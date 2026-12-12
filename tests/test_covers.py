"""Tests for the cached album covers, and the size variants the player asks for."""

import io
import os
import shutil
from pathlib import Path

import pytest
from PIL import Image

from musiclib.covers import CoverCache

COVERS = Path(os.environ["DATA_ROOT"]) / "cache" / "covers"
SLUG = "Sam Cooke_Live at the Harlem Square Club_ 1963 _1985_"


@pytest.fixture
def cover():
    COVERS.mkdir(parents=True, exist_ok=True)
    path = COVERS / f"{SLUG}.jpg"
    Image.new("RGB", (800, 600), "orange").save(path, "JPEG")
    yield path
    for file in COVERS.glob(f"{SLUG}*"):
        file.unlink()


def _image(response) -> Image.Image:
    assert response.status_code == 200
    assert response.content_type == "image/jpeg"
    return Image.open(io.BytesIO(response.data))


def test_a_cover_is_served_as_cached(client, cover):
    assert _image(client.get(f"/covers/{SLUG}.jpg")).size == (800, 600)


# The player asks for these for the lock screen and car systems (playerUtils.js), but they were
# only made when /api/covers was asked for a size
@pytest.mark.parametrize("size", ["96x96", "192x192", "512x512"])
def test_a_size_variant_is_made_from_the_cached_cover(client, cover, size):
    side = int(size.split("x")[0])

    image = _image(client.get(f"/covers/{SLUG}_{size}.jpg"))

    assert max(image.size) == side
    assert (COVERS / f"{SLUG}_{size}.jpg").is_file()
    assert not list(COVERS.glob("*.partial"))


def test_a_variant_once_made_is_served_from_the_cache(client, cover):
    client.get(f"/covers/{SLUG}_256x256.jpg")
    cover.unlink()

    assert max(_image(client.get(f"/covers/{SLUG}_256x256.jpg")).size) == 256


def test_a_variant_of_a_cover_that_is_not_there_is_not_found(client):
    assert client.get("/covers/Nobody_Nothing_512x512.jpg").status_code == 404


def test_only_the_player_sizes_are_made(client, cover):
    assert client.get(f"/covers/{SLUG}_4000x4000.jpg").status_code == 404
    assert client.get(f"/covers/{SLUG}_512x256.jpg").status_code == 404
    assert not (COVERS / f"{SLUG}_4000x4000.jpg").exists()


def test_a_variant_name_cannot_lead_out_of_the_cover_cache(client, cover):
    assert client.get(f"/covers/..%2F{SLUG}_512x512.jpg").status_code == 404



@pytest.fixture
def outside_cover():
    """An album folder with a cover next to the music folder, not in it."""
    outside = Path(os.environ["MUSIC_ROOT"]).parent / "outside"
    outside.mkdir(exist_ok=True)
    Image.new("RGB", (600, 600), "red").save(outside / "cover.jpg", "JPEG")
    before = set(COVERS.iterdir())
    yield before
    for file in set(COVERS.iterdir()) - before:
        file.unlink()


# /api/covers takes a folder from the address: it must not read covers outside the music folder,
# nor write them into the cache
@pytest.mark.parametrize("path", ["../outside", "..%2Foutside", "%2E%2E/outside", "%2E%2E%2Foutside"])
@pytest.mark.parametrize("size", ["", "?size=256x256"])
def test_the_cover_api_cannot_lead_out_of_the_music_folder(client, outside_cover, path, size):
    response = client.get(f"/api/covers/{path}{size}")

    assert response.status_code == 404 or response.data == (COVERS / "_fallback.jpg").read_bytes()
    assert set(COVERS.iterdir()) == outside_cover


def test_tracks_right_in_the_music_folder_still_get_its_cover():
    music = Path(os.environ["MUSIC_ROOT"])
    Image.new("RGB", (300, 300), "blue").save(music / "cover.jpg", "JPEG")
    cache = CoverCache(music, Path(os.environ["DATA_ROOT"]) / "root-covers")
    try:
        assert cache.get_cover("./") != "covers/_fallback.jpg"
    finally:
        (music / "cover.jpg").unlink()
        shutil.rmtree(cache.directory)
