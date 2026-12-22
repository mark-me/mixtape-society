---
icon: lucide/tablet-smartphone
---

# Progressive Web App

![PWA Features](../../../images/mobile.png){ align=right width="90" }

The service worker and the web app manifest that let a shared mixtape be installed and played offline: `src/service-worker.js` and `static/js/pwa/pwa-manager.js`. What the player page does for phones is on [PWA Optimizations](optimizations.md); what the listener sees is on [Listening to a Mixtape](../../../user/recipients/index.md).

## 🧭 Scope {#scope}

Only the player page (`play_mixtape.html`) loads `pwa-manager.js`, which registers the service worker with the scope `/play/`. The `system` blueprint serves the worker at `/service-worker.js` with `Service-Worker-Allowed: /play/` and `Cache-Control: no-cache, no-store, must-revalidate`, so a new version is found at once. The owner's pages lie outside the scope and never go through the worker; requests from `/play/` pages for `/static/` files and the CDN libraries do.

## 📦 What the worker keeps {#caches}

The worker keeps four caches, named with `CACHE_VERSION`; on activation it deletes caches with other names, and empties the `images` cache of everything but covers, which earlier versions kept there. Other `/play/` addresses, such as the admin cache stats, go to the server as they are.

| Cache | What | How |
| --- | --- | --- |
| `static` | The app's files the player page needs (`STATIC_ASSETS`) and the CDN libraries it loads (`CDN_ASSETS`), all fetched on install | `/static/` network first, so a new release is used at once; the CDN cache first |
| `metadata` | Pages under `/play/share/`, and the gift pages `/play/gift-playful/<slug>` and `/play/gift-elegant/<slug>` | Network first; a `410` removes the kept copy, so an unshared mixtape isn't shown offline either. Offline without a copy: an offline page with `503` |
| `audio` | Whole tracks, under the address the player asks for | See [Range Requests](../../audio-playback/backend/range-requests.md#service-worker) and [Download for offline](#download). A response with `no-store` is never kept |
| `images` | `/play/covers/` | Network first, so a changed cover shows; offline, an image that isn't kept becomes a grey "Offline" placeholder |

A failure to fetch a file on install fails the install, so the worker never takes over without what a saved player page needs offline. `tests/test_service_worker.py` checks that `STATIC_ASSETS` covers every file the player page loads and that `CDN_ASSETS` are the exact addresses the pages use.

## 🔄 Updates {#updates}

A new worker activates as soon as it is installed (`skipWaiting`, `clients.claim`) and takes over open pages. The page then keeps running on what it loaded, since reloading by itself would stop the music: on `controllerchange` it shows a toast with a **Reload** button, but not on a first visit. `PWAManager` asks for a new worker when the page opens and every hour.

## 📱 The manifest {#manifest}

`play.mixtape_manifest` makes a manifest for each mixtape at `/play/share/<slug>/manifest.json`, so each can be installed as its own app: the title as name (12 characters as short name), the share page as start address, `/play/` as scope, `standalone` display, the theme colour `#198754`, and as icons only the mixtape's own, at `/play/share/<slug>/icon-192.png` and `icon-512.png` (the 512 one also as `maskable`, as a cover fills its square). With the app's icons listed too, Android may pick one of those. See [the icons](optimizations.md#home-screen). It answers `410` for a mixtape that isn't shared (see [Sharing](../../mixtape-system/sharing.md#routes)).

`PWAManager` leaves the browser's own install prompt (`beforeinstallprompt`) alone, and shows a toast when the app has been installed (`appinstalled`).

## 📶 Online and offline {#network}

On the browser's `online` and `offline` events `PWAManager` shows a toast, shows or hides `#offline-indicator`, sets the `offline-mode` class on the body, and refreshes the download button.

## 📥 Download for Offline {#download}

A listener can download a whole mixtape before going somewhere without a connection. The button is `#download-mixtape-btn` in `play_mixtape.html`, on a line of its own under the play and share buttons, so that showing it or changing its label doesn't move them. Hidden, it keeps its place (`visibility: hidden`, not `display: none`): it shows after the tracks can be played, and the tracklist under it would move down just as a listener taps a track. `PWAManager` in `static/js/pwa/pwa-manager.js` drives it.

**What the button shows** (`data-state` on the button):

| State | Shown when |
| ----- | ---------- |
| `download` | Some tracks aren't kept yet: "Download for offline (84 MB)", the size of what is missing |
| `progress` | While downloading: "Downloading 3 of 12…" |
| `kept` | Every track is in the audio cache: "Available offline" |
| hidden | The mixtape has no tracks, or the listener is offline and not every track is kept |

**How it works:**

1. `refreshOfflineDownload()` runs when the page opens, when the connection comes or goes, when the quality changes (the `audio-quality-changed` event from `playerControls.js`) and when cassette mode is turned on or off.
2. Online, it asks `GET /play/share/<slug>/offline.json?quality=<q>` for each track's address and size, in the quality the player plays (`QualityManager.getPlaybackQuality()`). The size is that of the file the server sends: the version made for the quality, or else the original. Offline, it takes the addresses from the page.
3. It asks the service worker which of them are kept (`AUDIO_KEPT`). The worker looks in the cache itself, not in its list in memory, so a track the browser dropped to make room counts as missing.
4. A click asks for persistent storage (`navigator.storage.persist()`, not awaited: Firefox asks the listener first), then sends `CACHE_AUDIO` for each missing track, three at a time. The worker keeps a track as `keepAudioInBackground()` does while it plays: once, and not when the server says `no-store`, as it does for a cassette stand-in.
5. When all are done the button is refreshed; a toast says how many tracks could not be kept, and whether that is because their cassette sound isn't ready yet.

A track is kept under the address the player asks for (`/play/<path>?quality=<q>`), so a downloaded track plays offline exactly as a track that was played.

**Tests:** `tests/test_offline_download.py` (the list and its sizes) and `tests/browser/test_offline_download.py` (download, go offline, play a track never played; a dropped track is offered again).

## 🧪 Tests {#tests}

- `tests/test_service_worker.py`: the files kept on install, the CDN addresses, the worker's answers to audio requests, and that it takes a track in every format the library reads.
- `tests/test_routes.py`: the worker is served with its `/play/` scope.
- `tests/test_offline_download.py` and `tests/browser/test_offline_download.py`: download for offline.
- `tests/browser/test_offline.py`: a track that was played plays again offline, a gift page opened before shows offline, and a changed cover shows to a listener who was here before.
- `tests/browser/test_sharing.py`: a gift page opened before shows that the mixtape is no longer shared once the owner withdraws the link.
