"""Tests for the service worker: it caches everything a saved player page needs offline.

A file missing from its lists only shows up offline, and then as a player that does not start:
one module that fails to load stops every module that imports it.
"""

import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath

import pytest

SRC = Path(__file__).parent.parent / "src"
STATIC = SRC / "static"
SERVICE_WORKER = (SRC / "service-worker.js").read_text()
PLAYER_TEMPLATES = [SRC / "templates" / "base.html", SRC / "templates" / "play_mixtape.html"]

_IMPORT = re.compile(r"""(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\s*\(?\s*['"]([^'"]+)['"]""")
_STATIC_PATH = re.compile(r"""['"`](/static/[^'"`$]+)['"`]""")
_CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)""")


def _listed(name: str) -> list[str]:
    block = re.search(rf"const {name} = \[(.*?)\];", SERVICE_WORKER, re.DOTALL)
    assert block, f"{name} not found in service-worker.js"
    return re.findall(r"'([^']+)'", block.group(1))


def _references(path: str) -> list[str]:
    """The /static/ paths a file asks for: imports and paths in scripts, url() in styles."""
    if path.endswith(".js"):
        text = (STATIC / path).read_text()
        refs = [a or b for a, b in _IMPORT.findall(text)] + _STATIC_PATH.findall(text)
    elif path.endswith(".css"):
        text = (STATIC / path).read_text()
        refs = [u for u in _CSS_URL.findall(text) if not u.startswith(("data:", "http", "#"))]
    else:
        return []
    found = []
    for ref in refs:
        if ref.startswith("/static/"):
            found.append(ref.removeprefix("/static/"))
        elif ref.startswith("."):
            found.append(str((STATIC / path).parent.joinpath(ref).resolve().relative_to(STATIC.resolve())))
    return found


def _player_page_files() -> set[str]:
    """Every file under /static/ the player page loads, following imports from the templates."""
    templates = "".join(t.read_text() for t in PLAYER_TEMPLATES)
    to_visit = re.findall(r"""url_for\(\s*'static',\s*filename='([^']+)'\s*\)""", templates)
    seen: set[str] = set()
    while to_visit:
        path = str(PurePosixPath(to_visit.pop()))
        if path not in seen:
            seen.add(path)
            if (STATIC / path).is_file():
                to_visit.extend(_references(path))
    return seen


def test_static_assets_exist():
    # One missing file fails the install, and the worker would never activate.
    missing = [p for p in _listed("STATIC_ASSETS") if not (STATIC / p.removeprefix("/static/")).is_file()]
    assert not missing, f"Listed in STATIC_ASSETS but not in src/static: {missing}"


def test_static_assets_cover_the_player_page():
    listed = {p.removeprefix("/static/") for p in _listed("STATIC_ASSETS")}
    missing = sorted(_player_page_files() - listed)
    assert not missing, f"The player page loads these, but STATIC_ASSETS does not cache them: {missing}"


def test_cdn_assets_are_the_urls_the_player_page_loads():
    # The page asks for exact URLs: another version of a library is never served from the cache.
    templates = "".join(t.read_text() for t in PLAYER_TEMPLATES)
    loaded = set(re.findall(r"""(?:src|href)="(https://cdn\.jsdelivr\.net/[^"]+)\"""", templates))
    assert set(_listed("CDN_ASSETS")) == loaded


def test_the_security_policy_lets_the_service_worker_fetch_the_cdn_files():
    # It fetches them with fetch(), which the service worker's own policy checks against connect-src
    from security import _REPORTED_POLICY

    connect = next(d for d in _REPORTED_POLICY.split("; ") if d.startswith("connect-src "))
    hosts = {re.match(r"https://[^/]+", url).group(0) for url in _listed("CDN_ASSETS")}
    assert hosts <= set(connect.split()[1:]), connect


# The audio handler runs in node, with stand-ins for the cache and the network. A request it
# cannot answer must still get a response: if its promise fails, the browser reports an unexpected
# error in the service worker, and the player gets nothing.
_AUDIO_HARNESS = r"""
const vm = require("node:vm");
const fs = require("node:fs");
const [source, scenario] = process.argv.slice(1);

const cut = () => new Response(new ReadableStream({
    start(controller) { controller.error(new DOMException("The operation was aborted.", "AbortError")); }
}), { status: 200, headers: { "Content-Type": "audio/flac" } });
const offline = () => Promise.reject(new TypeError("NetworkError when attempting to fetch resource."));
const network = {
    // The whole file is fetched to cache it, but reading it is cut off, as when the player skips
    "cut-off": [async () => cut(), offline, offline],
    // The whole file cannot be fetched, and neither can the range asked for
    "offline": [offline, offline, offline],
    // The file in the cache can no longer be read
    "cached": [offline, offline],
}[scenario];

const cache = {
    match: async () => (scenario === "cached" ? cut() : undefined),
    put: async () => {},
    delete: async () => true,
};
const context = vm.createContext({
    self: { addEventListener() {}, location: { origin: "https://mixtape.test" } },
    caches: { open: async () => cache },
    fetch: (...args) => network.shift()(...args),
    console: { log() {}, warn() {}, error() {} },
    URL, Request, Response, Headers, ReadableStream, DOMException,
});
vm.runInContext(fs.readFileSync(source, "utf8"), context);

const request = new Request("https://mixtape.test/play/Sam%20Cooke/Live/01.flac", { headers: { Range: "bytes=0-" } });
context.handleAudioRequest(request).then(
    (response) => process.stdout.write(`response ${response.status}`),
    (error) => process.stdout.write(`failed ${error.name}`),
);
"""


@pytest.mark.parametrize("scenario", ["cut-off", "offline", "cached"])
def test_an_audio_request_that_fails_still_gets_a_response(scenario):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")

    result = subprocess.run(
        [node, "-e", _AUDIO_HARNESS, str(SRC / "service-worker.js"), scenario],
        capture_output=True, text=True, check=True, timeout=30,
    )

    assert result.stdout == "response 503"
