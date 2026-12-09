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
- Import of an M3U playlist as a new mixtape
- ✅ Refuse oversized uploads early (`MAX_CONTENT_LENGTH`), before a cover or a backup is read

### 🔊 v0.11.0 · Sound

How a mixtape sounds from start to finish.

- Browser tests in CI for the main flows: playing, seeking, playing offline, sharing. Two faults in the player were only found by testing in a browser, and the features below change the player
- Even volume across a mixtape: tracks from many albums differ in loudness. Even them out, either when the audio cache makes a version (ffmpeg's `loudnorm`) or in the player from ReplayGain tags
- Smooth transitions between tracks: gapless, or a short crossfade for a cassette feel
- Click on the cover in the player to see it large

### 💬 v0.12.0 · Sharing

- The phone's own share sheet (Web Share API) on the share button
- Withdraw a share link, or let it expire after a time
- Embed a mixtape on another site (iframe)

### 🖼️ v0.13.0 · Browsing & housekeeping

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
