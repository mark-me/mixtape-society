"""On a locked Android phone the next track must sound too: something plays all the time.

Android mutes Chrome on a locked phone once nothing plays, also for the moment between two
tracks. No browser here does that, so these tests check what prevents it: a silent sound that
plays from before the end of a track until the next one plays.
"""

import pytest
from playwright.sync_api import Page, expect

from conftest import SECONDS, SLUG, open_player, wait_until_playing
from test_android import ANDROID

# Finds the silent sound, which is not in the page, and notes at each event of the player
# whether the silence plays and what the phone is told
RECORD = """() => {
    window.log = [];
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
        if (this.loop && this.src.startsWith('blob:')) window.silence = this;
        return play.call(this);
    };
}"""
WATCH = """(selector) => {
    const audio = document.querySelector(selector);
    for (const type of ['ended', 'emptied', 'play', 'playing', 'pause']) {
        audio.addEventListener(type, () => window.log.push({
            type,
            silence: Boolean(window.silence && !window.silence.paused),
            state: navigator.mediaSession.playbackState,
        }));
    }
}"""
SILENCE_PLAYS = "() => Boolean(window.silence && !window.silence.paused && window.silence.currentTime > 0)"
SILENCE_STOPPED = "() => window.silence.paused"


@pytest.fixture
def phone(browser):
    context = browser.new_context(user_agent=ANDROID)
    context.add_init_script(f"({RECORD})()")
    yield context
    context.close()


@pytest.fixture
def phone_player(phone, app_url: str) -> Page:
    player = open_player(phone.new_page(), f"{app_url}/play/share/{SLUG}")
    player.click("#big-play-btn")
    wait_until_playing(player, "First")
    player.evaluate(WATCH, "#main-player")
    return player


def go_to_the_end(page: Page, selector: str = "#main-player") -> None:
    """To within the last five seconds, where the silence starts."""
    page.evaluate(f"(selector) => {{ document.querySelector(selector).currentTime = {SECONDS - 4.5}; }}", selector)


def test_something_plays_all_the_time_between_two_tracks(phone_player: Page):
    assert phone_player.evaluate("() => !window.silence"), "The silence plays in the middle of a track"

    go_to_the_end(phone_player)
    phone_player.wait_for_function(SILENCE_PLAYS)
    wait_until_playing(phone_player, "Second", after=0.1)

    log = phone_player.evaluate("() => window.log")
    ended = next(i for i, event in enumerate(log) if event["type"] == "ended")
    between = log[ended : next(i for i, event in enumerate(log) if i > ended and event["type"] == "playing") + 1]
    assert all(event["silence"] for event in between), log
    assert all(event["state"] == "playing" for event in between), log
    # Once the second track plays, the silence has done its work
    phone_player.wait_for_function(SILENCE_STOPPED)
    wait_until_playing(phone_player, "Second")


def test_a_pause_near_the_end_stops_the_silence_too(phone_player: Page):
    go_to_the_end(phone_player)
    phone_player.wait_for_function(SILENCE_PLAYS)

    phone_player.evaluate("() => document.getElementById('main-player').pause()")

    phone_player.wait_for_function(SILENCE_STOPPED)
    assert phone_player.evaluate("() => navigator.mediaSession.playbackState") == "paused"


def test_after_the_last_track_nothing_plays_on(phone_player: Page):
    phone_player.click('.track-item[data-title="Third"] .play-overlay-btn')
    wait_until_playing(phone_player, "Third")

    go_to_the_end(phone_player)
    phone_player.wait_for_function("() => document.getElementById('main-player').ended", timeout=15_000)

    assert phone_player.evaluate("() => !window.silence || window.silence.paused")
    assert phone_player.evaluate("() => navigator.mediaSession.playbackState") == "paused"


def test_the_embedded_player_keeps_playing_too(phone, app_url: str):
    page = phone.new_page()
    page.goto(f"{app_url}/play/embed/{SLUG}")
    page.click("#embed-play")
    page.wait_for_function("() => document.getElementById('embed-audio').currentTime > 0.2")
    page.evaluate(WATCH, "#embed-audio")

    go_to_the_end(page, "#embed-audio")
    page.wait_for_function(SILENCE_PLAYS)
    expect(page.locator("#embed-now")).to_contain_text("Second", timeout=15_000)

    page.wait_for_function(SILENCE_STOPPED, timeout=15_000)
    ended = [event for event in page.evaluate("() => window.log") if event["type"] == "ended"]
    assert ended and all(event["silence"] for event in ended), ended


def test_a_computer_plays_no_silence(page: Page, app_url: str):
    page.add_init_script(f"({RECORD})()")
    player = open_player(page, f"{app_url}/play/share/{SLUG}")
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    go_to_the_end(player)
    wait_until_playing(player, "Second")

    assert player.evaluate("() => !window.silence")
