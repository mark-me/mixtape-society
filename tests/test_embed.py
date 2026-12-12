"""The embedded player: a small page for a mixtape that any site may show in a frame."""

import json
import os
import re
from pathlib import Path

import pytest

MUSIC = Path(os.environ["MUSIC_ROOT"])
SLUG = "embed-test"
EMBED = f"/play/embed/{SLUG}"


@pytest.fixture
def mixtape(app):
    folder = MUSIC / "Embed"
    folder.mkdir(exist_ok=True)
    (folder / "track one.mp3").write_bytes(b"ID3 audio")
    path = Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json"
    path.write_text(
        json.dumps({
            "title": "Embed <test>",
            "created_at": "2026-12-01T12:00:00",
            "updated_at": "2026-12-01T12:00:00",
            "tracks": [{"artist": "A", "album": "B", "track": "C", "duration": "4:11", "path": "Embed/track one.mp3"}],
        })  # fmt: skip
    )
    yield path
    path.unlink(missing_ok=True)
    for file in folder.iterdir():
        file.unlink()
    folder.rmdir()


def withdraw(path: Path) -> None:
    data = json.loads(path.read_text())
    data["sharing"] = {"withdrawn": True}
    path.write_text(json.dumps(data))


def test_the_embedded_player_shows_the_mixtape_and_its_tracks(client, mixtape):
    response = client.get(EMBED)

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Embed &lt;test&gt;" in page
    assert 'data-src="/play/Embed/track%20one.mp3?quality=medium"' in page
    assert "4:11" in page
    assert f'href="/play/share/{SLUG}"' in page


def test_any_site_may_frame_the_embedded_player(client, mixtape):
    headers = client.get(EMBED).headers

    assert "X-Frame-Options" not in headers
    assert "frame-ancestors *" in headers["Content-Security-Policy-Report-Only"]
    # The other headers stay
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_every_other_page_stays_out_of_frames(client, mixtape):
    headers = client.get(f"/play/share/{SLUG}").headers

    assert headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy-Report-Only"]


def test_the_embedded_player_loads_nothing_from_elsewhere(client, mixtape):
    # A page on another site shows it: it gets its tracks and cover from this server only
    page = client.get(EMBED).get_data(as_text=True)

    addresses = re.findall(r'(?:src|href)="([^"]*)"', page)
    assert addresses
    for address in addresses:
        # A path on this server: not another host, nor one without a scheme (//host/...)
        assert address.startswith("/") and not address.startswith("//"), address


def test_a_mixtape_no_longer_shared_is_not_played_in_a_frame(client, mixtape):
    withdraw(mixtape)

    response = client.get(EMBED)

    assert response.status_code == 410
    assert response.headers["Cache-Control"] == "no-store"
    page = response.get_data(as_text=True)
    assert "no longer shared" in page
    assert "Embed" not in page.split("<body>")[1]


def test_the_owner_gets_no_more_than_a_listener(owner, mixtape):
    # In a frame on another site the browser sends no login cookie, so the page doesn't count on one
    withdraw(mixtape)

    assert owner.get(EMBED).status_code == 410


def test_an_unknown_mixtape_is_not_found(client):
    assert client.get("/play/embed/no-such-mixtape").status_code == 404
