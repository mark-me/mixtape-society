---
icon: lucide/image
---

# Cover Art System - Overview

![Cover Art](../../../images/cover-art.png){ align=right width="90" }

How the app finds an album's cover, makes it smaller, and keeps it in the sizes the player asks for: `CoverCache` in `src/musiclib/covers.py`, which the collection holds as `collection.covers`. How the covers are served is on [Cover Art Routes](routes.md).

## 🗂️ The cache {#cache}

The covers are kept in `DATA_ROOT/cache/covers` (next to the database). An album's cover is `<slug>.jpg`, where `slug()` makes the slug from the album's folder: letters, digits, `-`, `_` and spaces, with `/` becoming `_`, and a name longer than 200 characters cut short and ended with a hash so it stays unique. `_fallback.jpg`, copied from `static/images/default_cover.jpg`, stands in for an album without a cover.

Every file is written under a temporary name and moved into place when complete, so a request never reads half a cover.

## 🔍 Finding a cover {#finding}

`get_cover(release_dir)` returns `covers/<slug>.jpg`, and makes it the first time it is asked for. It looks in the album's folder for `cover.jpg`, `folder.jpg`, `album.jpg`, `front.jpg`, `cover.png` and `folder.png`, in that order, and otherwise for a picture embedded in one of its tracks. Without either it returns `covers/_fallback.jpg`, as it does for a folder that would lead out of the music folder.

A cover is kept as a JPEG in RGB (a transparent image on white), at most 800 pixels a side, at quality 85, lowered in steps of 10 down to 50 until the file is at most 500 KB.

The search results and the editor ask for covers this way, so a cover is made the first time an album shows up.

## 📐 Sizes {#sizes}

For the lock screen and car systems the player asks for square sizes: 96, 128, 192, 256, 384 and 512 pixels (`VALID_SIZES`), as `<slug>_512x512.jpg` and so on. Which sizes it asks for on which device is on [Player Utilities](../../audio-playback/frontend/player-utilities.md#track-details).

A size is made from the cached cover the first time it is asked for: scaled down to fit (never up), at quality 85 from 256 pixels and 80 below. `find()` makes it when the player asks for the file by name; `get_cover_sizes()` makes them for a folder. A size that can't be made falls back to the cover itself, and an album without a cover gets the fallback in every size.

## 🧪 Tests {#tests}

`tests/test_cover_cache.py`: covers from the folder and from a track, the 800-pixel limit, transparent PNGs, the fallback, the sizes, long folder names, and no cover taken from outside the music folder.
