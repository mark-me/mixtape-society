"""A listener plays a mixtape: start, skip, seek and let it play on to the next track."""

from playwright.sync_api import Page, expect

from conftest import SECONDS, audio_state, wait_until_playing


def test_play_starts_the_mixtape_at_the_first_track(player: Page):
    assert audio_state(player)["src"] == ""

    player.click("#big-play-btn")

    wait_until_playing(player, "First")
    assert audio_state(player)["src"] == "01 First.flac"
    expect(player.locator("#bottom-now-title")).to_contain_text("First")


def test_play_again_pauses_and_resumes(player: Page):
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    player.click("#big-play-btn")
    player.wait_for_function("() => document.getElementById('main-player').paused")
    paused_at = audio_state(player)["time"]

    player.click("#big-play-btn")
    wait_until_playing(player, "First", after=paused_at + 0.2)


def test_next_and_previous_change_the_track(player: Page):
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    player.click("#next-btn-bottom")
    wait_until_playing(player, "Second")

    player.click("#prev-btn-bottom")
    wait_until_playing(player, "First")


def test_a_track_from_the_list_plays(player: Page):
    player.locator('.track-item[data-title="Third"] .play-overlay-btn').click()

    wait_until_playing(player, "Third")


def test_the_mixtape_plays_on_to_the_next_track(player: Page):
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    # Close to the end, so the test needn't wait for the whole track
    player.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS - 1}; }}")

    wait_until_playing(player, "Second", after=0.1)


def test_seeking_plays_on_from_the_new_place(player: Page):
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    player.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS / 2}; }}")

    wait_until_playing(player, "First", after=SECONDS / 2 + 0.2)


def test_seeking_to_the_last_moment_of_a_track(player: Page):
    # A seek near the end asks the server for the last bytes of the file
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    player.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS - 0.3}; }}")

    wait_until_playing(player, "Second", after=0.1)


def test_keyboard_shortcuts_control_the_player(player: Page):
    player.locator("h1").first.click()

    player.keyboard.press("Space")
    wait_until_playing(player, "First")

    player.keyboard.press("l")
    wait_until_playing(player, "Second")

    player.keyboard.press("k")
    player.wait_for_function("() => document.getElementById('main-player').paused")


def test_the_footer_doesnt_cover_the_player_bar(player: Page):
    player.locator('.track-item[data-title="First"] .play-overlay-btn').click()
    wait_until_playing(player, "First")
    player.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")

    # A click on a button of the bar, or on its audio controls, doesn't land on the footer that
    # lies behind the bar. (A message may lie over the bar for a moment: that one may.)
    covered = player.evaluate(
        """() => [...document.querySelectorAll('#bottom-player-container button:not([hidden]), #main-player')]
            .filter((button) => {
                const box = button.getBoundingClientRect();
                const hit = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
                return hit?.closest('footer');
            })
            .map((button) => button.id || button.className)"""
    )
    assert covered == []


def test_the_title_of_the_playing_track_is_readable_in_the_light_theme(player: Page):
    # The theme of the browser Playwright starts, unless told otherwise
    expect(player.locator("html")).to_have_attribute("data-bs-theme", "light")
    player.click("#big-play-btn")
    wait_until_playing(player, "First")

    # Bootstrap makes the text of an active item white
    expect(player.locator(".track-item.active .fw-bold")).not_to_have_css("color", "rgb(255, 255, 255)")
