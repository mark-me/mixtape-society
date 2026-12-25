---
icon: lucide/braces
---

![Flask](../../images/editor.png){ align=right width="90" }

# Editor Backend API

The routes behind the editor: its page, the library search, saving, the composite cover, the progress of caching, and the gift preferences. They are in `src/routes/editor.py`, a blueprint registered under `/editor`. The scripts that call them are on [Editor Frontend](editor-frontend.md).

Every route needs a login (`require_auth` in `src/auth.py`). Without one, the request is redirected to the landing page, `/`, also for the JSON routes.

## 🗺️ The routes

| Route | What it does |
| ----- | ------------ |
| `GET /editor/` | The editor for a new mixtape |
| `GET /editor/<slug>` | The editor with that mixtape loaded |
| `GET /editor/search_library?q=` | Searches the library |
| `GET /editor/recently_added` | The 50 tracks added most recently, shown before a search |
| `GET /editor/artist_details?artist=` | An artist's albums with their tracks, when a search result is opened |
| `GET /editor/album_details?release_dir=` | An album's tracks |
| `GET /editor/background_info?kind=&artist=&album=&track=` | Articles on Wikipedia for the liner notes |
| `POST /editor/save` | Saves a new mixtape or changes one |
| `GET /editor/progress/<slug>` | Server-Sent Events with the progress of caching a saved mixtape |
| `POST /editor/generate_composite` | A cover made of the tracks' covers |
| `GET /editor/gift_preferences`, `POST /editor/gift_preferences` | The gift preferences: the creator's name and the default unwrap style |

The names next to `/editor/<slug>` have an underscore, which a slug never has. Otherwise a mixtape titled "Search" would share its address with a route, and couldn't be opened.

The QR codes of the share dialog are on [QR Codes](../web-application/routes/qr-codes.md).

## 📝 The editor page {#page}

Both page routes render `templates/editor.html`. The mixtape goes in as a JSON block (`#preloaded-mixtape`), which `static/js/editor/preloadedMixtape.js` reads into `window.PRELOADED_MIXTAPE`; for a new mixtape its fields are empty. `GET /editor/<slug>` also puts the slug in the hidden `#editing-slug` input, which tells the editor to change that mixtape rather than make a new one.

For a slug with no mixtape, `GET /editor/<slug>` answers 404.

## 🔍 Search {#search}

`GET /editor/search_library?q=` answers `[]` for fewer than two characters. Otherwise it returns `MusicCollectionUI.search_highlighting(q, limit=50)` as JSON: what the search finds, how it scores and marks matches, and the shape of the results are on [Searching the music collection](../music-collection/reading.md). A failure answers 500 with `{"error": "Search failed", "query": ...}`.

`GET /editor/recently_added` returns `recently_added_results(limit=50)`: the tracks by the date of their file (`mtime`), newest first, each in the shape of a track result with nothing marked. A failure answers 500.

`artist_details` and `album_details` return `get_artist_details` and `get_album_details` of the collection, and 400 without their parameter.

## 📚 Background from Wikipedia {#background}

`GET /editor/background_info` answers 404 unless `WIKIPEDIA_LANGUAGE` is set. `kind` is `artist`, `album` or `track`, anything else gives 400; the names are cut at 200 characters. `look_up()` in `src/wikipedia.py` does the work and the route returns `{"articles": [...]}`, at most five, each with `title`, `description`, `text` and `url`.

- It asks the search of Wikipedia's API, with a time limit of 5 seconds: first for articles with the name in their title that also mention the artist, or for an artist the album, then for a looser match. The articles whose title is the name come first.
- What tags add to a name, such as `(Remastered 2009)` or `feat.`, is left out of the search.
- `text` is the first paragraph, at most 1000 characters. Pages that only list the meanings of a word are left out.
- When Wikipedia can't be reached, is too busy or gives an answer that can't be read, the route answers 502 and logs a warning.
- The `User-Agent` names Mixtape Society and its repository, as Wikipedia asks of programs, and says nothing about the owner.

## 💾 Save {#save}

`POST /editor/save` takes JSON:

