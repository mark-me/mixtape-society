"""A listener downloads a whole mixtape before a trip, and plays it without a connection."""

import re

from playwright.sync_api import Page, expect

from conftest import SLUG, open_player, wait_until_playing


def test_a_downloaded_mixtape_plays_offline(context, page: Page, app_url: str):
    open_player(page, f"{app_url}/play/share/{SLUG}")
    button = page.locator("#download-mixtape-btn")
    # Before the download, the button says how much there is to download
    expect(button).to_have_attribute("data-state", "download", timeout=15_000)
    expect(button).to_have_text(re.compile(r"Download for offline \(\d+ (KB|MB)\)"))

    button.click()
    expect(button).to_have_attribute("data-state", "kept", timeout=30_000)
    expect(button).to_have_text("Available offline")

    context.set_offline(True)
    try:
        page.reload()
        # Offline it still knows that every track is on the device
        expect(button).to_have_attribute("data-state", "kept", timeout=15_000)
        # A track never played, so only the download kept it
        page.locator('.track-item[data-title="Third"] .play-overlay-btn').click()
        wait_until_playing(page, "Third")
    finally:
        context.set_offline(False)


def test_a_track_the_browser_dropped_is_downloaded_again(page: Page, app_url: str):
    open_player(page, f"{app_url}/play/share/{SLUG}")
    button = page.locator("#download-mixtape-btn")
    expect(button).to_have_attribute("data-state", "download", timeout=15_000)
    button.click()
    expect(button).to_have_attribute("data-state", "kept", timeout=30_000)

    # The browser may drop kept data when it runs short of space
    page.evaluate(
        """async () => {
            for (const name of await caches.keys()) {
                if (!name.startsWith('mixtape-audio')) continue;
                const cache = await caches.open(name);
                const requests = await cache.keys();
                await cache.delete(requests[0]);
            }
        }"""
    )
    page.reload()

    expect(button).to_have_attribute("data-state", "download", timeout=15_000)


def test_the_play_button_stays_where_it_is_when_the_download_button_shows(page: Page, app_url: str):
    page.goto(f"{app_url}/play/share/{SLUG}")
    play = page.locator("#big-play-btn")
    expect(play).to_be_enabled()
    before = play.bounding_box()

    expect(page.locator("#download-mixtape-btn")).to_be_visible(timeout=15_000)

    assert play.bounding_box() == before


def test_the_tracklist_stays_where_it_is_as_the_download_button_shows_or_goes(page: Page, app_url: str):
    # It shows once the page knows what is kept offline, after the tracks can be played: a
    # tracklist moving down then made a tap land on the heading above the track (#406)
    open_player(page, f"{app_url}/play/share/{SLUG}")
    button = page.locator("#download-mixtape-btn")
    expect(button).to_have_attribute("data-state", "download", timeout=15_000)
    track = page.locator('.track-item[data-title="First"]')
    shown = track.bounding_box()

    page.evaluate("() => window.pwaManager.showDownloadButton(null)")
    expect(button).to_be_hidden()
    assert track.bounding_box() == shown

    page.evaluate("() => window.pwaManager.showDownloadButton('download')")
    expect(button).to_be_visible()
    assert track.bounding_box() == shown
