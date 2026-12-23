"""The audio cache stays within its limit: what goes, what stays, and what isn't made."""

import json
import os
import subprocess
import time
from pathlib import Path

import pytest

from audio_cache import AudioCache, CacheWorker, schedule_mixtape_caching
from audio_cache.audio_cache import IN_USE
from config.config import _gigabytes

KB = 1024


def _version(cache: AudioCache, name: str, kilobytes: int, sent_hours_ago: float | None) -> Path:
    """A version of the given size, made four days ago, and sent a while ago or never (None)."""
    path = cache.cache_dir / f"{name}.mp3"
    path.write_bytes(b"x" * kilobytes * KB)
    made = time.time() - 4 * 86_400
    os.utime(path, (made if sent_hours_ago is None else time.time() - sent_hours_ago * 3600, made))
    return path


def _names(cache: AudioCache) -> set[str]:
    return {path.stem for path in cache.cache_dir.iterdir()}


@pytest.fixture
def tracks(tmp_path) -> list[Path]:
    """Four tracks of ten seconds: a version at Medium takes about 240 KB."""
    paths = []
    for number in range(4):
        path = tmp_path / "music" / f"{number}.flac"
        path.parent.mkdir(exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency={300 + number}:duration=10",
             "-ac", "2", str(path)],
            check=True,
        )  # fmt: skip
        paths.append(path)
    return paths


def _cache(tmp_path, kilobytes: int | None) -> AudioCache:
    return AudioCache(tmp_path / "cache", max_bytes=kilobytes and kilobytes * KB)


def _made(cache: AudioCache, tracks: list[Path]) -> list[int]:
    return [number for number, track in enumerate(tracks) if cache.is_cached(track, "medium")]


# -- What goes ---------------------------------------------------------------------------------


def test_the_versions_used_longest_ago_go_first(tmp_path):
    cache = _cache(tmp_path, 250)
    for name, hours in {"yesterday": 24, "last-week": 170, "never-sent": None, "today": 5}.items():
        _version(cache, name, 100, hours)

    cache.trim()

    assert _names(cache) == {"yesterday", "today"}


def test_a_version_being_listened_to_stays(tmp_path):
    cache = _cache(tmp_path, 50)
    _version(cache, "playing", 100, 0.5)
    _version(cache, "old", 100, 30)

    cache.trim()

    assert _names(cache) == {"playing"}


def test_without_a_limit_nothing_goes(tmp_path):
    cache = _cache(tmp_path, None)
    _version(cache, "old", 100, 1000)

    cache.trim()

    assert _names(cache) == {"old"}


def test_what_an_interrupted_job_left_goes_too(tmp_path):
    cache = _cache(tmp_path, 100)
    for name, age in {"left.part": 7200, "writing.part": 10}.items():
        (cache.cache_dir / name).write_bytes(b"x")
        os.utime(cache.cache_dir / name, (time.time() - age,) * 2)

    cache.trim()

    assert _names(cache) == {"writing"}


def test_emptying_the_cache_keeps_what_someone_listens_to(tmp_path):
    cache = _cache(tmp_path, None)
    _version(cache, "playing", 1, 0.5)
    _version(cache, "old", 1, 30)

    assert cache.clear_cache() == 1
    assert _names(cache) == {"playing"}


# -- Last use ----------------------------------------------------------------------------------


def test_sending_a_version_counts_as_using_it(app, client, tracks):
    music = Path(app.config["MUSIC_ROOT"]) / "limit.flac"
    music.write_bytes(tracks[0].read_bytes())
    mixtape = Path(app.config["MIXTAPE_DIR"]) / "limit.json"
    mixtape.write_text(json.dumps({"title": "Limit", "tracks": [{"path": "limit.flac"}]}))
    cache = AudioCache(app.config["AUDIO_CACHE_DIR"])
    made = cache.transcode_file(music, "medium")
    try:
        before = made.stat()
        assert not cache._in_use(before)

        client.get("/play/limit.flac?quality=medium", headers={"Range": "bytes=0-99"})

        after = made.stat()
        assert cache._in_use(after)
        # Its time of change tells whether it is newer than the track, so that stays
        assert after.st_mtime_ns == before.st_mtime_ns
    finally:
        for path in (music, mixtape, made):
            path.unlink()


def test_a_version_is_free_to_go_an_hour_after_it_was_sent(tmp_path):
    cache = _cache(tmp_path, None)
    path = _version(cache, "sent", 1, IN_USE / 3600 + 0.1)
    assert not cache._in_use(path.stat())

    cache.mark_used(path)

    assert cache._in_use(path.stat())


