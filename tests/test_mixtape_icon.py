"""A mixtape on the home screen gets its cover as the icon, on iOS and on Android."""

import json
import os
import re
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

MUSIC = Path(os.environ["MUSIC_ROOT"])
SLUG = "icon-test"
ICON = f"/play/share/{SLUG}/icon-180.png"


@pytest.fixture
def save(app):
    mixtape_path = Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json"
    cover_path = Path(app.config["COVER_DIR"]) / f"{SLUG}.jpg"
    folder = MUSIC / "Icon"
    folder.mkdir(exist_ok=True)
    (folder / "track.mp3").write_bytes(b"ID3 audio")

    def _save(cover: bytes | None):
        if cover is not None:
            cover_path.write_bytes(cover)
        mixtape_path.write_text(
            json.dumps({
                "title": "Icon test",
                "cover": f"covers/{SLUG}.jpg" if cover is not None else None,
                "created_at": "2026-12-01T12:00:00",
                "updated_at": "2026-12-01T12:00:00",
                "tracks": [{"artist": "A", "album": "B", "track": "C", "path": "Icon/track.mp3"}],
            })  # fmt: skip
        )

    yield _save
    mixtape_path.unlink(missing_ok=True)
    cover_path.unlink(missing_ok=True)
    for file in folder.iterdir():
        file.unlink()
    folder.rmdir()


def _image(size: tuple[int, int], colour: str) -> bytes:
    out = BytesIO()
    Image.new("RGB", size, colour).save(out, format="JPEG")
    return out.getvalue()


def _icon(client, url: str = ICON) -> Image.Image:
    response = client.get(url)
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    return Image.open(BytesIO(response.data))


def test_the_icon_is_the_cover_cut_to_a_square(client, save):
    # A wide cover: red in the middle, blue at the sides, which the square leaves out
    cover = Image.new("RGB", (1200, 600), "blue")
    cover.paste(Image.new("RGB", (600, 600), "red"), (300, 0))
    out = BytesIO()
    cover.save(out, format="JPEG")
    save(out.getvalue())

    icon = _icon(client)

    assert icon.size == (180, 180)
    for corner in [(0, 0), (179, 0), (0, 179), (179, 179)]:
        red, green, blue = icon.getpixel(corner)[:3]
        assert red > 200 and blue < 60, corner


def test_without_a_cover_the_icon_is_the_default_cover(app, client, save):
    save(None)

    icon = _icon(client)

    default = Image.open(Path(app.static_folder) / "images" / "default_cover.jpg").convert("RGB")
    assert icon.size == (180, 180)
    # Scaled the same way to within a few shades
    for spot in [(20, 20), (90, 90), (160, 140)]:
        got, expected = icon.convert("RGB").getpixel(spot), default.resize((180, 180)).getpixel(spot)
        assert all(abs(a - b) <= 8 for a, b in zip(got, expected)), spot


def test_a_cover_that_cannot_be_read_gives_the_default_cover(app, client, save):
    save(b"not an image")

    icon = _icon(client)

    save(None)
    without = _icon(client)
    assert icon.tobytes() == without.tobytes()


def test_the_icon_is_opaque(client, save):
    # iOS fills a transparent part of an icon with black
    save(_image((300, 300), "white"))

    assert _icon(client).mode == "RGB"


def test_a_mixtape_that_is_not_there_has_no_icon(client):
    assert client.get("/play/share/not-there/icon-180.png").status_code == 404


def test_the_player_names_the_mixtapes_icon_for_ios(client, save):
    save(None)

    page = client.get(f"/play/share/{SLUG}").get_data(as_text=True)

    assert re.findall(r'<link rel="apple-touch-icon" href="([^"]*)"', page) == [ICON]


@pytest.mark.parametrize("size", [180, 192, 512])
def test_the_icon_comes_in_the_sizes_ios_and_android_ask_for(client, save, size):
    save(_image((1200, 800), "white"))

    assert _icon(client, f"/play/share/{SLUG}/icon-{size}.png").size == (size, size)


def test_no_icon_comes_in_another_size(client, save):
    # Each is made when asked for: any size would let a request make the server draw any image
    save(None)

    assert client.get(f"/play/share/{SLUG}/icon-5000.png").status_code == 404


@pytest.mark.parametrize("cover", [b"cover", None])
def test_the_manifest_names_only_the_mixtapes_own_square_icons(client, save, cover):
    # A cover named as it is needn't be the square it says; the app's icon would be picked
    # over it, and a mixtape without a cover would look like the app
    save(_image((1200, 800), "white") if cover else None)

    icons = client.get(f"/play/share/{SLUG}/manifest.json").get_json()["icons"]

    assert {(icon["src"], icon["sizes"], icon["type"]) for icon in icons} == {
        (f"/play/share/{SLUG}/icon-192.png", "192x192", "image/png"),
        (f"/play/share/{SLUG}/icon-512.png", "512x512", "image/png"),
    }
    for icon in icons:
        size = int(icon["sizes"].split("x")[0])
        assert _icon(client, icon["src"]).size == (size, size)
    assert {icon["purpose"] for icon in icons} == {"any", "maskable"}
