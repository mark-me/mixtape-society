---
icon: lucide/book-open
---

# Searching the music collection

![Reading](../../images/musiclib_reading.png){ align=right width="90" }

How the editor's library search finds artists, albums and tracks: `MusicCollection` in `src/musiclib/reader.py` searches, and `MusicCollectionUI` in `src/musiclib/ui.py` turns the results into what the editor shows. What the owner types and sees is on [The Mixtape Editor](../../user/creators/editor.md#search); the route is on [Editor Backend API](../mixtape-system/editor-api.md#search). How the database is filled is on [Creating the database](loading.md), and the covers on [Cover Art](../media-assets/cover-art/index.md).

## 🔎 The query {#query}

`_parse_query()` splits the query into four lists: `artist`, `album`, `track` and `general`.

- `artist:`, `album:`, `track:` and `song:` (the same as `track:`) put the word after them, or a phrase in double quotes, in their list.
- The rest goes into `general`, word by word, with a phrase in double quotes kept as one term.
- `*` and `%` on their own are dropped, and at the start or end of a term they are taken off.

## ⚡ Finding candidates {#candidates}

`search_grouped()` asks the full-text index (`tracks_fts`, FTS5 with `remove_diacritics`) for every term at the start of a word (`term*`, a quoted phrase as it is), joined with `OR`, best first, at most six times the limit. Without the index it takes the first rows by artist, album and title.

Each row is then scored, as an artist, an album and a track, with `_score_text()`:

| Match | Score |
| --- | --- |
| The whole name | 100 |
| The start of the name | 70 |
| The start of a later word | 40 |
| A term tagged for this kind (`artist:` for an artist, `album:` for an album) | +30 |

Letters and accents are compared folded (`_fold()`), as the index does, so `beyonce` matches *Beyoncé*. A match must start a word (`_word_start()`): `se` doesn't match *Browser*. With several terms, every term must match or the score is 0. An artist or album is only scored on `general` terms when the query has no tags; a track is scored on its `track` and `general` terms.

## 🏘️ Grouping {#grouping}

`_build_hierarchical_results()` keeps, each up to the limit and best first:

1. the artists;
2. the albums, except those of an artist already in the results;
3. the tracks, except those of an artist or album already in the results.

So a match on an artist doesn't also list each of its albums and tracks. An album with more than three artists is a compilation and shows "Various Artists". Artists get their number of albums, albums their number of tracks.

## 🎯 What the editor gets {#results}

`search_highlighting()` returns one list of results, each with a `type` of `artist`, `album` or `track`. With a `track:` term it leaves out artists and albums. An artist that doesn't match its `artist:` terms, or an album that doesn't match its `album:` terms, is left out too; a quoted term must match the whole name.

- **Marking**: `_highlight_text()` wraps the matched starts of words in `<mark>`. The names come from the tags of music files and the editor puts these fields in the page as HTML, so the name is escaped first and only the `<mark>` tags are HTML. Where the editor needs the name itself, it uses `raw_artist`, `raw_album` and the track's `track`.
- **Reasons**: an artist says how many of its albums and tracks match the search too (`"1 matching album"`, `"5 matching tracks"`), an album how many of its tracks; a count of 0 gives no reason, and a track has none (`_count_reason()`).
- **Details later**: an artist or album comes without its albums or tracks. The editor fetches them when the owner opens it, with `get_artist_details()` and `get_album_details()`.

## 🆕 Recently added {#recent}

`recently_added()` gives the tracks with the newest `mtime`, and `recently_added_results()` puts them in the shape of the track results, so the editor shows both with the same code. The date is that of the file: the database doesn't keep when a track was first indexed, and would lose it when it is made again.

## 🧪 Tests {#tests}

- `tests/test_search.py`: matching by the start of words, marking, accents, escaped names, the reasons, the recently added tracks, and a longer query finding what the whole word finds.
- `tests/browser/test_editor_search.py`: the results in the editor.

## 🔌 API {#api}

The public methods are `MusicCollection.search_grouped`, `MusicCollectionUI.search_highlighting`, `MusicCollection.recently_added`, `MusicCollectionUI.recently_added_results`, `MusicCollection.rebuild`, `MusicCollection.resync`, `MusicCollection.close`, `MusicCollection.get_collection_stats`, and the covers through `MusicCollection.covers`: `CoverCache.get_cover`, `CoverCache.get_cover_sizes` and `CoverCache.find`.

### ::: src.musiclib.reader.MusicCollection

### ::: src.musiclib.ui.MusicCollectionUI

### ::: src.musiclib.covers.CoverCache
