"""A listener casts the mixtape to a Chromecast: it carries on there from where it was."""

import re
import time

import pytest
from playwright.sync_api import Page, expect

from conftest import SECONDS, SLUG, open_player, open_sleep_timer, wait_until_playing

# Stands in for Google's Cast SDK: there is no Chromecast here. It says the browser can cast,
# connects as soon as a session is asked for, and keeps what the page loads on the "device" in
# window.castLoaded. Like a real receiver it gives each queue item its own itemId. What the page asks
# of the queue later (a new order, a repeat mode) goes into window.castQueueCalls.
FAKE_CAST_SDK = r"""
(() => {
    const listeners = {};
    const remotePlayer = { isConnected: false, isPaused: true, currentTime: 0, duration: 0 };
    let session = null;
    const connect = (value) => {
        remotePlayer.isConnected = value;
        (listeners.isConnectedChanged || []).forEach((listener) => listener({ value }));
    };
    // A test moves the "device" on or pauses it through these
    window.castRemotePlayer = remotePlayer;
    window.castFire = (type) => (listeners[type] || []).forEach((listener) => listener({}));
    window.castLoaded = [];
    window.castQueueCalls = [];
    window.cast = { framework: {
        CastContext: { getInstance: () => ({
            setOptions() {},
            setLoggerLevel() {},
            getCurrentSession: () => session,
            requestSession: async () => {
                let media = null;
                session = {
                    getMediaSession: () => media,
                    loadMedia: async (request) => {
                        window.castLoaded.push({
                            startIndex: request.startIndex,
                            repeatMode: request.repeatMode,
                            items: request.items.map((item) => ({
                                url: item.media.contentId,
                                title: item.media.metadata.title,
                                startTime: item.startTime,
                            })),
                        });
                        request.items.forEach((item, position) => (item.itemId = 1001 + position));
                        // The device starts playing what it was given
                        Object.assign(remotePlayer, { isPaused: false, currentTime: request.items[request.startIndex].startTime || 0 });
                        media = {
                            items: request.items,
                            currentItemId: request.items[request.startIndex].itemId,
                            queueReorderItems(reorder, onSuccess) {
                                this.items = reorder.itemIdsToReorder.map(
                                    (itemId) => this.items.find((item) => item.itemId === itemId));
                                window.castQueueCalls.push({
                                    reorder: this.items.map((item) => item.media.metadata.title),
                                });
                                onSuccess();
                            },
                            queueSetRepeatMode(repeatMode, onSuccess) {
                                window.castQueueCalls.push({ repeatMode });
                                onSuccess();
                            },
                            queueJump(jump) { this.currentItemId = jump.itemId; },
                            pause() {
                                window.castQueueCalls.push({ pause: true });
                                remotePlayer.isPaused = true;
                            },
                        };
                    },
                    endSession: () => { session = null; connect(false); },
                };
                connect(true);
            },
        }) },
        LoggerLevel: { INFO: 0 },
        RemotePlayer: function () { return remotePlayer; },
        RemotePlayerController: function () {
            this.addEventListener = (type, listener) => (listeners[type] = listeners[type] || []).push(listener);
            this.playOrPause = () => {};
        },
        RemotePlayerEventType: {
            IS_CONNECTED_CHANGED: 'isConnectedChanged', CURRENT_ITEM_CHANGED: 'currentItemChanged',
            MEDIA_INFO_CHANGED: 'mediaInfoChanged', IS_PAUSED_CHANGED: 'isPausedChanged',
            VOLUME_LEVEL_CHANGED: 'volumeLevelChanged', IS_MUTED_CHANGED: 'isMutedChanged',
        },
    } };
    window.chrome = window.chrome || {};
    window.chrome.cast = {
        AutoJoinPolicy: { ORIGIN_SCOPED: 'origin_scoped' },
        Image: function (url) { this.url = url; },
        media: {
            DEFAULT_MEDIA_RECEIVER_APP_ID: 'CC1AD845',
            MediaInfo: function (contentId, contentType) { this.contentId = contentId; this.contentType = contentType; },
            MusicTrackMediaMetadata: function () {},
            QueueItem: function (media) { this.media = media; },
            QueueLoadRequest: function (items) { this.items = items; },
            QueueReorderItemsRequest: function (itemIds) { this.itemIdsToReorder = itemIds; },
            QueueJumpRequest: function (itemId) { this.itemId = itemId; },
            PauseRequest: function () {},
            RepeatMode: { OFF: 'REPEAT_OFF', ALL: 'REPEAT_ALL', SINGLE: 'REPEAT_SINGLE' },
        },
    };
    // The real SDK calls this once it has loaded; the page sets it when it starts
    const ready = () => window.__onGCastApiAvailable ? window.__onGCastApiAvailable(true) : setTimeout(ready, 50);
    ready();
})();
"""


@pytest.fixture
def casting_page(page: Page) -> Page:
    page.route(
        re.compile(r"https://www\.gstatic\.com/cv/js/sender/v1/cast_sender\.js.*"),
        lambda route: route.fulfill(content_type="text/javascript", body=FAKE_CAST_SDK),
    )
    return page


