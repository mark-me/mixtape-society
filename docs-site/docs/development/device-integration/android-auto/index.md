---
icon: lucide/car
---

# Android Auto Integration

![Android Auto](../../../images/car.png){ align=right width="90" }

`static/js/player/androidAuto.js` gives the player's Media Session on Android: the track and controls on the lock screen and in the notifications, and through them on Bluetooth devices and Android Auto. What the listener sees is on [Playing on Other Devices](../../../user/recipients/streaming.md#car).

## 🔀 When it is used {#when}

`updateLocalMediaSession()` in `playerControls.js` uses `setupAndroidAutoMediaSession()` on every Android device, as `detectAndroid()` sees it from the user agent, and `setupLocalMediaSession()` from `playerUtils.js` on iOS and desktop browsers (see [Player Utilities](../../audio-playback/frontend/player-utilities.md#devices)). While casting it sets no Media Session: the Chromecast has its own.

## 🎵 What it sets {#session}

For each track `setupAndroidAutoMediaSession()` sets:

- the title, artist and album, with "Unknown Track", "Unknown Artist" and "Mixtape" when one is missing, and the artwork;
- the playback state, from the audio element;
- handlers for play, pause, previous and next (through the player), stop (pause and back to the start), seeking to a position, and 10 seconds forward or back;
- the position, length and speed.

It also listens to the audio element, once per element, to keep the state and position in step: the position every second while playing, and after seeking or a change of length or speed. When a track ends it sets the state to `paused`, not `none`: with `none` Android may dismiss the notification and suspend the page, and the next track would not start on a locked phone.

When playback stops, `stopPlayback()` empties the Media Session again with `clearMediaSession()` from `playerUtils.js`.

## 🖼️ Artwork {#artwork}

`extractMetadataFromDOM()` in `playerUtils.js` builds the cover's addresses in the sizes the device uses (see [Player Utilities](../../audio-playback/frontend/player-utilities.md#track-details)). `setupAndroidAutoMediaSession()` passes that list on as it is, each address at its own size. The server makes each size of a cover the first time it is asked for; see [Cover Art Routes](../../media-assets/cover-art/routes.md).

## ⚠️ Known gaps {#gaps}

- `isAndroidAutoConnected()` also counts any browser that has `navigator.getInstalledRelatedApps`, which Chrome on Android has, so it says "connected" almost everywhere. It only chooses between two ways of emptying the Media Session that do the same, and a log line.
- `prepareArtwork()` uses only the first address, the smallest size the player asked for: in a car that is the 96-pixel cover, declared as up to 512 pixels.

## 🧪 Tests {#tests}

`tests/browser/test_android.py` plays a mixtape with an Android user agent and checks that each cover address in the Media Session is declared at its own size. The rest needs an Android phone: play a mixtape, lock the phone, and use the controls in the notification.
