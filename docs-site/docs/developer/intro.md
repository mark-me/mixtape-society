---
icon: lucide/code
---

# Development Guide

![Development](../images/development.png){ align=right width="90" }

How to run Mixtape Society from the source, test a change, and find the page on the part you are changing. How to propose a change is on [Contributing](../project/contributing.md); the choices a change must respect are on [Decisions](../project/decisions.md).

## 📂 The repository {#repository}

| Path | What is in it |
| ---- | ------------- |
| `src/app.py` | `create_app()`, which builds the app, and `serve()`, the development server |
| `src/routes/` | The Flask blueprints; see [Flask App Structure](web-application/flask-app.md) |
| `src/musiclib/` | Indexing and searching the music collection; see [Music Collection](music-collection/index.md) |
| `src/mixtape_manager/` | The mixtape files, sharing, backups; see [Mixtape Manager](mixtape-system/manager-backend.md) |
| `src/audio_cache/` | The versions of tracks the server streams; see [Audio Caching System](audio-playback/backend/server-cache-system.md) |
| `src/qr_generator/`, `src/preferences/`, `src/utils/`, `src/common/`, `src/logtools/` | QR codes, the owner's preferences, the composite cover and version, the logger interface, and logging setup; see [Utilities](web-application/utilities/utilities.md) |
| `src/config/` | The settings; see [Configuration](configuration.md) |
| `src/templates/`, `src/static/` | The Jinja2 pages, the styles and the scripts (no build step) |
| `src/service-worker.js` | The service worker of the player; see [PWA](web-application/pwa/index.md) |
| `tests/`, `tests/browser/` | The unit tests, and the browser tests with Playwright |
| `docker/` | The Dockerfile and a Compose file; see [The Docker Image](deployment.md) |
| `docs-site/` | This documentation site, built with Zensical |
| `scripts/browser-tests-like-ci.sh` | The browser tests as CI runs them |

`musiclib`, `mixtape_manager` and `audio_cache` don't import Flask, so they can be tested without the app.

## 🚀 Running it {#running}

You need Python 3.13 or later, [uv](https://docs.astral.sh/uv/) and ffmpeg. From the repository root:

```bash
uv sync                    # the app, with the tools for tests, linting and the docs
uv run python -m app       # the development server on port 5000
```

The first start indexes the music collection. The server doesn't reload when you change a file: stop it and start it again. With `FLASK_DEBUG=1` it runs Flask's debugger and listens on this computer only.

### The `.env` file {#env}

In development the app reads its settings from a `.env` file in the repository root. Git ignores this file, so each developer makes their own. At least `MUSIC_ROOT` is needed, as without it the app looks for the music in `/music`:

```bash
# .env (read only when APP_ENV is not "production")
MUSIC_ROOT=/home/youruser/Music        # Required: the music library to index
PASSWORD=my-dev-password               # Optional, defaults to dev-password
DATA_ROOT=/home/youruser/mixtape-data  # Optional, defaults to collection-data/ in the repository
LOG_LEVEL=DEBUG                        # Optional, defaults to INFO
```

Never commit it: it holds your password. Every setting is described in [Configuration](configuration.md). To run the app in a container instead, see [The Docker Image](deployment.md).

## 🧪 Checking a change {#checking}

| What | Command |
| ---- | ------- |
| Lint | `uv run python -m ruff check src tests` |
| Unit tests | `uv run python -m pytest` |
| Browser tests | `uv run --group browser python -m pytest tests/browser` (once: `uv run --group browser python -m playwright install chromium`) |
| Browser tests as in CI | `scripts/browser-tests-like-ci.sh`: CI is slower and has no sound card, which a local run doesn't show |
| Docs | `uv run python -m zensical build --strict` from `docs-site` |
| The help, as in the image | `uv run python build_help.py --strict` from `docs-site`: the user guide alone, into `help/`, which the app then serves at `/help/` |

CI (`.github/workflows/tests.yml`) runs the lint and the unit tests on every pull request, and the browser tests in Chromium and Firefox unless the pull request changes only the docs. `MIXTAPE_BROWSER=firefox` runs them locally in Firefox. How the docs are written is in the [Docs Style Guide](../project/style-guide.md).

## 🧭 The parts of the app {#parts}

| Section | What it covers |
| ------- | -------------- |
| [Data Model](data-model.md) | What the app stores, and how mixtapes, tracks and covers refer to each other |
| [Music Collection](music-collection/index.md) | Indexing the music folder and searching it |
| [Mixtape Editor](mixtape-system/index.md) | Making, saving and sharing a mixtape |
| [Playback](audio-playback/index.md) | Streaming, qualities and the player |
| [Device Integration](device-integration/index.md) | Chromecast and Android Auto |
| [Media Assets](media-assets/index.md) | Album covers and link preview images |
| [Web Application](web-application/index.md) | The Flask app, the PWA, the other routes, the toasts and the utilities |
