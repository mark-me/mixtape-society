"""Tests for the composite cover the editor makes from the tracks' album covers."""

import base64
import io
import os
from pathlib import Path

import pytest
from PIL import Image

COVERS = Path(os.environ["DATA_ROOT"]) / "cache" / "covers"


@pytest.fixture
def covers():
    COVERS.mkdir(parents=True, exist_ok=True)
    good = COVERS / "composite-good.jpg"
    broken = COVERS / "composite-broken.jpg"
    Image.new("RGB", (500, 500), "teal").save(good, "JPEG")
    broken.write_bytes(b"not an image")
    yield good, broken
    good.unlink()
    broken.unlink()


def test_a_cover_that_cant_be_read_is_left_out(owner, covers):
    good, broken = covers

    response = owner.post(
        "/editor/generate_composite",
        json={"covers": [f"covers/{good.name}", f"covers/{broken.name}"]},
    )

    assert response.status_code == 200
    data_url = response.get_json()["data_url"]
    image = Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1])))
    # Only the readable cover is left, so the grid holds one tile
    assert image.size == (400, 400)


def test_no_composite_when_no_cover_can_be_read(owner, covers):
    _, broken = covers

    response = owner.post("/editor/generate_composite", json={"covers": [f"covers/{broken.name}"]})

    assert response.status_code == 400


def test_a_missing_cover_leaves_no_empty_cell(owner, covers):
    good, _ = covers

    response = owner.post(
        "/editor/generate_composite",
        json={"covers": [f"covers/{good.name}", "covers/composite-gone.jpg"]},
    )

    data_url = response.get_json()["data_url"]
    image = Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1])))
    assert image.size == (400, 400)
