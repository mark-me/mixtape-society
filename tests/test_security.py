"""Tests for the security headers, for refusing changes sent from other sites, and for what
reaches a page or the audio cache without a login."""

import json
import logging
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from conftest import PASSWORD


def test_every_answer_carries_the_security_headers(client):
    headers = client.get("/").headers

    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "same-origin"
    assert "camera=()" in headers["Permissions-Policy"]


def test_the_content_security_policy_only_reports_for_now(client):
    headers = client.get("/").headers

    assert "default-src 'self'" in headers["Content-Security-Policy-Report-Only"]
    assert "Content-Security-Policy" not in headers


def test_the_help_has_no_content_security_policy(client):
    assert "Content-Security-Policy-Report-Only" not in client.get("/help/").headers


def test_the_session_cookie_stays_on_this_site(client):
    cookie = client.post("/auth/login", data={"password": "wrong"}).headers["Set-Cookie"]

    assert "SameSite=Lax" in cookie
    assert "HttpOnly" in cookie


@pytest.mark.parametrize(
    "headers",
    [
        {"Sec-Fetch-Site": "cross-site"},
        {"Sec-Fetch-Site": "same-site"},
        {"Origin": "https://evil.example"},
        {"Origin": "null"},
    ],
)
def test_a_change_from_another_site_is_refused(owner, headers):
    assert owner.post("/resync", headers=headers).status_code == 403


@pytest.mark.parametrize(
    "headers",
    [
        {"Sec-Fetch-Site": "same-origin"},
        {"Sec-Fetch-Site": "none"},
        {"Origin": "http://localhost"},
        {},
    ],
)
def test_a_change_from_the_app_itself_passes(client, headers):
    response = client.post("/auth/login", data={"password": PASSWORD}, headers=headers)

    assert response.status_code == 302


def test_reading_from_another_site_is_not_refused(client):
    assert client.get("/robots.txt", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200


ATTACK = '<script>alert(document.cookie)</script><img src=x onerror=alert(1)>'


@pytest.mark.parametrize("template", ["gift-playful.html", "gift-elegant.html"])
@pytest.mark.parametrize("field", ["gift_note", "liner_notes"])
def test_markup_in_a_gift_note_is_shown_as_text(app, template, field):
    from flask import render_template

    mixtape = {"slug": "tape", "title": "Tape", "tracks": [], "cover": None, "liner_notes": ""}
    note = ATTACK if field == "gift_note" else ""
    if field == "liner_notes":
        mixtape["liner_notes"] = ATTACK
    with app.test_request_context("/play/gift-playful/tape"):
        page = render_template(template, mixtape=mixtape, slug="tape", gift_note=note,
                               receiver_name="", from_name="", is_gift=True)

    assert "<script>alert" not in page
    assert "<img src=x" not in page
    assert "&lt;script&gt;alert(document.cookie)&lt;/script&gt;" in page


def test_no_template_writes_markup_unescaped():
    templates = Path(__file__).parent.parent / "src" / "templates"
    unescaped = [
        f"{page.name}:{number}"
        for page in templates.glob("*.html")
        for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1)
        for use in re.findall(r"[^{]*\|\s*safe\b", line)
        if "tojson" not in use
    ]

    assert unescaped == []


@pytest.fixture
def cached_file(app):
    cached = Path(app.config["AUDIO_CACHE_DIR"]) / "0123456789abcdef_medium_192k.mp3"
    cached.write_bytes(b"audio")
    yield cached
    cached.unlink(missing_ok=True)


def test_the_audio_cache_cannot_be_cleared_without_logging_in(client, cached_file):
    response = client.post("/play/admin/cache/clear")

    assert response.status_code == 302
    assert cached_file.exists()


def test_the_audio_cache_figures_need_a_login(client):
    assert client.get("/play/admin/cache/stats").status_code == 302


def test_the_owner_can_clear_the_audio_cache(owner, cached_file):
    response = owner.post("/play/admin/cache/clear")

    assert response.status_code == 200
    assert not cached_file.exists()


# Google serves these itself and changes them, so they can't be pinned or hashed.
UNPINNABLE_HOSTS = {"fonts.googleapis.com", "www.gstatic.com"}


class _ResourceFinder(HTMLParser):
    """Collects the scripts and stylesheets a page loads from other hosts, with their attributes.

    An HTML parser rather than a regular expression, so <SCRIPT SRC=...>, single quotes and
    attributes in any order are found too.
    """

    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        attributes = {name: value or "" for name, value in attrs}
        if tag == "script":
            url = attributes.get("src", "")
        elif tag == "link" and "stylesheet" in attributes.get("rel", "").lower().split():
            url = attributes.get("href", "")
        else:
            return
        if url.startswith(("https://", "http://", "//")):
            self.found.append((url, attributes))


