"""
Audio transcoding and caching utilities for bandwidth optimization.

This module provides functionality to transcode large audio files (especially FLAC)
to smaller formats on-the-fly or via pre-caching, significantly reducing bandwidth
requirements during playback.
"""

import hashlib
import math
import os
import re
import subprocess
import tempfile
import threading
import time
from collections.abc import Collection, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Literal

from tinytag import TinyTag

from common.logging import Logger, NullLogger


QualityLevel = Literal["high", "medium", "low", "cassette", "original"]

# The sound of a TDK D90 cassette (1995-1997): tape hiss, wow and flutter, the narrower
# frequency range of tape, and its tone. Taken from Audio Cassette Simulation by Aleksandr
# Romanov (https://github.com/AARomanov1985/Audio-Cassette-Simulation), MIT licensed; see
# cassette-simulation-LICENSE.txt.
TDK_D90_FILTER = (
    "aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[music];"
    "aevalsrc=exprs='(random(0)-0.5)*0.006|(random(1)-0.5)*0.006':s=44100[static];"
    "[music][static]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mixed];"
    "[mixed]vibrato=f=1.8:d=0.015,vibrato=f=15.0:d=0.003,highpass=f=40,lowpass=f=14500,"
    "equalizer=f=3000:width_type=q:width=0.5:g=1.5,"
    "equalizer=f=10000:width_type=q:width=0.7:g=-2[out]"
)

# Suffix of a file ffmpeg is still writing; one left by an interrupted job is removed by
# clear_cache once it is older than PARTIAL_MAX_AGE seconds.
PARTIAL_SUFFIX = ".part"
PARTIAL_MAX_AGE = 3600

# When a version was last sent is kept as its access time, which the app sets itself: many systems
# don't, or not each time. A version not sent yet has the time it was made. It is noted at most
# once in USED_STEP seconds, as the player asks for a track in many parts.
USED_STEP = 60
# A version sent less than this many seconds ago is not removed: someone may be listening, and
# the rest of the track would come from another file.
IN_USE = 3600

# Every cached version is made as loud as the others: tracks from many albums differ in loudness,
# and a mixtape should not make you reach for the volume. The level is measured (EBU R128) and the
# whole track moved up or down by one amount, so its own dynamics stay as they are. A quiet track
# is raised no further than leaves its loudest peak at PEAK_CEILING, so it never clips.
TARGET_LOUDNESS = -16.0  # LUFS
PEAK_CEILING = -1.0  # dBTP

# Marks a cached file as made at the even level; one without it was made before and is made again.
EVEN_SUFFIX = "_even"

# Lossless formats keep the bitrate of the quality asked for. A lossy file is never given more
# than it has: that would make it larger without making it sound better.
LOSSLESS_FORMATS = {".flac", ".wav", ".aiff", ".aif", ".ape", ".alac"}

QUALITY_SETTINGS = {
    "high": {"bitrate": "256k", "format": "mp3"},
    "medium": {"bitrate": "192k", "format": "mp3"},
    "low": {"bitrate": "128k", "format": "mp3"},
    # Played in the player's cassette mode. Made for every source format, as it changes the sound.
    "cassette": {"bitrate": "192k", "format": "mp3", "filter": TDK_D90_FILTER},
}


