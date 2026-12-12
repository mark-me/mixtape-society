---
icon: lucide/radio
---

# Audio Streaming

![Audio](../../../images/player.png){ align=right width="90" }

The route that sends a track: `play.stream_audio` in `src/routes/play.py`, at `GET /play/<path>`, where the path is the track's place in the music collection. The other routes of the `play` blueprint, for the player page, the playlist, the offline list and the manifest, are on [Sharing](../../mixtape-system/sharing.md#routes).

## 🔑 Who may stream what {#access}

Without a login, only tracks in a mixtape that is shared now can be streamed (`mixtape_manager.shared_track_paths()`). Any other file in the collection gets `404`, the same answer as a file that doesn't exist, so a visitor can't tell which files are there. The owner, logged in, can stream any file in the collection, as the editor does to preview tracks.

## 🔒 The path {#path}

`_resolve_and_validate_path()` resolves the path with `os.path.realpath`, which follows `..` and symbolic links, and only then checks that the result lies inside `MUSIC_ROOT`. A path that leads outside, also for the owner, gets `403`; a path inside that is not a file gets `404`.

## 📤 The answer {#answer}

The route picks the file for the quality asked for (see [Quality & Caching](quality-caching.md#serving)) and sends it with `send_file`, which also answers range requests (see [Range Requests](range-requests.md)). The type comes from Python's `mimetypes`, with `audio/flac`, `audio/mp4`, `audio/aac` and `audio/ogg` added for their extensions, and a fallback table for formats `mimetypes` doesn't know.

Every answer carries:

- `Accept-Ranges: bytes` and an ETag;
- `Access-Control-Allow-Origin: *` and the exposed headers a Chromecast needs (see [Chromecast](../../device-integration/chromecast/index.md#server));
- `Cache-Control: public, max-age=3600`, or `no-store` for the medium stand-in sent until a track's cassette version is made.

The route logs a warning when it sends an original because the version for the quality isn't made yet, and when it sends that stand-in.

## 🧪 Tests {#tests}

- `tests/test_streaming_access.py`: streaming without a login only for tracks in a shared mixtape, the same `404` for files that don't exist, the owner streaming any track, and no path or link leading outside the collection.
- `tests/test_streaming.py`: the whole track and parts of it.
- `tests/test_cassette.py`: the cassette version and its stand-in.
