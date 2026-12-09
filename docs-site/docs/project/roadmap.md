---
icon: lucide/map
---

![Roadmap](../images/roadmap.png){ align=right width="90" }

# Roadmap

Where Mixtape Society is heading. What has been built is in the [changelog](changelog.md); this page is about what comes next.

## 🚫 What NOT to add (to keep the soul of the project)

- No accounts on a central server, and no user accounts or roles within the app: one owner, one password, and listeners who need nothing but a link
- No Spotify/Apple Music integration
- No social features (likes, comments, following)
- No ads, analytics, telemetry by default; this includes counting how often a mixtape or QR code is opened
- No build step for the front end: the pages load their libraries from a CDN, and the service worker keeps them for offline use

## 🗓️ Planned releases

Each release has a theme. The order can change, and a feature may move to another release when that makes sense; what is released is in the [changelog](changelog.md).

### 📦 v0.10.0 · Your mixtapes, portable

Your mixtapes should never be locked in.

- ✅ Backup of all mixtapes, their covers and preferences as a `.zip`, and restoring it on this server or another
- ✅ M3U export of a mixtape, for use in other players
- ✅ Keyboard shortcuts in the player
- ✅ Refuse oversized uploads early (`MAX_CONTENT_LENGTH`), before a cover or a backup is read

### 🔊 v0.11.0 · Sound

How a mixtape sounds from start to finish.

- Browser tests in CI for the main flows: playing, seeking, playing offline, sharing. Two faults in the player were only found by testing in a browser, the features below change the player, and they are needed before 1.0 can promise that an update is safe
- Even volume across a mixtape: tracks from many albums differ in loudness. Even them out, either when the audio cache makes a version (ffmpeg's `loudnorm`) or in the player from ReplayGain tags
- Smooth transitions between tracks: gapless, or a short crossfade for a cassette feel
- Click on the cover in the player to see it large

### 🎉 v1.0.0 · Sharing, and a promise

From 1.0 on, an update does not break what you have: a link you gave away keeps working, your mixtapes and backups keep opening, and an install keeps running with the same settings. Until then, anything may still change.

Sharing:

- Withdraw a share link, or let it expire after a time. Sharing is what the app is for, and a link once given away can't be taken back yet
- The phone's own share sheet (Web Share API) on the share button
- Embed a mixtape on another site (iframe)

The promise:

- A test that upgrades the data of the previous release (mixtapes, covers, preferences) and checks that every mixtape still opens and plays; a change to how a mixtape is stored comes with a migration
- The guides describe what the app does, and nothing it doesn't: every promised feature checked against the app
- A page for developers and self-hosters on what stays stable: the share and play URLs, the mixtape and backup formats, the environment variables and the folders in `DATA_ROOT`. These change only in a new major version

### 🖼️ v1.1.0 · Browsing & housekeeping

- Smaller covers on the browse page, made by size as the cover cache already does for album covers
- A "random mixtape" button on the browse page
- A mixtape of the most recently added tracks, kept up to date
- Clean up the audio cache by size or by last use (LRU), next to clearing it by hand or by age as now

## 💡 Ideas

Not planned in a release yet.

- Background information on the artist, album or track in the liner notes
- Print a J-card: the inlay of a cassette case as a PDF, with the cover, the track list and a QR code to the mixtape, to go with a gift
- Optional scrobbling to Last.fm or ListenBrainz
- Optional short links, built in or through a service such as Shlink
