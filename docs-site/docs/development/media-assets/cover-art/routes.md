---
icon: lucide/route
---

# Cover Art Routes

How the album covers are served: the `covers` blueprint in `src/routes/covers.py`, registered without a prefix. How they are made is on [Cover Art System](index.md); the mixtape's own cover is served by the `play` blueprint at `/play/covers/<file>`, and the cover with the logo for link previews is on [OpenGraph Images](../opengraph.md).

## 🖼️ `GET /covers/<file>` {#covers}

Sends a file from the cover cache: a cover (`<slug>.jpg`), the fallback, or a size (`<slug>_512x512.jpg`), which `CoverCache.find()` makes on the first request. Search results, the editor and the player use these addresses.

- Only names ending in `.jpg`, `.jpeg` or `.png` are served; anything else, a name that would lead out of the cache, a size that isn't one of the player's, or a cover that isn't there gets `404`.
- The answer carries `Access-Control-Allow-Origin: *` (with `GET, OPTIONS` and a max age of an hour), `Cross-Origin-Resource-Policy: cross-origin` and `Cache-Control: public, max-age=86400`, so a Chromecast, a car system or the lock screen can load it from its own origin and keep it for a day.

## 📐 `GET /api/covers/<folder>?size=<size>` {#by-size}

Sends the cover of an album by its folder (URL-encoded), made if needed. Without `size` it sends the cover itself; with one of the player's sizes (`256x256`) that size, or the fallback when it can't be made. Another size gets `400` with the valid sizes as JSON. Nothing in the app calls this route.

## 🧪 Tests {#tests}

`tests/test_covers.py`: a cover served as cached, sizes made from it and served from the cache afterwards, only the player's sizes made, a size of a missing cover not found, and no name leading out of the cache. `tests/test_routes.py` checks that only images are served.

## 🔌 API {#api}

### ::: src.routes.covers