| Field | |
| ----- | - |
| `tracks` | Required, not empty; the editor sends each with `artist`, `album`, `track`, `duration`, `path` and `filename`, and `note` when it has one: text, at most 280 characters (`MAX_NOTE_LENGTH`) once white space is brought down to single spaces |
| `title` | At most 200 characters; empty becomes "Unnamed Mixtape" |
| `liner_notes` | Markdown |
| `side_b` | The place in `tracks` of the first track of side B, counted from 0, or `null` for no sides. A value that leaves a side empty counts as `null`; without the field the sides stay as they were |
| `tape_length` | `60` or `90`, the minutes on the tape, or `null` for no limit. Any other value counts as `null`; without the field the length stays as it was |
| `cover` | A new cover as a `data:image/...` URL, or `null` to keep the current one |
| `slug` | The mixtape to change; absent for a new one |
| `client_id` | The editor's id for a new mixtape (a string of at most 100 characters); passed on, so a save sent again after its answer got lost updates the mixtape the first one made |

The route leaves an empty `note` out, sets each track's `cover` from the library, then calls `MixtapeManager.update` for a slug, keeping `created_at` and, without a new cover, the old one, or `MixtapeManager.save` for a new mixtape. How the manager makes the slug from the title, stores the cover and writes the file is on [Mixtape Manager](manager-backend.md).

It answers `{"success": true, "title", "slug", "client_id", "url": "/editor/<slug>"}`, with the `client_id` passed on, or `null`. Errors: 400 `{"error": "Empty mixtape"}` or for a title or note that is too long, or a note that isn't text, 404 for a slug with no mixtape, 500 `{"error": "Could not save the mixtape"}`.

When `AUDIO_CACHE_PRECACHE_ON_UPLOAD` is on, the route then starts caching the tracks in a thread, in the qualities of `AUDIO_CACHE_PRECACHE_QUALITIES` (see [Configuration](../configuration.md)).

## 📶 Caching progress {#progress}

`GET /editor/progress/<slug>` is a Server-Sent Events stream (`text/event-stream`, with `X-Accel-Buffering: no` so nginx doesn't hold it back). Each event is a line `data: <json>` with the fields of `ProgressEvent` in `src/audio_cache/progress_tracker.py`:

| Field | |
| ----- | - |
| `task_id` | The slug |
| `step` | Such as `initializing`, `analyzing`, `completed` or `error` |
| `status` | `pending`, `in_progress`, `completed`, `failed` or `skipped` |
| `message` | Text for the progress window |
| `current`, `total` | Tracks done, and to do |
| `timestamp` | ISO time |

The stream listens for at most 300 seconds. When it breaks, it sends a `failed` event, so the progress window (`static/js/editor/progressModal.js`) can close; the caching itself goes on.

## 🖼️ Composite cover {#composite}

`POST /editor/generate_composite` takes `{"covers": [...]}`, the cover paths of the mixtape's tracks, and answers `{"data_url": "data:image/jpeg;base64,..."}`: a grid made by `CoverCompositor` in `src/utils/cover_compositor.py`. The editor shows it as the new cover, which saving then stores. It answers 400 for a missing or empty list, or when none of the covers could be loaded, and 500 when making the grid fails.

## 🎁 Gift preferences {#preferences}

`GET /editor/gift_preferences` returns the preferences, and `POST` takes any of `creator_name` and `default_unwrap_style` and returns `{"success": true, "preferences": {...}}`. They are kept by `PreferencesManager` in `src/preferences/preferences.py`; the share dialog uses them for gift links.

## 🧪 Tests

- `tests/test_templates.py`: the editor page and its data block, also for a slug with no mixtape.
- `tests/test_routes.py`: a broken progress stream ends with a `failed` event.
- `tests/test_uploads.py`: the size limits of a save and of a cover.
- `tests/test_save_retry.py`: a new mixtape's save sent again updates the mixtape the first one made.
- `tests/test_search.py`: what the search returns.
- `tests/browser/test_editor_search.py`: the search in the editor.

## 🔌 API

### ::: src.routes.editor
