"""The owner sees how long a mixtape is, and what is left on each side of a C60 or C90."""

import json

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA

TAPED = "taped"


@pytest.fixture
def open_editor(context, page: Page, app_url: str, owner_cookies):
    """Opens the editor with a mixtape of tracks this long: Track 1, Track 2 and so on.

    The library doesn't have these tracks, so the editor goes by what the mixtape's file says.
    """
    file = APP_DATA["root"] / "mixtapes" / f"{TAPED}.json"

    def _open(*durations: str, **fields) -> Page:
        tracks = [
            {"path": f"Nowhere/{n}.flac", "track": f"Track {n}", "artist": "Nobody", "album": "None", "duration": d}
            for n, d in enumerate(durations, start=1)
        ]
        file.write_text(json.dumps({"title": "Taped", "liner_notes": "", "tracks": tracks, **fields}))
        context.add_cookies(owner_cookies)
        page.goto(f"{app_url}/editor/{TAPED}")
        expect(page.locator("#playlist .playlist-item")).to_have_count(len(durations))
        return page

    yield _open
    file.unlink(missing_ok=True)


def _choose(editor: Page, tape: str) -> None:
    editor.get_by_label("Tape", exact=True).select_option(tape)


def _expect_rows(editor: Page, titles: list[str]) -> None:
    expect(editor.locator("#playlist > li strong")).to_have_text(titles)


def _save(editor: Page) -> dict:
    with editor.expect_response("**/editor/save") as answer:
        editor.click("#save-playlist")
    assert answer.value.ok
    return json.loads((APP_DATA["root"] / "mixtapes" / f"{TAPED}.json").read_text())


def test_without_a_tape_the_editor_shows_the_total_time_only(open_editor):
    editor = open_editor("20:00", "15:30", "1:02:03")

    expect(editor.locator("#total-time")).to_have_text("1:37:33")
    expect(editor.get_by_label("Tape", exact=True)).to_have_value("")
    expect(editor.locator("#time-left")).to_be_hidden()
    expect(editor.locator("#unknown-lengths")).to_be_hidden()
    _expect_rows(editor, ["Track 1", "Track 2", "Track 3"])
    saved = _save(editor)
    assert "tape_length" not in saved and "side_b" not in saved


def test_a_tape_splits_the_mixtape_where_side_a_is_full(open_editor):
    # Exactly 30 minutes fit on a side of a C60
    editor = open_editor("20:00", "10:00", "0:01", "9:59")

    _choose(editor, "60")

    _expect_rows(editor, ["Track 1", "Track 2", "Side B", "Track 3", "Track 4"])
    expect(editor.locator("#time-left span")).to_have_text(["Side A: 0:00 left", "Side B: 20:00 left"])
    expect(editor.locator(".does-not-fit")).to_have_count(0)
    saved = _save(editor)
    assert (saved["tape_length"], saved["side_b"]) == (60, 2)

    # The choice is there again, and no limit keeps the sides
    editor.reload()
    expect(editor.get_by_label("Tape", exact=True)).to_have_value("60")
    expect(editor.get_by_role("button", name="Remove the sides")).to_be_hidden()
    editor.get_by_label("Tape", exact=True).select_option("")
    expect(editor.locator("#time-left")).to_be_hidden()
    expect(editor.get_by_role("button", name="Remove the sides")).to_be_visible()
    saved = _save(editor)
    assert "tape_length" not in saved and saved["side_b"] == 2


def test_a_side_that_is_too_long_warns_and_still_saves(open_editor):
    editor = open_editor("20:00", "25:00", "20:00", "9:00", "5:00", side_b=2)

    _choose(editor, "60")

    # The sides the owner made stay as they are
    _expect_rows(editor, ["Track 1", "Track 2", "Side B", "Track 3", "Track 4", "Track 5"])
    expect(editor.locator("#time-left span")).to_have_text(["Side A: 15:00 too long", "Side B: 4:00 too long"])
    expect(editor.locator(".does-not-fit strong")).to_have_text(["Track 2", "Track 5"])
    assert _save(editor)["tape_length"] == 60

    _choose(editor, "90")
    expect(editor.locator("#time-left span")).to_have_text(["Side A: 0:00 left", "Side B: 11:00 left"])
    expect(editor.locator(".does-not-fit")).to_have_count(0)


def test_a_mixtape_that_fits_on_one_side_is_split_once_a_track_does_not(open_editor):
    editor = open_editor("20:00", "9:50")
    _choose(editor, "60")
    _expect_rows(editor, ["Track 1", "Track 2"])
    expect(editor.locator("#time-left span")).to_have_text(["Side A: 0:10 left", "Side B: 30:00 left"])

    # The track Second takes 16 seconds
    editor.fill("#searchInput", "se")
    editor.locator("li", has=editor.locator('.preview-btn[data-title="Second"]')).locator(".add-btn").click()

    _expect_rows(editor, ["Track 1", "Track 2", "Side B", "Second"])
    expect(editor.locator("#time-left span")).to_have_text(["Side A: 0:10 left", "Side B: 29:44 left"])


def test_a_first_track_longer_than_a_side_stays_on_side_a(open_editor):
    editor = open_editor("31:00", "3:00")

    _choose(editor, "60")

    _expect_rows(editor, ["Track 1", "Side B", "Track 2"])
    expect(editor.locator(".does-not-fit strong")).to_have_text(["Track 1"])


def test_tracks_without_a_known_length_do_not_count(open_editor):
    editor = open_editor("3:00", "?:??", "")
    note = editor.locator("#unknown-lengths")

    expect(editor.locator("#total-time")).to_have_text("3:00")
    expect(note).to_have_text("2 tracks have no known length and don't count.")

    editor.locator("#playlist .remove-btn").last.click()
    expect(note).to_have_text("1 track has no known length and doesn't count.")
