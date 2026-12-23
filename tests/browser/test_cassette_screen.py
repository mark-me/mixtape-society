"""Cassette mode fills the screen on a touch screen only, and its tape says what plays."""

import os

import pytest
from conftest import SLUG, open_player
from playwright.sync_api import expect


def _switch_to_cassette(page):
    page.click(".view-mode-btn[data-mode=cassette]")
    page.wait_for_function("() => document.body.classList.contains('cassette-mode')")


def test_a_narrow_window_on_a_computer_keeps_its_size(browser, app_url):
    context = browser.new_context(viewport={"width": 800, "height": 900})
    try:
        page = open_player(context.new_page(), f"{app_url}/play/share/{SLUG}")
        _switch_to_cassette(page)
        page.wait_for_timeout(300)

        assert page.evaluate("() => document.fullscreenElement") is None
    finally:
        context.close()


@pytest.mark.skipif(
    os.environ.get("MIXTAPE_BROWSER", "chromium") != "chromium",
    reason="Only Chromium emulates a touch screen as a phone",
)
def test_a_touch_screen_counts_as_one_however_wide(browser, app_url):
    context = browser.new_context(viewport={"width": 1280, "height": 800}, has_touch=True, is_mobile=True)
    try:
        page = open_player(context.new_page(), f"{app_url}/play/share/{SLUG}")
        _switch_to_cassette(page)

        page.wait_for_function("() => document.fullscreenElement !== null", timeout=3000)
    finally:
        context.close()


def test_the_tape_shows_which_track_plays_and_its_side(page, app_url):
    open_player(page, f"{app_url}/play/share/{SLUG}")
    _switch_to_cassette(page)
    track = page.locator("#cassette-track-info").first
    side = page.locator("#cassette-side").first

    page.click("#cassette-play")
    expect(track).to_have_text("Tester – Browser Album • Track 1 / 3")
    expect(side).to_have_text("Side A")

    page.click("#cassette-forward")
    expect(track).to_contain_text("Track 2 / 3")
    page.click("#cassette-forward")
    expect(track).to_contain_text("Track 3 / 3")
    expect(side).to_have_text("Side B")
