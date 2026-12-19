---
icon: lucide/audio-lines
---

# Playback Routes Overview

![Mixtape playback](../../images/player.png){ align=right width="90" }

How a mixtape gets from the server to a listener's ears, and which page describes each part. The server side is the `play` blueprint in `src/routes/play.py`, registered at `/play`; the player in the browser is in `static/js/player/`.

## 🗺️ The routes of the `play` blueprint {#routes}

| Route | What it does | Home |
| ----- | ------------ | ---- |
| `GET /play/<path>` | Streams a track, in the quality asked for, with byte ranges | [Audio Streaming](backend/audio-streaming.md) |
| `GET /play/share/<slug>` | The player page | [Sharing](../mixtape-system/sharing.md#routes) |
| `GET /play/gift-playful/<slug>`, `GET /play/gift-elegant/<slug>` | The gift pages | [Sharing](../mixtape-system/sharing.md#routes) |
| `GET /play/share/<slug>/playlist.m3u8` | The mixtape as an M3U playlist | [Sharing](../mixtape-system/sharing.md#routes) |
| `GET /play/share/<slug>/offline.json` | What to download to play the mixtape offline | [PWA](../web-application/pwa/index.md#download) |
| `GET /play/share/<slug>/manifest.json` | The page's web app manifest, with the mixtape's title and cover | [PWA](../web-application/pwa/index.md) |
| `GET /play/share/<slug>/icon-<size>.png` | The mixtape's home-screen icon: its cover in a square of 180 (iOS), 192 or 512 pixels (the manifest) | [PWA](../web-application/pwa/optimizations.md#home-screen) |
| `GET /play/covers/<file>` | A mixtape's own cover, from `DATA_ROOT/mixtapes/covers` | [Mixtape Manager](../mixtape-system/manager-backend.md) |
| `GET /play/admin/cache/stats`, `POST /play/admin/cache/clear` | The size of the audio cache, and clearing it; owner only | [Quality & Caching](backend/quality-caching.md#admin-endpoints) |

Album covers are served by another blueprint, at `/covers/<file>` ([Cover Art Routes](../media-assets/cover-art/routes.md)), and the QR codes at `/qr/` ([QR Codes](../web-application/routes/qr-codes.md)).

## 🔄 From a click on play to sound {#flow}

1. The player page lists the tracks; `playerControls.js` plays them in an `<audio>` element and asks for each track at `/play/<path>?quality=<quality>`. See [Player Controls](frontend/player-controls.md).
2. The server checks that the file is in the music folder, and that a listener without a login may stream it; see [Audio Streaming](backend/audio-streaming.md).
3. It sends the version made for that quality when there is one, else the original; see [Quality & Caching](backend/quality-caching.md). How versions are made is on [Server Cache System](backend/server-cache-system.md).
4. A seek asks for a byte range and gets `206 Partial Content`; see [Range Requests](backend/range-requests.md).
5. The lock screen, a Chromecast or Android Auto show and control what plays; see [Media Session Integration](media-integration.md).

## 📚 The pages {#pages}

| Page | What it covers |
| --- | --- |
| [Backend (Streaming)](backend/index.md) | Streaming, range requests, qualities and the audio cache |
| [Frontend (Player)](frontend/index.md) | The player's scripts, its shared utilities and the sleep timer |
| [Media Session Integration](media-integration.md) | Which playback mode does what: in the browser, on a Chromecast, on Android Auto |
