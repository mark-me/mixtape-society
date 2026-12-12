---
icon: lucide/activity
---

# System Routes

![System](../../../images/system.png){ align=right width="90" }

The routes about the app and the collection as a whole, rather than one mixtape: the `system` blueprint in `src/routes/system.py`, registered without a prefix. `create_system_blueprint(collection, data_root, limiter, logger)` gets the shared collection, the data folder and the rate limiter.

## 🌐 Routes {#routes}

| Route | Login | What it does | Called by |
| ----- | ----- | ------------ | --------- |
| `GET /service-worker.js` | no | `src/service-worker.js`, with `Service-Worker-Allowed: /play/` and no caching, so a new version is picked up | `pwa-manager.js`; see [PWA](../pwa/index.md) |
| `GET /manifest.json` | no | `src/manifest.json` | nothing; the player uses `/play/share/<slug>/manifest.json` |
| `GET /robots.txt` | no | `Disallow: /` for every crawler | |
| `GET /indexing-status` | no | `{"done": true}`, or `done: false` with `status`, `current`, `total` and `started_at` while the collection is indexed; not rate-limited, as it is polled | `indexing.html` |
| `GET /collection-stats` | yes | The number of artists, albums and tracks, the total duration and the last track added | the collection statistics dialog (`collectionStats.js`) |
| `POST /resync` | yes | Starts a resync in the background; `409` while indexing runs | the same dialog |
| `POST /reset-database` | yes | Deletes the database and its `-wal`, `-shm` and `-journal` files, then reloads the collection in the background, which starts a rebuild; `409` while indexing runs | `databaseCorruption.js`, from the page shown when the database is corrupt |
| `GET /check-database-health` | yes | `PRAGMA quick_check` and the track count, as `{healthy, track_count, check_result}`; `{healthy: false, requires_reset: true}` when the database is corrupt | `databaseCorruption.js` |

How rebuild and resync work is on [Creating the database](../../music-collection/loading.md#jobs).

## ♻️ Resetting in place {#reset}

`/reset-database` calls `collection.reload()`, which closes the collection and opens it again as the same object. The blueprints got that object once, at startup, so they all see the new database; a new object would leave them holding the closed one.

## 🧪 Tests {#tests}

`tests/test_routes.py`: the service worker's scope, the collection statistics and the database health for the owner. `tests/test_auth.py`: `/collection-stats` without a login. `tests/test_security.py`: `/resync` refused from another site.

## 🔌 API {#api}

### ::: src.routes.system
