"""Taking mixtapes out of the app and back in: a backup of all of them, and an M3U playlist of one.

A backup is a .zip with the mixtape files as they are on disk, their covers, the gift preferences
and a manifest. It holds no server address: tracks are paths within the music library, so it can
be restored on another server, as long as its library has the same folders.
"""

import json
import os
import posixpath
import re
import zipfile
import zlib
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

from PIL import Image

from .mixtape_manager import MixtapeManager

BACKUP_FORMAT = "mixtape-society-backup"
BACKUP_VERSION = 1
MANIFEST = "backup.json"
PREFERENCES = "preferences.json"

# What a backup may hold, so a damaged or crafted file cannot fill the disk or the memory
MAX_MIXTAPE_BYTES = 5 * 1024 * 1024
MAX_COVER_BYTES = 20 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024

# A mixtape's name on disk, and in the backup: letters, digits, hyphens and underscores only, so
# no entry can name a file outside the mixtape folder
_SLUG = r"[A-Za-z0-9][A-Za-z0-9_-]{0,199}"
_MIXTAPE_ENTRY = re.compile(rf"mixtapes/({_SLUG})\.json")


class BackupError(ValueError):
    """The file is not a backup this app can restore."""


@dataclass
class RestoreResult:
    """What came of restoring a backup."""

    restored: list[str] = field(default_factory=list)
    """Titles of the mixtapes that were added."""
    skipped: list[str] = field(default_factory=list)
    """Titles of the mixtapes that were left out, as one by that name exists already."""
    invalid: list[str] = field(default_factory=list)
    """Names of the entries that were left out, as they are not a mixtape this app can read."""
    missing_tracks: dict[str, list[str]] = field(default_factory=dict)
    """Per restored mixtape (by title), the tracks this server's library does not have."""
    tracks_checked: bool = True
    """False when the library could not be asked (while it is being indexed, for instance)."""
    preferences_restored: bool = False


def write_backup(manager: MixtapeManager, preferences_path: Path, target: BinaryIO, app_version: str) -> int:
    """
    Writes a backup of all mixtapes, their covers and the gift preferences as a .zip.

    The mixtape files go in as they are on disk; one that cannot be read is left out.

    Args:
        manager: The mixtapes.
        preferences_path: The gift preferences file; left out if it does not exist.
        target: Where the .zip is written.
        app_version: The version of the app, noted in the manifest.

    Returns:
        int: The number of mixtapes in the backup.
    """
    count = 0
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(manager.path_mixtapes.glob("*.json")):
            if not re.fullmatch(_SLUG, file.stem):
                continue
            try:
                raw = file.read_bytes()
                data = json.loads(raw)
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            archive.writestr(f"mixtapes/{file.name}", raw)
            count += 1
            cover = manager.path_cover / f"{file.stem}.jpg"
            if data.get("cover") == f"covers/{file.stem}.jpg" and cover.is_file():
                # A JPEG does not get smaller by compressing it again
                archive.write(cover, f"mixtapes/covers/{cover.name}", compress_type=zipfile.ZIP_STORED)
        if preferences_path.is_file():
            archive.write(preferences_path, PREFERENCES)
        manifest = {
            "format": BACKUP_FORMAT,
            "version": BACKUP_VERSION,
            "app_version": app_version,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "mixtapes": count,
        }
        archive.writestr(MANIFEST, json.dumps(manifest, indent=2))
    return count


def restore_backup(
    manager: MixtapeManager,
    preferences_path: Path,
    default_preferences: dict,
    source: BinaryIO,
    track_exists: Callable[[str], bool] | None,
) -> RestoreResult:
    """
    Adds the mixtapes of a backup that are not here yet, with their covers.

    A mixtape that exists already is never overwritten, so restoring is always safe; the gift
    preferences come back only where they were never changed. Each restored mixtape's tracks
    are looked up in this server's library, so a library with other folders shows at once.

    Args:
        manager: The mixtapes.
        preferences_path: The gift preferences file.
        default_preferences: The preferences a new installation starts with.
        source: The .zip.
        track_exists: Tells whether a track path is in the library; None if it cannot be asked.

    Returns:
        RestoreResult: What was restored, left out and missing.

    Raises:
        BackupError: If the file is not a backup of this app, or a larger one than it accepts.
    """
    try:
        archive = zipfile.ZipFile(source)
    except zipfile.BadZipFile as e:
        raise BackupError("This file is not a .zip") from e

    with archive:
        entries = {info.filename: info for info in archive.infolist()}
        manifest = _read_manifest(archive, entries)
        if manifest.get("format") != BACKUP_FORMAT or not isinstance(manifest.get("version"), int):
            raise BackupError("This .zip is not a Mixtape Society backup")
        if manifest["version"] > BACKUP_VERSION:
            raise BackupError("This backup was made by a newer version of Mixtape Society")
        if sum(info.file_size for info in entries.values()) > MAX_TOTAL_BYTES:
            raise BackupError("This backup is larger than the app accepts")

        result = RestoreResult(tracks_checked=track_exists is not None)
        for name in sorted(entries):
            if name.startswith("mixtapes/") and name.endswith(".json"):
                _restore_mixtape(manager, archive, entries, name, track_exists, result)
        result.preferences_restored = _restore_preferences(
            archive, entries, preferences_path, default_preferences
        )
    return result


