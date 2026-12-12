---
icon: lucide/gauge
---

# Quality & Caching

![Cache](../../../images/cache.png){ align=right width="90" }

The qualities the stream route offers, which file it sends for each, and how the versions it sends are made. What the listener chooses and hears is on [Player Guide](../../../user/recipients/player.md); how the cache stores and makes its files is on [Audio Caching System](server-cache-system.md).

## 🎚️ Qualities {#qualities}

The player asks for a quality with `?quality=` on the track's address (see [Player Controls](../frontend/player-controls.md#quality)). The levels are in `QUALITY_SETTINGS` in `src/audio_cache/audio_cache.py`:

| Quality | What the server sends |
| --- | --- |
| `high` | MP3 at 256 kbit/s |
| `medium` | MP3 at 192 kbit/s; also for no quality or one it doesn't know |
| `low` | MP3 at 128 kbit/s |
| `cassette` | MP3 at 192 kbit/s with the sound of a cassette, for the player's cassette mode |
| `original` | The file as it is in the collection |

A lossy file is never made at a higher bitrate than it has, since that would make it larger without sounding better; a lossless file (FLAC, WAV, AIFF, APE, ALAC) gets the quality's bitrate. The cassette version is always made at 192 kbit/s, whatever the source.

## 📤 Which file is sent {#serving}

`play.stream_audio` sends, for any quality but `original`, the version made for that quality when one exists and is newer than the file in the collection. Otherwise it sends the original and logs a warning. For `cassette` without a version it sends what `medium` would, without the tape sound and with `Cache-Control: no-store`, so the browser doesn't keep it under the cassette address. How it answers parts of a file is on [Range Requests](range-requests.md).

## 🛠️ When versions are made {#making}

When a mixtape is saved, the editor starts making the versions for its tracks in the background, at the qualities in `AUDIO_CACHE_PRECACHE_QUALITIES`: every quality but `original`, per track in the order `medium`, `cassette`, `high`, `low`. It reports its progress to the editor (see [Editor Backend API](../../mixtape-system/editor-api.md#progress)). At startup, the app makes those versions for tracks of saved mixtapes that lack one, one file at a time.

## 🔊 Even volume {#even-volume}

Every version is made at the same loudness. `AudioCache.measure_loudness()` measures a track (EBU R128), and the whole track is moved up or down by one amount to −16 LUFS, so its own dynamics stay as they are. A quiet track is raised no further than leaves its loudest peak at −1 dBTP, so it never clips. A measurement is kept for as long as the file stays the same. Versions made at the even level carry `_even` in their name; an older version without it is made again. The original is sent as it is.

## 📼 Cassette sound {#cassette}

The cassette version runs an ffmpeg filter for the sound of a TDK D90 tape: hiss, wow and flutter, the narrower range of tape, and its tone. It comes from Audio Cassette Simulation by Aleksandr Romanov, under the MIT licence (`src/audio_cache/cassette-simulation-LICENSE.txt`). The level is set first, so the tape sound comes on top of a track as loud as the others.

## 🧹 Admin endpoints {#admin-endpoints}

Both need a login.

| Route | What it does |
| --- | --- |
| `GET /play/admin/cache/stats` | The cache's size in bytes and MB, and its number of MP3 files |
| `POST /play/admin/cache/clear` | Removes cached files, or with `?older_than_days=` only older ones, and says how many |

## ⚠️ Known gaps {#gaps}

- `AUDIO_CACHE_ENABLED`, `AUDIO_CACHE_DEFAULT_QUALITY` and `AUDIO_CACHE_MAX_WORKERS` in `src/config/config.py` aren't read anywhere.

## 🧪 Tests {#tests}

- `tests/test_even_volume.py`: the even level, the original left as it is, and a lossy track not made larger.
- `tests/test_qualities.py`: every quality but `original` is made, `medium` and `cassette` first, and High and Low play the version made for them.
- `tests/test_cassette.py`: the cassette version, the stand-in until it is made, files still being written, and making missing versions at startup.
- `tests/test_security.py`: the admin endpoints need a login.
