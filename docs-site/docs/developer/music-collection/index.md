---
icon: lucide/library
---

# Musiclib - Music Collection handling

![Musiclib](../../images/music-library.png){ align=right width="90" }

How the app turns the music folder into a library it can search, and which page describes each part. The code is the package `src/musiclib`, which doesn't import Flask.

## 🧱 The parts {#parts}

| Module | What it does | Page |
| ------ | ------------ | ---- |
| `_extractor.py` (`CollectionExtractor`) | Keeps the SQLite database: rebuild, resync, and the one thread that writes | [Creating the database](loading.md) |
| `_watcher.py` (`EnhancedWatcher`) | Turns changes in the music folder into index events | [Creating the database](loading.md#watching) |
| `indexing_status.py` | The progress file the app reads while the collection is indexed | [Creating the database](loading.md#jobs) |
| `reader.py` (`MusicCollection`) | Opens the collection, starts indexing at startup, and searches | [Searching the music collection](reading.md) |
| `ui.py` (`MusicCollectionUI`) | Turns search results into what the editor shows, with the words found highlighted | [Searching the music collection](reading.md) |
| `covers.py` (`CoverCache`) | Album covers and their sizes, held as `collection.covers` | [Cover Art System](../media-assets/cover-art/index.md) |

## 🔀 From folder to search result {#flow}

1. `create_app()` makes one `MusicCollectionUI` for the app, with `MUSIC_ROOT` and the database `DATA_ROOT/collection.db`.
2. It starts watching the music folder, and starts a rebuild (the first time) or a resync (every start after) in the background. While that runs, the owner sees the indexing page.
3. A file added, changed, moved or removed while the app runs is indexed about two seconds after its last change.
4. The editor's search sends the query to `search_highlighting()`, which searches the full-text index and returns artists, albums and tracks.

The routes that start a resync or reset the database are on [System Routes](../web-application/routes/system.md).
