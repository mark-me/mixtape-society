---
icon: lucide/hard-drive
---

# Audio Caching System

![Audio cache](../../../images/cache.png){ align=right width="90" }

How the versions of tracks that the server streams are made and stored: `AudioCache` in `src/audio_cache/audio_cache.py` and `CacheWorker` in `src/audio_cache/cache_worker.py`. Which quality gets which version, the even volume and the cassette sound are on [Quality & Caching](quality-caching.md).

## 🗂️ The cache {#cache}

The versions are kept in `AUDIO_CACHE_DIR`, which is `DATA_ROOT/cache/audio`. A version is named `<hash>_<quality>_<bitrate>_even.mp3`, where `<hash>` is the MD5 of the original's absolute path and `<bitrate>` is the quality's (`192k` for `medium`). The name keeps the quality's bitrate when a lossy track is made at its own, lower one. Because the name comes from the absolute path, moving the music folder makes every version miss until it is made again.

A version counts as made (`is_cached`) when its file exists and is newer than the original, so a changed track is made again. `src/audio_cache/debug_cache.py` prints the name a track's version should have: `python src/audio_cache/debug_cache.py <MUSIC_ROOT> <path in the music folder> <AUDIO_CACHE_DIR>`.

## 🛠️ Making a version {#making}

`transcode_file(path, quality)` makes one version with ffmpeg: the first audio stream, raised or lowered to the even level, at 44.1 kHz in stereo (the cassette version runs its own filter instead), at the bitrate, with the tags copied as ID3v2.3. It writes to a temporary `.part` file and moves it into place when complete, so a file still being written is never served, and two jobs making the same version don't write into each other's. When ffmpeg fails, the error is logged and raised. ffmpeg must be installed on the server; the Docker image has it.

## ⏱️ When versions are made {#when}

- **When a mixtape is saved**, if `AUDIO_CACHE_PRECACHE_ON_UPLOAD` is on (it is by default). The editor route starts a thread that calls `schedule_mixtape_caching()`: the tracks that exist are made at the qualities in `AUDIO_CACHE_PRECACHE_QUALITIES` by `CacheWorker.cache_mixtape_async()`, four tracks at a time. Its progress goes to the editor as Server-Sent Events, through `ProgressTracker` and `ProgressCallback` in `src/audio_cache/progress_tracker.py`; the stream is on [Editor Backend API](../../mixtape-system/editor-api.md#progress).
- **At startup**, `create_app()` starts a thread with `CacheWorker.regenerate_outdated_cache()` for the tracks of all saved mixtapes: every version that is missing or older than its track is made, one at a time, so playback keeps the server's attention.

## 📏 Staying within a limit {#limit}

With `AUDIO_CACHE_MAX_GB` set, `AudioCache` keeps the versions within that size. Without it, none of this runs.

- **Last use** is the access time of a version, which `mark_used()` sets when the stream route sends it, as many systems don't keep it themselves. It leaves the time of change alone, since that tells whether the version is newer than its track. A backup program that reads the files can change access times; the order in which versions go is then less exact.
- **Before a version is made**, `room_for()` works out its size from the bitrate and the length of the track, and removes the versions used longest ago until it fits. When removing all it may would not be enough, it removes nothing and the version isn't made. The room stays reserved while ffmpeg runs, as four tracks are made at a time.
- **What stays**: the versions of the tracks being made for, and a version sent in the last hour (`IN_USE`), as the rest of a track someone listens to would come from another file.
- **For a saved mixtape**, those tracks are the mixtape's own, so it takes the room of others. **At startup** they are those of all mixtapes, so only versions of no mixtape make room, and the job stops when the cache is full. Otherwise each start would remove some and make them again.
- `trim()` brings the cache back within the limit at startup, for a limit that was lowered, and after a save.

## 🧹 Clearing {#clearing}

`clear_cache()` deletes every version, or with `older_than_days` only older ones, but not one sent in the last hour; `.part` files left by a stopped job go once they are an hour old. `get_cache_size()` adds up the files. The **Collection** dialog (`static/js/base/collectionStats.js`) uses both, through the [admin endpoints](quality-caching.md#admin-endpoints).

## 🧪 Tests {#tests}

`tests/test_even_volume.py` and `tests/test_cassette.py` make versions with ffmpeg: the level, the bitrate, the temporary files, and making missing versions at startup. `tests/test_audio_cache_limit.py` covers the limit: what goes first, what stays, and what isn't made. `tests/browser/test_audio_cache.py` empties the cache from the dialog.

## 🔌 API {#api}

### ::: src.audio_cache.audio_cache.AudioCache

### ::: src.audio_cache.cache_worker.CacheWorker

### ::: src.audio_cache.cache_worker.schedule_mixtape_caching

### ::: src.audio_cache.progress_tracker.ProgressTracker

### ::: src.audio_cache.progress_tracker.ProgressCallback
