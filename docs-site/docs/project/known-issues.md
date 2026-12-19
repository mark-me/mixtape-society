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
| A mixtape's manifest names its cover as a 512-pixel square icon, though a cover needn't be square or that size, and a mixtape without a cover gets the app's icon, not the default cover. | Low | On Android, a mixtape on the home screen may get a stretched or badly cut icon, and one without a cover looks like the app itself. | [Home screen](../development/web-application/pwa/optimizations.md#home-screen) · [#401](https://github.com/mark-me/mixtape-society/issues/401) |

## ⚙️ Running and developing the app {#running}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| A music file the app may not read is still added to the library, under its file name and without its tags; a folder it may not read is left out. Decided: leave such files out too, and say in the log which file couldn't be read. | Low | Tracks show in the search that don't play when added to a mixtape. | [#391](https://github.com/mark-me/mixtape-society/issues/391) |
| Right after a start, the app can say that indexing is done while the resync of the music folder hasn't begun: the resync writes its status only once its thread runs. | Low | For a moment the owner sees the library as it was before the app stopped, then the indexing page. | [Gaps](../development/music-collection/loading.md#gaps) · [#397](https://github.com/mark-me/mixtape-society/issues/397) |
