"""Tests for taking mixtapes out and back in: a backup of all of them, and an M3U playlist of one."""

import io
import json
import os
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from mixtape_manager import MixtapeManager
from mixtape_manager.portability import (
    MAX_TOTAL_BYTES,
    BackupError,
    m3u_playlist,
    restore_backup,
    write_backup,
)
from preferences import PreferencesManager

DEFAULTS = PreferencesManager.DEFAULT_PREFERENCES


def _jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(out, "JPEG")
    return out.getvalue()


def _mixtape(manager: MixtapeManager, slug: str, title: str, paths=("A/01.flac",), cover=True) -> None:
    data = {"title": title, "tracks": [{"path": p} for p in paths], "liner_notes": "Notes", "cover": None}
    if cover:
        (manager.path_cover / f"{slug}.jpg").write_bytes(_jpeg())
        data["cover"] = f"covers/{slug}.jpg"
    (manager.path_mixtapes / f"{slug}.json").write_text(json.dumps(data))


def _server(root: Path) -> tuple[MixtapeManager, Path]:
    root.mkdir()
    return MixtapeManager(path_mixtapes=root / "mixtapes", collection=None), root / "preferences.json"


def _backup(manager: MixtapeManager, preferences: Path) -> io.BytesIO:
    archive = io.BytesIO()
    write_backup(manager, preferences, archive, "0.9.5")
    archive.seek(0)
    return archive


def _zip(entries: dict[str, bytes | str], manifest: dict | None = None) -> io.BytesIO:
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("backup.json", json.dumps(manifest or {"format": "mixtape-society-backup", "version": 1}))
        for name, data in entries.items():
            z.writestr(name, data)
    archive.seek(0)
    return archive


def test_a_backup_restored_on_another_server_gives_the_same_mixtapes(tmp_path):
    old, old_prefs = _server(tmp_path / "old")
    _mixtape(old, "summer", "Summer")
    _mixtape(old, "winter", "Winter", cover=False)
    old_prefs.write_text(json.dumps({**DEFAULTS, "creator_name": "Mark"}))
    new, new_prefs = _server(tmp_path / "new")

    result = restore_backup(new, new_prefs, DEFAULTS, _backup(old, old_prefs), lambda path: True)

    assert sorted(result.restored) == ["Summer", "Winter"]
    assert result.skipped == result.invalid == []
    assert result.missing_tracks == {}
    for name in ("summer.json", "winter.json", "covers/summer.jpg"):
        assert (new.path_mixtapes / name).read_bytes() == (old.path_mixtapes / name).read_bytes()
    assert result.preferences_restored
    assert json.loads(new_prefs.read_text())["creator_name"] == "Mark"


def test_restoring_never_overwrites_a_mixtape(tmp_path):
    old, prefs = _server(tmp_path / "old")
    _mixtape(old, "summer", "Summer from the backup")
    new, new_prefs = _server(tmp_path / "new")
    _mixtape(new, "summer", "Summer as it is now", cover=False)
    before = (new.path_mixtapes / "summer.json").read_bytes()

    result = restore_backup(new, new_prefs, DEFAULTS, _backup(old, prefs), None)

    assert result.restored == []
    assert result.skipped == ["Summer from the backup"]
    assert (new.path_mixtapes / "summer.json").read_bytes() == before
    assert not (new.path_cover / "summer.jpg").exists()


def test_tracks_this_library_does_not_have_are_listed(tmp_path):
    old, prefs = _server(tmp_path / "old")
    _mixtape(old, "summer", "Summer", paths=("A/01.flac", "B/02.flac", "C/03.flac"))
    new, new_prefs = _server(tmp_path / "new")

    result = restore_backup(new, new_prefs, DEFAULTS, _backup(old, prefs), lambda path: path == "A/01.flac")

    assert result.missing_tracks == {"Summer": ["B/02.flac", "C/03.flac"]}


def test_without_the_library_the_tracks_are_not_checked(tmp_path):
    old, prefs = _server(tmp_path / "old")
    _mixtape(old, "summer", "Summer")
    new, new_prefs = _server(tmp_path / "new")

    result = restore_backup(new, new_prefs, DEFAULTS, _backup(old, prefs), None)

    assert result.restored == ["Summer"]
    assert not result.tracks_checked
    assert result.missing_tracks == {}


