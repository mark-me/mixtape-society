"""The owner splits a mixtape into side A and side B, and the listener turns the tape over."""

import json

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SECONDS, SLUG, open_player, wait_until_playing

SIDED = "sided-tape"


@pytest.fixture
def sided(app_url: str):
    """A mixtape with two tracks on side A and one on side B; returns its file."""
    folder = APP_DATA["root"] / "mixtapes"
    mixtape = json.loads((folder / f"{SLUG}.json").read_text())
    mixtape["title"] = "Sided tape"
    mixtape["side_b"] = 2
    file = folder / f"{SIDED}.json"
    file.write_text(json.dumps(mixtape))
    yield file
    file.unlink()


@pytest.fixture
def tape(page: Page, app_url: str, sided) -> Page:
    return open_player(page, f"{app_url}/play/share/{SIDED}")


def _to_the_cassette(page: Page) -> None:
    page.click(".view-mode-btn[data-mode=cassette]")
    page.wait_for_function("() => document.body.classList.contains('cassette-mode')")


def _play_the_end_of(page: Page, title: str) -> None:
    """Plays a track from a few seconds before its end."""
    page.evaluate(
        "(title) => document.querySelector(`.track-item[data-title=\"${title}\"] .play-overlay-btn`).click()", title
    )
    wait_until_playing(page, title)
    page.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS - 3}; }}")


def _paused(page: Page) -> bool:
    return page.evaluate("() => document.getElementById('main-player').paused")


def test_the_list_has_a_heading_for_each_side(tape: Page):
    expect(tape.locator(".side-heading")).to_have_text(["Side A", "Side B"])
    rows = tape.locator(".list-group > li").evaluate_all("rows => rows.map(r => r.dataset.title || r.textContent.trim())")
    assert rows == ["Side A", "First", "Second", "Side B", "Third"]


def test_outside_the_cassette_view_the_music_plays_on(tape: Page):
    _play_the_end_of(tape, "Second")

    wait_until_playing(tape, "Third")


def test_the_music_stops_after_side_a_until_the_tape_is_turned(tape: Page):
    _to_the_cassette(tape)
    side = tape.locator("#cassette-side").first
    turn = tape.get_by_role("button", name="Turn the tape over")
    _play_the_end_of(tape, "Second")
    expect(side).to_have_text("Side A")
    expect(turn).to_be_hidden()

    expect(turn).to_be_visible(timeout=15_000)
    assert _paused(tape)
    # Side A still lies in the deck
    expect(side).to_have_text("Side A")
    expect(tape.locator("#cassette-title").first).to_have_text("Second")
    tape.wait_for_timeout(1_000)
    assert _paused(tape), "Side B started by itself"

    turn.click()

    wait_until_playing(tape, "Third")
    expect(side).to_have_text("Side B")
    expect(turn).to_be_hidden()


def test_the_play_button_turns_the_tape_too(tape: Page):
    _to_the_cassette(tape)
    _play_the_end_of(tape, "Second")
    turn = tape.get_by_role("button", name="Turn the tape over")
    expect(turn).to_be_visible(timeout=15_000)

    tape.click("#cassette-play")

    wait_until_playing(tape, "Third")
    expect(turn).to_be_hidden()


def test_a_page_opened_again_goes_on_at_side_b(tape: Page, app_url: str):
    _to_the_cassette(tape)
    _play_the_end_of(tape, "Second")
    expect(tape.get_by_role("button", name="Turn the tape over")).to_be_visible(timeout=15_000)

    open_player(tape, f"{app_url}/play/share/{SIDED}")

    expect(tape.locator("#cassette-side").first).to_have_text("Side B")
    tape.click("#cassette-play")
    wait_until_playing(tape, "Third")


def test_with_auto_reverse_the_music_plays_on(tape: Page, app_url: str):
    _to_the_cassette(tape)
    switch = tape.get_by_role("button", name="AUTO-REVERSE")
    expect(switch).to_have_attribute("aria-pressed", "false")
    switch.click()
    expect(switch).to_have_attribute("aria-pressed", "true")

    _play_the_end_of(tape, "Second")

    wait_until_playing(tape, "Third")
    expect(tape.locator("#cassette-side").first).to_have_text("Side B")

    # The browser remembers it
    open_player(tape, f"{app_url}/play/share/{SIDED}")
    expect(switch).to_have_attribute("aria-pressed", "true")


def test_a_phone_on_its_side_has_the_switch_too(browser, app_url: str, sided):
    # There the cassette fills the screen, and most of what is below it is left out
    context = browser.new_context(viewport={"width": 800, "height": 360})
    try:
        page = context.new_page()
        page.add_init_script("localStorage.setItem('playerMode', 'cassette')")
        open_player(page, f"{app_url}/play/share/{SIDED}")

        switch = page.get_by_role("button", name="AUTO-REVERSE")
        switch.click()

        expect(switch).to_have_attribute("aria-pressed", "true")
    finally:
        context.close()


def test_a_link_to_a_track_on_side_b_has_side_b_in_the_deck(page: Page, app_url: str, sided):
    open_player(page, f"{app_url}/play/share/{SIDED}#track=3")

    _to_the_cassette(page)

    expect(page.locator("#cassette-side").first).to_have_text("Side B")
    assert _paused(page)
    page.click("#cassette-play")
    wait_until_playing(page, "Third")


def test_next_turns_the_tape_at_once(tape: Page):
    _to_the_cassette(tape)
    tape.click("#cassette-play")
    wait_until_playing(tape, "First")

    tape.click("#cassette-forward")
    tape.click("#cassette-forward")

    wait_until_playing(tape, "Third")
    expect(tape.locator("#cassette-side").first).to_have_text("Side B")


