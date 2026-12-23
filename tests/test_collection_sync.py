"""Tests for keeping the collection in step with the music folder: resync, and lost file events."""

import json
import logging
import os
import sqlite3
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from musiclib import _extractor
from musiclib._extractor import CollectionExtractor
from musiclib._watcher import add_overflow_listener, remove_overflow_listener
from musiclib.indexing_status import clear_indexing_status, get_indexing_status, set_indexing_status
from musiclib.reader import MusicCollection


def _song(path: Path, title: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-metadata", f"title={title}", "-metadata", "artist=Artist", "-metadata", "album=Album", "-y", str(path)],
        check=True,
    )
    return path


def _titles(extractor: CollectionExtractor) -> dict[str, str]:
    with extractor.get_conn(readonly=True) as conn:
        return {row["path"]: row["title"] for row in conn.execute("SELECT path, title FROM tracks")}


@pytest.fixture
def extractor(tmp_path):
    music = tmp_path / "music"
    _song(music / "Artist" / "Album" / "01 Song.mp3", "Old title")
    _song(music / "Artist" / "Album" / "02 Gone.mp3", "Gone")
    collection = CollectionExtractor(music, tmp_path / "data" / "collection.db")
    collection.rebuild()
    yield collection
    collection.stop()


def test_resync_reads_a_file_again_when_it_changed_on_disk(extractor):
    song = extractor.music_root / "Artist" / "Album" / "01 Song.mp3"
    _song(song, "New title")
    later = time.time() + 10
    os.utime(song, (later, later))

    extractor.resync()

    assert _titles(extractor)["Artist/Album/01 Song.mp3"] == "New title"


def _found(extractor: CollectionExtractor, word: str) -> list[str]:
    """The titles the full-text search finds, read from the tracks as the editor's search does."""
    with extractor.get_conn(readonly=True) as conn:
        rows = conn.execute("SELECT title FROM tracks_fts WHERE tracks_fts MATCH ?", (word,))
        return sorted(row["title"] for row in rows)


def test_the_search_follows_a_file_whose_tags_changed(extractor):
    # An entry left behind for the old tags makes every search that finds it fail (#434)
    song = extractor.music_root / "Artist" / "Album" / "01 Song.mp3"
    _song(song, "New title")
    later = time.time() + 10
    os.utime(song, (later, later))

    extractor.resync()

    assert _found(extractor, "New") == ["New title"]
    assert _found(extractor, "Old") == []
    assert _found(extractor, "Artist") == ["Gone", "New title"]


def test_resync_adds_new_files_and_drops_removed_ones(extractor):
    _song(extractor.music_root / "Artist" / "Album" / "03 New.mp3", "New")
    (extractor.music_root / "Artist" / "Album" / "02 Gone.mp3").unlink()

    extractor.resync()

    assert set(_titles(extractor)) == {"Artist/Album/01 Song.mp3", "Artist/Album/03 New.mp3"}


def _overflow_from_the_kernel() -> list:
    """Reads an inotify queue overflow event the way watchdog reads the kernel's events.

    A real overflow depends on how fast the machine reads compared with how fast files change,
    which differs per machine; this is the event the kernel sends when it happens.
    """
    from watchdog.observers.inotify_c import Inotify, InotifyConstants

    event = struct.pack("iIII", -1, InotifyConstants.IN_Q_OVERFLOW, 0, 0)
    return list(Inotify._parse_event_buffer(event))


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_an_inotify_queue_overflow_is_noticed():
    noticed = []
    listener = lambda: noticed.append(True)  # noqa: E731
    add_overflow_listener(listener)
    try:
        events = _overflow_from_the_kernel()
    finally:
        remove_overflow_listener(listener)

    assert noticed == [True]
    assert [wd for wd, *_ in events] == [-1]


