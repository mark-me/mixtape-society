---
icon: lucide/lightbulb
---

![Ideas](../../images/ideas.png){ align=right width="90" }

# Ideas & Exploration

Things I'm considering or that have been suggested, and not planned in a release yet. Some will happen, some won't, some need more thought before deciding. What is planned is on the [roadmap](../roadmap.md), what is built is in the [changelog](../changelog.md), and what will not be added follows from the [decisions](../decisions.md).

## 📼 The mixtape itself

- **A spoken introduction**: a short recording by the maker before the first track, as on a tape made at home
- **A hidden bonus track** that shows up after the last one, next to the setting that shows the track list only at the end

## 🖨️ Something to hold

A mixtape you give is more than a link. These are printed or written once; the server only makes the QR code, as it does now.

- **More printed cards**, next to the planned [J-card](../features/j-card.md): a CD sleeve with the liner notes, a postcard, a bookmark, a matchbox label
- **A sticker sheet** with a small QR code for each track, which opens the mixtape at that track (see the planned [link to one track](../features/track-link.md))
- **NFC**: a card, coin or tag that opens the mixtape when a phone touches it. A tag holds the link itself, so the app needs little for it beyond an explanation

## 💬 Sharing

- **Short links**, built in or through a service such as Shlink

## 🎵 Playback

- **Optional scrobbling** to Last.fm or ListenBrainz
- **A light app** around the player (a webview with the phone's own controls), for instance with Tauri

## 🛠️ For the owner and self-hosters

- **Pagination** on the browse page, for owners with many mixtapes; it shows them all at once now
- **Bulk actions** on the browse page: select mixtapes to delete or back up
- **A cache in Redis** for very large libraries (over 50,000 tracks)

## ♿ Everyone

- **Accessibility**: labels for screen readers, and focus that stays inside an open dialog
- **Translations** of the interface (Flask-Babel)

## 🗑️ Considered and dropped

- **Listen once, one track a day, or only at night**: it could only be enforced in the listener's browser, where one click gets round it
- **Bandcamp embeds** in the player: they bring an outside service into the player, as a streaming service would

---

**Got thoughts on any of these?** Open a [discussion](https://github.com/mark-me/mixtape-society/discussions) or comment on [issues](https://github.com/mark-me/mixtape-society/issues).
