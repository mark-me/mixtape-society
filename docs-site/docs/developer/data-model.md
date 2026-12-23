---
icon: lucide/waypoints
---

# Data Model

What the server stores, where, and how the pieces refer to each other. Read it before you change what a mixtape or the library holds. Everything is in the data folder (`DATA_ROOT`): the library is a SQLite database, and the rest are files.

## 🧭 Two kinds of data {#kinds}

| Data | Where | Made from | Described on |
| ---- | ----- | --------- | ------------ |
| Mixtapes | `mixtapes/<slug>.json` | The owner's work | [Mixtape Manager](mixtape-system/manager-backend.md#files) |
| Mixtape covers | `mixtapes/covers/<slug>.jpg` | The owner's work | [Mixtape Manager](mixtape-system/manager-backend.md#files) |
| Gift preferences | `preferences.json` | The owner's work | [Editor Backend API](mixtape-system/editor-api.md#preferences) |
| Session key | `session_key` | Random, at the first start | [Configuration](configuration.md#settings) |
| Library | `collection.db` | The music folder | [Below](#library) |
| Smaller mixtape covers | `cache/mixtape-covers/` | The mixtape covers | [Mixtape Manager](mixtape-system/manager-backend.md#small-covers) |
| Album covers | `cache/covers/` | The music folder | [Cover Art System](media-assets/cover-art/index.md) |
| Converted tracks | `cache/audio/` | The music folder | [Audio Caching System](audio-playback/backend/server-cache-system.md) |
| Indexing progress | `indexing_status.json`, only while a job runs | The running job | [Loading & Indexing](music-collection/loading.md#jobs) |

The owner's work can't be made again, so a new version must still read the files of older ones. What is made from the music folder or from the mixtape covers can be deleted and made again, so its layout may change in any version. [What Stays Stable](stability.md) has the promise in full.

## 🔗 How it fits together {#relations}

```mermaid
erDiagram
    MIXTAPE ||--|{ MIXTAPE_TRACK : "lists in order"
    MIXTAPE ||--o| MIXTAPE_COVER : "has"
    MIXTAPE_TRACK }o--o| TRACKS : "path"
    TRACKS ||--|| TRACKS_FTS : "rowid"
    TRACKS }|--o| ALBUM_COVER : "folder"
    TRACKS ||--o{ CONVERTED_TRACK : "hash of the full path"
```

`MIXTAPE_TRACK` is an entry in the `tracks` list of the mixtape's file, not a file or table of its own. The fields of a mixtape are on [Mixtape Manager](mixtape-system/manager-backend.md#files), and the columns of the tables under [The library](#library).

### A track is its path {#path}

A track has no id. The mixtapes, the library and the playlist all name it by its path relative to the music folder, such as `Artist/Album/01 Song.flac`.

- Nothing enforces the link between a mixtape and the library: one is a file, the other a database. A mixtape can name a track the library doesn't have, for instance after the file was moved or renamed.
- A mixtape therefore keeps a copy of each track's tags. When it is opened, the library's tags replace the copy if the track is there (see [Reading](mixtape-system/manager-backend.md#reading)).
- The database can be deleted and made again without touching a mixtape, as the paths stay the same.

### A mixtape is its slug {#slug}

The slug is the name of the file, and the same slug names the cover and the share link. A mixtape made now doesn't hold it as a field: the app adds `slug` when it reads the file. Renaming the file by hand therefore breaks the links given away.

### Artists and albums aren't stored {#albums}

There is no table for artists or albums. An artist is a value in the column `artist`. In the search, an album is a folder: `path` without `filename`, which the code calls `release_dir`. Two albums with the same title in different folders therefore stay apart, and an album cover belongs to a folder.

### The same thing under two names {#names}

| In a mixtape | In the library | Difference |
| ------------ | -------------- | ---------- |
| `track` | `title` | The title of the track. A mixtape's own `title` is that of the mixtape |
| `duration` | `duration` | Text such as `3:45` in a mixtape, seconds in the library |
| `cover` | none | `covers/<name>.jpg`, worked out from the folder |

A mixtape's own `cover` is a file in `mixtapes/covers/`, and a track's `cover` is one in `cache/covers/`, though both read `covers/<name>.jpg`.

## 🗄️ The library {#library}

The database `collection.db` has three tables. The schema is at the top of `src/musiclib/_extractor.py`; how the tables are filled and kept up to date is on [Loading & Indexing](music-collection/loading.md).

### `tracks` {#tracks}

One row per audio file.

| Column | Type | What it holds |
| ------ | ---- | ------------- |
| `path` | TEXT, primary key | Relative to the music folder |
| `filename` | TEXT | The last part of `path` |
| `artist` | TEXT | The artist, else the album artist, else `Unknown` |
| `album` | TEXT | The album, else `Unknown` |
| `title` | TEXT | The title, else the file name without its extension |
| `albumartist` | TEXT | The album artist, or empty (`NULL`) |
| `track_number`, `disc_number` | INTEGER | The number before the slash in a tag such as `3/12`, or `NULL` |
| `genre` | TEXT | As in the tag, or `NULL` |
| `year` | INTEGER | The first four characters of the tag, or `NULL` |
| `duration` | REAL | Seconds, or `NULL` |
| `mtime` | REAL | When the file last changed, in seconds since 1970; a resync compares it with the file |

The indexes in `INDEX_DEFINITIONS` cover artist, album and title without regard to case, the order of tracks on an album, and the folder (`idx_release_dir`).

### `tracks_fts` {#fts}

The full-text index the search uses, an FTS5 table (tokenizer `unicode61`, which ignores case and accents). It keeps only the index and reads the text itself from `tracks`, by `rowid` (`content='tracks'`). The two must therefore stay in step, which three triggers on `tracks` are for.

### `meta` {#meta}

Pairs of `key` and `value`. The only key is `initial_indexing_done`: `1` once a first rebuild has finished, else `0`.

## 🏷️ Versions of the layout {#versions}

| Data | Version kept in | When the layout changes |
| ---- | --------------- | ----------------------- |
| Library | `PRAGMA user_version`, from `SCHEMA_VERSION` | Raise the number: the app deletes a database with another one and indexes again, except for [version 1](music-collection/loading.md#database) |
| Mixtape | `schema_version` in the file | Nothing reads the number. Older files are recognized by their fields, such as `saved_at`, and converted when they are read |
| Backup | `version` in `backup.json`, from `BACKUP_VERSION` | A backup of any release from v0.11.0 on must still restore |

`tests/test_upgrade.py` opens the data of older releases with the code as it is now. Run it after any change to what a mixtape or the library holds.
