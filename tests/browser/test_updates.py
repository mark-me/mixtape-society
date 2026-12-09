"""The player keeps going while the service worker arrives or changes, and its buttons wait for its scripts."""

from playwright.sync_api import Page, expect

from conftest import SLUG, open_player, wait_until_playing

MARK = "() => { window.__sameDocument = true; }"
SAME_DOCUMENT = "() => window.__sameDocument === true"


def test_a_first_visit_does_not_reload_the_page(page: Page, app_url: str):
    page.goto(f"{app_url}/play/share/{SLUG}")
    page.evaluate(MARK)

    page.wait_for_function("() => navigator.serviceWorker.controller !== null", timeout=15_000)
    page.wait_for_timeout(1000)

    assert page.evaluate(SAME_DOCUMENT), "The page reloaded when the service worker took over"


def test_a_new_version_does_not_stop_the_music(page: Page, app_url: str):
    open_player(page, f"{app_url}/play/share/{SLUG}")
    page.click("#big-play-btn")
    wait_until_playing(page, "First")
    page.evaluate(MARK)

    # A service worker at another address counts as a new version, as one after a release does
    page.evaluate("() => navigator.serviceWorker.register('/service-worker.js?version=2', { scope: '/play/' })")

    expect(page.get_by_text("A new version of Mixtape Society is ready")).to_be_visible(timeout=15_000)
    assert page.evaluate(SAME_DOCUMENT), "The page reloaded for the new version"
    wait_until_playing(page, "First", after=1)


def test_the_play_buttons_wait_for_the_players_scripts(page: Page, app_url: str):
    held = []
    page.route("**/static/js/player/index.js", lambda route: held.append(route))

    # The page is there, but the browser holds DOMContentLoaded until the held script has run
    page.goto(f"{app_url}/play/share/{SLUG}", wait_until="commit")
    page.wait_for_selector(".play-overlay-btn", state="attached")
    expect(page.locator("#big-play-btn")).to_be_disabled()
    expect(page.locator(".play-overlay-btn").first).to_be_disabled()

    for _ in range(50):
        if held:
            break
        page.wait_for_timeout(100)
    assert held, "The player's script was not held back"
    for route in held:
        route.continue_()

    expect(page.locator("#big-play-btn")).to_be_enabled()
    expect(page.locator(".play-overlay-btn").first).to_be_enabled()
    page.click("#big-play-btn")
    wait_until_playing(page, "First")
