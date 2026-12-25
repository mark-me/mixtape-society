---
icon: lucide/pencil
---

# Editor Frontend Modules

![JavaScript](../../images/editor.png){ align=right width="90" }

The scripts behind the mixtape editor, in `static/js/editor`. What the editor does for its user is on [The Mixtape Editor](../../user/creators/editor.md); the routes these scripts call are on [Editor Backend API](editor-api.md).

## 🧩 The modules {#modules}

`editor.html` loads Sortable and EasyMDE from a CDN, then `editor/index.js` as a module.

| Module | What it does |
| --- | --- |
| `index.js` | Starts the editor once the page is loaded |
| `preloadedMixtape.js` | Reads the mixtape the editor opens with |
| `search.js` | Searches the library and shows the results |
| `playlist.js` | Holds and shows the mixtape's tracks |
| `tapeLength.js` | Adds up the tracks, and works out what fits on a side of the tape |
| `editorNotes.js` | The liner notes editor |
| `backgroundInfo.js` | Looks up background on Wikipedia for the notes |
| `ui.js` | Title, cover, saving and unsaved changes |
| `progressModal.js` | Shows the caching progress after a save |
| `utils.js` | Escaping, and the app's alert and confirm dialogs |

## 🚀 Starting {#start}

`editor.html` writes the mixtape being edited into a JSON block, `#preloaded-mixtape`; `preloadedMixtape.js` reads it into `window.PRELOADED_MIXTAPE`, because the Content-Security-Policy doesn't allow an inline script. `index.js` imports that module first, fills in the tracks, cover, title and liner notes, and starts the other modules. It also sets up the QR share button (`common/qrShare.js`), which shows straight away for a saved mixtape and after the first save for a new one, when `ui.js` fires a `mixtape-saved` event. A mixtape with liner notes opens on the notes' Preview tab.

## 🔍 Search {#search}

While the search field is empty, `search.js` shows the recently added tracks, from `GET /editor/recently_added`. It searches 300 ms after the last key press, from two characters on, with `GET /editor/search_library`. A new search, a query shorter than two characters, or the clear button breaks off the search still waiting for its answer (`AbortController`), so a late answer never replaces newer results. The query is kept in `localStorage` (`mixtape_editor_search_query`) and searched again when the editor opens. An artist or album shows its albums or tracks when the user opens it, with `/editor/artist_details` and `/editor/album_details`. Names from the tags go into the page as text, never as HTML. The add buttons hand tracks to `playlist.js`, and the play buttons play a track in the editor's own audio player.

## 🎵 The tracks {#tracks}

`playlist.js` keeps the tracks in the exported `playlist` array, which the other modules read. It shows them, lets the user reorder them by the drag handle (Sortable) and remove them, and skips a track whose path is already there. It doesn't import `ui.js`; instead `ui.js` registers callbacks for a change, an added track and a removed track, which mark the mixtape unsaved and show a toast.

A track's note is the field `note` on its object in the array, so it moves and goes with the track. Typing changes that object and doesn't draw the list again, which would take the cursor out of the field.

Where side B starts is `sideB`, the place of its first track in the array, or `null`. Every change goes through `setSideB()`, which drops a place that leaves a side empty. The line **Side B** is a row in the list (`.side-divider`) but not in the array: after a drag, both are read back from the order of the rows.

The chosen tape is `tapeLength`, `60` or `90` minutes, or `null` for no limit. Each time the list is drawn, `playlist.js` also shows the total time and the time left on each side, and gives the tracks past the end of their side the class `does-not-fit`. Choosing a tape and adding a track split a mixtape without sides once side A is full. A first track longer than a side stays on side A, which can't be empty.

The tapes are in two places that must agree: `TAPE_LENGTHS` in `tapeLength.js` and in `mixtape_manager.py`.

## 📝 Liner notes {#liner-notes}

`editorNotes.js` sets up EasyMDE with Bootstrap icons on its toolbar: EasyMDE's own Font Awesome would come from a CDN the Content-Security-Policy doesn't allow. Every preview goes through `renderLinerNotes()` from `common/linerNotes.js`, with the track references taken from the track list as it is now, so the notes look as the player will show them.

When `WIKIPEDIA_LANGUAGE` is set, the page has the dialog `#backgroundModal` and the toolbar a button for it. `backgroundInfo.js` calls `GET /editor/background_info` only when the owner clicks **Look up**, and shows the answer as text. **Add to notes** inserts the paragraph as a Markdown quote with its source. Characters that mean something in Markdown get a backslash, and so does `#1`, which `common/linerNotes.js` then leaves alone rather than taking it for a track.

## 💾 Saving {#save}

`ui.js` marks the mixtape unsaved on any change to the title, cover, notes or tracks: the Save button gets an "Unsaved" badge and a floating Save button appears. A link to another page and closing the tab ask first while there are unsaved changes.

A cover the user uploads must be an image (by extension or type) of at most 32 MB; it is kept as a data URL until the save. A composite cover comes from `POST /editor/generate_composite`.

Save sends the title, cover, liner notes, tracks, where side B starts, the tape length, slug and a `client_id` to `POST /editor/save`. Afterwards it keeps the returned slug, so the next save updates the same mixtape, and opens the progress dialog: `progressModal.js` follows `/editor/progress/<slug>` as a server-sent event stream until caching is done or has failed, or for at most five minutes.

## 🧪 Tests {#tests}

`tests/browser/test_editor_search.py` covers the recently added tracks and the search results: the reasons, matching by the start of words, names shown as text, and a late answer to an earlier search that doesn't replace a newer one.
`tests/browser/test_editor_playlist.py` checks that the track count keeps its brackets when a track is added.
`tests/test_background_info.py` covers the searches, the answers of Wikipedia and its failures, without asking it; `tests/browser/test_background_info.py` the dialog and what lands in the notes.
`tests/browser/test_track_notes.py` writes a note, moves and removes a track that has one, and saves; `tests/test_track_notes.py` covers what the save route keeps and refuses.
`tests/browser/test_tape_sides.py` splits a mixtape, drags the line and tracks across it, and saves.
`tests/browser/test_tape_length.py` chooses a tape and checks the times, the marked tracks, the split and the save.
