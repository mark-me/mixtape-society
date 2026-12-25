"""Tests for the templates: every URL they ask for exists, and the pages render."""

import json
import re
import subprocess
from pathlib import Path

import pytest
from flask import render_template

from mixtape_manager import MixtapeManager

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


def test_the_foot_of_a_page_shows_the_version(app, mixtape, monkeypatch):
    monkeypatch.setenv("APP_VERSION", "9.8.7")
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    footer = re.search(r"<footer.*?</footer>", page, re.S)
    assert footer and "Mixtape Society • 9.8.7" in footer.group()
    assert page.count("9.8.7") == 1, "The version shows in another place too"


@pytest.mark.parametrize("cover", ["covers/test-tape.jpg", None])
def test_the_link_preview_tags_name_full_addresses_once(app, mixtape, cover):
    mixtape["cover"] = cover
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    def contents(attribute: str, name: str) -> list[str]:
        return re.findall(rf'<meta {attribute}="{name}" content="([^"]*)"', page)

    for attribute, name in [("property", "og:image"), ("name", "twitter:image"), ("name", "twitter:card")]:
        assert len(contents(attribute, name)) == 1, name
    for image in contents("property", "og:image") + contents("name", "twitter:image"):
        assert image.startswith("http://"), image
    # The card shows the same picture as the other link previews
    assert contents("name", "twitter:image") == contents("property", "og:image")


def test_the_indexing_page_renders(app):
    status = {"status": "rebuilding", "current": 1, "total": 10, "progress": 0.1, "started_at": None}
    with app.test_request_context("/"):
        page = render_template("indexing.html", status=status)

    assert 'data-status-url="/indexing-status"' in page
    assert 'data-landing-url="/"' in page


def test_liner_notes_cannot_end_the_players_data_block(app, mixtape):
    mixtape["liner_notes"] = "</script><script>alert(1)</script>"
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    block = re.search(r'<script type="application/json" id="mixtape-data">(.*?)</script>', page, re.S)
    assert block, "No mixtape data on the page"
    data = json.loads(block.group(1))
    assert data["rawMarkdown"] == mixtape["liner_notes"]
    assert data["tracks"] == mixtape["tracks"]
    assert "<script>alert(1)" not in page


def test_there_is_no_owners_play_address_any_more(owner):
    assert owner.get("/mixtapes/play/test-tape").status_code == 404


# The pages the app serves itself: its templates, and the HTML among its static files (the gift
# reveal demos). The help is left out: it is the documentation site, with a policy of its own.
PAGES = [*(SRC / "templates").rglob("*.html"), *(SRC / "static").rglob("*.html")]


# UTF-8 read as Windows-1252 and saved again: "–" becomes "â€“", "é" becomes "Ã©"
MOJIBAKE = re.compile("â€|Ã[\u0080-\u00bf]|Â[\u00a0-\u00bf]|ðŸ")
OWN_FILES = [
    path
    for pattern in ("*.html", "*.js", "*.css")
    for path in [*(SRC / "templates").rglob(pattern), *(SRC / "static").rglob(pattern)]
    if "vendor" not in path.parts and not path.name.endswith(".min.js")
]


def test_no_page_shows_text_that_was_saved_in_the_wrong_encoding():
    found = [
        f"{path.relative_to(SRC)}:{number}"
        for path in OWN_FILES
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if MOJIBAKE.search(line)
    ]
    assert OWN_FILES and not found, f"Mangled characters: {found}"


# Dutch words that slipped into the interface before; the app speaks English
DUTCH = re.compile(
    r"\b(opslaan|opgeslagen|wachtwoord|afspelen|bewerken|verwijderen|annuleren|mislukt|inloggen|zoeken|gedeeld)\b",
    re.IGNORECASE,
)


def test_no_page_shows_dutch_words():
    comment = re.compile(r"^\s*(//|\*|/\*|<!--|\{#)")
    found = [
        f"{path.relative_to(SRC)}:{number}"
        for path in OWN_FILES
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if DUTCH.search(line) and not comment.match(line)
    ]
    assert not found, f"Dutch in the interface: {found}"