class AudioCache:
    """
    Manages audio file transcoding and caching for bandwidth optimization.

    Provides methods to check for cached versions, generate transcoded files,
    and manage the cache directory.
    """

    def __init__(self, cache_dir: Path, logger: Logger | None = None, max_bytes: int | None = None):
        """
        Initialize the AudioCache manager.

        Args:
            cache_dir: Directory where cached transcoded files will be stored.
            logger: Optional logger for tracking operations.
            max_bytes: The largest size of the cache, or None for no limit.
        """
        self.max_bytes = max_bytes
        # Room promised to versions being made now; the lock is held while room is made
        self._reserved = 0
        self._room_lock = threading.Lock()
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger or NullLogger()
        # Loudness measured per file and modification time, see measure_loudness
        self._measured: dict[tuple[str, int], tuple[float, float] | None] = {}

    def _normalize_path(self, path: Path) -> str:
        """
        Normalize a path for consistent hashing.

        This ensures that the same file always produces the same hash,
        regardless of how the path was constructed.

        Args:
            path: Path to normalize

        Returns:
            Normalized path string for hashing
        """
        try:
            # Try to resolve to absolute path
            normalized = path.resolve()
            return str(normalized)
        except Exception as e:
            # If resolve fails (e.g., file doesn't exist yet), use absolute
            self.logger.debug(f"Path resolve failed for {path}, using absolute: {e}")
            return str(path.absolute())

    def get_cache_path(
        self, original_path: Path, quality: QualityLevel = "medium"
    ) -> Path:
        """
        Generate a cache filename based on the original path and quality level.

        Args:
            original_path: Path to the original audio file.
            quality: Quality level for transcoding (high, medium, low).

        Returns:
            Path to the cached file location.
        """
        if quality == "original":
            return original_path

        # Create unique hash from the normalized file path
        path_str = self._normalize_path(original_path)
        path_hash = hashlib.md5(path_str.encode()).hexdigest()

        # Get quality settings
        settings = QUALITY_SETTINGS[quality]
        bitrate = settings["bitrate"]
        ext = settings["format"]

        cache_filename = f"{path_hash}_{quality}_{bitrate}{EVEN_SUFFIX}.{ext}"

        # Log for debugging
        self.logger.debug(
            f"Cache path generation: {original_path.name} -> {cache_filename} "
            f"(hash of: {path_str})"
        )

        return self.cache_dir / cache_filename

    def should_transcode(self, file_path: Path, quality: QualityLevel = "medium") -> bool:
        """
        Determine if a file is played from a version made for it.

        Every quality but the original is made, whatever the format: it is how each track gets
        the same loudness, and a lossless file gets smaller.

        Args:
            file_path: Path to the audio file.
            quality: Quality level asked for.

        Returns:
            True unless the original is asked for.
        """
        return quality != "original"

    def measure_loudness(self, file_path: Path) -> tuple[float, float] | None:
        """
        Measures how loud a track is, as EBU R128 does.

        A measurement is kept for as long as the file stays the same, so the versions of one
        track at several qualities are measured once.

        Args:
            file_path: Path to the audio file.

        Returns:
            The integrated loudness in LUFS and the true peak in dBTP, or None when it can't be
            measured, such as for silence or a file ffmpeg can't read.
        """
        try:
            key = (str(file_path), file_path.stat().st_mtime_ns)
        except OSError:
            key = None
        if key in self._measured:
            return self._measured[key]

        cmd = [
            "ffmpeg", "-hide_banner", "-nostats", "-i", str(file_path),
            "-map", "0:a:0", "-af", "ebur128=framelog=quiet:peak=true", "-f", "null", "-",
        ]  # fmt: skip
        try:
            found = subprocess.run(cmd, capture_output=True, check=True, text=True).stderr
            summary = found[found.rindex("Summary:"):]
            loudness = float(re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summary).group(1))
            peak = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary).group(1))
        except (OSError, subprocess.CalledProcessError, AttributeError, ValueError) as e:
            self.logger.warning(f"Could not measure the loudness of {file_path.name}: {e}")
            return None

        # Silence measures at the bottom of the scale, where a gain would mean nothing
        measured = (loudness, peak) if math.isfinite(peak) and loudness > -70 else None
        if key is not None:
            self._measured[key] = measured
        return measured

    @staticmethod
    def level_gain(measured: tuple[float, float] | None) -> float:
        """
        The change in dB that brings a track to TARGET_LOUDNESS, without its peak passing PEAK_CEILING.

        Args:
            measured: The loudness and true peak from measure_loudness, or None.

        Returns:
            The gain in dB, rounded to a tenth; 0 when the loudness is not known.
        """
        if measured is None:
            return 0.0
        loudness, peak = measured
        return round(min(TARGET_LOUDNESS - loudness, PEAK_CEILING - peak), 1)

    def _bitrate(self, file_path: Path, quality: QualityLevel) -> str:
        """The bitrate to make a version at: that of the quality, or less for a lossy file that has less."""
        wanted = QUALITY_SETTINGS[quality]["bitrate"]
        if quality == "cassette" or file_path.suffix.lower() in LOSSLESS_FORMATS:
            return wanted
        try:
            has = TinyTag.get(file_path).bitrate
        except Exception:
            return wanted
        if has and has < int(wanted.rstrip("k")):
            return f"{max(round(has), 32)}k"
        return wanted

    def is_cached(self, original_path: Path, quality: QualityLevel = "medium") -> bool:
        """
        Check if a cached version exists and is up-to-date.

        Args:
            original_path: Path to the original audio file.
            quality: Quality level to check.

        Returns:
            True if a valid cached version exists, False otherwise.
        """
        if quality == "original" or not self.should_transcode(original_path, quality):
            return True

        cache_path = self.get_cache_path(original_path, quality)

        if not cache_path.exists():
            self.logger.debug(f"Cache miss: {cache_path.name} does not exist")
            return False

        # Check if cache is newer than original
        try:
            cache_mtime = cache_path.stat().st_mtime

            # Only check mtime if original file exists
            if original_path.exists():
                original_mtime = original_path.stat().st_mtime
                if cache_mtime < original_mtime:
                    self.logger.debug(
                        f"Cache outdated: {cache_path.name} is older than source"
                    )
                    return False

            self.logger.debug(f"Cache hit: {cache_path.name}")
            return True

        except OSError as e:
            self.logger.warning(f"Error checking cache status for {cache_path}: {e}")
            return False

    def transcode_file(
        self,
        original_path: Path,
        quality: QualityLevel = "medium",
        overwrite: bool = False
    ) -> Path:
        """
        Transcode an audio file to a cached version.

        Args:
            original_path: Path to the original audio file.
            quality: Quality level for transcoding.
            overwrite: If True, regenerate cache even if it exists.

        Returns:
            Path to the transcoded file (or original if no transcoding needed).

        Raises:
            subprocess.CalledProcessError: If ffmpeg transcoding fails.
            FileNotFoundError: If the original file doesn't exist.
        """
        if quality == "original" or not self.should_transcode(original_path, quality):
            return original_path

        if not original_path.exists():
            raise FileNotFoundError(f"Original file not found: {original_path}")

        cache_path = self.get_cache_path(original_path, quality)

        # Check if we need to transcode
        if not overwrite and self.is_cached(original_path, quality):
            self.logger.debug(f"Using existing cache: {cache_path}")
            return cache_path

        # Get transcoding settings
        settings = QUALITY_SETTINGS[quality]
        bitrate = self._bitrate(original_path, quality)
        gain = self.level_gain(self.measure_loudness(original_path))

        self.logger.debug(
            f"Transcoding {original_path.name} to {quality} quality ({bitrate}, {gain:+.1f} dB)"
        )

        # Written under a temporary name of its own and moved into place when complete, so a file
        # still being written is never served as cached, and two jobs making the same file at
        # once don't write into each other's.
        handle, partial_name = tempfile.mkstemp(
            dir=self.cache_dir, prefix=f"{cache_path.name}.", suffix=PARTIAL_SUFFIX
        )
        os.close(handle)
        partial_path = Path(partial_name)
        partial_path.chmod(0o644)  # mkstemp makes it private; a cached file is readable as before

        # Build ffmpeg command
        cmd = ["ffmpeg", "-y", "-i", str(original_path)]  # Overwrite output file
        level = f"volume={gain}dB"
        if audio_filter := settings.get("filter"):
            # The level first, so the tape sound comes on top of a track as loud as the others
            cmd += ["-filter_complex", f"[0:a:0]{level},{audio_filter}", "-map", "[out]"]
        else:
            cmd += [
                "-map", "0:a:0",
                "-af", level,
                "-ar", "44100",  # Sample rate
                "-ac", "2",  # Stereo
            ]  # fmt: skip
        cmd += [
            "-b:a", bitrate,  # Target bitrate
            "-map_metadata", "0",  # Copy metadata
            "-id3v2_version", "3",  # ID3v2.3 for better compatibility
            "-f", settings["format"],
            str(partial_path),
        ]

        try:
            subprocess.run(
                cmd,
                capture_output=True,
                check=True,
                text=True,
            )
            # Not sent yet: the access time is that of the making (see IN_USE)
            made = partial_path.stat().st_mtime_ns
            os.utime(partial_path, ns=(made, made))
            os.replace(partial_path, cache_path)
            self.logger.debug(f"Successfully cached: {cache_path}")
            # The version made before the level was even is not played any more
            cache_path.with_name(cache_path.name.replace(EVEN_SUFFIX, "")).unlink(missing_ok=True)
            return cache_path

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Transcoding failed for {original_path}: {e.stderr}")
            raise

        finally:
            # Clean up the partial file, whatever stopped the job
            partial_path.unlink(missing_ok=True)

    # ---- Staying within the limit -----------------------------------------------------------

    def mark_used(self, cached_path: Path) -> None:
        """
        Notes that a version is sent now, so the ones used longest ago can go first.

        Args:
            cached_path: The version, in the cache directory.
        """
        with suppress(OSError):  # Removed meanwhile, or a file system without access times
            stat = cached_path.stat()
            now = time.time_ns()
            if now - stat.st_atime_ns > USED_STEP * 10**9 or stat.st_atime_ns <= stat.st_mtime_ns:
                # The time of change stays: it tells whether the version is newer than its track
                os.utime(cached_path, ns=(now, stat.st_mtime_ns))

    @staticmethod
    def _in_use(stat: os.stat_result) -> bool:
        """Whether a version was sent so recently that someone may be listening to it."""
        return stat.st_atime_ns > stat.st_mtime_ns and time.time() - stat.st_atime < IN_USE

    @contextmanager
    def room_for(
        self, original_path: Path, quality: QualityLevel, keep: Collection[Path] = ()
    ) -> Iterator[bool]:
        """
        Makes room in the cache for a version, and holds it while the version is made.

        The versions used longest ago are removed, only as many as needed, and none when that
        would not be enough.

        Args:
            original_path: Path to the original audio file.
            quality: The quality to make.
            keep: Versions that are not removed for it.

        Yields:
            bool: Whether there is room. Always True without a limit.
        """
        if self.max_bytes is None:
            yield True
            return
        size = self._expected_size(original_path, quality)
        with self._room_lock:
            room = self._shrink_to(self.max_bytes - self._reserved - size, keep)
            if room:
                self._reserved += size
        try:
            yield room
        finally:
            if room:
                with self._room_lock:
                    self._reserved -= size

    def trim(self) -> None:
        """Brings the cache back within its limit, such as after the limit was lowered."""
        if self.max_bytes is None:
            return
        for partial in self.cache_dir.glob(f"*{PARTIAL_SUFFIX}"):
            with suppress(OSError):
                if time.time() - partial.stat().st_mtime > PARTIAL_MAX_AGE:
                    partial.unlink()
        with self._room_lock:
            self._shrink_to(self.max_bytes, (), as_far_as_possible=True)

    def _shrink_to(self, target: int, keep: Collection[Path], as_far_as_possible: bool = False) -> bool:
        """
        Removes the versions used longest ago until the others take at most target bytes.

        Args:
            target: The size to get to.
            keep: Versions that stay.
            as_far_as_possible: Remove what can go also when that isn't enough.

        Returns:
            bool: Whether the versions take at most target bytes now.
        """
        versions = []
        for path in self.cache_dir.glob("*.mp3"):
            with suppress(OSError):
                versions.append((path, path.stat()))
        excess = sum(stat.st_size for _, stat in versions) - target
        if excess <= 0:
            return True
        removable = sorted(
            ((path, stat) for path, stat in versions if path not in keep and not self._in_use(stat)),
            key=lambda version: version[1].st_atime_ns,
        )
        if not as_far_as_possible and sum(stat.st_size for _, stat in removable) < excess:
            return False
        removed = 0
        for path, stat in removable:
            if excess <= 0:
                break
            try:
                path.unlink(missing_ok=True)
            except OSError as e:
                self.logger.error(f"Failed to delete {path}: {e}")
                continue
            excess -= stat.st_size
            removed += 1
        if removed:
            self.logger.info(f"Removed {removed} audio versions used longest ago, to stay within the cache's limit")
        return excess <= 0

    def _expected_size(self, original_path: Path, quality: QualityLevel) -> int:
        """About how many bytes a version will take: its bitrate over its length."""
        try:
            seconds = TinyTag.get(original_path).duration
        except Exception:  # TinyTag raises many kinds, for files it cannot read
            seconds = None
        if not seconds:
            return original_path.stat().st_size if original_path.exists() else 0
        bitrate = int(self._bitrate(original_path, quality).rstrip("k")) * 1000
        return int(seconds * bitrate / 8) + 4096  # And the tags

    def get_cache_size(self) -> int:
        """
        Calculate total size of the cache directory in bytes.

        Returns:
            Total size in bytes.
        """
        total_size = sum(
            file_path.stat().st_size
            for file_path in self.cache_dir.rglob("*")
            if file_path.is_file()
        )
        return total_size

    def clear_cache(self, older_than_days: int | None = None) -> int:
        """
        Clear cached files, optionally only those older than specified days.

        A version sent in the last hour stays, as someone may be listening to it.

        Args:
            older_than_days: If specified, only delete files older than this many days.

        Returns:
            Number of files deleted.
        """
        deleted_count = 0
        current_time = time.time()

        for file_path in [*self.cache_dir.rglob("*.mp3"), *self.cache_dir.rglob(f"*{PARTIAL_SUFFIX}")]:
            if file_path.is_file():
                stat = file_path.stat()
                file_age = current_time - stat.st_mtime
                if file_path.suffix == PARTIAL_SUFFIX:
                    # Left by an interrupted job; a younger one may still be written
                    should_delete = file_age > PARTIAL_MAX_AGE
                elif self._in_use(stat):
                    should_delete = False
                elif older_than_days is not None:
                    should_delete = file_age / 86400 > older_than_days
                else:
                    should_delete = True

                if should_delete:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                        self.logger.debug(f"Deleted cached file: {file_path}")
                    except OSError as e:
                        self.logger.error(f"Failed to delete {file_path}: {e}")

        self.logger.info(f"Cache cleanup: deleted {deleted_count} files")
        return deleted_count
