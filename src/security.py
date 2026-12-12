import json
import logging
import re
from urllib.parse import urlsplit

from flask import Flask, Response, abort, current_app, jsonify, request
from flask_limiter import Limiter
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

logger = logging.getLogger(__name__)

# Where browsers send what the policy would block: Firefox and others to report-uri, Chrome to
# the endpoint report-to names, which the Reporting-Endpoints header defines.
CSP_REPORT_PATH = "/csp-report"

# A report is a few hundred bytes; anything this large is not one.
_MAX_REPORT_BYTES = 16 * 1024

# What a page may load, besides itself. Only reported for now, in the browser's console and to
# the app's log: the pages no longer have inline scripts, but until the log stays quiet in use,
# an enforced policy could still stop something that was missed.
def _reported_policy(frame_ancestors: str) -> str:
    return "; ".join(
        [
            "default-src 'self'",
            "script-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://www.gstatic.com",
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com",
            "font-src 'self' data: https://cdn.jsdelivr.net https://fonts.gstatic.com",
            "img-src 'self' data: blob:",
            "media-src 'self' blob:",
            # The service worker fetches the CDN files the player needs, to keep them for offline use
            "connect-src 'self' https://cdn.jsdelivr.net",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            f"frame-ancestors {frame_ancestors}",
            f"report-uri {CSP_REPORT_PATH}",
            "report-to csp",
        ]
    )


_REPORTED_POLICY = _reported_policy("'none'")
# For a page made to be shown in a frame on another site, as the embedded player
_FRAMEABLE_POLICY = _reported_policy("*")

# Cross-Origin-Opener-Policy stays out: it can cut off the window the Cast SDK talks to.
_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
}

# Methods that change nothing; any other must come from a page of the app itself.
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def register_security(app: Flask) -> None:
    """
    Adds the security checks and headers to every request of the app.

    Args:
        app: The Flask application.
    """
    app.before_request(reject_other_sites)
    app.before_request(refuse_oversized_uploads)
    app.after_request(add_security_headers)
    app.register_error_handler(RequestEntityTooLarge, upload_too_large)


def allow_upload(max_bytes: int):
    """
    Lets a route take a larger request body than the app's MAX_CONTENT_LENGTH.

    Put it right below the route decorator, so it marks the function the route calls.

    Args:
        max_bytes: The largest body the route takes.
    """

    def mark(view):
        view.max_upload_bytes = max_bytes
        return view

    return mark


def allow_framing(view):
    """
    Lets any site show the route's page in a frame, as the embedded player is made to be.

    Every other page stays out of frames, so another site can't lay its own over the app's
    buttons. Put it right below the route decorator, so it marks the function the route calls.
    """
    view.allow_framing = True
    return view


def refuse_oversized_uploads() -> None:
    """
    Refuses a request whose body is larger than its route takes, before any of it is read.

    The limit is the app's MAX_CONTENT_LENGTH, or what the route allows with allow_upload. A body
    sent without a length is cut off at the same limit while it is read.
    """
    view = current_app.view_functions.get(request.endpoint)
    limit = getattr(view, "max_upload_bytes", None)
    if limit is not None:
        request.max_content_length = limit
    limit = request.max_content_length
    if limit is not None and (request.content_length or 0) > limit:
        abort(413)


def upload_too_large(error: RequestEntityTooLarge):
    """
    Tells the sender the upload was too large, as JSON to the app's own scripts.
    """
    limit = request.max_content_length
    message = "The upload is too large"
    if limit:
        message += f": the app takes at most {limit // (1024 * 1024)} MB"
    wants_json = (
        request.is_json
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.accept_mimetypes.best == "application/json"
    )
    if wants_json:
        return jsonify({"error": message}), 413
    return Response(message, status=413, mimetype="text/plain")


def trust_proxies(app: Flask, count: int) -> None:
    """
    Lets the app see a visitor's own address and scheme behind reverse proxies.

    Behind a proxy, every request comes from the proxy's address, so all visitors would share
    the login limit and one could lock out the owner. With the number of proxies before the
    app, the address is taken from the X-Forwarded-For header those proxies add. Without
    proxies, the count must stay 0: the header could then be made up to get around the limit.

    Args:
        app: The Flask application.
        count: The number of reverse proxies in front of the app.
    """
    if count > 0:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=count, x_proto=count, x_host=count)


