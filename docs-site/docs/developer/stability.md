---
icon: lucide/badge-check
---

# What Stays Stable

What an update of Mixtape Society doesn't break, from version 1.0 on: the links a listener got, your mixtapes and backups, and the settings your install runs with. This page is for whoever runs the app or builds on it. What is on it changes only in a new major version, and then with update notes in the [changelog](../project/changelog.md) that say what to do.

## 🔗 The addresses listeners get {#addresses}

A mixtape's link is in someone's messages, and its QR code may be printed on a card. These keep working:

| Address | What it is |
| ------- | ---------- |
| `/play/share/<slug>` | The share link |
| `/play/share/<slug>#track=<number>` | The share link, opened at the track in that place; the first is 1 |
| `/play/gift-playful/<slug>`, `/play/gift-elegant/<slug>` | The gift links, with `to`, `from` and `note` in the query |
| `/play/embed/<slug>` | The embedded player, as the code from the **Embed** tab puts it in a page |
| `/play/share/<slug>/playlist.m3u8` | The playlist for another player |
| `/play/<path>` | A track, by its path in the music folder, as the playlist names it |

- A mixtape's slug, once made, stays when the title changes (see [D6](../project/decisions.md#d6)).
- A track address keeps working as long as the file stays where it is in the music folder. A playlist saved in another player names the tracks this way.
- Whether a listener may open an address is up to you, as before: a mixtape that isn't shared answers that it is no longer shared (see [Sharing](mixtape-system/sharing.md#routes)).

## 💾 Your mixtapes and backups {#data}

- The mixtape files: `<slug>.json` in `mixtapes/` in the data folder, and their covers in `mixtapes/covers/`. A version that changes how a mixtape is stored still reads the files of earlier versions. The upgrade test opens the data of every release from v0.11.0 on and checks that every mixtape still opens and plays (see [Testing](../project/contributing.md#-testing)).
- The backup: a `.zip` from **Download backup** made by any release from v0.11.0 on can be restored (see [Backup & Export](../user/creators/backup.md)).
- The gift preferences: `preferences.json` in the data folder.

## ⚙️ The settings {#settings}

The environment variables `PASSWORD`, `APP_ENV`, `MUSIC_ROOT`, `DATA_ROOT`, `LOG_LEVEL`, `AUDIO_CACHE_MAX_GB`, `WIKIPEDIA_LANGUAGE`, `SESSION_COOKIE_SECURE` and `TRUSTED_PROXIES` keep their names and meaning (see [Settings](../user/creators/installation.md#settings)). Any version may add a new one, which then has a default, so an install keeps running without it.

`APP_VERSION` and `HELP_DIR`, which the Docker image sets, and `FLASK_DEBUG`, for development, aren't settings of yours and aren't on this list.

## 🔄 What may change in any version {#not-stable}

- The library database (`collection.db`) and the caches in the data folder. The app makes them from the music folder. When a version changes the layout of the library database, the app sees it at its start, deletes the database and indexes the music folder again, without a step of yours (see [Loading & Indexing](music-collection/loading.md#database)).
- The addresses the pages call themselves, such as the QR codes (`/qr/...`), the manifest, the home-screen icons and `offline.json`. A printed QR code holds the share or gift link, not the QR address.
- Your own pages, the editor and **My Mixtapes**, and their addresses.
- The look of the pages, and the log.
- The Python code: Mixtape Society is an application, not a library to build on.
