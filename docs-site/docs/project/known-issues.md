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

## 📺 Casting and Android {#casting}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Every track sent to a Chromecast is labelled as MP3. When the Medium file isn't cached yet, the server sends the original (for example FLAC) under that label. Not checked on a real Chromecast. | Medium | A track may fail to play on the Chromecast until its Medium file has been made. | [Chromecast](../developer/device-integration/chromecast/index.md#gaps), [#386](https://github.com/mark-me/mixtape-society/issues/386) |

## ✏️ Making mixtapes {#making}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The liner notes of an existing mixtape don't show under **Liner Notes** → **Write** in the editor until you click in the field. | Medium | The owner thinks the notes are gone. They are there, and saving keeps them. | [#457](https://github.com/mark-me/mixtape-society/issues/457) |

## 🔗 Sharing and gifts {#sharing}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The logo that belongs in the middle of a QR code is never drawn: the app tries its SVG file, which Pillow can't open. | Low | The codes work, without the logo. The log gets a line for each code. | [#458](https://github.com/mark-me/mixtape-society/issues/458) |

## ⚙️ Running and developing the app {#running}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the app opens images with, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet. | Low | None known: the app does not use `ImageMath`. | [#438](https://github.com/mark-me/mixtape-society/issues/438) |
