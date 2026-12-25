---
icon: lucide/sliders-horizontal
---

# Player Controls

![Player](../../../images/player.png){ align=right width="90" }

How the player plays a mixtape: `static/js/player/playerControls.js` and the managers it makes, each for one concern. Casting, the Media Session and the device helpers have pages of their own: [Chromecast](../../device-integration/chromecast/index.md), [Media integration](../media-integration.md) and [Player Utilities](player-utilities.md).

## 🧩 The modules {#modules}

`initPlayerControls()` in `playerControls.js` finds the page's audio element (`#main-player`) and track list, makes the managers below, and wires them to the buttons, the audio events and casting.

| Module | What it does |
| ------ | ------------ |
| `queueManager.js` | Which track comes next or before: shuffle (a Fisher–Yates order) and repeat (`off`, `all`, `one`; always `off` for a single track) |
| `playbackManager.js` | Loads a track into the audio element, with the URL from the quality manager, and saves the position every 5 seconds |
| `uiSyncManager.js` | The player bar (title, artist, cover, the maker's note), the play icons in the list, the progress bar, scrolling to the playing track |
| `autoAdvanceManager.js` | Starts the next track when one ends, also where the browser blocks a play it didn't see the listener ask for |
| `qualityManager.js` | The chosen quality and the audio URL that asks for it |
| `crossfadeManager.js` | Fades one track into the next, when the listener turns it on |
| `tapeSides.js` | Side A and side B, and the listener's AUTO-REVERSE choice |
| `trackLink.js` | The link to one track: copying it, and reading it from the page's address |
| `gapFiller.js` | On Android, plays silence between two tracks, so the next one sounds on a locked phone |
| `stateManager.js` | Where the listener was, to go on from there when the page opens again |
| `wakeLockManager.js` | A screen wake lock while playing |

### The note on a track {#track-note}

The template puts a track's note in `data-note` on its item in the list. `UISyncManager` shows it in `#bottom-now-note` with the title, always as text (`textContent`), and hides that element for a track without one. `cassettePlayer.js` copies it to the cassette view when the title changes, and once at the start, for a mixtape the listener goes on with. As the note is in the page, it is there offline too.

## ▶️ Playing a track {#play}

Everything that starts a track goes through `playTrack(index, isAutoAdvance)`:

- While casting, it sends the track to the Chromecast and only updates the page.
- Otherwise it loads the track, updates the player bar and the Media Session, and starts it: as a play the listener asked for, or, at the end of a track, through `AutoAdvanceManager.attemptAutoAdvancePlay`.
- Then it fetches the next track in the background (`requestIdleCallback` where there is one), unless the browser's cache already has it, so the move to it doesn't wait for the network. The next track is the one the queue manager gives, without repeating the same track for Repeat One.

At `ended`, the player saves where it was, asks the queue manager for the next track and plays it with `isAutoAdvance` set. At the end of the mixtape it clears the saved position and releases the wake lock.

### When the browser blocks the next track {#auto-advance}

On a phone, a browser can refuse a `play()` it didn't see the listener ask for. `attemptAutoAdvancePlay` then sets the Media Session to `playing` and tries again after 50, 100 and 200 ms. When all fail, it sets the Media Session to `paused`, so the listener can go on from the lock screen. A play broken off by the listener, a pause or another track (`AbortError`), is not tried again.

### Between two tracks on a locked phone {#gap}

Between two tracks nothing plays for a moment. Chrome on Android then stops the service that lets it play in the background, and Android doesn't let it start that service again while the phone is locked. [Android 17 mutes an app without such a service](https://developer.android.com/about/versions/17/changes/bg-audio): the next track runs on, `paused` is `false`, and there is no error, but nothing is heard until the phone is unlocked.

So on Android `GapFiller` plays a silent sound in an audio element of its own:

- It starts 5 seconds before the end of a track, at `ended` if that comes sooner, and when a track is loaded while the page is hidden, as with **Next** on the lock screen.
- It stops when the next track has played for a second, at a pause, when casting starts, and after a minute if no track starts.
- It doesn't start when no track follows: at the end of the mixtape, or when the sleep timer waits for the end of the track.
- The silence is a WAV file of 10 seconds that the script makes itself, so it is there offline. Chrome doesn't count a sound of 5 seconds or less as music.

The embedded player (`static/js/embed/player.js`) uses it as well.

### The end of side A {#sides}

For a mixtape with two sides the template puts `data-side` (`A` or `B`) on each track, and a heading above each side. `stopsAfterSideA()` says whether the music stops when the track ends: it is the last of side A, the cassette view is open, AUTO-REVERSE is off, and neither shuffle nor Repeat One is on. A crossfade then holds back, and so does the silence between two tracks.

At `ended`, `waitAtSideB()` loads the first track of side B without playing it, saves that place, and sends the event `side-a-ended`. `cassettePlayer.js` keeps showing side A and shows **Turn the tape over**. Whatever starts the player next, that button, the play button or the lock screen, starts side B: at `play`, the cassette turns and shows it.

Without sides, the cassette view calls the second half of the tracks side B and plays on.

### Errors {#errors}

On a network error of the audio element, the player loads the track again and goes on from where it was, after 1, 2 and 4 seconds, at most three times; then it says so in a toast. A file the browser can't decode or doesn't support gets a toast at once. The count starts again when a track plays. Errors while casting are left alone.

## 💾 What the player remembers {#storage}

In `localStorage`, per mixtape, with the slug from `/play/share/<slug>` in front:

| Key | |
| --- | - |
| `<slug>_playback_position` | Track, time, title, whether it was paused, and when this was saved |
| `<slug>_current_track`, `<slug>_current_time` | The track and time on their own |
| `<slug>_shuffle_state` | Shuffle on or off, and its order |
| `<slug>_repeat_mode` | The repeat mode |

And for every mixtape: `audioQuality`, `crossfade` and `autoReverse`.

When the page opens, the player goes on from the saved position if it is less than 24 hours old and the title at that place in the list still matches; after the mixtape was changed it starts at the first track instead.

### A link to one track {#track-link}

`#track=3` after the share link names the third track. `linkedTrack()` reads it when the page opens, before the saved position, and `waitAtTrack()` loads that track without playing it. A number the mixtape doesn't have gives -1, and the page opens as usual. The server never sees this part of the address, so the page works the same offline.

At the first `play`, `forgetLinkedTrack()` takes it out of the address with `history.replaceState()`. Otherwise a page loaded again, as a phone does with a tab it had put away, would go back to that track. A track link opened in a tab that already has the mixtape loads nothing, so `hashchange` handles it.

## 🎚️ Quality {#quality}

`QualityManager` offers `high`, `medium` (the default), `low` and `original`, and adds the choice to the audio URL as `?quality=`. What the server makes of each, and its cache, is on [Quality and caching](../backend/quality-caching.md).

## 🔀 Crossfade {#crossfade}

- On the player's `timeupdate`, once the track is within its fade length of the end, it starts the fade: six seconds, or a quarter of a shorter track.
- A second audio element, made only for the fade, plays the end of the leaving track from where the player is.
- The player itself then moves on to the next track through `playTrack(next, true)`, as at the end of a track: the queue, the page, the Media Session, the wake lock and the prefetch work as before, and every other module keeps using `#main-player`.
- The two volumes follow equal-power curves (cosine out, sine in), so together they sound as loud as one track.
- A pause, a track the listener picks, casting or stopping the player cancel the fade: the leaving track stops and the player gets its volume back.

It holds back, and the track ends as usual, with Repeat One, while casting, while the sleep timer waits for the track to end (`isStoppingAtTrackEnd()` in `sleepTimer.js`), and at the [end of side A](#sides). If the second element can't play, the track also ends as usual.

It isn't offered on iOS: a page can't set an audio element's volume there. `canFadeVolume()` tests this, and the button stays hidden.

## 🔒 Wake lock {#wake-lock}

`WakeLockManager` asks for a screen wake lock (`navigator.wakeLock.request('screen')`) when playback starts, and asks again when the system releases it. It lets go on a pause the listener makes, but not on the pause between two tracks, and at the end of the mixtape. When the page is hidden while playing, the player asks for the lock again and sets the Media Session to `playing`. Without the Wake Lock API, which needs HTTPS, the player works without it.

## 🧪 Tests {#tests}

- `tests/browser/test_player.py`: play and pause, next and previous, a track from the list, playing on to the next track, seeking, the keyboard shortcuts.
- `tests/browser/test_crossfade.py`: the fade, its setting, and pausing or picking a track during it.
- `tests/browser/test_locked_phone.py`: with an Android user agent, something plays all the time between two tracks. The muting itself only shows on a phone: lock it and let the music pass two track changes.
- `tests/browser/test_tape_sides.py`: the headings, the stop after side A, AUTO-REVERSE, and what plays on.
- `tests/browser/test_track_link.py`: copying the link, opening it, also offline and after listening before, and numbers the mixtape doesn't have.
- `tests/browser/test_track_notes.py`: the note of the playing track, as text, in the player bar, the cassette view and offline.
- `tests/browser/test_casting.py`: moving playback to a Chromecast and back.
