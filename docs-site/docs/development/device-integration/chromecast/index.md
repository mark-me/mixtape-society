---
icon: lucide/cast
---

# Chromecast Integration

![Cast](../../../images/chromecast.png){ align=right width="90" }

How the player hands a mixtape to a Chromecast: `static/js/player/chromecast.js`, and the cast callbacks in `playerControls.js`. What the listener sees and does is on [Playing on Other Devices](../../../user/recipients/streaming.md#chromecast).

## 🚀 Starting a session {#start}

`play_mixtape.html` loads Google's Cast sender library from `gstatic.com`. Once it is available, `chromecast.js` sets it up for Google's Default Media Receiver, so no receiver app of our own is needed, and fires a `cast:ready` event. `player/index.js` shows the Cast button on that event, so the button only appears in browsers that can cast. A click asks for a session with `requestCastSession()`, or ends the current one with `stopCasting()`.

When a session connects, `onCastStart` in `playerControls.js`:

1. stops any crossfade and silences the page's own player (see [Player Utilities](../../audio-playback/frontend/player-utilities.md));
2. loads the mixtape onto the Chromecast with `loadPlaylistAndCast()`, unless the device already plays it: a session joined again after a reload keeps playing;
3. empties the page's Media Session, so the phone shows only the cast controls.

`loadPlaylistAndCast()` sends every track of the track list as one queue, in the order the player plays them: the shuffle order when shuffle is on, else the list order. Each item carries the track's full address (the device fetches the tracks itself), the title, artist, album and cover, and in `customData.trackIndex` its place in the track list; the receiver gives each item its own item id. The queue starts at the track the listener was on, from the moment they were at, with the player's repeat mode: Off, All or One become the Cast SDK's `REPEAT_OFF`, `REPEAT_ALL` and `REPEAT_SINGLE`. As on the page, without repeat the queue ends at the last track of the shuffle order, so the tracks before the starting one in that order don't play. The addresses carry no quality, so the server sends Medium quality.

## 📺 While casting {#casting}

The player's buttons go to the cast device instead of the page: play and pause, previous and next (the queue's own previous and next), and a click on a track jumps to the queue item of that track. Turning shuffle on or off reorders the queue to the new order with `castSetOrder()`; the track that plays carries on. A new repeat mode goes to the queue with `castSetRepeatMode()`. In the other direction, `chromecast.js` listens to the device:

- a change of queue item gives the track's place in the list, from the item's `customData`, and the player highlights that track;
- a change between playing and paused updates the play buttons;
- every second it reads the position and length, for the progress bar.

The page can't seek on the cast device, and the keyboard shortcuts for mute and position do nothing while casting (`keyboardShortcuts.js`).

While connected, `chromecast.js` keeps the device's position and whether it is paused, read every second and on each change between playing and paused, as the remote player no longer says once the session has ended. When the session ends, `onCastEnd` gets them, gives the page its player back, and loads the track the cast device was on at that moment. It plays on only when the device was playing.

## 📡 What the server sends {#server}

The cast device asks for the tracks and covers from its own address, so both routes allow that. The stream route (`play.stream_audio`) sends `Access-Control-Allow-Origin: *` and exposes the `Content-Type`, `Accept-Encoding`, `Range` and `Content-Range` headers, so the device can ask for parts of a track and seek; see [Range Requests](../../audio-playback/backend/range-requests.md). The cover route sends the same origin header; see [Cover Art Routes](../../media-assets/cover-art/routes.md).

## 🧪 Tests {#tests}

`tests/browser/test_casting.py` replaces Google's library with a stand-in and checks that the Cast button appears, that casting starts at the track and moment the listener was at with full addresses, that the queue gets the shuffle order and repeat mode, also when they change while casting, that a track picked with shuffle on plays on the device, and that stopping gives the music back to the page, at the moment the device was at, and paused when the device was.

## ⚠️ Known gaps {#gaps}

- Every queue item is labelled `audio/mpeg`. At Medium the server sends an MP3 once that version is made; before that it sends the original, such as a FLAC file, under that label. Not checked on a real Chromecast.
- Leftover code: `playerControls.js` drives a cast volume control (`#cast-volume-slider` and its icon and value) that no template has; `currentPlaylist` and `currentCastIndex` in `chromecast.js` are written but never read; the Cast SDK's log level is set to `INFO`; and seeking while casting only logs that it isn't implemented.

