---
icon: lucide/settings
---

# Configuration

![Configuration](../images/configuration.png){ align=right width="90" }

How the app gets its settings: `src/config/config.py`, and the few variables `src/app.py` reads itself. What a self-hoster sets, and what is in the data folder, is on [Installation](../user/creators/installation.md#settings); this page is for running and changing the app.

## 📥 Where settings come from {#loading}

- When `APP_ENV` isn't `production`, `config.py` first reads a `.env` file in the repository root (see [the `.env` file](intro.md#env)). In production only real environment variables count.
- `get_configuration()` in `app.py` picks the class by `APP_ENV`: `DevelopmentConfig` (also for no or an unknown value), `TestConfig` or `ProductionConfig`. It calls `ensure_dirs()`, which makes `DATA_ROOT`, `MIXTAPE_DIR`, `COVER_DIR` and `AUDIO_CACHE_DIR`.
- `create_app()` refuses to start without a password.

The classes are read when `config.py` is imported, so a variable changed afterwards has no effect until the app starts again.

## 🌱 The settings {#settings}

| Setting | Default | What it does |
| ------- | ------- | ------------ |
| `APP_ENV` | `development` | Picks the class, and whether `.env` is read |
| `MUSIC_ROOT` | `/music` | The music folder |
| `DATA_ROOT` | `collection-data/` in the repository | Everything the app writes |
| `PASSWORD` | `dev-password` in development; none in production | The owner's password; in `TestConfig` always `test-password` |
| `HELP_DIR` | `help/` in the repository | The built user guide, served as the help at `/help/`; the Docker image sets `/app/help`. Without it, the help comes from GitHub Pages |
| `SESSION_COOKIE_SECURE` | off | `1` sends the session cookie over HTTPS only |
| `TRUSTED_PROXIES` | `0` | The number of reverse proxies whose `X-Forwarded-*` headers are trusted (see [Flask App Structure](web-application/flask-app.md)) |
| `AUDIO_CACHE_MAX_GB` | none | The largest size of the audio cache in gigabytes, kept in bytes as `AUDIO_CACHE_MAX_BYTES`; `0` or empty is no limit, and anything that is no size stops the app at its start (see [Audio Caching System](audio-playback/backend/server-cache-system.md#limit)) |
| `WIKIPEDIA_LANGUAGE` | none | The language code of the Wikipedia the editor looks things up in; empty is off, and anything that is no language code stops the app at its start (see [Editor Backend API](mixtape-system/editor-api.md#background)) |
| `LOG_LEVEL` | `INFO` | Read by `app.py`; the log is `DATA_ROOT/logs/app.log` |
| `FLASK_DEBUG` | off | `1` runs the development server with Flask's debugger, on this computer only |
| `APP_VERSION` | `git describe`, else `dev` | The version shown in the app; the Docker image bakes it in (`src/utils/version_info.py`) |

Set in the code, not by a variable:

| Setting | Value | What it does |
| ------- | ----- | ------------ |
| `DB_PATH`, `MIXTAPE_DIR`, `COVER_DIR`, `AUDIO_CACHE_DIR` | `DATA_ROOT/collection.db`, `DATA_ROOT/mixtapes`, `DATA_ROOT/mixtapes/covers`, `DATA_ROOT/cache/audio` | Worked out from `DATA_ROOT`; change that instead. A class that sets its own `DATA_ROOT`, as `TestConfig` does, gets them worked out again from it (`BaseConfig.__init_subclass__`) |
| `MAX_CONTENT_LENGTH` | 64 MB | The largest request the app reads; a backup may be larger |
| `SESSION_COOKIE_SAMESITE` | `Lax` | |
| `AUDIO_CACHE_PRECACHE_ON_UPLOAD` | `True` | Make versions of a mixtape's tracks when it is saved (see [Audio Caching System](audio-playback/backend/server-cache-system.md#when)) |
| `AUDIO_CACHE_PRECACHE_QUALITIES` | `["medium", "cassette", "high", "low"]` | The qualities made, per track in this order |

The session cookie is signed with a key made from `DATA_ROOT/session_key`, a random key made at the first start, and the password (`derive_session_key` in `src/auth.py`). Changing the password or deleting the file logs everyone out.

## 🧪 Tests {#tests}

`tests/test_config.py` checks that each configuration works out its paths from its own `DATA_ROOT`, so `TestConfig` writes only in its own data folder. The tests themselves don't use `TestConfig`: `tests/conftest.py` sets `APP_ENV=development` with folders of its own.

## 🔌 API {#api}

### ::: src.config.config