def _external_resources():
    templates = Path(__file__).parent.parent / "src" / "templates"
    for page in templates.glob("*.html"):
        finder = _ResourceFinder()
        finder.feed(page.read_text(encoding="utf-8"))
        for url, attributes in finder.found:
            yield page.name, attributes, url


def test_every_script_and_stylesheet_from_elsewhere_is_pinned_and_checked():
    resources = list(_external_resources())
    assert resources

    unchecked = []
    for page, attributes, url in resources:
        if urlsplit(url).hostname in UNPINNABLE_HOSTS:
            continue
        pinned = re.search(r"@\d+\.\d+\.\d+|/ajax/libs/[^/]+/\d+\.\d+\.\d+/", url)
        checked = attributes.get("integrity", "").startswith("sha384-") and attributes.get("crossorigin") == "anonymous"
        if not (pinned and checked):
            unchecked.append(f"{page}: {url}")

    assert unchecked == []


def test_bootstrap_is_loaded_once():
    loads = [url for _, _, url in _external_resources() if url.endswith("bootstrap.bundle.min.js")]

    assert len(loads) == 1


# What the policy would block is reported to /csp-report and logged, so pages that still break it
# show up in the log before it is enforced. Each test sends from its own address, as the limit on
# reports counts per address in the app all tests share.

FIREFOX_REPORT = {
    "csp-report": {
        "document-uri": "https://mixtape.example/mixtapes/?q=secret",
        "violated-directive": "script-src-attr",
        "effective-directive": "script-src-attr",
        "blocked-uri": "inline",
        "source-file": "https://mixtape.example/mixtapes/",
        "line-number": 12,
        "script-sample": "window.location.href='/editor'",
    }
}

CHROME_REPORT = [
    {
        "type": "csp-violation",
        "url": "https://mixtape.example/mixtapes/",
        "body": {
            "documentURL": "https://mixtape.example/mixtapes/",
            "effectiveDirective": "img-src",
            "blockedURL": "https://via.placeholder.com/400",
            "sourceFile": None,
            "lineNumber": None,
            "sample": "",
        },
    }
]


def _report(client, body, address, **headers):
    data = body if isinstance(body, (str, bytes)) else json.dumps(body)
    return client.post(
        "/csp-report",
        data=data,
        content_type=headers.pop("content_type", "application/csp-report"),
        headers=headers,
        environ_base={"REMOTE_ADDR": address},
    )


def test_the_policy_says_where_to_report(client):
    headers = client.get("/").headers

    assert "report-uri /csp-report" in headers["Content-Security-Policy-Report-Only"]
    assert "report-to csp" in headers["Content-Security-Policy-Report-Only"]
    assert headers["Reporting-Endpoints"] == 'csp="/csp-report"'


def test_a_report_from_firefox_is_logged(client, caplog):
    with caplog.at_level(logging.WARNING, logger="security"):
        assert _report(client, FIREFOX_REPORT, "198.51.100.1").status_code == 204

    logged = caplog.messages[-1]
    assert "script-src-attr" in logged
    assert "window.location.href='/editor'" in logged
    assert "/mixtapes/" in logged
    assert "secret" not in logged  # a page by its path only: a query can hold a search


def test_a_report_from_chrome_is_logged(client, caplog):
    with caplog.at_level(logging.WARNING, logger="security"):
        response = _report(client, CHROME_REPORT, "198.51.100.2", content_type="application/reports+json")

    assert response.status_code == 204
    assert "img-src" in caplog.messages[-1]
    assert "(https://via.placeholder.com/400)" in caplog.messages[-1]


def test_a_report_is_taken_without_a_login_and_whatever_site_the_browser_names(client):
    # The browser sends reports itself; they change nothing, so the check on other sites is off
    response = _report(client, FIREFOX_REPORT, "198.51.100.3", **{"Sec-Fetch-Site": "cross-site"})
    assert response.status_code == 204


def test_a_report_is_logged_on_one_line(client, caplog):
    report = {"csp-report": {**FIREFOX_REPORT["csp-report"], "script-sample": "x\nFAKE LOG LINE"}}
    with caplog.at_level(logging.WARNING, logger="security"):
        _report(client, report, "198.51.100.4")

    assert "\n" not in caplog.messages[-1]


@pytest.mark.parametrize("body", ["not json", {"something": "else"}, [{"type": "deprecation", "body": {}}]])
def test_what_is_not_a_report_is_refused(client, body):
    assert _report(client, body, "198.51.100.5").status_code == 400


def test_a_report_too_large_to_be_one_is_refused(client):
    report = {"csp-report": {**FIREFOX_REPORT["csp-report"], "script-sample": "x" * 20_000}}
    assert _report(client, report, "198.51.100.6").status_code == 413


def test_one_address_can_send_a_limited_number_of_reports(client):
    codes = [_report(client, FIREFOX_REPORT, "198.51.100.7").status_code for _ in range(31)]
    assert codes[:30] == [204] * 30
    assert codes[30] == 429
