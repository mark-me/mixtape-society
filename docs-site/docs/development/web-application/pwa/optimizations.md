---
icon: lucide/zap
---

# PWA Optimizations

![PWA](../../../images/app.png){ align=right width="90" }

What the player page does for phones and tablets, beyond the service worker and manifest on [Progressive Web App](index.md). What the listener sees is on [Player Guide](../../../user/recipients/player.md) and [Playing on Other Devices](../../../user/recipients/streaming.md).

## 📱 On the home screen {#home-screen}

Besides the manifest link, `play_mixtape.html` sets a theme colour (`#198754`), and for iOS the `apple-mobile-web-app-*` tags (full screen when started from the home screen, default status bar, the title "Mixtape Society") and the touch icon, `/play/share/<slug>/icon-180.png`, as iOS doesn't read the manifest's icons. `play.mixtape_icon` makes each icon, at `/play/share/<slug>/icon-<size>.png`, from the mixtape's cover, or from `static/images/default_cover.jpg` when it has none or the cover can't be read. A cover needn't be square, so the route cuts it to an opaque square (iOS fills a transparent part with black) of one of `ICON_SIZES`: 180 for iOS, 192 and 512 for the manifest. Another size is not found, so a request can't have the server draw an image of any size. The page replaces the `apple_touch_icon` block of `base.html`, so it names only this icon.

## 🔒 Lock screen and screen {#lock-screen}

The lock screen and the headphone buttons work through the Media Session; see [Player Utilities](../../audio-playback/frontend/player-utilities.md). The player keeps the screen awake while it plays; see [Wake lock](../../audio-playback/frontend/player-controls.md#wake-lock).

## 🍎 AirPlay {#airplay}

The app has no AirPlay code. Safari offers AirPlay for the page's own audio player, in its controls, in Control Center and on the lock screen.

## 📼 Cassette mode on a phone or tablet {#cassette}

`static/js/player/cassettePlayer.js` treats a device as a phone or tablet when its main pointer is a finger (`pointer: coarse`), whatever the window's width: a narrow window on a computer keeps its size, and an iPad, which gives a Mac's user agent, still counts. There, switching to cassette mode makes the page fill the screen and locks it to landscape; the first time, a hint says how to go back. The play button enters full screen again when the device left it, for instance after being locked. Switching back to modern mode, hiding the page or leaving it gives the screen back its own rotation.

Browsers that don't allow full screen or an orientation lock skip that step; cassette mode still works.

## 🧪 Tests {#tests}

`tests/browser/test_cassette_screen.py`: a narrow window on a computer keeps its size, and a touch screen as wide as a computer's fills the screen (Chromium only, as Firefox doesn't emulate a touch screen).
