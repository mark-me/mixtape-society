"""The sleep timer stops the music, at the end of the track if the listener asked for that."""

import time

import pytest
from playwright.sync_api import Page, expect

from conftest import SECONDS, SLUG, open_player, wait_until_playing

STATE = """() => {
    const audio = document.getElementById('main-player');
    return {
        track: decodeURIComponent(audio.src).split('/').pop().split('?')[0],
        time: audio.currentTime,
        paused: audio.paused,
    };
}"""


def _wait_for(player: Page, check, what: str) -> dict:
    # Asked from here: with the page's clock installed, waits inside the page don't come round
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        state = player.evaluate(STATE)
        if check(state):
            return state
        time.sleep(0.25)
    pytest.fail(f"{what}; the player is at {state}")


def _open_the_timer(player: Page) -> None:
    player.click("#sleep-timer-btn")
    # Bootstrap ignores a click that would close the dialog while it is still opening
    deadline = time.monotonic() + 5
    while player.evaluate(
        "() => { const modal = document.getElementById('sleepTimerModal');"
        " const dialog = modal && bootstrap.Modal.getInstance(modal);"
        " return !dialog || dialog._isTransitioning !== false; }"
    ):
        if time.monotonic() > deadline:
            pytest.fail("The sleep timer dialog didn't open")
        time.sleep(0.1)


def _timer_runs_out_during_the_first_track(page: Page, app_url: str) -> Page:
    # The page's own clock, so the test needn't wait half an hour; the music plays in real time
    page.clock.install()
    player = open_player(page, f"{app_url}/play/share/{SLUG}")
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    _open_the_timer(player)
    expect(player.locator("#sleep-wait-track-end")).to_be_checked()
    player.click("#sleep-start-btn")
    expect(player.locator("#sleepTimerModal")).to_be_hidden()

    player.clock.fast_forward("31:00")
    expect(player.get_by_text("Waiting for current track to finish")).to_be_visible()
    return player


def _play_to_the_end_of_the_track(player: Page) -> None:
    player.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS - 1}; }}")


def test_the_timer_stops_the_music_at_the_end_of_the_track(page: Page, app_url: str):
    player = _timer_runs_out_during_the_first_track(page, app_url)
    assert not player.evaluate(STATE)["paused"]

    _play_to_the_end_of_the_track(player)

    _wait_for(player, lambda state: state["track"] != "01 First.flac", "The first track didn't end")
    player.wait_for_timeout(1000)
    state = player.evaluate(STATE)
    assert state["paused"] and state["time"] == 0, state


def test_a_timer_cancelled_while_it_waits_for_the_track_lets_the_music_play_on(page: Page, app_url: str):
    player = _timer_runs_out_during_the_first_track(page, app_url)

    _open_the_timer(player)
    player.click("#sleep-cancel-btn")
    expect(player.locator("#sleepTimerModal")).to_be_hidden()
    _play_to_the_end_of_the_track(player)

    _wait_for(
        player,
        lambda state: state["track"] == "02 Second.flac" and not state["paused"] and state["time"] > 0.5,
        "The second track doesn't play",
    )
