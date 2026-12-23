"""A QR code opens the link the owner chose: the share link, or the gift with its names and note."""

import io
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from PIL import Image

import routes.qr_blueprint as qr_blueprint

SLUG = "qr-test"
GIFT = {"to": "Sam & Kim", "from": "Mark", "note": "For the drive home, 100% loud"}


@pytest.fixture
def mixtape(app):
    path = Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json"
    path.write_text(
        json.dumps({
            "title": "QR test",
            "created_at": "2026-12-01T12:00:00",
            "updated_at": "2026-12-01T12:00:00",
            "tracks": [{"artist": "A", "album": "B", "track": "C", "path": "QR/track.mp3"}],
        })  # fmt: skip
    )
    yield path
    path.unlink(missing_ok=True)


@pytest.fixture
def encoded(monkeypatch):
    """The links put in QR codes, in place of the images."""
    urls = []

    def remember(url, **_):
        urls.append(url)
        return b"PNG"

    monkeypatch.setattr(qr_blueprint, "generate_mixtape_qr", remember)
    monkeypatch.setattr(qr_blueprint, "generate_mixtape_qr_with_cover", remember)
    return urls


ROUTES = [f"/qr/{SLUG}.png", f"/qr/{SLUG}/download"]


@pytest.mark.parametrize("route", ROUTES)
def test_a_qr_code_opens_the_share_link(owner, mixtape, encoded, route):
    assert owner.get(route).status_code == 200
    assert urlsplit(encoded[0]).path == f"/play/share/{SLUG}"


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize("style", ["playful", "elegant"])
def test_a_gift_qr_code_carries_the_names_and_the_note(owner, mixtape, encoded, route, style):
    assert owner.get(route, query_string={"type": f"gift-{style}", **GIFT}).status_code == 200

    url = urlsplit(encoded[0])
    assert url.path == f"/play/gift-{style}/{SLUG}"
    assert {key: values[0] for key, values in parse_qs(url.query).items()} == GIFT


@pytest.mark.parametrize("route", ROUTES)
def test_a_gift_without_names_or_note_has_a_plain_link(owner, mixtape, encoded, route):
    owner.get(route, query_string={"type": "gift-playful", "to": "", "note": ""})

    assert urlsplit(encoded[0]).query == ""


@pytest.mark.parametrize("route", ROUTES)
def test_the_names_are_not_added_to_a_share_link(owner, mixtape, encoded, route):
    owner.get(route, query_string=GIFT)

    assert urlsplit(encoded[0]).query == ""


def test_a_downloaded_gift_qr_code_is_named_as_a_gift(owner, mixtape, encoded):
    response = owner.get(f"/qr/{SLUG}/download", query_string={"type": "gift-elegant"})

    assert "QR test-gift-qr-code.png" in response.headers["Content-Disposition"]


def test_no_shared_cache_keeps_a_qr_code(owner, mixtape, encoded):
    # The owner gets the codes of mixtapes that are not shared; a listener may not
    response = owner.get(f"/qr/{SLUG}.png")

    assert response.headers["Cache-Control"].startswith("private")


@pytest.fixture
def sizes(monkeypatch):
    """The sizes asked of the QR code functions, in place of the images."""
    asked = []

    def remember(url, size=None, qr_size=None, **_):
        asked.append(size or qr_size)
        return b"PNG"

    monkeypatch.setattr(qr_blueprint, "generate_mixtape_qr", remember)
    monkeypatch.setattr(qr_blueprint, "generate_mixtape_qr_with_cover", remember)
    return asked


@pytest.mark.parametrize(
    ("route", "default", "largest"),
    [(f"/qr/{SLUG}.png", 400, 800), (f"/qr/{SLUG}/download", 800, 1200)],
)
@pytest.mark.parametrize("size", ["abc", "", "1.5"])
def test_a_size_that_is_no_number_gives_the_default_size(owner, mixtape, sizes, route, default, largest, size):
    assert owner.get(route, query_string={"size": size}).status_code == 200
    assert sizes == [default]


@pytest.mark.parametrize(
    ("route", "largest"), [(f"/qr/{SLUG}.png", 800), (f"/qr/{SLUG}/download", 1200)]
)
@pytest.mark.parametrize(("size", "expected"), [("-5", 1), ("0", 1), ("99999", None)])
def test_a_size_out_of_range_is_kept_within_it(owner, mixtape, sizes, route, largest, size, expected):
    assert owner.get(route, query_string={"size": size}).status_code == 200
    assert sizes == [expected or largest]


@pytest.mark.parametrize("route", ROUTES)
def test_a_qr_code_has_the_logo_in_the_middle(owner, mixtape, route, capsys):
    response = owner.get(route)

    code = Image.open(io.BytesIO(response.data)).convert("RGB")
    # The code is the square at the bottom, above 40 pixels of padding in the download
    bottom = code.height - (0 if route.endswith(".png") else 40)
    middle = (code.width // 2, bottom - code.width // 2)
    around = code.crop((middle[0] - 40, middle[1] - 25, middle[0] + 40, middle[1] + 25))
    # The code itself is navy blue on white; the grey of the cassette is in the logo alone
    greys = sum(
        count
        for count, (r, g, b) in around.getcolors(around.width * around.height)
        if max(r, g, b) - min(r, g, b) < 8 and 60 < r < 180
    )
    assert greys > around.width * around.height * 0.2
    assert "Failed" not in capsys.readouterr().out


def test_a_qr_code_can_do_without_the_logo(owner, mixtape):
    with_logo = owner.get(f"/qr/{SLUG}.png").data

    assert owner.get(f"/qr/{SLUG}.png", query_string={"logo": "false"}).data != with_logo
