---
icon: lucide/arrow-left-right
---

# HTTP Range Requests

![Seek](../../../images/player.png){ align=right width="90" }

How the app answers a request for part of a track, as the browser and a Chromecast send while they play and seek. Which file is sent for a quality is on [Quality & Caching](quality-caching.md#serving).

## 📡 The server {#server}

`play.stream_audio` sends the track with Flask's `send_file(..., conditional=True)`, so Werkzeug answers the `Range` header. It doesn't read the track into memory: it streams the part from the file in chunks.

- No `Range`: `200` with the whole track.
- A range it can give: `206 Partial Content`, with `Content-Range` and `Content-Length` for the part. An open end (`bytes=100-`), the last bytes (`bytes=-500`) and an end past the file (cut to the end of the file) all work.
- A range that starts past the end of the file: `416 Range Not Satisfiable`.

Every answer carries `Accept-Ranges: bytes`, an ETag for conditional requests, `Access-Control-Allow-Origin: *`, and exposes `Content-Type`, `Accept-Encoding`, `Range` and `Content-Range`, so a Chromecast can ask for parts from its own address (see [Chromecast](../../device-integration/chromecast/index.md#server)). The app's CORS settings in `src/app.py` also allow the `Range` header in requests from other origins.

## 📦 The service worker {#service-worker}

On the player page the service worker sees the range requests first. For a track it has kept for offline listening, it cuts the part from the whole file it keeps and answers `206` itself. While online, a part of a track it hasn't kept goes to the server, and the worker fetches the whole track once in the background, because the cache keeps only whole `200` answers. What it keeps and when is on [Progressive Web App](../../web-application/pwa/index.md).

## ⚠️ Known gaps {#gaps}

The service worker's own range answers (`createRangeResponse()` in `src/service-worker.js`) are stricter than the server's: a range whose end lies past the file gets `416` instead of what there is, and a request for the last bytes (`bytes=-500`) gets the whole track with `200`.

## 🧪 Tests {#tests}

- `tests/test_streaming.py`: the whole track, the kinds of range above, `416` past the end, and a part streamed from the file rather than read into memory.
- `tests/test_service_worker.py`: parts of a kept track answered from the cache, and parts of other tracks left to the server.
