"""Tests for the smaller covers My Mixtapes loads: their sizes, and that they follow the cover."""

import io
import os
import re
from base64 import b64encode
from pathlib import Path

import pytest
from PIL import Image

from mixtape_manager import MixtapeManager
from mixtape_manager.small_covers import SIZES

TRACK = {"path": "Artist/Album/01 Song.flac", "artist": "Artist", "album": "Album", "track": "Song"}


def _data_url(color: str, size: tuple[int, int] = (1200, 900)) -> str:
    data = io.BytesIO()
    Image.new("RGB", size, color).save(data, "JPEG")
    return f"data:image/jpeg;base64,{b64encode(data.getvalue()).decode()}"


def _image(response) -> Image.Image:
    assert response.status_code == 200
    return Image.open(io.BytesIO(response.data)).convert("RGB")


@pytest.fixture
def manager(app) -> MixtapeManager:
    return MixtapeManager(path_mixtapes=Path(app.config["MIXTAPE_DIR"]), collection=None)


@pytest.fixture
def slug(manager):
    slug = manager.save({"title": "Small covers", "tracks": [TRACK], "cover": _data_url("red")})
    yield slug
    manager.delete(slug)


@pytest.fixture
def kept(app):
    """The smaller covers that are kept now, by name."""
    folder = Path(app.config["DATA_ROOT"]) / "cache" / "mixtape-covers"
    return lambda: sorted(file.name for file in folder.glob("*")) + sorted(f.name for f in folder.glob(".*"))


@pytest.mark.parametrize("size", SIZES)
def test_a_small_cover_keeps_the_covers_shape(owner, slug, size):
    image = _image(owner.get(f"/mixtapes/covers/{size}/{slug}.jpg"))

    assert image.size == (size * 4 // 3, size)


def test_a_small_cover_is_made_once(owner, slug, kept, monkeypatch):
    first = owner.get(f"/mixtapes/covers/120/{slug}.jpg")
    assert kept() == [f"{slug}_120.jpg"]

    monkeypatch.setattr(Image, "open", lambda *a, **k: pytest.fail("made again"))
    assert owner.get(f"/mixtapes/covers/120/{slug}.jpg").data == first.data


def test_another_cover_shows_at_once(owner, slug, manager):
    before = owner.get(f"/mixtapes/covers/120/{slug}.jpg")
    manager.update(slug, {"cover": _data_url("blue")})

    # As a browser does that kept the first one
    after = owner.get(f"/mixtapes/covers/120/{slug}.jpg", headers={"If-None-Match": before.headers["ETag"]})

    assert "max-age" not in after.headers.get("Cache-Control", "")
    red, _, blue = _image(after).getpixel((10, 10))
    assert blue > 200 and red < 50


def test_a_cover_put_back_with_an_older_date_shows_too(owner, slug, manager):
    owner.get(f"/mixtapes/covers/120/{slug}.jpg")
    cover = manager.path_cover / f"{slug}.jpg"
    Image.new("RGB", (300, 300), "blue").save(cover, "JPEG")
    os.utime(cover, (1_000_000_000, 1_000_000_000))

    assert _image(owner.get(f"/mixtapes/covers/120/{slug}.jpg")).size == (120, 120)


def test_a_deleted_mixtape_leaves_no_small_covers(owner, slug, kept):
    for size in SIZES:
        owner.get(f"/mixtapes/covers/{size}/{slug}.jpg")
    assert len(kept()) == len(SIZES)

    assert owner.post(f"/mixtapes/delete/{slug}").status_code == 200

    assert kept() == []


def test_a_cover_with_another_name_than_the_mixtape_works_too(owner, slug, manager, kept):
    # Mixtapes of the first versions have these
    (manager.path_cover / f"{slug}.jpg").rename(manager.path_cover / "Old Name.jpg")
    manager.update(slug, {"cover": "covers/Old Name.jpg"})

    page = owner.get("/mixtapes/").get_data(as_text=True)
    assert "/mixtapes/covers/120/Old%20Name.jpg 120w" in page
    assert _image(owner.get("/mixtapes/covers/120/Old%20Name.jpg")).size == (160, 120)

    manager.delete(slug)
    assert kept() == []
    (manager.path_cover / "Old Name.jpg").unlink()


def test_a_small_cover_is_not_scaled_up(owner, slug, manager):
    manager.update(slug, {"cover": _data_url("red", (200, 200))})

    assert _image(owner.get(f"/mixtapes/covers/600/{slug}.jpg")).size == (200, 200)


def test_a_cover_that_cannot_be_read_is_sent_as_it_is(owner, slug, manager, kept):
    (manager.path_cover / f"{slug}.jpg").write_bytes(b"not a picture")

    assert owner.get(f"/mixtapes/covers/120/{slug}.jpg").data == b"not a picture"
    assert kept() == []


def test_a_cover_with_too_many_pixels_is_sent_as_it_is(owner, slug, manager, monkeypatch, kept):
    monkeypatch.setattr("mixtape_manager.small_covers.Image.Image.convert", lambda *a: pytest.fail("decoded"))
    Image.new("L", (10_000, 5_001)).save(manager.path_cover / f"{slug}.jpg", "JPEG")

    assert owner.get(f"/mixtapes/covers/120/{slug}.jpg").status_code == 200
    assert kept() == []


@pytest.mark.parametrize("address", ["121/{slug}", "120/no-such-mixtape", "120/..%2F{slug}", "120/%00", "120/" + "a" * 300])
def test_no_other_size_cover_or_folder(owner, slug, address):
    assert owner.get(f"/mixtapes/covers/{address.format(slug=slug)}.jpg").status_code == 404


def test_small_covers_are_for_the_owner(client, slug):
    assert client.get(f"/mixtapes/covers/120/{slug}.jpg").status_code == 302


def test_my_mixtapes_loads_the_small_covers(owner, slug):
    page = owner.get("/mixtapes/").get_data(as_text=True)

    srcset = re.search(rf'src="/mixtapes/files/covers/{slug}\.jpg" srcset="([^"]*)" sizes="([^"]*)"', page)
    assert srcset[1] == ", ".join(f"/mixtapes/covers/{size}/{slug}.jpg {size}w" for size in SIZES)
    assert srcset[2] == "(max-width: 480px) 100vw, 120px"
