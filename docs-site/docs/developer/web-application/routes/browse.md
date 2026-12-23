---
icon: lucide/folder-open
---

# Browse Mixtapes

![Browse Mixtapes](../../../images/browser.png){ align=right width="90" }

The owner's list of mixtapes and what can be done from it: the `browse_mixtapes` blueprint in `src/routes/browse_mixtapes.py`, registered under `/mixtapes`, with the page `browse_mixtapes.html` and its scripts in `static/js/browser/`. What the owner sees is on [Creator's Guide](../../../user/creators/index.md).

## 🗺️ The routes {#routes}

Every route needs a login; without one the blueprint sends the visitor to `/`.

| Route | What it does |
| --- | --- |
| `GET /mixtapes/` | The list, sorted and searched as below |
| `GET /mixtapes/backup` | All mixtapes, their covers and the gift preferences as a `.zip` download |
| `POST /mixtapes/backup/restore` | Adds the mixtapes of an uploaded backup (field `backup`, at most 1 GB) that aren't here yet, and sends the owner back to the list with the outcome |
| `GET`, `POST /mixtapes/sharing/<slug>` | Whether a mixtape is shared, or share or withdraw it; see [Sharing](../../mixtape-system/sharing.md#routes) |
| `POST /mixtapes/copy/<slug>` | Copies the mixtape. Takes JSON with the `title` of the copy, 1 to 200 characters, and answers with its `slug` and the `url` of the editor; `400` without such a title, `404` when there is no such mixtape |
| `POST /mixtapes/delete/<slug>` | Deletes the mixtape, its cover and the smaller versions of it: JSON `{"success": true}`, or `404` when there is no such mixtape |
| `GET /mixtapes/covers/<size>/<name>.jpg` | A mixtape's cover at a smaller size, for the tiles on this page; see [Mixtape Manager](../../mixtape-system/manager-backend.md#small-covers) |
| `GET /mixtapes/files/<file>` | A file from the mixtapes folder, used for the mixtape covers in the editor, and on this page by a browser that doesn't pick a size |

## 🔍 Sorting and searching {#search}

`browse()` sorts by `sort_by`: `updated_at` (the default; a mixtape never changed counts by its creation date), `created_at`, `title` or `track_count`, in `sort_order` `desc` (the default) or `asc`. The sort menu (`sorting.js`) reloads the page with those parameters.

Searching works in two ways (`search.js`):

- **By title**, as the owner types: the page hides the cards whose title doesn't contain the text, without asking the server.
- **In the tracks**: the **Tracks** button (`#deepSearchBtn`) reloads the page with `search=<text>&deep=true`, and `browse()` keeps only the mixtapes with the text in their title, liner notes, or a track's title, artist or album. Both ignore case.

**Random** (`randomMixtape.js`) picks from the cards that show, so both ways of searching limit it, and opens the link of that card's play button. It keeps the last pick in the browser's `localStorage`, to pick another one next time.

`browse()` also adds each mixtape's share state for the badge on its card.

## 💾 Backup and restore {#backup}

`write_backup()` and `restore_backup()` in `src/mixtape_manager/portability.py` do the work. A restore never overwrites a mixtape that is here already, leaves out entries that are no mixtape, name another place or are damaged (their check sum doesn't match, or they can't be unpacked), refuses a backup whose `backup.json` is damaged, and keeps the gift preferences changed on this server. When the library can be asked, it lists the tracks this server doesn't have; while the library is being indexed it doesn't check them. The outcome travels to the list as a flashed message and is shown above the mixtapes; a backup over 1 GB gets the same message on the list instead of a bare `413`. What the owner does is on [Backup & Export](../../../user/creators/backup.md).

## 🧪 Tests {#tests}

- `tests/test_backup.py`: writing and restoring backups, the routes needing a login, and the outcome shown after a restore.
- `tests/test_sharing.py`: the sharing route.
- `tests/test_copy_mixtape.py` and `tests/browser/test_copy_mixtape.py`: what a copy has, that it stands apart from the original, and the dialog.
- `tests/browser/test_random_mixtape.py`: **Random** never picks the same one twice in a row, and follows the search.
- `tests/test_small_covers.py`: the smaller covers, and that the list loads them.
- `tests/test_routes.py`: the owner's pages ask for a login.

## 📌 API {#api}

### ::: src.routes.browse_mixtapes