# Words that only Dutch has, for the code: comments, docstrings and log messages are English too
DUTCH_IN_CODE = re.compile(
    r"\b(wordt|worden|deze|zorgt|zodat|niet|nieuwe|aanmaken|gerenderde|mislukt|opslaan|eenvoudige|wachtwoord)\b",
    re.IGNORECASE,
)
CODE = [
    path
    for pattern in ("*.py", "*.js", "*.html", "*.css")
    for path in SRC.rglob(pattern)
    if "vendor" not in path.parts and not path.name.endswith((".min.js", ".min.css"))
]


def test_the_code_is_in_english():
    found = [
        f"{path.relative_to(SRC)}:{number}"
        for path in CODE
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if DUTCH_IN_CODE.search(line)
    ]
    assert CODE and not found, f"Dutch in the code: {found}"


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


def test_no_page_has_an_inline_script():
    # The Content-Security-Policy blocks them. A JSON data block is not run, so it may stay.
    inline = re.compile(r"<script(?![^>]*\bsrc=)(?![^>]*type=\"application/json\")[^>]*>", re.IGNORECASE)
    found = [str(page.relative_to(SRC)) for page in PAGES if inline.search(page.read_text())]
    assert not found, f"Inline scripts: {found}"


@pytest.mark.parametrize(
    "page_name", ["mockups/mockup-elegant.html", "mockups/mockup-playful.html", "cast_receiver.html"]
)
def test_each_element_a_static_page_script_looks_up_is_on_its_page(page_name):
    # The scripts that were inline in these pages, now in a file of their own next to them
    page_path = SRC / "static" / page_name
    script_path = page_path.with_suffix(".js")
    page = page_path.read_text()
    script = script_path.read_text()
    assert f'<script src="{script_path.name}"></script>' in page
    looked_up = set(re.findall(r"getElementById\('([^']+)'\)", script))
    missing = sorted(i for i in looked_up if f'id="{i}"' not in page)
    assert looked_up and not missing, f"Not on the page: {missing}"


def test_the_mixtapes_page_links_to_the_editor(owner):
    page = owner.get("/mixtapes/").get_data(as_text=True)
    assert 'href="/editor/"' in page


def test_the_gift_defaults_checkbox_says_it_saves_the_style_too(owner):
    # saveGiftPreferences() in qrShare.js sends creator_name and default_unwrap_style
    page = owner.get("/mixtapes/").get_data(as_text=True)
    assert 'Save "From" name and style as default' in page


def _preloaded(page: str) -> dict:
    block = re.search(r'<script type="application/json" id="preloaded-mixtape">(.*?)</script>', page, re.S)
    assert block, "No preloaded mixtape on the page"
    return json.loads(block.group(1))


def test_the_editor_gets_a_new_mixtape_as_data_not_as_a_script(owner):
    page = owner.get("/editor/").get_data(as_text=True)

    assert "window.PRELOADED_MIXTAPE" not in page
    mixtape = _preloaded(page)
    assert mixtape["title"] == ""
    assert mixtape["cover"] is None
    assert mixtape["tracks"] == []


def test_a_title_cannot_end_the_editors_data_block(owner, monkeypatch):
    # tojson writes <, > and & as \\u escapes, so "</script>" in a title stays inside the block
    title = '</script><script>alert(1)</script>'
    stored = {"title": title, "cover": "covers/data-block.jpg", "tracks": [], "slug": "data-block"}
    monkeypatch.setattr(MixtapeManager, "get", lambda self, slug: stored)

    page = owner.get("/editor/data-block").get_data(as_text=True)

    mixtape = _preloaded(page)
    assert mixtape["title"] == title
    assert mixtape["cover"] == "/mixtapes/files/covers/data-block.jpg"
    assert "<script>alert(1)" not in page


def test_the_editor_for_a_mixtape_that_is_not_there_is_not_found(owner):
    assert owner.get("/editor/not-there").status_code == 404


