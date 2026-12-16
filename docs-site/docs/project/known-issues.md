---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. Each one will be fixed or, where a choice is needed first, decided. A fixed issue leaves this page; a fix that changes what the app does goes into the [changelog](changelog.md). The [roadmap](roadmap.md) says which release a fix is planned for.

## 🧭 How to read this page {#how-to-read}

- **Risk** is how likely the problem is to bite, and how bad it is when it does: **High**, **Medium** or **Low**.
- **Impact** says who notices it, and what they see.
- **Decision** marks an issue where the fix depends on a choice the owner of the project makes first. Some of these may turn out to be meant as they are.
- **More** links to the developer page that names the issue under its known gaps, where there is one.

## 🎧 Playing a mixtape {#playing}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |

## 📺 Casting and Android {#casting}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Every track sent to a Chromecast is labelled as MP3. When the Medium file isn't cached yet, the server sends the original (for example FLAC) under that label. Not checked on a real Chromecast. | Medium | A track may fail to play on the Chromecast until its Medium file has been made. | [Chromecast](../development/device-integration/chromecast/index.md#gaps), [#386](https://github.com/mark-me/mixtape-society/issues/386) |

## 📲 Offline and the installed app {#offline}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| On an iPhone or iPad, a mixtape added to the home screen gets the app's icon, not its cover: the player page names a fixed icon for iOS, while Android takes the cover from the mixtape's manifest. Decided: the cover on iOS too, and the default cover when there is none. | Low | A listener with several mixtapes on an iPhone's home screen can tell them apart only by name. | [#388](https://github.com/mark-me/mixtape-society/issues/388) |

## ✏️ Making mixtapes {#editor}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| A mixtape without a cover of its own looks different on each page: the editor, the Elegant gift and the link preview show the app's default cover, My Mixtapes a music note, the Playful gift the title, and the player and the embedded player no cover. Decided: the default cover everywhere. | Low | You and your listeners see the same mixtape in different ways. | [#389](https://github.com/mark-me/mixtape-society/issues/389) |
| The gift's **Save "From" name as default** also saves the unwrap style you chose, which its label doesn't say. | Low | The next gift starts with that style, also when you only meant to save your name. | [#390](https://github.com/mark-me/mixtape-society/issues/390) |

## ⚙️ Running and developing the app {#running}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| A music file the app may not read is still added to the library, under its file name and without its tags; a folder it may not read is left out. Decided: leave such files out too, and say in the log which file couldn't be read. | Low | Tracks show in the search that don't play when added to a mixtape. | [#391](https://github.com/mark-me/mixtape-society/issues/391) |
| Right after a start, the app can say that indexing is done while the resync of the music folder hasn't begun: the resync writes its status only once its thread runs. | Low | For a moment the owner sees the library as it was before the app stopped, then the indexing page. | [Gaps](../development/music-collection/loading.md#gaps) · [#397](https://github.com/mark-me/mixtape-society/issues/397) |
