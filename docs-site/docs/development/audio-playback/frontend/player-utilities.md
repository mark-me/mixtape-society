---
icon: lucide/wrench
---

# Player Utilities

![Utilities](../../../images/utilities.png){ align=right width="90" }

`static/js/player/playerUtils.js` holds the helpers the player needs around playback: which device it runs on, the local player while casting, the Media Session, and the track details for the lock screen. Only `playerControls.js` imports it; see [Player Controls](player-controls.md) for the player itself.

## 📱 Device detection {#devices}

`detectiOS()` and `detectAndroid()` read the user agent and return `null` on other devices. On a match they return the system version, whether it supports the Media Session (iOS 15 and up, Android 5 and up) and whether the page runs as an installed app. `detectAndroid()` also sets `isAndroidAuto` when the user agent mentions a vehicle or automotive system. `logDeviceInfo()` writes what it found to the console when the player starts.

The player uses the result to pick a Media Session: on any Android device it calls `setupAndroidAutoMediaSession()` from `androidAuto.js` (see [Android Auto](../../device-integration/android-auto/frontend.md)), on iOS and desktop browsers `setupLocalMediaSession()` from this module.

## 🔇 The local player while casting {#casting}

When a cast session starts, `silenceLocalPlayer()` stops the page's own `#main-player`: it pauses it, empties its source, hides its controls and mutes it, so only the cast device plays. `clearMediaSession()` then empties the Media Session, so the phone's lock screen doesn't show a second player. When the session ends, `enableLocalPlayer()` gives the controls and the sound back. The browser tests in `tests/browser/test_casting.py` cover both directions. Casting itself is on the [Chromecast](../../device-integration/chromecast/index.md) page.

## 🎵 Media Session {#media-session}

`setupLocalMediaSession(metadata, playerControls)` sets the title, artist, album and artwork, and connects play, pause, previous track, next track and seeking to the player. `updateMediaSessionPosition()` passes the position, length and speed on, and only does so once the track's length is known. How the Media Session fits with the other ways of playing is on the [Media integration](../media-integration.md) page.

## 🖼️ Track details {#track-details}

`extractMetadataFromDOM(trackElement)` reads a track's title, artist and album from the track list, and builds the artwork list from the track's cover. It asks for the cover in the sizes the device uses:

| Device | Sizes (pixels) |
| --- | --- |
| iOS | 512, 256, 192 |
| Android Auto | 96, 128, 192, 256, 512 |
| Other | 192, 512 |

Each size is a full URL of the form `/covers/<slug>_<size>x<size>.jpg`; the server makes a size the first time it is asked for. See [Cover Art Routes](../../media-assets/cover-art/routes.md).