def test_the_cast_button_shows_when_the_browser_can_cast(casting_page: Page, app_url: str):
    open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    casting_page.locator('.track-item[data-title="First"] .play-overlay-btn').click()

    expect(casting_page.locator("#cast-button")).to_be_visible()


def test_casting_carries_on_from_the_track_and_moment_it_was_at(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="Second"] .play-overlay-btn').click()
    wait_until_playing(player, "Second", after=2)

    player.click("#cast-button")

    player.wait_for_function("() => window.castLoaded.length === 1")
    loaded = player.evaluate("() => window.castLoaded[0]")
    assert loaded["startIndex"] == 1
    assert [item["title"] for item in loaded["items"]] == ["First", "Second", "Third"]
    # The cast device fetches the tracks itself, so it needs whole addresses
    assert all(item["url"].startswith(f"{app_url}/play/") for item in loaded["items"])
    assert loaded["items"][1]["startTime"] >= 2
    expect(player.locator("#cast-button")).to_have_class(re.compile(r"\bconnected\b"))
    # The music now plays on the cast device, not here
    assert player.evaluate("() => document.getElementById('main-player').paused")


def _cast_and_move_the_device_to(player: Page, seconds: float, paused: bool) -> None:
    player.click("#cast-button")
    player.wait_for_function("() => window.castLoaded.length === 1")
    player.evaluate(
        """([seconds, paused]) => {
            Object.assign(window.castRemotePlayer, { currentTime: seconds, isPaused: paused });
            window.castFire('isPausedChanged');
        }""",
        [seconds, paused],
    )


