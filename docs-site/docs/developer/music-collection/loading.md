---
icon: lucide/database
---

# Creating/maintaining the music collection database

![Musiclib](../../images/musiclib_loading.png){ align=right width="90" }

How the database of the music collection is built and kept up to date: `CollectionExtractor` in `src/musiclib/_extractor.py`, the file watcher in `src/musiclib/_watcher.py`, and the progress file in `src/musiclib/indexing_status.py`. How the database is searched is on [Searching the music collection](reading.md).

## 🗄️ The database {#database}

The database is `collection.db` in `DATA_ROOT`, in SQLite's WAL mode. Its tables `tracks`, `tracks_fts` and `meta` are described on [Data Model](../data-model.md#library). The triggers `tracks_ai`, `tracks_ad` and `tracks_au` carry each change to `tracks` over to `tracks_fts`. A file indexed again updates its row (`ON CONFLICT DO UPDATE`): `INSERT OR REPLACE` would delete the old row without firing `tracks_ad`, and leave its entry in the search index.

The files read are those with the extensions in `SUPPORTED_EXTS`: `.mp3`, `.flac`, `.ogg`, `.oga`, `.m4a`, `.mp4`, `.wav` and `.wma`. Their tags are read with TinyTag. A file that can't be opened, such as one the app may not read, is left out with a warning in the log, and its row is deleted if it was indexed before; a file that opens but whose tags can't be read is kept. A track without an artist gets its album artist, a track without a title its file name, and what is still missing becomes `Unknown`. A database that SQLite finds malformed when it opens is deleted and made again. So is one of another layout: `SCHEMA_VERSION` in `_extractor.py` is kept in the database's `PRAGMA user_version`, and a database with another number is deleted when the app opens it, so the startup job indexes the music folder from scratch. A database from before the number was kept has 0, which counts as version 1. Version 1 is the exception: its tables are those of version 2, but its search index may hold entries of rows that are gone, so the app keeps the tracks and makes only `tracks_fts` again. Raise `SCHEMA_VERSION` with any change to the tables, indexes or triggers: an update then needs no **Reset Database** (see [What Stays Stable](../stability.md#not-stable)).

## ✍️ One writer {#writer}

Only one thread writes: `_db_writer_loop`, on its own connection. Everything else puts an `IndexEvent` on its queue: `INDEX_FILE`, `DELETE_FILE`, `CLEAR_DB`, or `REBUILD_DONE`/`RESYNC_DONE` at the end of a job. It commits every 50 file events (`BATCH_SIZE`) and whenever the queue is empty, so a single change from the watcher is written at once. Readers use `get_conn(readonly=True)`.

## 🔄 Rebuild and resync {#jobs}

At startup, `MusicCollection` (`src/musiclib/reader.py`) starts a job in the background: a **rebuild** when `initial_indexing_done` isn't set, else a **resync**. The owner can start a resync from the app, or reset the database, which deletes it and starts a rebuild (see [System Routes](../web-application/routes/system.md)). One job runs at a time; a job asked for while another runs waits for it.

- **Rebuild** empties the database, then indexes every file under the music folder. File watching is paused while it runs.
- **Resync** compares the files on disk with the database. It indexes new files and files whose `mtime` is newer than the stored one, and deletes the rows of files that are gone. When a folder can't be read, or the music folder is missing or seems empty, it deletes nothing.

While a job runs, `indexing_status.json` in `DATA_ROOT` holds `status` (`rebuilding` or `resyncing`), `started_at`, `updated_at`, `total`, `current` and `progress`; `total` is `-1` while the files are still being counted. The file is written atomically and removed when the job ends or fails. `_indexing_job` starts it afresh, with a new `started_at`, by replacing the old file in one go, so there is no moment without one. The startup job runs in a thread of its own (`_start_background_startup_job`), which writes the file before the thread starts, so the app says a job runs from the moment it starts; when the job fails before it begins, the thread removes it. The app reads it to show the indexing page (see [Flask app](../web-application/flask-app.md)).

## 👀 Watching the music folder {#watching}

`start_monitoring()` watches the music folder with watchdog for files created, changed, deleted and moved; folders themselves are ignored, and a renamed folder comes in as a move of each file in it. `EnhancedWatcher` waits until a file has had no changes for two seconds (`DEBOUNCE_DELAY`), then queues the last action for it: a move is a delete of the old path and an index of the new one.

When the kernel's inotify queue overflows, events are lost. watchdog drops that signal, so `_watcher.py` hooks into where it reads the raw events. A resync follows once there has been no overflow for 30 seconds, or later if a job is running.

## 🧪 Tests {#tests}

`tests/test_collection_sync.py`: resync finding new, changed and removed files, the search index following a changed file and made again for a version 1 database, keeping the tracks when the music folder can't be read, leaving out a file that can't be read, a database of another layout made again, one job at a time, the status file right after a start and after a failed or stopped job, watching files and folders being added, changed, renamed and removed, and the resync after an inotify overflow.

## 🔌 API {#api}

### ::: src.musiclib._extractor.EventType

### ::: src.musiclib._extractor.IndexEvent

### ::: src.musiclib._extractor.CollectionExtractor

### ::: src.musiclib.indexing_status

### ::: src.musiclib._watcher.EnhancedWatcher
