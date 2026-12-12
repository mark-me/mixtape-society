---
icon: lucide/circle-help
---

![FAQ](../images/faq.png){ align=right width="90" }

# Creator FAQ

Short answers for the owner of the app. Each links to where the subject is explained in full.

## 🚀 Running the app

### Does it run on a Raspberry Pi?

Yes, on one with a 64-bit system: the image is built for `arm64` as well as `amd64`. See [The image](installation.md#image).

### Can more people log in?

No. The app has one password, for you. Listeners need no login at all. See [Decisions](../../project/decisions.md).

### How do I change the password?

Change `PASSWORD` in `.env` and run `docker compose up -d`. See [Settings](installation.md#settings).

### How do I update?

`docker compose pull`, then `docker compose up -d`. Your mixtapes stay. See [Update](installation.md#update).

### Where are my mixtapes stored?

As one file per mixtape in `mixtapes/` in the data folder, with their covers next to them. See [What is in the data folder](installation.md#data).

### Can I run more than one server?

Yes. Give each its own container name, port, data folder and password. Each has one music library; to use more folders in one server, mount them under `/music`, such as `/music/vinyl` and `/music/cd`.

### The audio cache is large. Can I empty it?

Yes, while the app is stopped: empty `cache/audio/` in the data folder. When it starts again, the app converts the tracks of your mixtapes again in the background, one at a time; until a track is converted, listeners get the original file. See [What is in the data folder](installation.md#data).

## 🎵 Music library

### I added music. Do I need to do anything?

No. While it runs, the app notices new, changed and removed files and updates the library a few seconds later. See [Your Music Library](collection-management.md#indexing).

### When do I need Resync Library?

When the library doesn't match your files, such as on a network share that doesn't pass changes on. See [Resync the library](collection-management.md#resync).

### Which formats does it play?

MP3, FLAC, Ogg, M4A, MP4, WAV and WMA. See [What the app reads](collection-management.md#reads).

### Where do album covers come from?

From a picture such as `cover.jpg` or `folder.jpg` in the album's folder, or else from a picture inside the audio files. See [What the app reads](collection-management.md#reads).

## 🎨 Mixtapes

### How many tracks can a mixtape have?

The app sets no limit.

### Can I change a mixtape after sharing it?

Yes. The link stays the same, and listeners get the new version when they open it again. See [The share link](sharing.md#link).

### Can I copy a mixtape?

Not in the app. Make a new mixtape and add the same tracks.

### How do I mention a track in the liner notes?

Type `#3` for the third track, or `#2-4` for tracks 2 to 4. See [Write liner notes](editor.md#liner-notes).

## 🔗 Sharing

### How long does a link work?

For as long as you share the mixtape: without an end, or for a day, a week or a month. See [Stop sharing, or share for a while](sharing.md#withdraw).

### Someone passed my link on. What can I do?

[Stop sharing](sharing.md#withdraw) the mixtape. Sharing it again brings the same link back, so to share it privately again, make a new mixtape with the same tracks: it gets a link of its own.

### Can I put a password on a mixtape?

No. Anyone with the link can play it, for as long as you share it.

### Can I see who listened?

No. The app keeps no list of listeners and counts no plays. See [What the app knows about listeners](sharing.md#listeners).

### Why doesn't the link work outside my home?

The server must be reachable from the internet, usually through a reverse proxy with HTTPS. See [Running behind a reverse proxy](installation.md#reverse-proxy).
