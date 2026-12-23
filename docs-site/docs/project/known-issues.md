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

## 🎵 Music collection {#collection}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| When the tags or the content of a file in the library change, the search index keeps an entry for the old version. | High | The owner's search in the editor fails for words of that track, until **Reset Database**. | [Loading & Indexing](../developer/music-collection/loading.md#gaps), [#434](https://github.com/mark-me/mixtape-society/issues/434) |

## 📺 Casting and Android {#casting}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Every track sent to a Chromecast is labelled as MP3. When the Medium file isn't cached yet, the server sends the original (for example FLAC) under that label. Not checked on a real Chromecast. | Medium | A track may fail to play on the Chromecast until its Medium file has been made. | [Chromecast](../developer/device-integration/chromecast/index.md#gaps), [#386](https://github.com/mark-me/mixtape-society/issues/386) |

## ⚙️ Running and developing the app {#running}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the app opens images with, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet. | Low | None known: the app does not use `ImageMath`. | [#438](https://github.com/mark-me/mixtape-society/issues/438) |
