---
icon: lucide/timer
---

![Sleep Timer](../../../images/sleep.png){ align=right width="90" }

# Sleep Timer

How the sleep timer in the player works: `static/js/player/sleepTimer.js`. What the listener sees and can choose is on [the player guide](../../../user/recipients/player.md#sleep-timer).

## ⏰ How it works {#how}

- `initSleepTimer()`, called from `static/js/player/index.js`, gives the alarm button in the player bar (`#sleep-timer-btn`) its click handler. The **T** key presses the same button (`keyboardShortcuts.js`).
- The button opens a Bootstrap modal that `showSleepTimerModal()` builds anew each time, with the presets, a slider from 5 to 120 minutes in steps of 5, and **Wait until current track ends**.
- Starting the timer keeps its end time in the module's `sleepTimerState` and checks it every second. Every 30 seconds it updates the button's tooltip with the time left. At 60, 30, 15, 10, 5 and 1 minutes before the end, it shows a toast with **Extend**, which opens the modal again, and **Cancel**.
- When the time is up, it pauses `#main-player`. With **Wait until current track ends** on and the music playing, it waits for that track's `ended` first, and until then `isStoppingAtTrackEnd()` returns `true`, so the crossfade (`crossfadeManager.js`) doesn't fade into the next track. The player has moved on to the next track by then, and is paused at its start. Cancelling the timer or setting a new one in that wait removes it, and the music plays on.
- While casting, the page's own player is silent, so the timer pauses the cast device instead (`castPause()` in `chromecast.js`). To wait for the end of the track there, it waits for the `cast-track-changed` event that `chromecast.js` sends when the device moves on to the next queue item. When casting starts or stops during that wait, the wait moves along with the music, on the `cast-started` and `cast-ended` events of `chromecast.js`.
- Setting a new time while a timer runs starts again from now; it doesn't add to the time left.

The timer lives in the page only: reloading or leaving the page ends it. The last duration set is kept in `localStorage` as `sleep_timer_duration`, for every mixtape, and is what the modal starts with (30 minutes the first time).

## 🧪 Tests {#tests}

`tests/browser/test_sleep_timer.py` runs the page's clock forward to the end of the timer: with **Wait until current track ends** the music stops at the end of the track, and a timer cancelled in that wait lets the next track play. `tests/browser/test_casting.py` checks that the timer pauses the cast device, at once or when the device moves on to the next track, and that the wait follows the music when casting starts or stops during it.