# -- Making versions ahead ---------------------------------------------------------------------


def test_a_saved_mixtape_takes_the_room_of_versions_used_longest_ago(tmp_path, tracks):
    cache = _cache(tmp_path, 800)
    _version(cache, "old", 300, 300)
    _version(cache, "recent", 300, 3)

    schedule_mixtape_caching([{"path": track.name} for track in tracks[:2]], tracks[0].parent, cache)

    assert _made(cache, tracks) == [0, 1]
    assert "old" not in _names(cache) and "recent" in _names(cache)
    assert cache.get_cache_size() <= cache.max_bytes


def test_a_mixtape_larger_than_the_cache_is_made_for_as_far_as_it_fits(tmp_path, tracks):
    cache = _cache(tmp_path, 550)

    results = schedule_mixtape_caching([{"path": track.name} for track in tracks], tracks[0].parent, cache)

    # Two fit, and none of the mixtape's own is removed for another
    assert len(_made(cache, tracks)) == 2
    assert sorted(str(made["medium"]) for made in results.values()) == ["None", "None", "True", "True"]
    assert cache.get_cache_size() <= cache.max_bytes


def test_nothing_is_removed_when_that_would_not_make_enough_room(tmp_path, tracks):
    cache = _cache(tmp_path, 200)
    _version(cache, "old", 100, 300)

    schedule_mixtape_caching([{"path": tracks[0].name}], tracks[0].parent, cache)

    assert _names(cache) == {"old"}


def test_each_start_leaves_a_full_cache_as_it_is(tmp_path, tracks):
    cache = _cache(tmp_path, 550)
    worker = CacheWorker(cache)

    worker.regenerate_outdated_cache(tracks, ["medium"])
    first = {path.name: path.stat().st_mtime_ns for path in cache.cache_dir.iterdir()}
    worker.regenerate_outdated_cache(tracks, ["medium"])

    assert _made(cache, tracks) == [0, 1]
    assert {path.name: path.stat().st_mtime_ns for path in cache.cache_dir.iterdir()} == first


def test_a_start_removes_versions_of_no_mixtape_for_those_of_one(tmp_path, tracks):
    cache = _cache(tmp_path, 300)
    _version(cache, "of-a-deleted-mixtape", 200, 2)

    CacheWorker(cache).regenerate_outdated_cache(tracks[:1], ["medium"])

    assert _made(cache, tracks) == [0]
    assert "of-a-deleted-mixtape" not in _names(cache)


def test_a_lowered_limit_counts_at_the_next_start(tmp_path, tracks):
    CacheWorker(_cache(tmp_path, None)).regenerate_outdated_cache(tracks, ["medium"])
    cache = _cache(tmp_path, 300)

    CacheWorker(cache).regenerate_outdated_cache(tracks, ["medium"])

    assert len(_made(cache, tracks)) == 1
    assert cache.get_cache_size() <= cache.max_bytes


# -- The setting and the dialog ----------------------------------------------------------------


@pytest.mark.parametrize("value, size", [("", None), ("0", None), ("20", 20 * 1024**3), ("0.5", 512 * 1024**2)])
def test_the_setting_is_in_gigabytes(monkeypatch, value, size):
    monkeypatch.setenv("AUDIO_CACHE_MAX_GB", value)
    assert _gigabytes("AUDIO_CACHE_MAX_GB") == size


@pytest.mark.parametrize("value", ["20GB", "-1", "nan", "inf"])
def test_a_setting_that_is_no_size_stops_the_app_with_a_reason(monkeypatch, value):
    monkeypatch.setenv("AUDIO_CACHE_MAX_GB", value)
    with pytest.raises(ValueError, match="AUDIO_CACHE_MAX_GB is a number of gigabytes"):
        _gigabytes("AUDIO_CACHE_MAX_GB")


def test_the_dialog_gets_the_size_and_the_limit(app, owner, monkeypatch):
    assert owner.get("/play/admin/cache/stats").get_json()["max_size_bytes"] is None

    monkeypatch.setitem(app.config, "AUDIO_CACHE_MAX_BYTES", 5 * 1024**3)
    stats = owner.get("/play/admin/cache/stats").get_json()
    assert stats["max_size_bytes"] == 5 * 1024**3
    assert stats["cache_size_bytes"] >= 0