@pytest.mark.parametrize(
    "name",
    ["../escape.json", "/abs.json", "mixtapes/../escape.json", "mixtapes/sub/x.json", "mixtapes/.hidden.json"],
)
def test_an_entry_that_names_another_place_is_left_out(tmp_path, name):
    new, prefs = _server(tmp_path / "new")
    mixtape = json.dumps({"title": "Escape", "tracks": [{"path": "A/01.flac"}]})

    result = restore_backup(new, prefs, DEFAULTS, _zip({name: mixtape}), None)

    assert result.restored == []
    assert not (tmp_path / "escape.json").exists()
    assert not (tmp_path / "new" / "escape.json").exists()
    assert sorted(p.name for p in new.path_mixtapes.glob("*.json")) == []


@pytest.mark.parametrize(
    "mixtape",
    [
        "not json",
        json.dumps(["a list"]),
        json.dumps({"title": "No tracks"}),
        json.dumps({"title": "Outside", "tracks": [{"path": "../../etc/passwd"}]}),
        json.dumps({"title": "Absolute", "tracks": [{"path": "/etc/passwd"}]}),
    ],
)
def test_a_file_that_is_not_a_mixtape_is_left_out(tmp_path, mixtape):
    new, prefs = _server(tmp_path / "new")

    result = restore_backup(new, prefs, DEFAULTS, _zip({"mixtapes/odd.json": mixtape}), None)

    assert result.invalid == ["mixtapes/odd.json"]
    assert not (new.path_mixtapes / "odd.json").exists()


def test_a_cover_that_is_not_a_picture_is_left_out(tmp_path):
    new, prefs = _server(tmp_path / "new")
    mixtape = json.dumps({"title": "Summer", "tracks": [{"path": "A/01.flac"}], "cover": "covers/summer.jpg"})

    result = restore_backup(
        new, prefs, DEFAULTS, _zip({"mixtapes/summer.json": mixtape, "mixtapes/covers/summer.jpg": b"<script>"}), None
    )

    assert result.restored == ["Summer"]
    assert not (new.path_cover / "summer.jpg").exists()
    assert json.loads((new.path_mixtapes / "summer.json").read_text())["cover"] is None


def _damaged(archive: io.BytesIO, name: str) -> io.BytesIO:
    """The backup with one file's bytes changed, so its check sum no longer matches."""
    data = bytearray(archive.getvalue())
    with zipfile.ZipFile(io.BytesIO(bytes(data))) as z:
        info = z.getinfo(name)
    # The file's bytes start after its local header: 30 bytes, its name and its extra field
    start = info.header_offset + 30 + len(info.filename.encode()) + len(info.extra)
    data[start] ^= 0xFF
    return io.BytesIO(bytes(data))


@pytest.mark.parametrize("compression", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_a_damaged_mixtape_is_left_out_and_the_rest_restored(tmp_path, compression):
    new, prefs = _server(tmp_path / "new")
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression) as z:
        z.writestr("backup.json", json.dumps({"format": "mixtape-society-backup", "version": 1}))
        for slug in ("autumn", "summer"):
            z.writestr(f"mixtapes/{slug}.json", json.dumps({"title": slug.title(), "tracks": [{"path": "A/01.flac"}]}))

    result = restore_backup(new, prefs, DEFAULTS, _damaged(archive, "mixtapes/autumn.json"), None)

    assert result.invalid == ["mixtapes/autumn.json"]
    assert result.restored == ["Summer"]
    assert not (new.path_mixtapes / "autumn.json").exists()


def test_a_damaged_cover_is_left_out(tmp_path):
    new, prefs = _server(tmp_path / "new")
    mixtape = json.dumps({"title": "Summer", "tracks": [{"path": "A/01.flac"}], "cover": "covers/summer.jpg"})
    archive = _zip({"mixtapes/summer.json": mixtape, "mixtapes/covers/summer.jpg": _jpeg()})

    result = restore_backup(new, prefs, DEFAULTS, _damaged(archive, "mixtapes/covers/summer.jpg"), None)

    assert result.restored == ["Summer"]
    assert not (new.path_cover / "summer.jpg").exists()


def test_a_backup_with_a_damaged_description_is_refused(tmp_path):
    new, prefs = _server(tmp_path / "new")

    with pytest.raises(BackupError, match="This backup is damaged"):
        restore_backup(new, prefs, DEFAULTS, _damaged(_zip({}), "backup.json"), None)


