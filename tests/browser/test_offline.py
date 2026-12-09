"""A listener plays a mixtape again without a connection, from what the service worker kept."""

import time

import pytest
from playwright.sync_api import Page

from conftest import SLUG, open_player, wait_until_playing

KEPT_AUDIO = """async (file) => {
    for (const name of await caches.keys()) {
        if (!name.startsWith('mixtape-audio')) continue;
        const cache = await caches.open(name);
        for (const request of await cache.keys()) {
            if (decodeURIComponent(request.url).includes(file)) return true;
        }
    }
    return false;
}"""


def wait_until_kept(page: Page, file: str) -> None:
    # Asked here rather than with wait_for_function, which takes the promise itself as true
    deadline = time.monotonic() + 20
    while not page.evaluate(KEPT_AUDIO, file):
        if time.monotonic() > deadline:
            pytest.fail(f"The service worker did not keep {file}")
        page.wait_for_timeout(250)


def test_a_played_track_plays_again_offline(context, page: Page, app_url: str):
    open_player(page, f"{app_url}/play/share/{SLUG}")

    page.click("#big-play-btn")
    wait_until_playing(page, "First")
    # The service worker keeps the track while it plays
    wait_until_kept(page, "01 First.flac")

    context.set_offline(True)
    try:
        page.reload()
        page.wait_for_selector('.track-item[data-title="First"]')
        page.click("#big-play-btn")
        wait_until_playing(page, "First")
    finally:
        context.set_offline(False)