def _wait_for(condition, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return condition()


@pytest.fixture
def quick_resync(monkeypatch, extractor):
    monkeypatch.setattr(_extractor, "OVERFLOW_RESYNC_DELAY", 0.3)
    resyncs = []
    monkeypatch.setattr(extractor, "resync", lambda: resyncs.append(time.monotonic()))
    return extractor, resyncs


def test_a_burst_of_overflows_leads_to_one_resync_once_it_is_over(quick_resync):
    extractor, resyncs = quick_resync

    for _ in range(5):
        extractor._schedule_overflow_resync()

    assert _wait_for(lambda: resyncs)
    time.sleep(_extractor.OVERFLOW_RESYNC_DELAY * 3)
    assert len(resyncs) == 1


def test_the_resync_waits_while_indexing_runs(quick_resync):
    extractor, resyncs = quick_resync
    set_indexing_status(extractor.data_root, "rebuilding", total=10, current=1)

    extractor._schedule_overflow_resync()
    time.sleep(_extractor.OVERFLOW_RESYNC_DELAY * 3)
    assert resyncs == []

    clear_indexing_status(extractor.data_root)
    assert _wait_for(lambda: resyncs)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_monitoring_resyncs_after_file_events_were_lost(quick_resync):
    extractor, resyncs = quick_resync
    extractor.start_monitoring()

    _overflow_from_the_kernel()

    assert _wait_for(lambda: resyncs)


# A status file that outlives its job shows the indexing page for good, and makes the resync
# after lost file events wait forever: on 3 December one stayed at "resyncing" for days.

STALE = {"status": "resyncing", "started_at": "2026-12-03T23:23:51+00:00", "total": -1, "current": 31300}


def _leave_stale_status(data_root: Path) -> None:
    data_root.mkdir(parents=True, exist_ok=True)
    (data_root / "indexing_status.json").write_text(json.dumps(STALE))


def test_a_failed_resync_leaves_no_status_behind(extractor, monkeypatch):
    def broken():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(extractor, "_get_database_paths", broken)

    with pytest.raises(sqlite3.OperationalError):
        extractor.resync()

    assert get_indexing_status(extractor.data_root) is None


def test_a_resync_does_not_take_the_start_time_of_an_old_job(extractor, monkeypatch):
    _leave_stale_status(extractor.data_root)
    seen = []
    database_paths = extractor._get_database_paths

    def watched():
        seen.append(get_indexing_status(extractor.data_root))
        return database_paths()

    monkeypatch.setattr(extractor, "_get_database_paths", watched)
    extractor.resync()

    assert seen[0]["started_at"] != STALE["started_at"]


@pytest.fixture
def indexed_collection(tmp_path):
    """A collection indexed once and then closed, like the app before a restart."""
    music = tmp_path / "music"
    db = tmp_path / "data" / "collection.db"
    _song(music / "Artist" / "Album" / "01 Song.mp3", "Song")
    first = MusicCollection(music, db)
    # Until the first indexing is marked done, a new start would rebuild rather than resync
    assert _wait_for(lambda: first._extractor.is_initial_indexing_done(), timeout=30)
    first.close()
    return music, db


def test_a_status_left_by_a_stopped_job_is_gone_after_a_restart(indexed_collection):
    music, db = indexed_collection
    _leave_stale_status(db.parent)

    collection = MusicCollection(music, db)
    try:
        assert _wait_for(lambda: get_indexing_status(db.parent) is None, timeout=30)
        assert not collection.is_indexing()
    finally:
        collection.close()


def test_right_after_a_start_the_app_says_the_resync_runs(indexed_collection, monkeypatch):
    # Until the job's thread wrote the status, the app said nothing ran and showed the library
    # as it was before it stopped
    music, db = indexed_collection
    go = threading.Event()
    resync = CollectionExtractor.resync

    def held_back(self):
        go.wait(timeout=30)
        resync(self)

    monkeypatch.setattr(CollectionExtractor, "resync", held_back)
    collection = MusicCollection(music, db)
    try:
        status = get_indexing_status(db.parent)
        assert status is not None and status["status"] == "resyncing"
        assert collection.is_indexing()
    finally:
        go.set()
    try:
        assert _wait_for(lambda: get_indexing_status(db.parent) is None, timeout=30)
        assert not collection.is_indexing()
    finally:
        collection.close()


def test_a_startup_job_that_fails_before_it_begins_leaves_no_status(indexed_collection, monkeypatch):
    music, db = indexed_collection

    def broken(self):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(CollectionExtractor, "resync", broken)
    collection = MusicCollection(music, db)
    try:
        assert _wait_for(lambda: get_indexing_status(db.parent) is None, timeout=30)
    finally:
        collection.close()


def test_files_added_while_the_app_was_not_running_are_found_at_its_start(indexed_collection):
    music, db = indexed_collection
    _song(music / "Artist" / "Album" / "02 New.mp3", "New")

    collection = MusicCollection(music, db)
    try:
        assert _wait_for(lambda: collection.count() == 2, timeout=30)
    finally:
        collection.close()


# Watching the collection: only changes count. Watchdog opens every folder when it starts
# watching, and each resync restarts it; when opening counted as an event, a large collection
# overflowed the kernel's queue each time, and every resync led to the next, every 35 seconds.


@pytest.fixture
def watched(extractor):
    extractor.start_monitoring()
    time.sleep(0.5)
    return extractor


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_monitoring_indexes_a_file_added_changed_and_removed(watched):
    song = watched.music_root / "Artist" / "Album" / "03 Live.mp3"

    _song(song, "Live")
    assert _wait_for(lambda: _titles(watched).get("Artist/Album/03 Live.mp3") == "Live", timeout=20)

    _song(song, "Live, again")
    assert _wait_for(lambda: _titles(watched).get("Artist/Album/03 Live.mp3") == "Live, again", timeout=20)

    song.unlink()
    assert _wait_for(lambda: "Artist/Album/03 Live.mp3" not in _titles(watched), timeout=20)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_watching_a_large_collection_loses_no_file_events(tmp_path, monkeypatch):
    monkeypatch.setattr(_extractor, "OVERFLOW_RESYNC_DELAY", 3600)
    music = tmp_path / "music"
    for album in range(8000):
        (music / f"Artist {album // 10}" / f"Album {album}").mkdir(parents=True)
    overflows = []
    listener = lambda: overflows.append(True)  # noqa: E731
    add_overflow_listener(listener)
    collection = CollectionExtractor(music, tmp_path / "data" / "collection.db")
    try:
        collection.start_monitoring()
        with collection._pause_observer():  # as every resync does
            pass
        time.sleep(1)
        assert overflows == []
    finally:
        remove_overflow_listener(listener)
        collection.stop()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_monitoring_follows_a_renamed_file(watched):
    album = watched.music_root / "Artist" / "Album"
    (album / "01 Song.mp3").rename(album / "01 Renamed.mp3")

    assert _wait_for(lambda: set(_titles(watched)) == {"Artist/Album/01 Renamed.mp3", "Artist/Album/02 Gone.mp3"}, timeout=20)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_monitoring_follows_a_renamed_album_folder(watched):
    artist = watched.music_root / "Artist"
    (artist / "Album").rename(artist / "Album (Remastered)")

    assert _wait_for(
        lambda: set(_titles(watched)) == {"Artist/Album (Remastered)/01 Song.mp3", "Artist/Album (Remastered)/02 Gone.mp3"},
        timeout=20,
    )


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_monitoring_indexes_a_download_once_it_gets_its_music_name(watched, tmp_path):
    # Download programs write to a temporary name and rename the file when it is complete.
    album = watched.music_root / "Artist" / "Album"
    partial = _song(tmp_path / "03 Download.mp3", "Download").rename(album / "03 Download.mp3.part")
    time.sleep(1)

    partial.rename(album / "03 Download.mp3")

    assert _wait_for(lambda: _titles(watched).get("Artist/Album/03 Download.mp3") == "Download", timeout=20)


# A resync only removes tracks it knows are gone: a music folder that is not there (yet), seems
# empty, or has a folder that cannot be read says nothing about what was removed.


def test_a_resync_keeps_the_tracks_when_the_music_folder_is_not_there(extractor):
    extractor.music_root.rename(extractor.music_root.with_name("unmounted"))

    extractor.resync()

    assert len(_titles(extractor)) == 2


def test_a_resync_keeps_the_tracks_when_the_music_folder_seems_empty(extractor):
    # As a mount point looks before the disk or share is mounted on it
    album = extractor.music_root / "Artist" / "Album"
    for song in album.iterdir():
        song.unlink()

    extractor.resync()

    assert len(_titles(extractor)) == 2


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0, reason="needs a folder its user cannot read")
def test_a_resync_keeps_the_tracks_in_a_folder_it_cannot_read(extractor):
    _song(extractor.music_root / "Other" / "Album" / "01 Other.mp3", "Other")
    extractor.resync()
    locked = extractor.music_root / "Artist"
    locked.chmod(0)
    try:
        extractor.resync()
    finally:
        locked.chmod(0o755)

    assert len(_titles(extractor)) == 3


