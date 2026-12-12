"""The share picture route: a mixtape's cover with the logo, for link previews."""

import io
import os
from pathlib import Path

import pytest
from PIL import Image

from routes import logo_on_cover

COVERS = Path(os.environ["DATA_ROOT"]) / "mixtapes" / "covers"


@pytest.fixture
def cover():
    COVERS.mkdir(parents=True, exist_ok=True)
    path = COVERS / "og-test.jpg"
    Image.new("RGB", (800, 800), "teal").save(path, "JPEG")
    yield path.name
    path.unlink(missing_ok=True)


def test_the_player_page_settings_give_a_card_sized_png(client, cover):
    response = client.get(f"/og/cover/{cover}?scale=0.20&corner=center&margin=20")

    assert response.status_code == 200
    assert response.content_type == "image/png"
    assert Image.open(io.BytesIO(response.data)).size == (1200, 630)


def test_a_cover_that_is_not_there_is_not_found(client):
    assert client.get("/og/cover/nothing-here.jpg").status_code == 404


@pytest.mark.parametrize(
    "query",
    ["scale=0", "scale=-1", "scale=abc", "scale=1.01", "scale=50", "scale=1e9", "scale=nan", "scale=inf",
     "margin=-1", "margin=abc", "margin=100000", "corner=middle"],
)
def test_parameters_out_of_range_are_refused(client, cover, query):
    assert client.get(f"/og/cover/{cover}?{query}").status_code == 400


def test_a_large_scale_never_reaches_the_drawing(client, cover, monkeypatch):
    def draw(*args, **kwargs):
        raise AssertionError("the logo was drawn")

    monkeypatch.setattr(logo_on_cover, "overlay_logo_bytes", draw)

    assert client.get(f"/og/cover/{cover}?scale=50").status_code == 400
