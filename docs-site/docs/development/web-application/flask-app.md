---
icon: lucide/layers
---

# App

![modules](../../images/app.png){ align=right width="90" }

`src/app.py` builds the Flask application: `create_app()` reads the configuration, sets up the security checks and the shared services, and registers the blueprints that hold the routes. The image runs it with Gunicorn (see [The Docker Image](../deployment.md)); `serve()` starts Flask's own server on port 5000 for development.

## ⚙️ Configuration {#configuration}

`get_configuration()` picks the configuration class from `APP_ENV`: `development` (also when it is unset or unknown), `test` or `production`, from `src/config/config.py`. It creates the data folders (`ensure_dirs()`) and returns the class. `create_app()` stops with an error when `PASSWORD` is empty. The settings and their environment variables are on [Configuration](../configuration.md).

## 🏗️ What create_app sets up {#create-app}

In this order:

1. **The session key**, derived from `DATA_ROOT` and `PASSWORD` (`derive_session_key()` in `src/auth.py`), and the configuration.
2. **Security**: the request checks and headers below, `ProxyFix` when `TRUSTED_PROXIES` is above 0, so the app sees a visitor's own address behind a reverse proxy, and CORS for all origins without credentials, which allows the `Range` header and exposes the range headers.
3. **Rate limiting** with Flask-Limiter, its counts kept in memory: the image runs one Gunicorn worker, so every request sees the same counts. There is no default limit; the login allows 5 attempts a minute and the CSP report route 30.
4. **Logging** to `DATA_ROOT/logs/app.log`, at `LOG_LEVEL` (`INFO` by default). Under Gunicorn the root logger takes Gunicorn's handlers.
5. **The shared services**: `MusicCollectionUI` for the music collection and its database, `AudioCache` (also on `app.audio_cache`), and `MixtapeManager` for the saved mixtapes. Each is made once and handed to the blueprints that need it; a database reset reloads the collection rather than replacing it, so those references stay valid.
6. **A background thread** that makes the cached versions saved mixtapes still lack (see [Quality & Caching](../audio-playback/backend/quality-caching.md#making)).
7. **The error handler, the indexing check, the landing route and the template helpers** below, then the blueprints.

## 🔒 Request checks {#request-checks}

`register_security()` in `src/security.py` adds to every request:

- **Changes only from the app's own pages**: a request that isn't `GET`, `HEAD` or `OPTIONS` must have `Sec-Fetch-Site` `same-origin` (or `none`), or, without that header, an `Origin` that is this host; otherwise `403`. CSP reports are exempt.
- **An upload limit**: a body larger than `MAX_CONTENT_LENGTH` (64 MB) gets `413` before any of it is read; a body without a length is cut off at the limit. A route allows more with `@allow_upload(max_bytes)` below its route decorator, as restoring a backup does (1 GB). The `413` is JSON for the app's own scripts and plain text otherwise.
- **Security headers** on every answer (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`), and a `Content-Security-Policy-Report-Only` with its report endpoint on every page but the help.

`create_app()` adds the **indexing check**: while the collection is being rebuilt or resynced, a logged-in owner gets `indexing.html` for any page. Paths under `/static`, `/play`, `/help`, `/indexing-status`, `/check-database-health` and `/csp-report` pass, so listeners, the progress page and the help keep working.

## ⚠️ A damaged database {#database-corruption}

A `DatabaseCorruptionError` from the collection gives `500`: for the app's scripts (an `X-Requested-With: XMLHttpRequest`, an `Accept` of JSON or a JSON body) as JSON with `"error": "database_corrupted"` and `"requires_reset": true`, otherwise as the page `database_error.html`.

## 🌐 The landing route {#landing}

`/` is the only route on the app itself. It shows `indexing.html` while the collection is being indexed, sends a logged-in owner to `/mixtapes`, and shows the login page `landing.html` otherwise.

## 🧩 Templates {#templates}

Every template gets `app_version`, `now` (UTC), `is_authenticated` and `is_indexing`, and can use the filter `to_datetime`, which reads a timestamp in `%Y-%m-%d %H:%M:%S` or ISO 8601.

`base.html` is the layout every page extends. Its blocks are `title`, `extra_meta`, `extra_css`, `content` and `extra_js`. It holds the navigation bar, the footer, the app's dialog for alerts and confirmations (`#appModal`), and the dialogs for the collection's figures, a resync, a damaged database and a database reset. Toasts are on [Toast System](ui-components/toast-system.md).

## 📜 Blueprints {#blueprints}

| Blueprint | Prefix | Page |
| --- | --- | --- |
| Authentication | `/auth` | [Authentication](routes/authentication.md) |
| Browser | `/mixtapes` | [Browse Mixtapes](routes/browse.md) |
| Play | `/play` | [Audio Streaming](../audio-playback/backend/audio-streaming.md), [Sharing](../mixtape-system/sharing.md#routes) |
| Editor | `/editor` | [Editor Backend API](../mixtape-system/editor-api.md) |
| OG cover | `/og` | The mixtape cover with the logo, for link previews (`/og/cover/<file>`) |
| QR | none | [QR Codes](routes/qr-codes.md) |
| System | none | [System](routes/system.md) |
| Covers | none | [Cover Art Routes](../media-assets/cover-art/routes.md) |
| Help | `/help` | The built documentation site, from `HELP_DIR` |

## ⚠️ Known gaps {#gaps}

`TestConfig` sets its own `DATA_ROOT`, but `DB_PATH`, `MIXTAPE_DIR`, `COVER_DIR` and `AUDIO_CACHE_DIR` are worked out once in `BaseConfig`, from `BaseConfig`'s `DATA_ROOT`: with `APP_ENV=test` those still point at the normal data folder.

## 🔌 API {#api}

### ::: src.app