def test_two_resyncs_asked_for_at_once_run_one_after_the_other(extractor, monkeypatch):
    running = []
    overlaps = []
    queue_file_operations = extractor._queue_file_operations

    def slow(*args, **kwargs):
        running.append(True)
        overlaps.append(len(running) > 1)
        time.sleep(0.5)
        running.pop()
        return queue_file_operations(*args, **kwargs)

    monkeypatch.setattr(extractor, "_queue_file_operations", slow)
    threads = [threading.Thread(target=extractor.resync) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert overlaps == [False, False]


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="inotify is Linux only")
def test_a_file_added_while_a_resync_scans_is_not_missed(watched, monkeypatch):
    added = watched.music_root / "Artist" / "Album" / "03 During.mp3"
    database_paths = watched._get_database_paths

    def add_after_the_scan():
        _song(added, "During")
        return database_paths()

    monkeypatch.setattr(watched, "_get_database_paths", add_after_the_scan)
    watched.resync()

    assert _wait_for(lambda: _titles(watched).get("Artist/Album/03 During.mp3") == "During", timeout=20)


def test_opening_an_emptied_collection_does_not_wait_for_a_rebuild(indexed_collection):
    music, db = indexed_collection
    with sqlite3.connect(db) as conn:
        conn.execute("DELETE FROM tracks")

    started = time.monotonic()
    collection = MusicCollection(music, db)
    try:
        assert time.monotonic() - started < 3
    finally:
        collection.close()