def reject_other_sites() -> None:
    """
    Refuses a change that comes from another site, so a visitor can't be tricked into sending it.

    Browsers say where a request comes from. Sec-Fetch-Site must then be same-origin; a browser
    that doesn't send it, as over plain HTTP, still sends Origin, which must be this host. A
    request with neither is not a browser's.
    """
    if request.method in _SAFE_METHODS:
        return
    # Reports are sent by the browser itself, not by a page, and change nothing
    if request.path == CSP_REPORT_PATH:
        return
    site = request.headers.get("Sec-Fetch-Site")
    if site is not None:
        if site not in ("same-origin", "none"):
            abort(403)
        return
    origin = request.headers.get("Origin")
    if origin is not None and (origin == "null" or urlsplit(origin).netloc != request.host):
        abort(403)


def add_security_headers(response):
    """
    Adds the security headers to a response.

    The help is left out of the reported policy: it is the documentation site, whose theme
    runs inline scripts of its own and holds nothing but our own pages.

    Args:
        response: The response.

    Returns:
        Response: The same response, with the headers added.
    """
    frameable = getattr(current_app.view_functions.get(request.endpoint), "allow_framing", False)
    for name, value in _HEADERS.items():
        if not (frameable and name == "X-Frame-Options"):
            response.headers.setdefault(name, value)
    if request.blueprint != "help":
        response.headers["Content-Security-Policy-Report-Only"] = (
            _FRAMEABLE_POLICY if frameable else _REPORTED_POLICY
        )
        response.headers["Reporting-Endpoints"] = f'csp="{CSP_REPORT_PATH}"'
    return response


def register_csp_reports(app: Flask, limiter: Limiter) -> None:
    """
    Adds the endpoint where browsers report what the Content-Security-Policy would block.

    Each report becomes a warning in the app's log, so pages that still break the policy show
    up there, from any visitor, before it is enforced. Anyone can send one, without logging in:
    the endpoint takes one small report at a time, a limited number a minute, and logs only
    short, single-line fields of it.

    Args:
        app: The Flask application.
        limiter: Limits how many reports one address can send.
    """

    @limiter.limit("30 per minute")
    def csp_report() -> Response:
        if (request.content_length or 0) > _MAX_REPORT_BYTES:
            abort(413)
        try:
            data = json.loads(request.get_data(cache=False) or b"null")
        except ValueError:
            abort(400)
        violations = _violations(data)
        if not violations:
            abort(400)
        for violation in violations:
            logger.warning(
                "Content-Security-Policy would block %s on %s (%s), from %s line %s: %s",
                violation["directive"],
                violation["page"],
                violation["blocked"],
                violation["source"],
                violation["line"],
                violation["sample"],
            )
        return Response(status=204)

    app.add_url_rule(CSP_REPORT_PATH, "csp_report", csp_report, methods=["POST"])


def _violations(data: object) -> list[dict[str, str]]:
    """
    Reads the violations from a report in either format browsers send.

    report-uri sends {"csp-report": {...}} with dashed names; the Reporting API sends a list
    of reports, each {"type": "csp-violation", "body": {...}} with camelCase names.

    Args:
        data: The parsed JSON of the request.

    Returns:
        list[dict[str, str]]: The violations, with their fields made safe to log.
    """
    if isinstance(data, dict) and isinstance(data.get("csp-report"), dict):
        report = data["csp-report"]
        return [
            _loggable(
                directive=report.get("effective-directive") or report.get("violated-directive"),
                page=report.get("document-uri"),
                blocked=report.get("blocked-uri"),
                source=report.get("source-file"),
                line=report.get("line-number"),
                sample=report.get("script-sample"),
            )
        ]
    if isinstance(data, list):
        return [
            _loggable(
                directive=body.get("effectiveDirective"),
                page=body.get("documentURL"),
                blocked=body.get("blockedURL"),
                source=body.get("sourceFile"),
                line=body.get("lineNumber"),
                sample=body.get("sample"),
            )
            for item in data[:10]
            if isinstance(item, dict)
            and item.get("type") == "csp-violation"
            and isinstance(body := item.get("body"), dict)
        ]
    return []


def _loggable(**fields: object) -> dict[str, str]:
    """
    Makes report fields safe to log: one line each, short, and a page only by its path.

    Args:
        **fields: The fields of one violation, as the browser sent them.

    Returns:
        dict[str, str]: The same fields as short, single-line text.
    """
    safe = {}
    for name, value in fields.items():
        text = "" if value is None else str(value)
        if name == "page":
            # The path is enough to find the page; a query could hold a search or a token
            text = urlsplit(text).path
        safe[name] = re.sub(r"[\x00-\x1f\x7f]", " ", text)[:200] or "-"
    return safe