@pytest.mark.parametrize(
    ("archive", "message"),
    [
        (io.BytesIO(b"not a zip"), "not a .zip"),
        (_zip({}, manifest={"format": "something-else", "version": 1}), "not a Mixtape Society backup"),
        (_zip({}, manifest={"format": "mixtape-society-backup", "version": 99}), "newer version"),
    ],
)
def test_a_file_that_is_not_a_backup_is_refused(tmp_path, archive, message):
    new, prefs = _server(tmp_path / "new")

    with pytest.raises(BackupError, match=message):
        restore_backup(new, prefs, DEFAULTS, archive, None)


def test_a_backup_too_large_to_unpack_is_refused(tmp_path, monkeypatch):
    new, prefs = _server(tmp_path / "new")
    monkeypatch.setattr("mixtape_manager.portability.MAX_TOTAL_BYTES", 100)
    assert MAX_TOTAL_BYTES > 100

    with pytest.raises(BackupError, match="larger"):
        restore_backup(new, prefs, DEFAULTS, _zip({"mixtapes/big.json": "x" * 500}), None)


def test_gift_preferences_changed_here_are_kept(tmp_path):
    old, old_prefs = _server(tmp_path / "old")
    old_prefs.write_text(json.dumps({**DEFAULTS, "creator_name": "From the backup"}))
    new, new_prefs = _server(tmp_path / "new")
    new_prefs.write_text(json.dumps({**DEFAULTS, "creator_name": "Set here"}))

    result = restore_backup(new, new_prefs, DEFAULTS, _backup(old, old_prefs), None)

    assert not result.preferences_restored
    assert json.loads(new_prefs.read_text())["creator_name"] == "Set here"


def test_a_setting_an_older_version_wrote_does_not_count_as_a_change(tmp_path):
    # Older versions wrote "default_show_tracklist" and "default_gift_flow_enabled", which are gone
    old, old_prefs = _server(tmp_path / "old")
    old_prefs.write_text(json.dumps({**DEFAULTS, "creator_name": "From the backup"}))
    new, new_prefs = _server(tmp_path / "new")
    new_prefs.write_text(json.dumps({**DEFAULTS, "default_show_tracklist": True, "default_gift_flow_enabled": False}))

    result = restore_backup(new, new_prefs, DEFAULTS, _backup(old, old_prefs), None)

    assert result.preferences_restored
    assert json.loads(new_prefs.read_text())["creator_name"] == "From the backup"


def test_an_older_mixtape_with_fields_that_are_gone_still_opens(tmp_path):
    manager, _ = _server(tmp_path / "server")
    _mixtape(manager, "old", "Old")
    path = manager.path_mixtapes / "old.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "show_tracklist_after_completion": False, "gift_flow_enabled": True}))

    assert manager.get("old")["title"] == "Old"


def test_a_playlist_links_each_track_to_its_stream():
    mixtape = {
        "title": "Summer\n2026",
        "tracks": [
            {"path": "Sam Cooke/Live/01.flac", "artist": "Sam Cooke", "track": "Chain Gang", "duration": "3:10"},
            {"path": "X/02.flac", "artist": None, "track": None, "filename": "02.flac", "duration": "1:02:03"},
            {"path": "X/03.flac", "artist": "A", "track": "Line\r\nbreak", "duration": None},
        ],
    }

    text = m3u_playlist(mixtape, lambda path: f"https://m.test/play/{path}")

    assert text.splitlines() == [
        "#EXTM3U",
        "#PLAYLIST:Summer 2026",
        "#EXTINF:190,Sam Cooke - Chain Gang",
        "https://m.test/play/Sam Cooke/Live/01.flac",
        "#EXTINF:3723,02.flac",
        "https://m.test/play/X/02.flac",
        "#EXTINF:-1,A - Line break",
        "https://m.test/play/X/03.flac",
    ]


# The routes, in the app

MUSIC = Path(os.environ["MUSIC_ROOT"])


@pytest.fixture
def saved(app):
    folder = MUSIC / "Backup Test"
    folder.mkdir(exist_ok=True)
    (folder / "01 Song #1.mp3").write_bytes(b"ID3 audio")
    path = Path(app.config["MIXTAPE_DIR"]) / "backup-route.json"
    path.write_text(json.dumps({"title": "Backup route", "tracks": [{"path": "Backup Test/01 Song #1.mp3"}]}))
    yield path
    path.unlink(missing_ok=True)
    for file in folder.iterdir():
        file.unlink()
    folder.rmdir()


