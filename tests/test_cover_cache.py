"""Tests for the cache of album covers, apart from the app: finding, optimising and sizing them."""

import io
import struct

import pytest
from PIL import Image

from musiclib.covers import FALLBACK, VALID_SIZES, CoverCache


@pytest.fixture
def music(tmp_path):
    root = tmp_path / "music"
    root.mkdir()
    return root


@pytest.fixture
def cache(tmp_path, music):
    return CoverCache(music, tmp_path / "covers")


def _album(music, name):
    folder = music / name
    folder.mkdir(parents=True)
    return folder


def _jpeg(size, colour="orange") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, "JPEG")
    return out.getvalue()


def _mp3_with_cover(path, image: bytes):
    """An MP3 with only an ID3 tag that holds a front cover (APIC frame)."""
    body = b"\x00" + b"image/jpeg\x00" + b"\x03" + b"\x00" + image
    frame = b"APIC" + struct.pack(">I", len(body)) + b"\x00\x00" + body
    size = len(frame)
    syncsafe = bytes([(size >> 21) & 127, (size >> 14) & 127, (size >> 7) & 127, size & 127])
    path.write_bytes(b"ID3\x03\x00\x00" + syncsafe + frame + b"\xff\xfb\x90\x00" + b"\x00" * 400)


def test_the_fallback_cover_is_in_the_cache(cache):
    assert (cache.directory / FALLBACK).is_file()


def test_a_cover_in_the_album_folder_is_kept_at_most_800_pixels(cache, music):
    (_album(music, "Sam Cooke/Live") / "cover.jpg").write_bytes(_jpeg((1600, 1200)))

    assert cache.get_cover("Sam Cooke/Live") == "covers/Sam Cooke_Live.jpg"
    with Image.open(cache.directory / "Sam Cooke_Live.jpg") as kept:
        assert kept.size == (800, 600)
        assert kept.format == "JPEG"


def test_a_transparent_png_cover_is_kept_on_white(cache, music):
    Image.new("RGBA", (100, 100), (0, 0, 0, 0)).save(_album(music, "Clear") / "folder.png")

    cache.get_cover("Clear")

    with Image.open(cache.directory / "Clear.jpg") as kept:
        assert kept.mode == "RGB"
        assert kept.getpixel((50, 50)) == (255, 255, 255)


def test_a_cover_in_a_track_is_used_when_the_folder_has_none(cache, music):
    _mp3_with_cover(_album(music, "Tagged") / "01.mp3", _jpeg((1000, 1000), "blue"))

    assert cache.get_cover("Tagged") == "covers/Tagged.jpg"
    with Image.open(cache.directory / "Tagged.jpg") as kept:
        assert kept.size == (800, 800)


def test_an_album_without_a_cover_gets_the_fallback(cache, music):
    _album(music, "Bare")

    assert cache.get_cover("Bare") == f"covers/{FALLBACK}"
    assert cache.get_cover("Not there") == f"covers/{FALLBACK}"
    assert cache.get_cover("") == f"covers/{FALLBACK}"


def test_each_size_is_made_from_the_cover(cache, music):
    (_album(music, "Sized") / "cover.jpg").write_bytes(_jpeg((800, 800)))

    sizes = cache.get_cover_sizes("Sized")

    assert list(sizes) == list(VALID_SIZES)
    for size, path in sizes.items():
        assert path == f"covers/Sized_{size}.jpg"
        with Image.open(cache.directory / f"Sized_{size}.jpg") as made:
            assert made.size == (int(size.split("x")[0]),) * 2
    assert not list(cache.directory.glob("*.partial"))


def test_an_album_without_a_cover_has_the_fallback_in_each_size(cache, music):
    _album(music, "Bare")

    assert set(cache.get_cover_sizes("Bare").values()) == {f"covers/{FALLBACK}"}


def test_find_makes_a_size_the_player_asks_for(cache, music):
    (_album(music, "Asked") / "cover.jpg").write_bytes(_jpeg((800, 800)))
    cache.get_cover("Asked")

    assert cache.find("Asked.jpg") == cache.directory / "Asked.jpg"
    assert cache.find("Asked_192x192.jpg") == cache.directory / "Asked_192x192.jpg"
    assert cache.find("Asked_4000x4000.jpg") is None
    assert cache.find("Nobody_192x192.jpg") is None
    assert cache.find("../Asked.jpg") is None


def test_a_long_folder_name_is_cut_and_stays_unique(cache):
    one, other = "a" * 300, "a" * 299 + "b"

    assert len(cache.slug(one)) < 120
    assert cache.slug(one) != cache.slug(other)
    assert cache.slug("AC/DC: Live!") == "AC_DC_ Live_"


@pytest.mark.parametrize("folder", ["../outside", "../outside/", "Artist/../../outside"])
def test_no_cover_is_taken_from_outside_the_music_folder(cache, music, folder):
    outside = music.parent / "outside"
    outside.mkdir()
    (outside / "cover.jpg").write_bytes(_jpeg((600, 600), "red"))
    before = set(cache.directory.iterdir())

    assert cache.get_cover(folder) == f"covers/{FALLBACK}"
    assert set(cache.get_cover_sizes(folder).values()) == {f"covers/{FALLBACK}"}
    assert set(cache.directory.iterdir()) == before


def test_tracks_right_in_the_music_folder_get_its_cover(cache, music):
    (music / "cover.jpg").write_bytes(_jpeg((300, 300)))

    assert cache.get_cover("./") != f"covers/{FALLBACK}"
