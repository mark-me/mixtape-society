"""Tests for the even volume: every version the audio cache makes is as loud as the others."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from audio_cache import AudioCache
from audio_cache.audio_cache import PEAK_CEILING, TARGET_LOUDNESS


def _make_audio(path: Path, source: str, *encoding: str) -> Path:
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", source, "-ac", "2", *encoding, "-y", str(path)],
        check=True,
    )
    return path


def _loudness(path: Path) -> float:
    found = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", found).group(1))


def _bitrate(path: Path) -> int:
    found = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=bit_rate", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return int(json.loads(found)["format"]["bit_rate"])


@pytest.fixture
def cache(tmp_path):
    return AudioCache(tmp_path / "cache")


def test_a_loud_and_a_quiet_track_come_out_as_loud(tmp_path, cache):
    loud = _make_audio(tmp_path / "loud.flac", "sine=frequency=440:duration=4,volume=-3dB")
    quiet = _make_audio(tmp_path / "quiet.mp3", "sine=frequency=440:duration=4,volume=-24dB")
    assert _loudness(loud) - _loudness(quiet) > 15

    for quality in ("medium", "cassette"):
        made = [_loudness(cache.transcode_file(source, quality)) for source in (loud, quiet)]

        assert made == pytest.approx([TARGET_LOUDNESS, TARGET_LOUDNESS], abs=1.0), quality


def test_the_original_is_played_as_it_is(tmp_path, cache):
    source = _make_audio(tmp_path / "loud.mp3", "sine=frequency=440:duration=2")

    assert cache.transcode_file(source, "original") == source


@pytest.mark.parametrize(
    ("measured", "gain"),
    [
        ((-8.8, -0.4), TARGET_LOUDNESS + 8.8),  # loud: turned down to the target
        ((-20.0, -10.0), 4.0),  # quiet, with room above its peak: turned up to the target
        ((-24.0, -2.0), PEAK_CEILING + 2.0),  # quiet with a high peak: turned up until the peak
        (None, 0.0),  # not measured: left as it is
    ],
)
def test_the_gain(measured, gain):
    assert AudioCache.level_gain(measured) == pytest.approx(gain)


def test_silence_is_not_measured(tmp_path, cache):
    silence = _make_audio(tmp_path / "silence.flac", "anullsrc=r=44100:cl=stereo:d=2")

    assert cache.measure_loudness(silence) is None


def test_a_lossy_track_is_not_made_larger(tmp_path, cache):
    source = _make_audio(tmp_path / "small.mp3", "sine=frequency=440:duration=4", "-b:a", "96k")

    made = cache.transcode_file(source, "high")

    assert _bitrate(made) <= 100_000


def test_the_version_made_before_the_even_level_is_removed(tmp_path, cache):
    source = _make_audio(tmp_path / "song.flac", "sine=frequency=440:duration=2")
    made = cache.get_cache_path(source, "medium")
    before = made.with_name(made.name.replace("_even", ""))
    before.write_bytes(b"made without the even level")

    assert not cache.is_cached(source, "medium")
    cache.transcode_file(source, "medium")

    assert made.is_file()
    assert not before.exists()