def test_stopping_the_cast_carries_on_here_from_where_the_device_was(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    _cast_and_move_the_device_to(player, 9, paused=False)

    stopped = time.monotonic()
    player.click("#cast-button")

    wait_until_playing(player, "First", after=9)
    # Well within 9 seconds, so it is not the page playing the track from its start
    assert time.monotonic() - stopped < 5


def test_stopping_a_paused_cast_keeps_the_music_paused(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    _cast_and_move_the_device_to(player, 9, paused=True)

    player.click("#cast-button")

    expect(player.locator("#cast-button")).not_to_have_class(re.compile(r"\bconnected\b"))
    player.wait_for_function("() => document.getElementById('main-player').currentTime >= 9")
    player.wait_for_timeout(1000)
    state = player.evaluate(
        "() => { const audio = document.getElementById('main-player');"
        " return { paused: audio.paused, src: decodeURIComponent(audio.src) }; }"
    )
    assert state["paused"]
    assert "01 First.flac" in state["src"]


def test_stopping_the_cast_gives_the_music_back_to_the_page(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    player.click("#cast-button")
    expect(player.locator("#cast-button")).to_have_class(re.compile(r"\bconnected\b"))

    player.click("#cast-button")

    expect(player.locator("#cast-button")).not_to_have_class(re.compile(r"\bconnected\b"))
    wait_until_playing(player, "First")


def _titles_in_shuffle_order(player: Page) -> list[str]:
    """The track titles in the order the player's shuffle plays them."""
    return player.evaluate(
        """() => {
            const key = Object.keys(localStorage).find((name) => name.endsWith('_shuffle_state'));
            const order = JSON.parse(localStorage.getItem(key)).order;
            const titles = [...document.querySelectorAll('.track-item')].map((item) => item.dataset.title);
            return order.map((index) => titles[index]);
        }"""
    )


def test_casting_keeps_shuffle_and_repeat(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="Second"] .play-overlay-btn').click()
    wait_until_playing(player, "Second")
    player.click("#shuffle-btn-bottom")
    player.click("#repeat-btn-bottom")  # off → all
    shuffled = _titles_in_shuffle_order(player)

    player.click("#cast-button")

    player.wait_for_function("() => window.castLoaded.length === 1")
    loaded = player.evaluate("() => window.castLoaded[0]")
    assert [item["title"] for item in loaded["items"]] == shuffled
    assert loaded["items"][loaded["startIndex"]]["title"] == "Second"
    assert loaded["repeatMode"] == "REPEAT_ALL"


def test_shuffle_and_repeat_changed_while_casting_go_to_the_cast_device(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    player.click("#cast-button")
    player.wait_for_function("() => window.castLoaded.length === 1")

    player.click("#shuffle-btn-bottom")
    player.wait_for_function("() => window.castQueueCalls.length === 1")
    assert player.evaluate("() => window.castQueueCalls[0].reorder") == _titles_in_shuffle_order(player)

    player.click("#repeat-btn-bottom")  # off → all
    player.click("#repeat-btn-bottom")  # all → one
    player.wait_for_function("() => window.castQueueCalls.length === 3")
    assert player.evaluate("() => window.castQueueCalls.slice(1)") == [
        {"repeatMode": "REPEAT_ALL"},
        {"repeatMode": "REPEAT_SINGLE"},
    ]

    player.click("#shuffle-btn-bottom")
    player.wait_for_function("() => window.castQueueCalls.length === 4")
    assert player.evaluate("() => window.castQueueCalls[3].reorder") == ["First", "Second", "Third"]


def test_picking_a_track_while_casting_with_shuffle_plays_that_track(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    player.click("#shuffle-btn-bottom")
    player.click("#cast-button")
    player.wait_for_function("() => window.castLoaded.length === 1")

    player.locator('.track-item[data-title="Third"] .play-overlay-btn').click()

    player.wait_for_function(
        """() => {
            const media = cast.framework.CastContext.getInstance().getCurrentSession().getMediaSession();
            const item = media.items.find((candidate) => candidate.itemId === media.currentItemId);
            return item.media.metadata.title === 'Third';
        }"""
    )


PAUSED_ON_DEVICE = "() => window.castQueueCalls.some((call) => call.pause)"


def _cast_with_a_sleep_timer(page: Page, app_url: str, wait_for_track_end: bool) -> Page:
    # The page's own clock, so the test needn't wait half an hour
    page.clock.install()
    player = open_player(page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    player.click("#cast-button")
    expect(player.locator("#cast-button")).to_have_class(re.compile(r"\bconnected\b"))

    open_sleep_timer(player)
    player.locator("#sleep-wait-track-end").set_checked(wait_for_track_end)
    player.click("#sleep-start-btn")
    expect(player.locator("#sleepTimerModal")).to_be_hidden()

    player.clock.fast_forward("31:00")
    return player


def _paused_on_device(player: Page) -> bool:
    # Asked from here: with the page's clock installed, waits inside the page don't come round
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if player.evaluate(PAUSED_ON_DEVICE):
            return True
        time.sleep(0.25)
    return False


def test_the_sleep_timer_pauses_the_cast_device(casting_page: Page, app_url: str):
    player = _cast_with_a_sleep_timer(casting_page, app_url, wait_for_track_end=False)

    assert _paused_on_device(player)


def test_the_sleep_timer_pauses_the_cast_device_when_its_track_ends(casting_page: Page, app_url: str):
    player = _cast_with_a_sleep_timer(casting_page, app_url, wait_for_track_end=True)
    expect(player.get_by_text("Waiting for current track to finish")).to_be_visible()
    assert not player.evaluate(PAUSED_ON_DEVICE)

    # The device moves on to the next track
    player.evaluate(
        """() => {
            const media = cast.framework.CastContext.getInstance().getCurrentSession().getMediaSession();
            media.currentItemId = media.items[1].itemId;
            window.castFire('currentItemChanged');
        }"""
    )

    assert _paused_on_device(player)


PAGE_PLAYER = """() => {
    const audio = document.getElementById('main-player');
    return { track: decodeURIComponent(audio.src).split('/').pop().split('?')[0], time: audio.currentTime, paused: audio.paused };
}"""


def _wait_for_page_player(player: Page, check, what: str) -> dict:
    # Asked from here: with the page's clock installed, waits inside the page don't come round
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        state = player.evaluate(PAGE_PLAYER)
        if check(state):
            return state
        time.sleep(0.25)
    pytest.fail(f"{what}; the page's player is at {state}")


def test_the_sleep_timer_stops_the_page_when_casting_stopped_while_it_waited(casting_page: Page, app_url: str):
    player = _cast_with_a_sleep_timer(casting_page, app_url, wait_for_track_end=True)
    expect(player.get_by_text("Waiting for current track to finish")).to_be_visible()

    player.click("#cast-button")
    # Played on for a moment: the page has put the track where the device was, so moving it to
    # its end below isn't undone by that
    _wait_for_page_player(
        player, lambda state: not state["paused"] and state["time"] > 1, "The page didn't take the music back"
    )
    player.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS - 1}; }}")

    _wait_for_page_player(player, lambda state: state["track"] != "01 First.flac", "The first track didn't end")
    player.wait_for_timeout(1000)
    state = player.evaluate(PAGE_PLAYER)
    assert state["paused"] and state["time"] == 0, state


def test_the_sleep_timer_stops_the_cast_device_when_casting_started_while_it_waited(casting_page: Page, app_url: str):
    casting_page.clock.install()
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    open_sleep_timer(player)
    player.click("#sleep-start-btn")
    expect(player.locator("#sleepTimerModal")).to_be_hidden()
    player.clock.fast_forward("31:00")
    expect(player.get_by_text("Waiting for current track to finish")).to_be_visible()

    player.click("#cast-button")
    expect(player.locator("#cast-button")).to_have_class(re.compile(r"\bconnected\b"))
    assert not player.evaluate(PAUSED_ON_DEVICE)
    player.evaluate(
        """() => {
            const media = cast.framework.CastContext.getInstance().getCurrentSession().getMediaSession();
            media.currentItemId = media.items[1].itemId;
            window.castFire('currentItemChanged');
        }"""
    )

    assert _paused_on_device(player)