def test_a_crossfade_does_not_pass_the_end_of_side_a(tape: Page):
    tape.evaluate("() => localStorage.setItem('crossfade', 'on')")
    tape.reload()
    _to_the_cassette(tape)

    _play_the_end_of(tape, "Second")

    expect(tape.get_by_role("button", name="Turn the tape over")).to_be_visible(timeout=15_000)
    assert _paused(tape)


def test_in_shuffle_the_music_plays_on(tape: Page):
    # An order in which side A's last track is followed by the first
    tape.evaluate(
        f"() => localStorage.setItem('{SIDED}_shuffle_state', JSON.stringify({{ enabled: true, order: [1, 0, 2] }}))"
    )
    tape.reload()
    _to_the_cassette(tape)

    _play_the_end_of(tape, "Second")

    wait_until_playing(tape, "First")


def test_without_sides_nothing_changes(page: Page, app_url: str):
    open_player(page, f"{app_url}/play/share/{SLUG}")
    expect(page.locator(".side-heading")).to_have_count(0)
    _to_the_cassette(page)
    expect(page.get_by_role("button", name="AUTO-REVERSE")).to_have_count(0)

    _play_the_end_of(page, "Second")

    wait_until_playing(page, "Third")
    expect(page.locator("#cassette-side").first).to_have_text("Side B")


def test_the_sides_show_offline(context, tape: Page):
    tape.click("#download-mixtape-btn")
    expect(tape.locator("#download-mixtape-btn")).to_contain_text("Available offline", timeout=30_000)

    context.set_offline(True)
    try:
        tape.reload()
        expect(tape.locator(".side-heading")).to_have_text(["Side A", "Side B"])
        # The cassette view has a sound of its own, which this download doesn't hold: only its switch
        _to_the_cassette(tape)
        expect(tape.get_by_role("button", name="AUTO-REVERSE")).to_be_visible()
    finally:
        context.set_offline(False)


@pytest.fixture
def editor(context, page: Page, app_url: str, owner_cookies, sided) -> Page:
    context.add_cookies(owner_cookies)
    # All rows on the screen, for the mouse to reach
    page.set_viewport_size({"width": 1280, "height": 1400})
    page.goto(f"{app_url}/editor/{SIDED}")
    expect(page.locator("#playlist .playlist-item")).to_have_count(3)
    return page


def _rows(editor: Page) -> list[str]:
    return editor.locator("#playlist > li").evaluate_all("rows => rows.map(r => r.querySelector('strong').textContent)")


def _expect_rows(editor: Page, titles: list[str]) -> None:
    expect(editor.locator("#playlist > li strong")).to_have_text(titles)


def _drag(editor: Page, row: int, to: int, titles: list[str]) -> None:
    """Drags a row onto the place of another, until the list shows the titles in this order."""
    handle = editor.locator("#playlist > li .drag-handle").nth(row).bounding_box()
    target = editor.locator("#playlist > li").nth(to).bounding_box()
    x = handle["x"] + 5
    y = target["y"] + (target["height"] - 4 if to > row else 4)
    editor.mouse.move(x, handle["y"] + 5)
    editor.mouse.down()
    editor.mouse.move(x, y, steps=10)
    # The list takes no new place while its rows still slide: see test_track_notes.py
    for step in range(50):
        if _rows(editor) == titles:
            break
        editor.wait_for_timeout(100)
        editor.mouse.move(x, y - step % 2)
    assert _rows(editor) == titles
    editor.mouse.up()


def _save(editor: Page, file) -> dict:
    with editor.expect_response("**/editor/save") as answer:
        editor.click("#save-playlist")
    assert answer.value.ok
    return json.loads(file.read_text())


def test_the_owner_splits_a_mixtape_and_joins_it_again(editor: Page, sided):
    _expect_rows(editor, ["First", "Second", "Side B", "Third"])
    split = editor.get_by_role("button", name="Split into side A and side B")
    expect(split).to_be_hidden()

    editor.get_by_role("button", name="Remove the sides").click()
    _expect_rows(editor, ["First", "Second", "Third"])
    assert "side_b" not in _save(editor, sided)

    editor.reload()
    split.click()
    _expect_rows(editor, ["First", "Second", "Side B", "Third"])
    assert _save(editor, sided)["side_b"] == 2


def test_the_owner_drags_the_line(editor: Page, sided):
    _drag(editor, 2, 1, ["First", "Side B", "Second", "Third"])

    saved = _save(editor, sided)
    assert saved["side_b"] == 1
    assert [track["track"] for track in saved["tracks"]] == ["First", "Second", "Third"]


def test_the_line_goes_back_when_it_would_empty_a_side(editor: Page):
    _drag(editor, 2, 3, ["First", "Second", "Third", "Side B"])

    _expect_rows(editor, ["First", "Second", "Side B", "Third"])


def test_a_track_dragged_across_the_line_changes_side(editor: Page, sided):
    _drag(editor, 1, 2, ["First", "Side B", "Second", "Third"])

    assert _save(editor, sided)["side_b"] == 1


def test_the_line_stays_with_its_tracks_when_one_goes(editor: Page, sided):
    editor.locator("#playlist .remove-btn").first.click()
    _expect_rows(editor, ["Second", "Side B", "Third"])

    # The last one of side A: no sides are left
    editor.locator("#playlist .remove-btn").first.click()
    _expect_rows(editor, ["Third"])
    assert "side_b" not in _save(editor, sided)