def _read(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes | None:
    """A file from the backup, or None when it is damaged: its check sum doesn't match, or it
    can't be unpacked. Such a file is left out, as one that isn't a mixtape is."""
    try:
        return archive.read(info)
    except (zipfile.BadZipFile, zlib.error, EOFError):
        return None


def _read_manifest(archive: zipfile.ZipFile, entries: dict) -> dict:
    info = entries.get(MANIFEST)
    if info is None or info.file_size > MAX_MIXTAPE_BYTES:
        raise BackupError("This .zip is not a Mixtape Society backup")
    raw = _read(archive, info)
    if raw is None:
        raise BackupError("This backup is damaged")
    try:
        manifest = json.loads(raw)
    except ValueError as e:
        raise BackupError("This .zip is not a Mixtape Society backup") from e
    return manifest if isinstance(manifest, dict) else {}


def _restore_mixtape(
    manager: MixtapeManager,
    archive: zipfile.ZipFile,
    entries: dict,
    name: str,
    track_exists: Callable[[str], bool] | None,
    result: RestoreResult,
) -> None:
    found = _MIXTAPE_ENTRY.fullmatch(name)
    info = entries[name]
    if not found or info.file_size > MAX_MIXTAPE_BYTES:
        result.invalid.append(name)
        return
    slug = found.group(1)
    raw = _read(archive, info)
    if raw is None:
        result.invalid.append(name)
        return
    try:
        data = json.loads(raw)
    except ValueError:
        result.invalid.append(name)
        return
    if not _is_mixtape(data):
        result.invalid.append(name)
        return

    title = data.get("title") or slug
    target = manager.path_mixtapes / f"{slug}.json"
    if target.exists():
        result.skipped.append(title)
        return

    cover = _read_cover(archive, entries, slug) if data.get("cover") == f"covers/{slug}.jpg" else None
    if cover is None and data.get("cover"):
        # No cover came with it, or none that is a picture: the mixtape shows the default
        data["cover"] = None
        raw = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
    if cover is not None:
        _write_new_file(manager.path_cover / f"{slug}.jpg", cover)
    _write_new_file(target, raw)
    result.restored.append(title)

    if track_exists is not None:
        missing = [t["path"] for t in data["tracks"] if not track_exists(t["path"])]
        if missing:
            result.missing_tracks[title] = missing


def _is_mixtape(data: object) -> bool:
    """Whether the data is a mixtape: a title and a list of tracks, each a path within the library."""
    if not isinstance(data, dict) or not isinstance(data.get("tracks"), list):
        return False
    if not isinstance(data.get("title", ""), str):
        return False
    for track in data["tracks"]:
        path = track.get("path") if isinstance(track, dict) else None
        if not isinstance(path, str) or not path:
            return False
        normal = posixpath.normpath(path)
        if normal.startswith(("/", "../")) or normal == ".." or "\\" in path:
            return False
    return True


def _read_cover(archive: zipfile.ZipFile, entries: dict, slug: str) -> bytes | None:
    info = entries.get(f"mixtapes/covers/{slug}.jpg")
    if info is None or info.file_size > MAX_COVER_BYTES:
        return None
    data = _read(archive, info)
    if data is None:
        return None
    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
    except Exception:
        return None
    return data


def _write_new_file(path: Path, data: bytes) -> None:
    """Writes a file whole or not at all, so an interrupted restore leaves no half mixtape."""
    temporary = path.with_name(f".{path.name}.restoring")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def _restore_preferences(
    archive: zipfile.ZipFile, entries: dict, preferences_path: Path, default_preferences: dict
) -> bool:
    info = entries.get(PREFERENCES)
    if info is None or info.file_size > MAX_MIXTAPE_BYTES:
        return False
    try:
        current = json.loads(preferences_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        current = default_preferences
    except (OSError, ValueError):
        return False
    if not isinstance(current, dict):
        return False
    # Only the settings this app knows count: a file can hold one an older version wrote
    known = {key: current.get(key, value) for key, value in default_preferences.items()}
    if known != default_preferences:
        # Changed on this server: those are kept
        return False
    raw = _read(archive, info)
    if raw is None:
        return False
    try:
        saved = json.loads(raw)
    except ValueError:
        return False
    if not isinstance(saved, dict):
        return False
    # Only the settings this app knows, each of the kind it expects
    preferences = {
        key: saved[key] if isinstance(saved.get(key), type(value)) else value
        for key, value in default_preferences.items()
    }
    if preferences == known:
        return False
    _write_new_file(preferences_path, json.dumps(preferences, indent=2, ensure_ascii=False).encode("utf-8"))
    return True


def m3u_playlist(mixtape: dict, stream_url: Callable[[str], str]) -> str:
    """
    Writes a mixtape as an extended M3U playlist, with a link to the app's stream for each track.

    Args:
        mixtape: The mixtape, with its tracks.
        stream_url: Gives the full address of a track's stream from its path in the library.

    Returns:
        str: The playlist, to be saved as UTF-8 (.m3u8).
    """
    lines = ["#EXTM3U", f"#PLAYLIST:{_one_line(mixtape.get('title') or 'Mixtape')}"]
    for track in mixtape.get("tracks") or []:
        name = " - ".join(_one_line(part) for part in (track.get("artist"), track.get("track")) if part)
        lines.append(f"#EXTINF:{_seconds(track.get('duration'))},{name or _one_line(track.get('filename') or '')}")
        lines.append(stream_url(track["path"]))
    return "\n".join(lines) + "\n"


def _one_line(text: object) -> str:
    """Text for one line of a playlist: a line break in a title would start a new entry."""
    return " ".join(str(text).split())


def _seconds(duration: object) -> int:
    """'4:11' or '1:02:03' as seconds; -1, which M3U reads as unknown, for anything else."""
    if not isinstance(duration, str) or not re.fullmatch(r"\d+(:\d{1,2}){1,2}", duration.strip()):
        return -1
    seconds = 0
    for part in duration.strip().split(":"):
        seconds = seconds * 60 + int(part)
    return seconds
