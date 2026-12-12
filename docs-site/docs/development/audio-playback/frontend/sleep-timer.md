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
- When the time is up, it pauses `#main-player`. With **Wait until current track ends** on and the music playing, it waits for that track's `ended` first, and until then `isStoppingAtTrackEnd()` returns `true`, so the crossfade (`crossfadeManager.js`) doesn't fade into the next track.
- Setting a new time while a timer runs starts again from now; it doesn't add to the time left.

The timer lives in the page only: reloading or leaving the page ends it. The last duration set is kept in `localStorage` as `sleep_timer_duration`, for every mixtape, and is what the modal starts with (30 minutes the first time).

## ⚠️ Known gaps {#gaps}

- While casting, the timer pauses the page's own player, which casting has already silenced, so the Chromecast plays on.
- Cancelling the timer, or setting a new one, while it waits for the end of the track leaves the wait in place: the music still stops at the end of the track, and the crossfade stays held back until then.

## 🧪 Tests {#tests}

No automated test covers the sleep timer.