def test_only_the_owner_can_download_or_restore_a_backup(client, saved):
    assert client.get("/mixtapes/backup").status_code == 302
    assert client.post("/mixtapes/backup/restore").status_code == 302


def test_the_owner_downloads_a_backup_with_the_mixtapes(owner, saved):
    response = owner.get("/mixtapes/backup")

    assert response.status_code == 200
    assert response.mimetype == "application/zip"
    assert "attachment" in response.headers["Content-Disposition"]
    with zipfile.ZipFile(io.BytesIO(response.data)) as archive:
        assert archive.read("mixtapes/backup-route.json") == saved.read_bytes()
        assert json.loads(archive.read("backup.json"))["format"] == "mixtape-society-backup"


def test_restoring_shows_what_came_of_it(owner, saved):
    backup = _zip({
        "mixtapes/backup-route.json": saved.read_text(),
        "mixtapes/backup-restored.json": json.dumps({"title": "Came back", "tracks": [{"path": "Nowhere/x.flac"}]}),
    })
    try:
        response = owner.post(
            "/mixtapes/backup/restore", data={"backup": (backup, "backup.zip")}, follow_redirects=True
        )
        page = response.get_data(as_text=True)

        assert "Restored 1 mixtape:</strong> Came back" in page
        assert "Already here, so left as they are: Backup route" in page
        assert "Came back: 1 track not found" in page
        assert "<code>Nowhere/x.flac</code>" in page
    finally:
        (saved.parent / "backup-restored.json").unlink(missing_ok=True)


def test_restoring_a_file_that_is_not_a_backup_says_so(owner):
    response = owner.post(
        "/mixtapes/backup/restore", data={"backup": (io.BytesIO(b"nope"), "notes.txt")}, follow_redirects=True
    )

    assert "This file is not a .zip" in response.get_data(as_text=True)


def test_restoring_a_damaged_backup_says_what_came_of_it(owner, saved):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("backup.json", json.dumps({"format": "mixtape-society-backup", "version": 1}))
        z.writestr("mixtapes/damaged-one.json", json.dumps({"title": "Damaged", "tracks": [{"path": "A/01.flac"}]}))

    response = owner.post(
        "/mixtapes/backup/restore",
        data={"backup": (_damaged(archive, "mixtapes/damaged-one.json"), "backup.zip")},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "1 file in the backup could not be read as a mixtape and was left out" in response.get_data(as_text=True)


def test_anyone_with_the_link_gets_the_playlist(client, saved):
    response = client.get("/play/share/backup-route/playlist.m3u8")

    assert response.status_code == 200
    assert response.mimetype == "audio/x-mpegurl"
    assert 'filename="Backup route.m3u8"' in response.headers["Content-Disposition"]
    lines = response.get_data(as_text=True).splitlines()
    assert lines[0] == "#EXTM3U"
    assert "http://localhost/play/Backup%20Test/01%20Song%20%231.mp3" in lines
    # And the link plays
    assert client.get("/play/Backup%20Test/01%20Song%20%231.mp3?quality=original").status_code == 200


def test_there_is_no_playlist_of_a_mixtape_that_does_not_exist(client):
    assert client.get("/play/share/no-such-mixtape/playlist.m3u8").status_code == 404


def test_a_saved_mixtape_holds_no_gift_name_or_style(tmp_path):
    # The gift's sender and style are in its link; the mixtape no longer keeps its own
    manager, _ = _server(tmp_path / "server")
    slug = manager.save({"title": "New", "tracks": [{"path": "a.mp3"}]})

    saved = json.loads((manager.path_mixtapes / f"{slug}.json").read_text())
    assert "creator_name" not in saved
    assert "unwrap_style" not in saved


def test_a_mixtape_with_the_old_gift_name_and_style_still_opens(tmp_path):
    manager, _ = _server(tmp_path / "server")
    manager.path_mixtapes.mkdir(parents=True, exist_ok=True)
    (manager.path_mixtapes / "old.json").write_text(json.dumps({
        "title": "Old", "tracks": [{"path": "a.mp3"}], "creator_name": "", "unwrap_style": "playful",
        "created_at": "2025-01-01T12:00:00", "updated_at": "2025-01-01T12:00:00",
    }))  # fmt: skip

    assert manager.update("old", {"title": "Old, again"}) == "old"
    assert json.loads((manager.path_mixtapes / "old.json").read_text())["title"] == "Old, again"
