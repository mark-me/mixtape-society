"""What a listener downloads to play a mixtape offline: each track's address and its size."""

import json
import os
from pathlib import Path

import pytest

from audio_cache import AudioCache

MUSIC = Path(os.environ["MUSIC_ROOT"])
SLUG = "offline-test"
URL = f"/play/share/{SLUG}/offline.json"


@pytest.fixture
def mixtape(app):
    folder = MUSIC / "Offline"
    folder.mkdir(exist_ok=True)
    (folder / "one track.flac").write_bytes(b"f" * 5000)
    (folder / "two.mp3").write_bytes(b"m" * 3000)
    path = Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json"
    path.write_text(
        json.dumps({
            "title": "Offline test",
            "tracks": [
                {"path": "Offline/one track.flac"},
                {"path": "Offline/two.mp3"},
                {"path": "Offline/gone.mp3"},
                {"path": "../outside.mp3"},
            ],
        })  # fmt: skip
    )
    made = []
    yield made
    path.unlink(missing_ok=True)
    for file in made:
        file.unlink(missing_ok=True)
    for file in folder.iterdir():
        file.unlink()
    folder.rmdir()


def make_version(app, made: list, track: str, quality: str, size: int) -> None:
    """Writes the version of a track the cache makes for a quality."""
    cache = AudioCache(cache_dir=app.config["AUDIO_CACHE_DIR"])
    path = cache.get_cache_path((MUSIC / track).resolve(), quality)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"v" * size)
    made.append(path)


def test_each_track_has_the_address_the_player_asks_for(client, mixtape):
    data = client.get(f"{URL}?quality=low").get_json()

    assert data["quality"] == "low"
    assert [track["url"] for track in data["tracks"]] == [
        "/play/Offline/one%20track.flac?quality=low",
        "/play/Offline/two.mp3?quality=low",
    ]


def test_a_track_that_isnt_there_or_is_outside_the_music_is_left_out(client, mixtape):
    data = client.get(URL).get_json()

    assert len(data["tracks"]) == 2


def test_without_a_quality_it_is_medium(client, mixtape):
    data = client.get(URL).get_json()

    assert data["quality"] == "medium"
    assert data["tracks"][0]["url"].endswith("?quality=medium")


def test_a_track_without_its_version_counts_as_the_original(client, mixtape):
    # The server sends the original until the version for the quality is made
    data = client.get(URL).get_json()

    assert [track["size"] for track in data["tracks"]] == [5000, 3000]
    assert data["size"] == 8000


def test_a_track_with_its_version_counts_as_that(client, app, mixtape):
    make_version(app, mixtape, "Offline/one track.flac", "medium", 1200)

    data = client.get(URL).get_json()

    assert data["tracks"][0]["size"] == 1200
    assert data["size"] == 4200


def test_original_quality_counts_the_originals(client, app, mixtape):
    make_version(app, mixtape, "Offline/one track.flac", "medium", 1200)

    data = client.get(f"{URL}?quality=original").get_json()

    assert data["size"] == 8000


def test_a_cassette_track_without_its_tape_sound_is_not_ready(client, app, mixtape):
    make_version(app, mixtape, "Offline/two.mp3", "cassette", 900)

    data = client.get(f"{URL}?quality=cassette").get_json()

    assert [track["ready"] for track in data["tracks"]] == [False, True]
    # The stand-in the server sends until then is what medium sends
    assert [track["size"] for track in data["tracks"]] == [5000, 900]


def test_the_list_is_not_kept_by_the_browser(client, mixtape):
    # It changes when a version is made, and when the mixtape is withdrawn
    assert client.get(URL).headers["Cache-Control"] == "no-store"


def test_there_is_no_list_for_a_mixtape_that_doesnt_exist(client):
    assert client.get("/play/share/no-such-mixtape/offline.json").status_code == 404