def test_the_database_error_page_has_the_marker_that_opens_the_recovery_modal():
    # No script of its own: databaseCorruption.js, on every page, opens the modal when it finds this
    script = (SRC / "static" / "js" / "base" / "databaseCorruption.js").read_text()
    page = (SRC / "templates" / "database_error.html").read_text()
    assert "getElementById('database-corruption-detected')" in script
    assert 'id="database-corruption-detected"' in page



_CLICK = r"""\s*\??\.\s*(?:addEventListener\(\s*['"]click|onclick\s*=)"""


def _has_a_click_handler(button: str, scripts: list[str]) -> bool:
    quoted = rf"""['"`]#?{re.escape(button)}['"`]"""
    for text in scripts:
        # Looked up and given a handler in one statement
        if re.search(quoted + r"\s*\)" + _CLICK, text):
            return True
        # Looked up into a name that gets a handler
        for name in re.findall(r"(?:const|let|var)\s+(\w+)\s*=[^;\n]*?" + quoted, text):
            if re.search(rf"\b{name}" + _CLICK, text):
                return True
        # Handed to the share code, which gives each button it selects a handler (qrShare.js)
        if re.search(r"shareButtonSelector:\s*" + quoted, text):
            return True
    return False


def _buttons_without_a_click_handler() -> list[str]:
    # The pages have no inline scripts (the security policy forbids them), so a button with an id
    # and no Bootstrap or form behaviour of its own does something only if a script handles its click
    scripts = [p.read_text() for p in (SRC / "static" / "js").rglob("*.js") if "vendor" not in p.parts]
    dead = []
    for template in sorted((SRC / "templates").glob("*.html")):
        for tag in re.findall(r"<button\b[^>]*>", template.read_text(), re.S):
            found = re.search(r'\bid="([^"{}]+)"', tag)
            if not found or re.search(r'data-bs-(?:toggle|dismiss|target)=|type="submit"', tag):
                continue
            if not _has_a_click_handler(found.group(1), scripts):
                dead.append(f"{template.name}: {found.group(1)}")
    return dead


def test_every_button_has_a_click_handler():
    # "Play mixtape" lost its handler in a refactor and did nothing for months, unnoticed
    assert _buttons_without_a_click_handler() == []


def test_each_button_a_keyboard_shortcut_presses_is_on_the_player(app, mixtape):
    # A shortcut presses a button by its id; a renamed button would leave the key doing nothing
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)
    script = (SRC / "static" / "js" / "player" / "keyboardShortcuts.js").read_text()
    pressed = set(re.findall(r"""^\s+(?:'[^']+'|\w+): '([\w-]+)',$""", script, re.MULTILINE))
    pressed |= set(re.findall(r"getElementById\('([^']+)'\)", script))
    missing = sorted(i for i in pressed if f'id="{i}"' not in page)
    assert pressed and not missing, f"Not on the player: {missing}"
    assert "initKeyboardShortcuts();" in (SRC / "static" / "js" / "player" / "index.js").read_text()


def test_the_download_button_keeps_its_place_until_it_shows(app, mixtape):
    # display: none would move the tracklist down as it shows, just as a listener taps a track
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    button = re.search(r'<button id="download-mixtape-btn"[^>]*>', page).group(0)
    assert 'style="visibility: hidden;"' in button


