---
icon: lucide/zap
---

# PWA Optimizations

![PWA](../../../images/app.png){ align=right width="90" }

What the player page does for phones and tablets, beyond the service worker and manifest on [Progressive Web App](index.md). What the listener sees is on [Player Guide](../../../user/recipients/player.md) and [Playing on Other Devices](../../../user/recipients/streaming.md).

## 📱 On the home screen {#home-screen}

Besides the manifest link, `play_mixtape.html` sets a theme colour (`#198754`), and for iOS the `apple-mobile-web-app-*` tags (full screen when started from the home screen, default status bar, the title "Mixtape Society") and `static/icons/icon-192.png` as the touch icon.

## 🔒 Lock screen and screen {#lock-screen}

The lock screen and the headphone buttons work through the Media Session; see [Player Utilities](../../audio-playback/frontend/player-utilities.md). The player keeps the screen awake while it plays; see [Wake lock](../../audio-playback/frontend/player-controls.md#wake-lock).

## 🍎 AirPlay {#airplay}

The app has no AirPlay code. Safari offers AirPlay for the page's own audio player, in its controls, in Control Center and on the lock screen.

## 📼 Cassette mode on a phone {#cassette}

`static/js/player/cassettePlayer.js` treats a device as a phone when its user agent says so or the window is at most 932 pixels wide. There, switching to cassette mode makes the page fill the screen and locks it to landscape; the first time, a hint says how to go back. The play button enters full screen again when the phone left it, for instance after being locked. Switching back to modern mode, hiding the page or leaving it gives the screen back its own rotation.

Browsers that don't allow full screen or an orientation lock skip that step; cassette mode still works.
