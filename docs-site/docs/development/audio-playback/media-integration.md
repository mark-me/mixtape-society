---
icon: lucide/smartphone
---

# Media Playback Integration

![Streaming](../../images/media-integration.png){ align=right width="90" }

The ways a mixtape plays besides the page itself, and where each is described. All of them get the tracks from the same stream route; see [Audio Streaming](backend/audio-streaming.md).

## 🗺️ The ways of playing {#modes}

| Where it plays | What the app does | Page |
| --- | --- | --- |
| The page, on iOS and desktop browsers | The page's audio element plays; `setupLocalMediaSession()` gives the lock screen and media keys | [Player Utilities](frontend/player-utilities.md#media-session) |
| The page, on Android (also through Bluetooth and Android Auto) | The page's audio element plays; `setupAndroidAutoMediaSession()` gives the notification and the car's controls | [Android Auto](../device-integration/android-auto/index.md) |
| A Chromecast | The player hands the whole mixtape to the device, which fetches the tracks itself | [Chromecast](../device-integration/chromecast/index.md) |
| AirPlay | Nothing of its own: Safari sends the page's audio to the speaker | [PWA Optimizations](../web-application/pwa/optimizations.md#airplay) |

## 🔀 Who is in control {#control}

`playerControls.js` checks whether a cast session is on before each action. While casting, play, pause, previous, next and a click on a track go to the Chromecast, the page's audio element is silenced and the page sets no Media Session. Otherwise the page plays the track and sets the Media Session for the device it runs on. When casting stops, the page takes the music back. See [Player Controls](frontend/player-controls.md) for the player itself.

## 🎚️ Quality per way of playing {#quality}

The page asks for the quality the listener chose, or for `cassette` in cassette mode. A Chromecast always gets `medium`, since its track addresses carry no quality. What the server sends for each is on [Quality & Caching](backend/quality-caching.md#qualities).
