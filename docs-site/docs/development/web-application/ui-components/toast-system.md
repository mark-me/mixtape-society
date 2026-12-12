---
icon: lucide/bell
---

# Toast System Quick Reference

![Toast System](../../../images/toast.png){ align=right width="90" }

The short messages at the bottom right of the player and the share dialog: `static/js/common/toastSystem.js`. It shows one toast at a time and queues the rest. A closed toast fades out for 150 ms before the next one shows.

## 🏷️ The types {#types}

Each type has a function of its own. Each takes the message and an optional object with `duration` (ms), `autohide` and `actions`.

| Function | Type | Color | Hides after | Notes |
| -------- | ---- | ----- | ----------- | ----- |
| `showSuccessToast` | success | green | 3 s | |
| `showInfoToast` | info | blue | 4 s | |
| `showWarningToast` | warning | yellow | 5 s | |
| `showErrorToast` | error | red | stays | Hides only with `autohide: true` |
| `showPWAToast` | pwa | blue | 3 s | Jumps the queue; the toast on screen goes back to the front of the queue and shows again after it, for its full time. Shown above dialogs |

`showToast(message, {type, ...})` is what they all call. `showPlaybackErrorToast(message, {isTerminal, onSkip})` is an error that hides by itself unless `isTerminal`, which instead gets a **Skip Track** button calling `onSkip`. `showLegacyToast(message, type)` takes Bootstrap's names (`success`, `danger`, `warning`, `info`).

Each `action` is `{label, handler, primary}`: a button under the message that runs `handler` and closes the toast. Every function returns `{dismiss}` to close its toast early.

The header shows the type's icon (Bootstrap Icons) and its name, and a close button. A toast is announced to screen readers politely, a PWA toast assertively.

## 📍 Where they are used {#used}

- The player (`playerControls.js`): a changed quality, and playback errors, with **Skip Track** when a track can't be played.
- The sleep timer (`sleepTimer.js`): set, the countdown, waiting for the track to end, cancelled and ended.
- The share dialog (`qrShare.js`) through `showLegacyToast`: a copied link, a downloaded QR code, saved gift details, and errors.
- The installed app (`pwa-manager.js`): its own `showToast` sends `success` and `warning` (installed, online again, offline, downloaded for offline) as a PWA toast, and the rest through `showLegacyToast`. A new version ready is a PWA toast too.

## 🧪 Tests {#tests}

`tests/browser/test_toasts.py` checks that a toast asked for while another fades out goes away in its time, and that a toast replaced by a PWA toast shows again after it.
