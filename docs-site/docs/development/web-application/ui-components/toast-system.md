---
icon: lucide/bell
---

# Toast System Quick Reference

![Toast System](../../../images/toast.png){ align=right width="90" }

The short messages at the bottom right of the player and the share dialog: `static/js/common/toastSystem.js`. It shows one toast at a time and queues the rest.

## 🏷️ The types {#types}

Each type has a function of its own. Each takes the message and an optional object with `duration` (ms), `autohide` and `actions`.

| Function | Type | Color | Hides after | Notes |
| -------- | ---- | ----- | ----------- | ----- |
| `showSuccessToast` | success | green | 3 s | |
| `showInfoToast` | info | blue | 4 s | |
| `showWarningToast` | warning | yellow | 5 s | |
| `showErrorToast` | error | red | stays | Hides only with `autohide: true` |
| `showPWAToast` | pwa | blue | 3 s | Jumps the queue and replaces the toast on screen; shown above dialogs |

`showToast(message, {type, ...})` is what they all call. `showPlaybackErrorToast(message, {isTerminal, onSkip})` is an error that hides by itself unless `isTerminal`, which instead gets a **Skip Track** button calling `onSkip`. `showLegacyToast(message, type)` takes Bootstrap's names (`success`, `danger`, `warning`, `info`).

Each `action` is `{label, handler, primary}`: a button under the message that runs `handler` and closes the toast. Every function returns `{dismiss}` to close its toast early.

The header shows the type's icon (Bootstrap Icons) and its name, and a close button. A toast is announced to screen readers politely, a PWA toast assertively.

## 📍 Where they are used {#used}

- The player (`playerControls.js`): a changed quality, and playback errors, with **Skip Track** when a track can't be played.
- The sleep timer (`sleepTimer.js`): set, the countdown, waiting for the track to end, cancelled and ended.
- The share dialog (`qrShare.js`) through `showLegacyToast`: a copied link, a downloaded QR code, saved gift details, and errors.
- The installed app (`pwa-manager.js`): its own `showToast` sends `success` and `warning` (installed, online again, offline, downloaded for offline) as a PWA toast, and the rest through `showLegacyToast`. A new version ready is a PWA toast too.

## ⚠️ Known gaps {#gaps}

- A toast closes in 150 ms, but the next one may start in that time. A toast asked for then is shown at once, and when the 150 ms are over the queue shows another next to it. The first of the two is no longer tracked, so it stays on screen.
- A PWA toast removes the toast on screen without putting it back in the queue, so that message is lost.
