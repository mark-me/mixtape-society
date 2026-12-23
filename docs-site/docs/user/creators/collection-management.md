---
icon: lucide/library
---

![Manage collection](../../images/manage-collection.png){ align=right width="90" }

# Your Music Library

How the app reads your music, what it shows about your library, and what to do when it misses a change.

## 📂 What the app reads {#reads}

The app reads the folder you mount as the music library (`/music` in the container). It never changes your files: the library is mounted read-only.

- **Formats:** `.mp3`, `.flac`, `.ogg`, `.oga`, `.m4a`, `.mp4`, `.wav` and `.wma`.
- **Tags:** title, artist, album, album artist, track and disc number, genre, year and duration. Search uses the artist, album and title.
- **Album covers:** a picture in the album's folder, named `cover.jpg`, `folder.jpg`, `album.jpg`, `front.jpg`, `cover.png` or `folder.png`. Without one, a picture inside one of the album's audio files. The app keeps a copy of at most 800 pixels.

Files without tags still show, under their file name. A tagger such as MusicBrainz Picard or Mp3tag fixes missing tags and covers.

## ⏳ The first reading {#indexing}

When the app starts with an empty library database, it reads the whole music library. Until it is done, you see a progress screen with the number of files read, and the rest of the app waits. Listeners can keep playing shared mixtapes.

On every later start, the app only looks for what changed since it last ran.

While it runs, the app notices files that are added, changed, moved or removed, and updates the library a few seconds later. You don't need to do anything after adding music.

## 📊 Library statistics {#statistics}

Click **Collection** in the top bar to see:

- **Artists**, **Albums** and **Tracks**: how many your library has.
- **Total Duration**: all tracks together, in days, hours and minutes.
- **Last Added**: when the newest file in the library was changed, going by its file date.
- **Audio Cache**: how much room the converted tracks take, with a button to [empty it](#audio-cache).

![The Collection dialog, with the statistics, the size of the audio cache and the Resync Library button](../images/screenshot/collection-manager.png)

## 🔄 Resync the library {#resync}

**Resync Library** compares the whole library with the app's database: it adds new files, updates changed ones and removes the ones that are gone. Use it when the library doesn't match your files, for example:

- after changing files while the app was off: a resync also happens by itself at the next start;
- when the library is on a network share that doesn't pass changes on, so the app doesn't notice them while it runs.

1. Click **Collection** in the top bar.
2. Click **Resync Library**.
3. Click **Start Resync** to confirm.

While the resync runs, you see the progress screen and the rest of the app waits. It can't be stopped. Your mixtapes are not part of the library database, so a resync leaves them as they are. A track of a mixtape that is gone from the library still shows in the mixtape, but doesn't play.

## 💽 The audio cache {#audio-cache}

The app converts every track of your mixtapes ahead, once for each quality a listener can choose. The converted versions are in the audio cache, which takes about 23 MB for a track of four minutes.

To limit its size, set `AUDIO_CACHE_MAX_GB` to a number of gigabytes, such as `20` (see [Settings](installation.md#settings)). When a mixtape you save needs room, the versions that were played longest ago are removed. When all your mixtapes together need more than the limit, some tracks have no converted version. Those play as the original file, which can be much larger and isn't brought to an even volume.

To empty the cache:

1. Click **Collection** in the top bar.
2. Click **Empty** next to **Audio Cache**.
3. Click **Empty Cache** to confirm.

Tracks played in the last hour are kept, so nobody's music stops. The app converts the tracks of a mixtape again when you save it, and those of all mixtapes when the app starts again.

## 🛠️ When the database is damaged

When the library database can't be read, for example after a crash, the app shows **Database Issue Detected**. Click **Reset Database** and confirm: the app deletes the library database and reads the music library again from the start. Your music files and your mixtapes stay as they are.