def test_the_player_says_when_the_mixtape_last_changed_in_english(app, mixtape):
    mixtape["updated_at"] = "2026-11-02T14:30:00"
    with app.test_request_context("/play/share/test-tape"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    assert "Last changes: 2026-11-02 at 14:30" in page


def test_an_elegant_gift_without_a_cover_shows_the_default_cover(app, mixtape):
    # Not an image from elsewhere: the page must work without other sites, and offline
    mixtape["cover"] = None
    with app.test_request_context("/play/gift-elegant/test-tape"):
        page = render_template("gift-elegant.html", mixtape=mixtape)

    assert "url('/static/images/default_cover.jpg')" in page
    assert "placeholder.com" not in page


@pytest.mark.parametrize("page_name", ["play_mixtape.html", "embed_mixtape.html", "gift-playful.html"])
def test_a_mixtape_without_a_cover_shows_the_default_cover(app, mixtape, page_name):
    mixtape["cover"] = None
    with app.test_request_context("/"):
        page = render_template(page_name, mixtape=mixtape, public=True)

    assert 'src="/static/images/default_cover.jpg"' in page


@pytest.mark.parametrize("gift", ["gift-playful.html", "gift-elegant.html"])
def test_the_link_preview_of_a_gift_without_a_cover_shows_the_default_cover(app, mixtape, gift):
    mixtape["cover"] = None
    with app.test_request_context("/"):
        page = render_template(gift, mixtape=mixtape)

    assert '<meta property="og:image" content="http://localhost/static/images/default_cover.jpg"/>' in page


def test_my_mixtapes_shows_the_default_cover_for_a_mixtape_without_one(owner, mixtape, monkeypatch):
    mixtape["cover"] = None
    monkeypatch.setattr(MixtapeManager, "list_all", lambda self: [mixtape])

    page = owner.get("/mixtapes/").get_data(as_text=True)

    assert 'src="/static/images/default_cover.jpg" class="mixtape-cover"' in page


def test_random_shows_only_when_there_are_mixtapes(owner, mixtape, monkeypatch):
    monkeypatch.setattr(MixtapeManager, "list_all", lambda self: [mixtape])
    assert 'id="randomBtn"' in owner.get("/mixtapes/").get_data(as_text=True)

    monkeypatch.setattr(MixtapeManager, "list_all", lambda self: [])
    assert 'id="randomBtn"' not in owner.get("/mixtapes/").get_data(as_text=True)


GIFTS = ["gift-playful.html", "gift-elegant.html"]


def _gift_notes_data(page: str):
    block = re.search(r'<script type="application/json" id="gift-liner-notes-data">(.*?)</script>', page, re.S)
    return json.loads(block.group(1)) if block else None


@pytest.mark.parametrize("gift", GIFTS)
def test_a_gift_gets_its_liner_notes_to_show_as_the_player_does(app, mixtape, gift):
    mixtape["liner_notes"] = "Start with **#1**"
    with app.test_request_context(f"/play/{gift[:-5]}/test-tape"):
        page = render_template(gift, mixtape=mixtape)

    # As plain text first, for without JavaScript; then rendered by the gift's script
    assert re.search(r'id="gift-liner-notes">Start with \*\*#1\*\*<', page)
    assert _gift_notes_data(page) == {
        "notes": "Start with **#1**",
        "tracks": [{"track": "Track", "artist": "Artist"}],
    }
    assert "/static/js/player/giftLinerNotes.js" in page


@pytest.mark.parametrize("gift", GIFTS)
def test_liner_notes_cannot_end_a_gifts_data_block(app, mixtape, gift):
    mixtape["liner_notes"] = "</script><script>alert(1)</script>"
    with app.test_request_context(f"/play/{gift[:-5]}/test-tape"):
        page = render_template(gift, mixtape=mixtape)

    assert _gift_notes_data(page)["notes"] == mixtape["liner_notes"]
    assert "<script>alert(1)" not in page


@pytest.mark.parametrize("gift", GIFTS)
def test_a_gift_note_takes_the_place_of_the_liner_notes(app, mixtape, gift):
    mixtape["liner_notes"] = "The liner notes"
    with app.test_request_context(f"/play/{gift[:-5]}/test-tape"):
        page = render_template(gift, mixtape=mixtape, gift_note="For you, **Sam**")

    assert "For you, **Sam**" in page
    assert "The liner notes" not in page
    assert _gift_notes_data(page) is None
    assert "giftLinerNotes.js" not in page


@pytest.mark.parametrize("gift", GIFTS)
@pytest.mark.parametrize(("sender", "shown"), [("Mark", "From Mark"), ("", "From a friend")])
def test_a_gift_names_the_sender_from_its_link(app, mixtape, gift, sender, shown):
    # Not from the mixtape: a name saved with an older mixtape is no longer read
    mixtape["creator_name"] = "Saved name"
    with app.test_request_context(f"/play/{gift[:-5]}/test-tape"):
        page = render_template(gift, mixtape=mixtape, from_name=sender)

    assert f'<p class="creator">{shown}</p>' in page
    assert "Saved name" not in page
