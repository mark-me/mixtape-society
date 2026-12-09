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

## 🎯 Next up

### 📦 Backup & portability

Your mixtapes should never be locked in.

- One-click export of all mixtapes with their cover art and liner notes as a `.zip`, and import of such a file
- M3U export of a mixtape, for use in other players
- Import of an M3U playlist as a new mixtape

### 🔊 Even volume across a mixtape

A mixtape takes tracks from many albums, and their loudness differs. Even them out, either when the audio cache makes a version (ffmpeg's `loudnorm`) or in the player from ReplayGain tags.

## 📋 Open

### 🎧 Player

- Keyboard shortcuts: space to play or pause, J/K for the next and previous track
- Click on the cover in the player to see it large
- Smooth transitions between tracks: gapless, or a short crossfade for a cassette feel
- Background information on the artist, album or track in the liner notes

### 💬 Sharing

- The phone's own share sheet (Web Share API) on the share button
- Embed a mixtape on another site (iframe)
- Withdraw a share link, or let it expire after a time

### 🖼️ Pages & covers

- Smaller covers on the browse page, made by size as the cover cache already does for album covers
- A "random mixtape" button on the browse page
- A mixtape of the most recently added tracks, kept up to date

### 📡 Audio cache

- Clean up the audio cache by size or by last use (LRU), next to clearing it by hand or by age as now

### 🛡️ Robustness

- Refuse oversized uploads early (`MAX_CONTENT_LENGTH`), before a cover is decoded
- Browser tests in CI for the main flows: playing, seeking, playing offline, sharing. Two faults in the player were only found by testing in a browser.

## 💡 Ideas

- Print a J-card: the inlay of a cassette case as a PDF, with the cover, the track list and a QR code to the mixtape, to go with a gift
- Optional scrobbling to Last.fm or ListenBrainz
- Optional short links, built in or through a service such as Shlink

## ❓ To decide

- **Multiple music libraries** (such as "Main", "Vinyl rips" and "Live bootlegs"): work on this started on the `feature/multi-collections` branch, last changed in February 2026. Bring it up to date with master and finish it, or close it.
