"""Tests for the templates: every URL they ask for exists, and the pages render."""

import re
import subprocess
from pathlib import Path

import pytest
from flask import render_template

SRC = Path(__file__).parent.parent / "src"


def _endpoints_asked_for() -> list[tuple[str, str]]:
    found = subprocess.run(
        ["git", "grep", "-n", "-oE", r"""url_for\(\s*['"][^'"]+""", "--", "templates", "routes", "app.py"],
        cwd=SRC,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    asked = []
    for line in found.splitlines():
        place, _, call = line.rpartition(":")
        asked.append((place, re.sub(r"""url_for\(\s*['"]""", "", call)))
    return asked


def test_every_url_for_names_an_endpoint_that_exists(app):
    endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
    asked = _endpoints_asked_for()

    assert asked
    missing = [f"{place}: {name}" for place, name in asked if not name.startswith(".") and name not in endpoints]
    assert missing == []


@pytest.fixture
def mixtape():
    return {
        "slug": "test-tape",
        "title": "Test tape",
        "cover": "covers/test-tape.jpg",
        "liner_notes": "",
        "created_at": "2026-11-01T12:00:00",
        "updated_at": "2026-11-01T12:00:00",
        "tracks": [
            {
                "artist": "Artist",
                "album": "Album",
                "track": "Track",
                "duration": "3:00",
                "path": "Artist/Album/01 Track.flac",
                "filename": "01 Track.flac",
                "cover": "covers/Artist_Album.jpg",
            }
        ],
    }


def test_the_public_player_shows_track_covers(app, mixtape):
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    assert 'src="/covers/Artist_Album.jpg"' in page


def test_the_indexing_page_renders(app):
    status = {"status": "rebuilding", "current": 1, "total": 10, "progress": 0.1, "started_at": None}
    with app.test_request_context("/"):
        page = render_template("indexing.html", status=status)

    assert '"/indexing-status"' in page


def test_the_owners_play_link_goes_to_the_public_player(owner):
    response = owner.get("/mixtapes/play/test-tape")

    assert response.status_code == 302
    assert response.headers["Location"] == "/play/share/test-tape"


# The pages the app serves itself: its templates, and the HTML among its static files (the gift
# reveal demos). The help is left out: it is the documentation site, with a policy of its own.
PAGES = [*(SRC / "templates").rglob("*.html"), *(SRC / "static").rglob("*.html")]


def test_no_page_has_an_inline_event_handler():
    # The Content-Security-Policy allows no inline scripts, onclick and the like included: once
    # it is enforced, such a handler does nothing.
    handler = re.compile(r"""<[^>]*\son[a-z]+\s*=\s*["']""", re.IGNORECASE)
    found = [
        f"{page.relative_to(SRC)}:{number}"
        for page in PAGES
        for number, line in enumerate(page.read_text().splitlines(), start=1)
        if handler.search(line)
    ]
    assert not found, f"Inline event handlers: {found}"


def test_no_static_page_has_an_inline_script():
    # Templates still have some, which keeps the policy at report-only; static pages have none.
    # Except the custom Cast receiver: it runs on the Chromecast, not in the app, and is unused
    # while the player casts to Google's default receiver.
    inline = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.IGNORECASE)
    pages = [page for page in (SRC / "static").rglob("*.html") if page.name != "cast_receiver.html"]
    found = [str(page.relative_to(SRC)) for page in pages if inline.search(page.read_text())]
    assert not found, f"Inline scripts: {found}"


@pytest.mark.parametrize("style", ["elegant", "playful"])
def test_each_element_a_gift_demo_script_looks_up_is_on_its_page(style):
    page = (SRC / "static" / "mockups" / f"mockup-{style}.html").read_text()
    script = (SRC / "static" / "mockups" / f"mockup-{style}.js").read_text()
    assert f'<script src="mockup-{style}.js"></script>' in page
    looked_up = set(re.findall(r"getElementById\('([^']+)'\)", script))
    missing = sorted(i for i in looked_up if f'id="{i}"' not in page)
    assert looked_up and not missing, f"Not on the page: {missing}"


def test_the_mixtapes_page_links_to_the_editor(owner):
    page = owner.get("/mixtapes/").get_data(as_text=True)
    assert 'href="/editor/"' in page
