---
icon: lucide/list-music
---

# Mixtape Editor Overview

![Mixtape editor](../../images/editor.png){ align=right width="90" }

How a mixtape is made, kept and shared, and which page describes each part. What the owner does is on [The Mixtape Editor](../../user/creators/editor.md) and [Sharing Mixtapes](../../user/creators/sharing.md).

## 🔄 From editor to listener {#flow}

1. The owner opens the editor at `/editor/` (new) or `/editor/<slug>`, searches the library and puts tracks, a title, a cover and liner notes together. The scripts are on [Editor Frontend Modules](editor-frontend.md), the routes on [Editor Backend API](editor-api.md), and the search on [Searching the music collection](../music-collection/reading.md).
2. Saving sends it to `POST /editor/save`. `MixtapeManager` writes it as `<slug>.json` in `DATA_ROOT/mixtapes`, with its cover in `mixtapes/covers`; see [Mixtape Manager](manager-backend.md). The server then makes the cached versions of its tracks in the background (see [Quality & Caching](../audio-playback/backend/quality-caching.md#making)).
3. The owner shares it for a time, or for good. Its link `/play/share/<slug>` and the gift pages then open for anyone, and its tracks can be streamed without a login; see [Sharing](sharing.md). The QR code of the link is on [QR Code Generation](qr-generation.md).
4. The listener plays it in the player; see [Player Controls](../audio-playback/frontend/player-controls.md).

The owner's list of mixtapes, with backup and restore, is on [Browse Mixtapes](../web-application/routes/browse.md).

## 📚 The pages {#pages}

| Page | What it covers |
| --- | --- |
| [Mixtape Manager](manager-backend.md) | The JSON files, slugs, covers and saving |
| [Editor Frontend Modules](editor-frontend.md) | The editor's scripts |
| [Editor Backend API](editor-api.md) | The editor's routes |
| [Sharing](sharing.md) | When a mixtape is shared, and the routes listeners use |
| [QR Code Generation](qr-generation.md) | The QR codes for the share and gift links |
| [J-card](j-card.md) | The PDF of a cassette inlay to print |
