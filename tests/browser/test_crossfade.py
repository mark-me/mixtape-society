"""A listener turns on the crossfade: one track fades into the next."""

from playwright.sync_api import Page, TimeoutError, expect

from conftest import SECONDS, settle, wait_until_playing

# A track of SECONDS fades for a quarter of its length
FADE = SECONDS * 0.25

# The page notes what the player does, and does `duringFade` (pause, or pick the third track)
# the moment the second track fades in. The fade is short and a slow browser in CI may not
# look in time: the page doesn't miss it.
RECORD_THE_FADE = """(duringFade) => {
    const audio = document.getElementById('main-player');
    const title = () => document.querySelector('.track-item.active')?.dataset.title;
    const actions = {
        pause: () => audio.pause(),
        pickThird: () => document.querySelector('.track-item[data-title="Third"] .play-overlay-btn').click(),
    };
    window.playerLog = [];
    window.fadeSeen = false;
    for (const level of ['log', 'warn', 'error']) {
        const original = console[level].bind(console);
        console[level] = (...args) => {
            const text = args.map(String).join(' ');
            if (/[Cc]rossfade|playTrack|ended/.test(text)) window.playerLog.push(`console: ${text}`);
            original(...args);
        };
    }
    for (const type of ['play', 'pause', 'ended', 'emptied', 'volumechange', 'seeking', 'seeked', 'waiting', 'stalled', 'error', 'timeupdate', 'durationchange']) {
        audio.addEventListener(type, () => {
            window.playerLog.push(`${type} ${title()} at ${audio.currentTime.toFixed(2)}s of ${audio.duration}, volume ${audio.volume.toFixed(2)}, crossfade ${localStorage.getItem('crossfade')}`);
            if (type === 'volumechange' && !window.fadeSeen && audio.volume < 1 && title() === 'Second') {
                window.fadeSeen = true;
                if (duringFade) actions[duringFade]();
            }
        });
    }
}"""


def turn_on_crossfade(player: Page) -> None:
    """
    Starts the mixtape, as the button is in the player bar, and turns the crossfade on.

    The player is paused meanwhile: the tracks are short, and a slow browser in CI would
    otherwise have played the whole mixtape before the test gets to the fade.
    """
    player.click("#big-play-btn")
    wait_until_playing(player, "First")
    player.evaluate("() => document.getElementById('main-player').pause()")
    button = player.locator("#crossfade-btn-bottom")
    expect(button).to_have_attribute("aria-pressed", "false")
    button.click()
    expect(button).to_have_attribute("aria-pressed", "true")


def play_into_the_fade(player: Page, during_fade: str | None = None) -> None:
    """Plays the first track on from just before its fade, and waits until the second fades in."""
    player.evaluate(RECORD_THE_FADE, during_fade)
    player.evaluate(
        f"""() => {{
            const audio = document.getElementById('main-player');
            audio.currentTime = {SECONDS - FADE - 0.5};
            return audio.play();
        }}"""
    )
    try:
        player.wait_for_function("() => window.fadeSeen", timeout=10_000)
    except TimeoutError as error:
        raise AssertionError(f"The second track did not fade in:\n{player_log(player)}") from error


def player_log(player: Page) -> str:
    return "\n".join(player.evaluate("() => window.playerLog"))


def volume(player: Page) -> float:
    return player.evaluate("() => document.getElementById('main-player').volume")


def test_the_next_track_fades_in_before_this_one_ends(player: Page):
    turn_on_crossfade(player)

    play_into_the_fade(player)

    player.wait_for_function("() => document.getElementById('main-player').volume === 1", timeout=5_000)
    wait_until_playing(player, "Second", after=FADE)
    # The first track never ended in the player: the second took over before its end
    assert "ended First" not in player_log(player), player_log(player)


def test_the_crossfade_is_kept_for_the_next_visit(player: Page):
    turn_on_crossfade(player)

    player.reload()
    settle(player)

    expect(player.locator("#crossfade-btn-bottom")).to_have_attribute("aria-pressed", "true")


def test_pause_during_the_fade_stops_it(player: Page):
    turn_on_crossfade(player)

    play_into_the_fade(player, during_fade="pause")

    player.wait_for_function(
        "() => { const audio = document.getElementById('main-player'); return audio.paused && audio.volume === 1; }",
        timeout=5_000,
    )
    # And it stays paused: the next track must not be started again behind the listener's back
    player.wait_for_timeout(1_000)
    assert player.evaluate("() => document.getElementById('main-player').paused"), player_log(player)


def test_a_track_picked_during_the_fade_plays_at_full_volume(player: Page):
    turn_on_crossfade(player)

    play_into_the_fade(player, during_fade="pickThird")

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
