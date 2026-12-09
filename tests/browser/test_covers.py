"""A listener opens a cover large: the mixtape's, and that of the track that plays."""

from playwright.sync_api import Page, expect

from conftest import wait_until_playing

LOADED = "() => document.getElementById('cover-modal-img').naturalWidth > 0"


def test_the_mixtapes_cover_opens_large(player: Page):
    player.get_by_role("button", name="Show the cover large").first.click()

    modal = player.locator("#coverModal")
    expect(modal).to_be_visible()
    expect(modal.locator("#cover-modal-caption")).to_have_text("Browser test")
    player.wait_for_function(LOADED)
    assert player.evaluate("() => document.getElementById('cover-modal-img').naturalWidth") == 800

    # Escape closes it once it has opened, and the dialog has the keyboard
    player.wait_for_function("() => document.getElementById('coverModal').contains(document.activeElement)")
    player.keyboard.press("Escape")
    expect(modal).to_be_hidden()


def test_the_cover_of_the_track_that_plays_opens_large(player: Page):
    bottom = player.locator("#bottom-player-container .cover-zoom-btn")
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    expect(bottom).to_be_visible()
    player.wait_for_function("() => document.getElementById('bottom-now-cover').naturalWidth > 0")
    bottom.click()

    modal = player.locator("#coverModal")
    expect(modal).to_be_visible()
    expect(modal.locator("#cover-modal-caption")).to_have_text("First · Tester · Browser Album")
    player.wait_for_function(LOADED)

    # A click on the large cover closes it, and the music plays on
    player.click("#cover-modal-img")
    expect(modal).to_be_hidden()
    wait_until_playing(player, "First", after=1)


def test_keyboard_shortcuts_wait_while_a_cover_is_open(player: Page):
    player.get_by_role("button", name="Show the cover large").first.click()
    expect(player.locator("#coverModal")).to_be_visible()

    player.keyboard.press("k")
    player.wait_for_timeout(500)

    assert player.evaluate("() => document.getElementById('main-player').paused")
