---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. Each one will be fixed or, where a choice is needed first, decided. A fixed issue leaves this page; a fix that changes what the app does goes into the [changelog](changelog.md).

## 🧭 How to read this page {#how-to-read}

- **Risk** is how likely the problem is to bite, and how bad it is when it does: **High**, **Medium** or **Low**.
- **Impact** says who notices it, and what they see.
- **Decision** marks an issue where the fix depends on a choice the owner of the project makes first. Some of these may turn out to be meant as they are.
- **More** links to the developer page that names the issue under its known gaps, where there is one.

## 🎧 Playing a mixtape {#playing}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| High and Low quality are never made. Only Medium and Cassette are made ahead; on a miss the server sends the original file. **Decision**: make every quality, make them on demand, or drop High and Low. | High | A listener who picks High or Low gets the original file: often larger, and not at the even volume the [player guide](../user/recipients/player.md#even-volume) promises. | [Quality and caching](../development/audio-playback/backend/quality-caching.md#gaps) |
| The sleep timer doesn't stop a Chromecast. While casting the local player is paused, so the timer "stops" a player that is already silent. | Medium | A listener who falls asleep while casting finds the music still playing. | [Sleep timer](../development/audio-playback/frontend/sleep-timer.md#gaps) |
| Cancelling the sleep timer while it waits for the end of a track leaves that wait in place. | Medium | Playback still stops at the end of the track after the listener cancelled the timer, and the crossfade into the next track stays off. | [Sleep timer](../development/audio-playback/frontend/sleep-timer.md#gaps) |
| The player exports a Media Session helper that nothing calls; three other files set the state themselves. | Low | None for listeners. Developers find two ways to do one thing. | [Player utilities](../development/audio-playback/frontend/player-utilities.md) |
| A toast asked for while another is closing can be shown next to the next one, and then stays on screen. A PWA toast drops the toast it replaces. | Low | A message in the player or the share dialog that doesn't go away, or one that is never seen. | [Toast system](../development/web-application/ui-components/toast-system.md#gaps) |

## 📺 Casting and Android {#casting}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Casting ignores shuffle and repeat: the Chromecast gets the tracks in mixtape order, without repeat. **Decision**: should shuffle and repeat carry over? | Medium | A listener with shuffle or repeat on hears something else on the Chromecast than on the phone. | [Chromecast](../development/device-integration/chromecast/index.md#gaps) |
| Stopping the cast starts the current track again from the beginning, and plays it even when the Chromecast was paused. | Medium | The listener loses their place in the track, and music starts on the phone when they expected silence. | [Chromecast](../development/device-integration/chromecast/index.md#gaps) |
| Every track sent to a Chromecast is labelled as MP3. When the Medium file isn't cached yet, the server sends the original (for example FLAC) under that label. Not checked on a real Chromecast. | Medium | A track may fail to play on the Chromecast until its Medium file has been made. | [Chromecast](../development/device-integration/chromecast/index.md#gaps) |
| Leftover casting code: a volume control for elements no page has, state nothing reads, a logger left at its debug level, and an unfinished seek path. | Low | None for listeners beyond extra log lines. Developers read code that does nothing. | [Chromecast](../development/device-integration/chromecast/index.md#gaps) |
| Android gets only the smallest cover, declared as large. | Low | The cover on an Android lock screen or car display can look blurry. | [Android Auto](../development/device-integration/android-auto/index.md#gaps) |
| The check for a connected Android Auto is true in almost any Chrome, and both branches it picks between do the same. | Low | None for listeners. Developers may trust a check that tells them nothing. | [Android Auto](../development/device-integration/android-auto/index.md#gaps) |

## 📲 Offline and the installed app {#offline}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The service worker serves the gift pages from its cache after the first visit, also after the mixtape was edited or stopped being shared. | High | A listener who opened a gift before sees an old version, and still sees the gift page after you [stopped sharing](../user/creators/sharing.md) it. | [PWA](../development/web-application/pwa/index.md#gaps) |
| The app holds back the browser's own install prompt to show its own install button, but no page has that button. The cache buttons it wires up and the `/manifest.json` it serves are on no page either, and the background sync handler does nothing. | Medium | Listeners don't get the browser's offer to install the player as an app. | [PWA](../development/web-application/pwa/index.md#gaps) |
| The service worker answers range requests on cached tracks more strictly than the server: a range past the end of the file gets an error, and a range counted from the end gets the whole file. | Low | Seeking in a track downloaded for offline can fail in a browser that asks for such a range. | [Range requests](../development/audio-playback/backend/range-requests.md#gaps) |
| In cassette mode, any window at most 932 pixels wide counts as a phone. **Decision**: is that meant? | Low | On a narrow desktop window, cassette mode goes full screen and tries to turn the screen. | [PWA optimizations](../development/web-application/pwa/optimizations.md) |

## ✏️ Making mixtapes {#editor}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The editor sends an id with each save so that a retried save finds the mixtape it made before, but the save route drops it. **Decision**: pass it on, or remove the mechanism. | Medium | When the answer to a first save gets lost and you save again, you end up with two copies of the mixtape. | |
| A slow answer to an earlier search can replace the results of a newer one. | Medium | While typing quickly in the search box, you can see results for what you typed before. | [Editor frontend](../development/mixtape-system/editor-frontend.md#gaps) |
| Opening the editor for a mixtape that doesn't exist shows an empty editor; only saving answers "Mixtape not found". **Decision**: a not-found page when opening instead? | Low | You can fill in a mixtape from an old or mistyped link and lose the work when you save. | |
| The track count loses its brackets after you add a track, until the list is drawn again. | Low | A count that shows `12` instead of `(12)` for a moment. | |
| Leftover editor code: the reorder toggle calls a function nothing sets, and the liner notes fall back to a value nothing sets. | Low | The reorder toggle doesn't redraw the list. Developers read code that does nothing. | |
| Search results carry fields the editor never reads, one of them a search tag the search doesn't know. | Low | None for you. Developers may build on fields that don't work. | [Reading the collection](../development/music-collection/reading.md#gaps) |
| The composite cover fails as a whole when one album cover can't be read, as the error can't be logged. | Low | **Generate Composite** gives an error instead of a cover without that album. | [Utilities](../development/web-application/utilities/utilities.md#gaps) |
| The player page names a relative address as the preview picture of a mixtape without a cover, and has the Twitter card tags twice. | Low | A shared link to such a mixtape may show no picture in a chat app. | [Open Graph](../development/media-assets/opengraph.md#gaps) |

## ⚙️ Running and developing the app {#running}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The test configuration changes `DATA_ROOT`, but the database, mixtape, cover and audio cache paths are worked out from the normal one. | Medium | Running with `APP_ENV=test` reads and writes the normal data folder instead of a separate one. | [Flask app](../development/web-application/flask-app.md#gaps) |
| The commented-out build section in `docker/docker-compose.yml` builds from the wrong folder. | Low | A self-hoster who turns it on to build their own image gets a failing build. | |
| `docker/test/docker-compose.yml` has been out of date since the first commit. **Decision**: update or remove it. | Low | Anyone who uses it gets a placeholder image, a password that is ignored and a music path from one machine. | |
| The configuration page gives the wrong default for `DATA_ROOT`. | Low | A developer looks for the data in the wrong folder. | [Configuration](../development/configuration.md) |
| Three audio cache settings in the configuration are read by nothing. | Low | Setting them changes nothing. | [Quality and caching](../development/audio-playback/backend/quality-caching.md#gaps) |
| `/mixtapes/play/<slug>` is linked from no page or script. **Decision**: remove it, or keep it for old bookmarks. | Low | None, unless someone kept a bookmark to it. | |
| A mixtape's own cover at `/play/covers/<file>` and its preview picture at `/og/cover/<file>` can be opened without a login, also when the mixtape isn't shared. **Decision**: meant, like the album covers, or only for shared mixtapes? | Low | Someone who guesses a slug can see the cover of a mixtape you haven't shared. | |
| Code nothing calls: bulk edit mode and the full-text bootstrap in the indexer, four audio cache methods, and `src/corrupt_db.py`, a script that breaks the database at a path on one machine. | Low | None for you. Developers read code that does nothing, and the script could break a database by accident. | [Creating the database](../development/music-collection/loading.md#gaps), [Audio caching](../development/audio-playback/backend/server-cache-system.md#gaps) |
| No test covers saving a mixtape, its slug, or reading it with the collection's tags, nor the preview picture route. | Low | A change there can break without a test noticing. | [Mixtape Manager](../development/mixtape-system/manager-backend.md#gaps) |
| Album covers at `/covers/<file>` can be opened without logging in, for the whole collection, and their names follow the folder names. **Decision**: meant, since the player and Chromecast need covers without a login, or limit them to the covers of shared mixtapes? | Low | Someone who guesses a name can see which albums are in your collection. | |
