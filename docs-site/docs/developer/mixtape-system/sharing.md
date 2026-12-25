---
icon: lucide/share-2
---

# Sharing

A mixtape's link is made from its title: `/play/share/<slug>`. Anyone with that link can play the mixtape while it is shared. The owner can share it without an end, share it for a day, a week or a month, or withdraw it. The link itself never changes, so sharing a mixtape again makes the links already given away work again. Why it works this way is decision [D6](../../project/decisions.md#d6); who may stream what is [D7](../../project/decisions.md#d7).

## 🗂️ The `sharing` field {#field}

Whether a mixtape is shared is kept in its JSON file, in the field `sharing`:

| Value | Meaning |
| ----- | ------- |
| no field | Shared, without an end |
| `{"until": "2026-12-17T21:30:00"}` | Shared until then, in the server's local time |
| `{"withdrawn": true}` | Not shared |

A mixtape saved before sharing could end has no field, so the links given away for it keep working. Times are naive and in the server's local time, like the mixtape's other times ([D11](../../project/decisions.md#d11)). A time with a zone, written by hand, is converted to local time when it is read.

Changing the sharing doesn't change the mixtape, so its time of change (`updated_at`) stays as it is.

## 🧩 The module {#module}

`mixtape_manager/sharing.py` holds the rules; it reads and writes nothing itself.

| Name | What it does |
| ---- | ------------ |
| `TERMS` | The terms the owner can pick: `forever` (no end), `day` (1), `week` (7) and `month` (30 days) |
| `share_state(mixtape, now=None)` | `{"shared": bool, "until": iso or None}`, plus `"reason": "withdrawn" or "expired"` when it isn't shared |
| `is_shared(mixtape, now=None)` | Just `share_state(...)["shared"]` |
| `sharing_for(term, now=None)` | The field to save for a term: `None` (no field) for `forever`, `{"until": ...}` for the others, `{"withdrawn": true}` for `term=None` |

A mixtape shared until a time stops being shared when that time passes, without anything being saved: every check judges it again against the current time.

`MixtapeManager` uses it in three places:

- `share_state_of(slug)` reads the file and returns its state, or `None` if there is no such mixtape.
- `set_sharing(slug, term)` saves the field for a term (or removes it, for `forever`) and returns the new state. It raises `FileNotFoundError` for an unknown slug.
- `shared_track_paths()` returns the paths of the tracks in the mixtapes that are shared now. It reads the mixtape files again only when one is added, changed or removed, but judges at every call whether each one is shared.

## 🌐 Routes {#routes}

| Route | Who | What it does |
| ----- | --- | ------------ |
| `GET /mixtapes/sharing/<slug>` | owner | The mixtape's state, as `share_state` gives it; 404 if there is no such mixtape |
| `POST /mixtapes/sharing/<slug>` | owner | Takes `{"term": "forever" \| "day" \| "week" \| "month"}` to share it for that long from now, or `{"term": null}` to withdraw it; answers with the new state, 400 for anything else |
| `GET /play/share/<slug>` | anyone | The player page; for a listener, `410 Gone` with `not_shared.html` when it isn't shared |
| `GET /play/gift-playful/<slug>`, `GET /play/gift-elegant/<slug>` | anyone | The gift pages; 410 with `not_shared.html` when it isn't shared |
| `GET /play/embed/<slug>` | anyone | The [embedded player](#embed), which any site may frame; `410 Gone` when it isn't shared, also for the owner |
| `GET /play/share/<slug>/playlist.m3u8` | anyone | The M3U playlist; 410 when it isn't shared |
| `GET /play/share/<slug>/offline.json` | anyone | What to download to play it offline (see [PWA](../web-application/pwa/index.md#download)); 410 when it isn't shared |
| `GET /play/share/<slug>/manifest.json` | anyone | The page's web app manifest; 410 when it isn't shared |
| `GET /play/share/<slug>/icon-<size>.png` | anyone | The home-screen icon, made from the cover; 410 when it isn't shared |
| `GET /qr/<slug>.png`, `GET /qr/<slug>/download` | anyone | The QR code of the share or gift link, for the share dialog; 410 when it isn't shared, as the picture shows the title and, for the download, the cover. Sent with `Cache-Control: private`, as the owner gets the codes of mixtapes that aren't shared |
| `GET /play/covers/<slug>.jpg`, `GET /og/cover/<slug>.jpg` | anyone | The mixtape's cover, and the share picture made from it; 410 when it isn't shared |
| `GET /play/<path>` | anyone | Streams a track. Without a login, only a track of a mixtape that is shared now; any other file answers 404, as one that doesn't exist |

The owner, logged in, can always open the pages, the playlist, the manifest and the QR codes. The player page then shows a note that only the owner can play it, with the reason.

### Why 410 and `no-store`

A link that is no longer shared answers `410 Gone` rather than 404: the link was right, the mixtape just isn't shared now. The service worker (`src/service-worker.js`, `handleMixtapePage`) deletes its offline copy of a page that answers 410, so a withdrawn mixtape can't be opened offline either.

Browsers keep a 410 response unless told not to. Every 410 is sent with `Cache-Control: no-store`, so a listener sees the mixtape again as soon as the owner shares it again.

## 💬 The share dialog {#dialog}

The share dialog is in `templates/base.html` (`#share-term`, `#share-apply`, `#share-withdraw`) and `static/js/common/qrShare.js`. When it opens, it fetches the state from `GET /mixtapes/sharing/<slug>` and says whether and until when the mixtape is shared. Share and Withdraw `POST` the chosen term and show the state that comes back. On the mixtapes page, a badge on the card shows a mixtape that is shared until a time or not shared; `browse()` adds each mixtape's state as `mixtape["share"]`.

**Copy Link** and **Share…** (`#qr-native-share-btn`) give the same link: the player page on the Share tab, the gift link as the Gift tab sets it up. **Share…** shows only where the browser has `navigator.share`, as phones do, and passes only the address: a chat app takes the title and cover from the page's link preview. Closing the menu without a choice shows nothing; another failure shows a toast.

The **Embed** tab (`#embed-share-pane`) shows the `<iframe>` for the [embedded player](#embed), as `embedCode()` makes it, with **Copy Code** and a preview: the embedded player itself, loaded when the tab opens and unloaded when the tab or the dialog closes, so a preview that plays stops. While the tab shows, the dialog's footer (`#share-footer`, with **Copy Link**, **Share…** and **Download QR**) is hidden.

The **J-card** tab (`#j-card-share-pane`) is in the page for the owner only, and hides the footer too. What it makes is on [J-card](j-card.md).

## 🖼️ The embedded player {#embed}

`GET /play/embed/<slug>` is a small player for another site to show in an `<iframe>`: the cover, the title, play and pause, the previous and next track, a position bar, the tracklist, and a link that opens the full player in a new tab. It plays the tracks in order at Medium quality, and stops after the last one. A track that can't be played says so where the track's name shows. In a frame under 400 pixels wide the cover is smaller and the position bar can move to a line of its own.

- `templates/embed_mixtape.html`, `static/css/embed.css` and `static/js/embed/player.js`. The page doesn't use `base.html`: it loads no Bootstrap, nothing from a CDN, and no service worker, and it keeps nothing in the browser. It follows the device's light or dark setting.
- `@allow_framing` (in `security.py`) below the route decorator lets any site frame it: the answer has no `X-Frame-Options`, and its reported policy has `frame-ancestors *`. Every other page keeps `X-Frame-Options: DENY`.
- A mixtape that isn't shared gets `410` with `no-store` and only the words that it is no longer shared. The owner gets the same: in a frame on another site the browser doesn't send the login cookie, which is `SameSite=Lax`.

## 🧪 Tests {#tests}

- `tests/test_sharing.py`: the rules in `sharing.py`, the routes, the 410 answers and their `no-store` header, and streaming without a login.
- `tests/test_embed.py`: the embedded player's page, its headers, and `410` when the mixtape isn't shared.
- `tests/browser/test_embed.py`: another site plays the mixtape in a frame, and can't frame the player page.
- `tests/test_streaming_access.py`: which files can be streamed without a login.
- `tests/browser/test_sharing.py`: the share dialog, a listener playing the link, the device's share menu (with a stand-in for `navigator.share`), the Embed tab, and the owner withdrawing the link and sharing it again.
