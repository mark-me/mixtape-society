"""A link opens the mixtape at one track: the share link with #track=3 after it."""

import pytest
from playwright.sync_api import Page, expect

from conftest import SLUG, audio_state, open_player, settle, wait_until_playing, wait_until_ready
from test_offline import wait_until_kept
from test_sharing import RECORD_COPIES


@pytest.fixture
def link(app_url: str) -> str:
    return f"{app_url}/play/share/{SLUG}"


def _active(page: Page):
    return page.locator(".track-item.active")


def test_the_player_copies_the_link_to_a_track(context, page: Page, link: str):
    context.add_init_script(RECORD_COPIES)
    open_player(page, link)

    page.locator(".copy-track-link").nth(2).click()

    page.wait_for_function("() => window.__copied")
    assert page.evaluate("() => window.__copied") == f"{link}#track=3"
    # The button copies; it doesn't start the track
    assert audio_state(page)["paused"]


def test_the_link_opens_the_mixtape_at_the_track(page: Page, link: str):
    open_player(page, f"{link}#track=2")

    expect(_active(page)).to_have_attribute("data-title", "Second")
    expect(_active(page)).to_be_in_viewport()
    expect(page.locator(".track-item")).to_have_count(3)
    assert audio_state(page)["paused"]

    page.click("#big-play-btn")
    wait_until_playing(page, "Second")
    page.click("#next-btn-bottom")
    wait_until_playing(page, "Third")


def test_it_goes_before_where_the_listener_left_off_and_only_once(page: Page, link: str):
    open_player(page, link)
    page.locator(".track-item .play-overlay-btn").nth(2).click(force=True)
    wait_until_playing(page, "Third", after=1)
    page.goto("about:blank")

    open_player(page, f"{link}#track=2")
    page.click("#big-play-btn")
    wait_until_playing(page, "Second")
    assert audio_state(page)["time"] < 8
    page.click("#next-btn-bottom")
    wait_until_playing(page, "Third", after=1)
    page.click("#big-play-btn")

    # The address no longer names the track, so the page goes on where the listener was
    page.reload()
    wait_until_ready(page)
    expect(_active(page)).to_have_attribute("data-title", "Third")


@pytest.mark.parametrize("place", ["0", "4", "-1", "2x", ""])
def test_a_number_the_mixtape_does_not_have_opens_it_as_usual(page: Page, link: str, place: str):
    open_player(page, f"{link}#track={place}")

    expect(_active(page)).to_have_count(0)
    page.click("#big-play-btn")
    wait_until_playing(page, "First")


def test_a_second_link_in_the_same_tab_moves_the_player(page: Page, link: str):
    open_player(page, link)
    page.click("#big-play-btn")
    wait_until_playing(page, "First")

    page.goto(f"{link}#track=3")

    expect(_active(page)).to_have_attribute("data-title", "Third")
    page.wait_for_function("() => document.getElementById('main-player').paused")
    page.click("#big-play-btn")
    wait_until_playing(page, "Third")


def test_the_link_works_offline(context, page: Page, link: str):
    open_player(page, link)
    page.locator(".track-item .play-overlay-btn").nth(1).click(force=True)
    wait_until_playing(page, "Second")
    wait_until_kept(page, "02 Second.flac")
    page.goto("about:blank")

    context.set_offline(True)
    try:
        page.goto(f"{link}#track=2")
        settle(page)
        expect(_active(page)).to_have_attribute("data-title", "Second")
        page.click("#big-play-btn")
        wait_until_playing(page, "Second")
    finally:
        context.set_offline(False)
