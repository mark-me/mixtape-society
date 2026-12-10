"""A listener turns on the crossfade: one track fades into the next."""

from playwright.sync_api import Page, TimeoutError, expect

from conftest import SECONDS, audio_state, settle, wait_until_playing

# A track of SECONDS fades for a quarter of its length
FADE = SECONDS * 0.25


def turn_on_crossfade(player: Page) -> None:
    """Starts the mixtape, as the button is in the player bar, and turns the crossfade on."""
    player.click("#big-play-btn")
    wait_until_playing(player, "First")
    button = player.locator("#crossfade-btn-bottom")
    expect(button).to_have_attribute("aria-pressed", "false")
    button.click()
    expect(button).to_have_attribute("aria-pressed", "true")


def play_into_the_fade(player: Page) -> None:
    """Plays the first track from just before its fade, and waits until the second fades in."""
    # What the player says about the fade, for a test that fails
    messages = []
    player.on("console", lambda message: messages.append(message.text))
    player.evaluate(f"() => {{ document.getElementById('main-player').currentTime = {SECONDS - FADE - 0.5}; }}")
    try:
        player.wait_for_function(
            """() => {
                const audio = document.getElementById('main-player');
                return !audio.paused && audio.volume < 1
                    && document.querySelector('.track-item.active')?.dataset.title === 'Second';
            }""",
            timeout=10_000,
        )
    except TimeoutError as error:
        log = "\n".join(m for m in messages if any(word in m for word in ("Crossfade", "playTrack", "ended", "⚠️", "❌")))
        raise AssertionError(f"The second track did not fade in: {audio_state(player)}\n{log}") from error


def volume(player: Page) -> float:
    return player.evaluate("() => document.getElementById('main-player').volume")


def test_the_next_track_fades_in_before_this_one_ends(player: Page):
    turn_on_crossfade(player)

    play_into_the_fade(player)
    # The first track had not ended yet when the second came in
    assert audio_state(player)["time"] < FADE

    player.wait_for_function("() => document.getElementById('main-player').volume === 1", timeout=5_000)
    wait_until_playing(player, "Second", after=FADE)


def test_the_crossfade_is_kept_for_the_next_visit(player: Page):
    turn_on_crossfade(player)

    player.reload()
    settle(player)

    expect(player.locator("#crossfade-btn-bottom")).to_have_attribute("aria-pressed", "true")


def test_pause_during_the_fade_stops_it(player: Page):
    turn_on_crossfade(player)
    play_into_the_fade(player)

    player.evaluate("() => document.getElementById('main-player').pause()")

    assert volume(player) == 1
    assert audio_state(player)["paused"]


def test_a_track_picked_during_the_fade_plays_at_full_volume(player: Page):
    turn_on_crossfade(player)
    play_into_the_fade(player)

    player.locator('.track-item[data-title="Third"] .play-overlay-btn').click()

    wait_until_playing(player, "Third")
    assert volume(player) == 1


def test_without_crossfade_a_track_plays_to_its_end(player: Page):
    player.click("#big-play-btn")
    wait_until_playing(player, "First")
    player.evaluate(
        f"""() => {{
            const audio = document.getElementById('main-player');
            window.trackEnded = false;
            audio.addEventListener('ended', () => {{ window.trackEnded = true; }}, {{ once: true }});
            audio.currentTime = {SECONDS - FADE - 0.5};
        }}"""
    )

    wait_until_playing(player, "Second", after=0.1)
    # The first track played to its end, and only then the second began
    assert player.evaluate("() => window.trackEnded")
