---
icon: lucide/server
---

# Mixtape Manager

![Mixtape editor](../../images/mixtape.png){ align=right width="90" }

How mixtapes are kept on disk: `MixtapeManager` in `src/mixtape_manager/mixtape_manager.py`. The editor routes that call it are on [Editor Backend API](editor-api.md), sharing on [Sharing](sharing.md), and backups and the M3U playlist (`portability.py`) on [Browse Mixtapes](../web-application/routes/browse.md).

## 📂 The files {#files}

Each mixtape is a JSON file `<slug>.json` in `MIXTAPE_DIR` (`DATA_ROOT/mixtapes`), and its own cover, if it has one, is `covers/<slug>.jpg` next to it. The cover is served at `/play/covers/<file>`.

| Field | What it holds |
| ----- | ------------- |
| `title`, `liner_notes` | As the owner wrote them; the editor saves a mixtape without a title as `Unnamed Mixtape` (see [Editor Backend API](editor-api.md)) |
| `tracks` | Each with `path`, relative to the music folder, and `artist`, `album`, `track`, `filename`, `duration` and the album's `cover`. A track may have a `note`, the owner's text on it; without one the field is absent |
| `side_b` | For a mixtape with two sides: the place in `tracks` of the first track of side B, counted from 0. Absent without sides |
| `tape_length` | The minutes on the tape the owner chose, `60` or `90` (`TAPE_LENGTHS`). Absent for no limit |
| `cover` | `covers/<slug>.jpg`, or absent |
| `created_at`, `updated_at` | Local time, ISO 8601, without a zone ([D11](../../project/decisions.md#d11)) |
| `client_id` | The id the editor sends to find an earlier save of the same mixtape (see below) |
| `schema_version` | `2` on a mixtape made now |
| `sharing` | Whether it is shared; see [Sharing](sharing.md) |

The slug is made from the title when the mixtape is first saved: lower case, spaces and underscores as `-`, and every character but `a`–`z`, `0`–`9` and `-` left out, so a title in another script gives `untitled`. A slug already taken gets `-1`, `-2` and so on. The slug stays the same when the title changes later.

A slug can come from a request, such as the slug the editor sends with a save. Every file is therefore found through `_file_in()`, which resolves it with `realpath` and only takes a file right in the mixtapes folder or its covers folder. A slug that would lead elsewhere reads as no such mixtape, and so does one no file can have: with a null byte, or a name over 255 bytes (`MAX_FILE_NAME_BYTES`). Every route that takes a slug then answers 404, rather than failing on the file system.

## 💾 Saving {#saving}

- `save(data)` makes a new mixtape, with both times set to now. If `data` has a `client_id` that an existing mixtape has, it updates that one instead.
- `update(slug, data)` changes only `title`, `tracks`, `liner_notes`, `cover`, `side_b`, `tape_length`, `client_id` and `schema_version`, and sets `updated_at`. It raises `FileNotFoundError` for an unknown slug.
- `copy(slug, title)` makes a new mixtape from the file of another, with a slug from the new title, a cover file of its own and both times set to now. It leaves out the `client_id`, or a save of the one could end up in the other, and sets `sharing` to withdrawn.
- A `cover` that is a `data:image/...;base64,` URL is decoded and saved as `covers/<slug>.jpg`: flattened onto white if it is transparent, at most 1200 pixels wide, JPEG quality 95. An image over 50 million pixels, or one that can't be read, is refused and logged; the mixtape is saved without it.
- `delete(slug)` removes the JSON file, the cover and its smaller versions.

## 🖼️ Smaller covers {#small-covers}

`small_cover(name, size)` gives a cover at one of the `SIZES` in `src/mixtape_manager/small_covers.py`, for the tiles on **My Mixtapes**. The sizes follow the tile in `browse_mixtapes.css`: 120 pixels, 240 for a sharp screen, and 600 for a small phone, where the tile is as wide as the screen. The size is that of the shortest side, so a cover that isn't square still fills the tile that crops it.

A smaller cover is made the first time it is asked for, and kept in `DATA_ROOT/cache/mixtape-covers`, as the app can make it again. It gets the cover's time of change. When the two times differ, the cover was changed and the smaller one is made again. When it can't be made, `small_cover()` gives the cover itself.

## 📖 Reading {#reading}

- `get(slug)` reads a mixtape and fills in each track's `artist`, `album`, `track`, `filename`, `duration` and `cover` from the collection, so a retagged track shows its new tags. When a track isn't in the collection, or the collection can't be read, it uses what the file holds. A track's `note` always comes from the file. It returns `None` for a mixtape that is missing, can't be read, or has no tracks.
- `list_all()` reads every mixtape, without asking the collection, newest change first. A file that can't be read is skipped and logged.
- Both rename an old `saved_at` to `updated_at` and fill in an empty `liner_notes` and `client_id`; `get()` also renames an old track field `title` to `track`, and leaves out a `side_b` that would leave a side without a track (`valid_side_b()`) and a `tape_length` that isn't one of the tapes (`valid_tape_length()`).

## 🧪 Tests {#tests}

- `tests/test_mixtape_manager.py`: slugs from the title and numbered when taken, the slug kept when the title changes, saving with a known `client_id`, the fields an update may change, and reading with the collection's tags, without them, and from an old mixtape.
- `tests/test_copy_mixtape.py`: copying a mixtape.
- `tests/test_tape_sides.py`: keeping, refusing, removing and copying the sides.
- `tests/test_tape_length.py`: the same for the tape length.
- `tests/test_small_covers.py`: the sizes, another cover showing at once, nothing left after deleting, and a cover that can't be made smaller.
- `tests/test_uploads.py`: a cover with too many pixels is refused before it is decoded.
- `tests/test_sharing.py`: `share_state_of`, `set_sharing` and `shared_track_paths`.
- `tests/test_backup.py`: the mixtapes and covers in a backup.
- `tests/test_mixtape_paths.py`: no slug leads out of the folder, through the save route or the manager.

## 🔌 API {#api}

### ::: src.mixtape_manager.mixtape_manager.MixtapeManager