cannot_lock = pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0, reason="needs a file its user cannot read"
)


@cannot_lock
def test_a_file_it_cannot_read_is_left_out_and_named_in_the_log(tmp_path, caplog):
    # It wouldn't play: a track in the search that can't be added to a mixtape
    music = tmp_path / "music"
    _song(music / "Artist" / "Album" / "01 Song.mp3", "Song")
    locked = _song(music / "Artist" / "Album" / "02 Locked.mp3", "Locked")
    locked.chmod(0)
    collection = CollectionExtractor(music, tmp_path / "data" / "collection.db", logging.getLogger("unreadable"))
    try:
        with caplog.at_level(logging.WARNING, logger="unreadable"):
            collection.rebuild()
        titles = _titles(collection)
    finally:
        locked.chmod(0o644)
        collection.stop()

    assert set(titles) == {"Artist/Album/01 Song.mp3"}
    assert any(str(locked) in record.getMessage() for record in caplog.records)


@cannot_lock
def test_a_file_that_can_no_longer_be_read_leaves_the_library_when_it_changes(extractor):
    song = extractor.music_root / "Artist" / "Album" / "01 Song.mp3"
    later = time.time() + 10
    os.utime(song, (later, later))
    song.chmod(0)
    try:
        extractor.resync()
        titles = _titles(extractor)
    finally:
        song.chmod(0o644)

    assert set(titles) == {"Artist/Album/02 Gone.mp3"}


def test_a_file_whose_tags_cannot_be_read_is_kept_under_its_name(extractor):
    # It opens, so it may well play: only the tags are lost
    broken = extractor.music_root / "Artist" / "Album" / "03 Broken.mp3"
    broken.write_bytes(b"not an mp3 file at all")

    extractor.resync()

    assert _titles(extractor)["Artist/Album/03 Broken.mp3"] == "03 Broken"


# The layout of the library database: a version that changes it makes the database again from
# the music, so an update needs no Reset Database of the owner's


def _user_version(db: Path) -> int:
    with sqlite3.connect(db) as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


def test_a_new_library_database_has_the_layout_of_this_version(extractor):
    assert _user_version(extractor.db_path) == _extractor.SCHEMA_VERSION


def test_a_library_database_from_before_the_layout_was_kept_is_kept(extractor):
    # Every install before 1.0 has one: an update must not index the whole music folder again
    extractor.stop()
    with sqlite3.connect(extractor.db_path) as conn:
        conn.execute("PRAGMA user_version = 0")

    reopened = CollectionExtractor(extractor.music_root, extractor.db_path)
    try:
        assert len(_titles(reopened)) == 2
        assert reopened.is_initial_indexing_done()
        assert _user_version(reopened.db_path) == _extractor.SCHEMA_VERSION
    finally:
        reopened.stop()


@pytest.mark.parametrize("version", [0, 1])
def test_a_search_index_with_entries_left_behind_is_made_again(extractor, version):
    # Up to v1.0.0 a changed file left its old entry in the search index (#434)
    extractor.stop()
    with sqlite3.connect(extractor.db_path) as conn:
        conn.execute("INSERT INTO tracks_fts(rowid, artist, title) VALUES (999, 'Artist', 'Left behind')")
        conn.execute(f"PRAGMA user_version = {version}")

    reopened = CollectionExtractor(extractor.music_root, extractor.db_path)
    try:
        assert _found(reopened, "Artist") == ["Gone", "Old title"]
        assert _found(reopened, "behind") == []
        # The tracks are kept, so the music folder isn't indexed again
        assert reopened.is_initial_indexing_done()
        assert _user_version(reopened.db_path) == _extractor.SCHEMA_VERSION
    finally:
        reopened.stop()


def test_a_library_database_of_another_layout_is_made_again(extractor):
    extractor.stop()
    with sqlite3.connect(extractor.db_path) as conn:
        conn.execute(f"PRAGMA user_version = {_extractor.SCHEMA_VERSION + 1}")

    reopened = CollectionExtractor(extractor.music_root, extractor.db_path)
    try:
        assert _titles(reopened) == {}
        # So the app indexes the music folder from scratch at its start
        assert not reopened.is_initial_indexing_done()
        assert _user_version(reopened.db_path) == _extractor.SCHEMA_VERSION
    finally:
        reopened.stop()
