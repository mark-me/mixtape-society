"""Every quality the player offers is made ahead, so none falls back to the original file."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from audio_cache import AudioCache, CacheWorker
from config.config import BaseConfig
from routes.play import QUALITIES


def _make_audio(path: Path) -> Path:
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-ac", "2", "-y", str(path)],
        check=True,
    )
    return path


def test_every_quality_but_the_original_is_made():
    assert set(BaseConfig.AUDIO_CACHE_PRECACHE_QUALITIES) == set(QUALITIES) - {"original"}


def test_the_default_quality_and_cassette_mode_are_made_first():
    assert BaseConfig.AUDIO_CACHE_PRECACHE_QUALITIES[:2] == ["medium", "cassette"]


@pytest.fixture
def track(app):
    path = _make_audio(Path(os.environ["MUSIC_ROOT"]) / "qualities.flac")
    # In a saved mixtape, as a recipient without a login may only stream those tracks
    mixtape = Path(app.config["MIXTAPE_DIR"]) / "qualities.json"
    mixtape.write_text(json.dumps({"title": "Qualities", "tracks": [{"path": "qualities.flac"}]}))
    yield path
    mixtape.unlink()
    path.unlink()
    for made in Path(app.config["AUDIO_CACHE_DIR"]).iterdir():
        made.unlink()


@pytest.mark.parametrize("quality", ["high", "low"])
def test_high_and_low_play_the_version_made_for_them(app, client, track, quality):
    cache = AudioCache(app.config["AUDIO_CACHE_DIR"])
    CacheWorker(cache).regenerate_outdated_cache([track], app.config["AUDIO_CACHE_PRECACHE_QUALITIES"])

    response = client.get(f"/play/qualities.flac?quality={quality}")

    assert response.mimetype == "audio/mpeg"
    assert response.data == cache.get_cache_path(track, quality).read_bytes()
