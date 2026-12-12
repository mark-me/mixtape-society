---
icon: lucide/hammer
---

# Utilities

![Utilities](../../../images/utilities.png){ align=right width="90" }

The small modules the routes share: the version, the composite cover, logging, the owner's preferences and the QR codes. The logger interface the core packages use is on [Common](common.md).

## 🔖 The version {#version}

`get_version()` in `src/utils/version_info.py` gives the version the app shows as the tooltip of its logo and writes into a backup. It takes `APP_VERSION` when set, as in the Docker image. Otherwise it asks `git describe --tags`, which gives the tag, or the tag with the number of commits after it and the commit; without Git it is `dev`.

## 🖼️ The composite cover {#composite}

`CoverCompositor` in `src/utils/cover_compositor.py` makes the cover of a mixtape from its tracks' album covers, for `POST /editor/generate_composite` (see [Editor Backend API](../../mixtape-system/editor-api.md#composite)). Each distinct cover becomes a square tile of 400 pixels, cropped from the middle, with a little more contrast. The tiles fill the smallest square grid that holds them; spare cells repeat the covers that occur most in the mixtape. The grid comes back as a JPEG data URL (quality 95).

## 📝 Logging {#logging}

`setup_logging()` in `src/logtools/log_config.py`, called once by `create_app()`, sends the log to two places. The console (stderr, which `docker logs` shows) gets readable lines from `LOG_LEVEL` up, but never below `INFO`. `DATA_ROOT/logs/app.log` gets JSON lines from `LOG_LEVEL` up, in files of 200 KB, with 10 kept. `get_logger(name)` returns a standard logger, which `create_app()` hands to the parts of the app.

## ⚙️ Preferences and QR codes {#others}

- `PreferencesManager` in `src/preferences/preferences.py` keeps the owner's name and gift style in `DATA_ROOT/preferences.json`; the routes are on [Editor Backend API](../../mixtape-system/editor-api.md#preferences).
- `src/qr_generator/qr_generator.py` makes the QR codes; see [QR Code Generation](../../mixtape-system/qr-generation.md).

## ⚠️ Known gaps {#gaps}

- The editor makes `CoverCompositor` without a logger. A cover file that can't be read then raises an error when it is logged, so the whole composite fails with a 500 instead of leaving that cover out.

## 🔌 API {#api}

### ::: src.utils.version_info

### ::: src.utils.cover_compositor.CoverCompositor

### ::: src.logtools.log_config
