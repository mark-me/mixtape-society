"""
A proxy for Firefox that answers the CDN's addresses from the copies in tests/browser/cdn.

Firefox doesn't let a test answer for a service worker, and the worker fetches the libraries
from the CDN when it installs. Through this proxy those requests get the copies too. It answers
a CDN host itself, with a certificate it makes for the run (the browser context ignores that the
certificate isn't trusted), and passes every other host on unchanged.
"""

import socket
import ssl
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path
from urllib.parse import quote

CDN_HOSTS = ("cdn.jsdelivr.net", "cdnjs.cloudflare.com", "www.gstatic.com")
CONTENT_TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
}


def _make_certificate(folder: Path) -> tuple[Path, Path]:
    cert, key = folder / "cdn.pem", folder / "cdn-key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
            "-subj", "/CN=cdn copies for tests",
            "-addext", "subjectAltName=" + ",".join(f"DNS:{host}" for host in CDN_HOSTS),
            "-keyout", str(key), "-out", str(cert),
        ],
        check=True,
        capture_output=True,
    )  # fmt: skip
    return cert, key


def _relay(source: socket.socket, target: socket.socket) -> None:
    try:
        while data := source.recv(65536):
            target.sendall(data)
    except OSError:
        pass
    finally:
        for end in (source, target):
            try:
                end.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def _read_head(stream) -> bytes:
    head = b""
    while not head.endswith(b"\r\n\r\n"):
        byte = stream.recv(1)
        if not byte:
            return b""
        head += byte
    return head


class CdnProxy:
    """Listens on 127.0.0.1, at the address `server`."""

    def __init__(self, folder: Path, answer: Callable[[str], tuple[int, str, bytes]]):
        self._answer = answer
        self._tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self._tls.load_cert_chain(*_make_certificate(folder))
        self._listener = socket.create_server(("127.0.0.1", 0))
        self.server = f"http://127.0.0.1:{self._listener.getsockname()[1]}"
        threading.Thread(target=self._accept, daemon=True).start()

    def firefox_prefs(self) -> dict:
        """Firefox settings that send only the CDN hosts through the proxy, and the rest direct."""
        hosts = " || ".join(f'host == "{host}"' for host in CDN_HOSTS)
        address = self.server.removeprefix("http://")
        pac = f'function FindProxyForURL(url, host) {{ return ({hosts}) ? "PROXY {address}" : "DIRECT"; }}'
        return {"network.proxy.type": 2, "network.proxy.autoconfig_url": "data:text/plain," + quote(pac)}

    def close(self) -> None:
        self._listener.close()

    def _accept(self) -> None:
        while True:
            try:
                client, _ = self._listener.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(client,), daemon=True).start()

    def _handle(self, client: socket.socket) -> None:
        with client:
            head = _read_head(client)
            if not head.startswith(b"CONNECT "):
                client.sendall(b"HTTP/1.1 405 Method Not Allowed\r\nContent-Length: 0\r\n\r\n")
                return
            host, _, port = head.split()[1].decode().rpartition(":")
            if host not in CDN_HOSTS:
                try:
                    upstream = socket.create_connection((host, int(port)), timeout=30)
                except OSError:
                    client.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
                    return
                client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                with upstream:
                    threading.Thread(target=_relay, args=(upstream, client), daemon=True).start()
                    _relay(client, upstream)
                return
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            try:
                with self._tls.wrap_socket(client, server_side=True) as tls:
                    self._serve(tls, host)
            except (OSError, ssl.SSLError):
                pass

    def _serve(self, tls: ssl.SSLSocket, host: str) -> None:
        while head := _read_head(tls):
            path = head.split(b" ", 2)[1].decode()
            status, content_type, body = self._answer(f"https://{host}{path}")
            reason = {200: "OK", 404: "Not Found"}[status]
            tls.sendall(
                f"HTTP/1.1 {status} {reason}\r\nContent-Type: {content_type}\r\n"
                f"Content-Length: {len(body)}\r\nAccess-Control-Allow-Origin: *\r\n"
                "Connection: keep-alive\r\n\r\n".encode()
                + body
            )


def answer_from(copies: Path) -> Callable[[str], tuple[int, str, bytes]]:
    """What a CDN address gets: its copy, an empty Cast library, or 404."""

    def answer(url: str) -> tuple[int, str, bytes]:
        if url.startswith("https://www.gstatic.com/cv/js/sender/"):
            return 200, "text/javascript", b""
        copy = copies / url.split("://", 1)[1].split("?", 1)[0]
        if copy.is_file():
            return 200, CONTENT_TYPES.get(copy.suffix, "application/octet-stream"), copy.read_bytes()
        return 404, "text/plain", b""

    return answer
