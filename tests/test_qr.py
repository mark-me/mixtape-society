"""A QR code opens the link the owner chose: the share link, or the gift with its names and note."""

import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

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
