"""The owner writes a note on a track, and a listener reads it while that track plays."""

import json

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SLUG, open_player, wait_until_playing

NOTED = "noted-tape"
# Would run a script if the player put it in as HTML
NOTE = 'The night we met <img src=x onerror="window.injected=true">'


@pytest.fixture
def noted(app_url: str):
    """A mixtape whose first and third tracks have a note; returns its file."""
    folder = APP_DATA["root"] / "mixtapes"
    mixtape = json.loads((folder / f"{SLUG}.json").read_text())
    mixtape["title"] = "Noted tape"
    mixtape["tracks"][0]["note"] = NOTE
    mixtape["tracks"][2]["note"] = "Our last song"
    file = folder / f"{NOTED}.json"
    file.write_text(json.dumps(mixtape))
    yield file
    file.unlink()


def _play(page: Page, title: str) -> None:
    page.click(f'.track-item[data-title="{title}"] .play-overlay-btn')
    wait_until_playing(page, title)


def test_the_player_shows_the_note_of_the_track_that_plays(page: Page, app_url: str, noted):
    open_player(page, f"{app_url}/play/share/{NOTED}")
    note = page.locator("#bottom-now-note")

    _play(page, "First")
    expect(note).to_have_text(NOTE)
    expect(note).to_be_visible()
    assert page.evaluate("() => window.injected") is None

    _play(page, "Second")
    expect(note).to_be_hidden()

    _play(page, "Third")
    expect(note).to_have_text("Our last song")


def test_the_cassette_view_shows_the_note(page: Page, app_url: str, noted):
    open_player(page, f"{app_url}/play/share/{NOTED}")
    page.click(".view-mode-btn[data-mode=cassette]")
    note = page.locator("#cassette-note")

    page.click("#cassette-play")
    expect(note).to_have_text(NOTE)
    expect(note).to_be_visible()
    assert page.evaluate("() => window.injected") is None

    page.click("#cassette-forward")
    expect(note).to_be_hidden()


def test_the_cassette_view_shows_the_note_of_the_track_it_goes_on_with(page: Page, app_url: str, noted):
    open_player(page, f"{app_url}/play/share/{NOTED}")
    _play(page, "Third")
    # The player keeps where the listener is every few seconds
    page.wait_for_function("() => localStorage.getItem('noted-tape_playback_position')")

    open_player(page, f"{app_url}/play/share/{NOTED}")
    page.click(".view-mode-btn[data-mode=cassette]")

    expect(page.locator("#cassette-title").first).to_have_text("Third")
    expect(page.locator("#cassette-note")).to_have_text("Our last song")


def test_the_note_shows_offline(context, page: Page, app_url: str, noted):
    open_player(page, f"{app_url}/play/share/{NOTED}")
    page.click("#download-mixtape-btn")
    expect(page.locator("#download-mixtape-btn")).to_contain_text("Available offline", timeout=30000)

    context.set_offline(True)
    try:
        page.reload()
        page.wait_for_selector('.track-item[data-title="First"]')
        _play(page, "First")
        expect(page.locator("#bottom-now-note")).to_have_text(NOTE)
    finally:
        context.set_offline(False)


@pytest.fixture
def editor(context, page: Page, app_url: str, owner_cookies, noted) -> Page:
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/editor/{NOTED}")
    expect(page.locator("#playlist .playlist-item")).to_have_count(3)
    return page


def _row(editor: Page, title: str):
    return editor.locator("#playlist .playlist-item", has=editor.locator("strong", has_text=title))


def _save(editor: Page, file) -> dict:
    """Saves the mixtape; returns the note of each track by its title, in order."""
    with editor.expect_response("**/editor/save") as answer:
        editor.click("#save-playlist")
    assert answer.value.ok
    return {track["track"]: track.get("note") for track in json.loads(file.read_text())["tracks"]}


def test_the_owner_writes_a_note(editor: Page, noted):
    expect(_row(editor, "First").locator(".note-btn")).to_have_text(NOTE)
    second = _row(editor, "Second")
    expect(second.locator(".note-btn")).to_have_text("Add a note")

    second.locator(".note-btn").click()
    second.locator("textarea").press_sequentially("Loud, please")
    second.locator("textarea").press("Enter")

    expect(second.locator("textarea")).to_be_hidden()
    expect(second.locator(".note-btn")).to_have_text("Loud, please")
    assert _save(editor, noted) == {"First": NOTE, "Second": "Loud, please", "Third": "Our last song"}


def test_a_note_moves_and_goes_with_its_track(editor: Page, noted):
    # All three rows on the screen, for the mouse to reach
    editor.set_viewport_size({"width": 1280, "height": 1400})
    handle = _row(editor, "First").locator(".drag-handle").bounding_box()
    last = _row(editor, "Third").bounding_box()
    x, bottom = handle["x"] + 5, last["y"] + last["height"] - 4
    titles = editor.locator("#playlist .playlist-item strong")
    editor.mouse.move(x, handle["y"] + 5)
    editor.mouse.down()
    editor.mouse.move(x, bottom, steps=10)
    # The list takes no new place while its rows still slide to the one before (150 ms), and a
    # test drags faster than that: keep moving, and let go once the list shows the new order
    for step in range(50):
        if titles.all_inner_texts() == ["Second", "Third", "First"]:
            break
        editor.wait_for_timeout(100)
        editor.mouse.move(x, bottom - step % 2)
    editor.mouse.up()
    expect(titles).to_have_text(["Second", "Third", "First"])
    expect(_row(editor, "First").locator(".note-btn")).to_have_text(NOTE)

    _row(editor, "Third").locator(".remove-btn").click()

    assert _save(editor, noted) == {"Second": None, "First": NOTE}
