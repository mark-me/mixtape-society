"""A listener casts the mixtape to a Chromecast: it carries on there from where it was."""

import re

import pytest
from playwright.sync_api import Page, expect

from conftest import SLUG, open_player, wait_until_playing

# Stands in for Google's Cast SDK: there is no Chromecast here. It says the browser can cast,
# connects as soon as a session is asked for, and keeps what the page loads on the "device" in
# window.castLoaded.
FAKE_CAST_SDK = r"""
(() => {
    const listeners = {};
    const remotePlayer = { isConnected: false, isPaused: true, currentTime: 0, duration: 0 };
    let session = null;
    const connect = (value) => {
        remotePlayer.isConnected = value;
        (listeners.isConnectedChanged || []).forEach((listener) => listener({ value }));
    };
    window.castLoaded = [];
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
                            items: request.items.map((item) => ({
                                url: item.media.contentId,
                                title: item.media.metadata.title,
                                startTime: item.startTime,
                            })),
                        });
                        media = { items: request.items, currentItemId: request.startIndex };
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
            RepeatMode: { OFF: 'REPEAT_OFF' },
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


def test_stopping_the_cast_gives_the_music_back_to_the_page(casting_page: Page, app_url: str):
    player = open_player(casting_page, f"{app_url}/play/share/{SLUG}")
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    player.click("#cast-button")
    expect(player.locator("#cast-button")).to_have_class(re.compile(r"\bconnected\b"))

    player.click("#cast-button")

    expect(player.locator("#cast-button")).not_to_have_class(re.compile(r"\bconnected\b"))
    wait_until_playing(player, "First")
