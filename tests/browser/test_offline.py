"""A listener plays a mixtape again without a connection, from what the service worker kept."""

import shutil
import time

import pytest
from PIL import Image
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SLUG, open_player, wait_until_playing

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


KEPT_PAGE = """async (path) => {
    for (const name of await caches.keys()) {
        const cache = await caches.open(name);
        for (const request of await cache.keys()) {
            if (new URL(request.url).pathname === path) return true;
        }
    }
    return false;
}"""


def test_a_gift_opened_before_shows_offline(context, page: Page, app_url: str):
    open_player(page, f"{app_url}/play/share/{SLUG}")
    page.goto(f"{app_url}/play/gift-elegant/{SLUG}?to=Sam")
    expect(page.locator(".receiver")).to_have_text("For Sam")
    deadline = time.monotonic() + 20
    while not page.evaluate(KEPT_PAGE, f"/play/gift-elegant/{SLUG}"):
        if time.monotonic() > deadline:
            pytest.fail("The service worker did not keep the gift page")
        page.wait_for_timeout(250)

    context.set_offline(True)
    try:
        page.reload()
        expect(page.locator(".receiver")).to_have_text("For Sam")
    finally:
        context.set_offline(False)


COVER_WIDTH = """async (url) => {
    const image = new Image();
    image.src = url;
    await image.decode();
    return image.naturalWidth;
}"""


def test_a_changed_cover_shows_to_a_listener_who_was_here_before(page: Page, app_url: str, tmp_path):
    cover = APP_DATA["root"] / "mixtapes" / "covers" / f"{SLUG}.jpg"
    url = f"/play/covers/{SLUG}.jpg"
    open_player(page, f"{app_url}/play/share/{SLUG}")
    # Asked once the service worker runs the page, so it keeps the cover
    page.reload()
    assert page.evaluate(COVER_WIDTH, url) == 800
    deadline = time.monotonic() + 20
    while not page.evaluate(KEPT_PAGE, url):
        if time.monotonic() > deadline:
            pytest.fail("The service worker did not keep the cover")
        page.wait_for_timeout(250)

    shutil.copy(cover, tmp_path / "cover.jpg")
    try:
        Image.new("RGB", (400, 400), "gold").save(cover)
        page.reload()

        assert page.evaluate(COVER_WIDTH, url) == 400
    finally:
        # The other tests share this mixtape: it gets its own cover back
        shutil.copy(tmp_path / "cover.jpg", cover)
