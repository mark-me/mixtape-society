"""The owner withdraws a mixtape's link, or shares it for a time: then listeners can't play it."""

import json
import os
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from mixtape_manager.sharing import TERMS, is_shared, share_state, sharing_for

MUSIC = Path(os.environ["MUSIC_ROOT"])
SLUG = "sharing-test"
NOW = datetime(2026, 12, 10, 21, 30)

PUBLIC_PAGES = [
    f"/play/share/{SLUG}",
    f"/play/gift-playful/{SLUG}",
    f"/play/gift-elegant/{SLUG}",
]
PUBLIC_FILES = [
    f"/play/share/{SLUG}/playlist.m3u8",
    f"/play/share/{SLUG}/manifest.json",
    f"/play/share/{SLUG}/icon-180.png",
    f"/play/share/{SLUG}/icon-512.png",
    f"/play/share/{SLUG}/offline.json",
    # The QR codes show the title and the cover, which a withdrawn mixtape no longer gives away
    f"/qr/{SLUG}.png",
    f"/qr/{SLUG}.png?type=gift-elegant&to=Sam",
    f"/qr/{SLUG}/download",
    # The cover, as it is and as the share picture (#410)
    f"/play/covers/{SLUG}.jpg",
    f"/og/cover/{SLUG}.jpg",
]


# -- The rules ---------------------------------------------------------------------------


def test_a_mixtape_without_the_field_is_shared_without_an_end():
    # Every mixtape saved before sharing could end: its links keep working
    assert share_state({"title": "Old"}, NOW) == {"shared": True, "until": None}


def test_a_withdrawn_mixtape_is_not_shared():
    assert share_state({"sharing": {"withdrawn": True}}, NOW) == {
        "shared": False,
        "until": None,
        "reason": "withdrawn",
    }


def test_a_mixtape_is_shared_until_its_time_is_over():
    mixtape = {"sharing": {"until": "2026-12-11T21:30:00"}}

    assert is_shared(mixtape, NOW)
    assert is_shared(mixtape, datetime(2026, 12, 11, 21, 29))
    assert share_state(mixtape, datetime(2026, 12, 11, 21, 30)) == {
        "shared": False,
        "until": "2026-12-11T21:30:00",
        "reason": "expired",
    }


@pytest.mark.parametrize("field", [None, "yes", {"until": "not a time"}, {"until": 12}])
def test_a_field_that_makes_no_sense_leaves_the_mixtape_shared(field):
    # Better a link that keeps working than one that breaks over a field nobody wrote
    assert is_shared({"sharing": field}, NOW)


@pytest.mark.parametrize("term, days", [("day", 1), ("week", 7), ("month", 30)])
def test_a_term_shares_for_that_many_days(term, days):
    assert sharing_for(term, NOW) == {"until": (NOW + timedelta(days=days)).isoformat()}


def test_sharing_without_an_end_needs_no_field():
    assert sharing_for("forever", NOW) is None


def test_no_term_withdraws():
    assert sharing_for(None, NOW) == {"withdrawn": True}


def test_an_unknown_term_is_refused():
    with pytest.raises(ValueError):
        sharing_for("year", NOW)


# -- In the app --------------------------------------------------------------------------


@pytest.fixture
def mixtape(app):
    folder = MUSIC / "Sharing"
    folder.mkdir(exist_ok=True)
    (folder / "track.mp3").write_bytes(b"ID3 audio")
    cover = Path(app.config["COVER_DIR"]) / f"{SLUG}.jpg"
    image = BytesIO()
    Image.new("RGB", (64, 64), "teal").save(image, format="JPEG")
    cover.write_bytes(image.getvalue())
    path = Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json"
    path.write_text(
        json.dumps({
            "title": "Sharing test",
            "cover": f"covers/{SLUG}.jpg",
            "created_at": "2026-12-01T12:00:00",
            "updated_at": "2026-12-01T12:00:00",
            "tracks": [{"artist": "A", "album": "B", "track": "C", "path": "Sharing/track.mp3"}],
        })  # fmt: skip
    )
    yield path
    path.unlink(missing_ok=True)
    cover.unlink(missing_ok=True)
    for file in folder.iterdir():
        file.unlink()
    folder.rmdir()


def set_sharing(path: Path, sharing: dict | None) -> None:
    data = json.loads(path.read_text())
    data.pop("sharing", None)
    if sharing is not None:
        data["sharing"] = sharing
    path.write_text(json.dumps(data))


@pytest.mark.parametrize("url", PUBLIC_PAGES + PUBLIC_FILES)
def test_a_shared_mixtape_opens_for_listeners(client, mixtape, url):
    assert client.get(url).status_code == 200


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_a_withdrawn_mixtape_tells_listeners_it_is_no_longer_shared(client, mixtape, url):
    set_sharing(mixtape, {"withdrawn": True})

    response = client.get(url)

    assert response.status_code == 410
    assert b"This mixtape is no longer shared" in response.data
    # Not kept by the browser, which would go on showing it once the mixtape is shared again
    assert response.headers["Cache-Control"] == "no-store"
    assert b"Sharing test" not in response.data


@pytest.mark.parametrize("url", PUBLIC_FILES)
def test_a_withdrawn_mixtape_gives_none_of_its_files(client, mixtape, url):
    set_sharing(mixtape, {"withdrawn": True})

    response = client.get(url)

    assert response.status_code == 410
    assert response.headers["Cache-Control"] == "no-store"


def test_an_expired_mixtape_is_no_longer_shared(client, mixtape):
    set_sharing(mixtape, {"until": (datetime.now() - timedelta(minutes=1)).isoformat()})

    assert client.get(f"/play/share/{SLUG}").status_code == 410


def test_a_mixtape_shared_for_a_time_opens_until_then(client, mixtape):
    set_sharing(mixtape, {"until": (datetime.now() + timedelta(days=1)).isoformat()})

    assert client.get(f"/play/share/{SLUG}").status_code == 200


def test_the_tracks_of_a_withdrawn_mixtape_can_no_longer_be_streamed(client, mixtape):
    assert client.get("/play/Sharing/track.mp3").status_code == 200

    set_sharing(mixtape, {"withdrawn": True})

    assert client.get("/play/Sharing/track.mp3").status_code == 404


def test_the_tracks_stop_when_the_time_is_over_without_a_change_to_the_file(
    client, mixtape, monkeypatch
):
    set_sharing(mixtape, {"until": (datetime.now() + timedelta(hours=1)).isoformat()})
    assert client.get("/play/Sharing/track.mp3").status_code == 200

    import mixtape_manager.mixtape_manager as manager

    later = datetime.now() + timedelta(hours=2)
    monkeypatch.setattr(manager, "datetime", type("Later", (datetime,), {"now": staticmethod(lambda: later)}))

    assert client.get("/play/Sharing/track.mp3").status_code == 404


def test_a_track_in_another_shared_mixtape_still_streams(client, app, mixtape):
    set_sharing(mixtape, {"withdrawn": True})
    other = Path(app.config["MIXTAPE_DIR"]) / "sharing-other.json"
    other.write_text(json.dumps({"title": "Other", "tracks": [{"path": "Sharing/track.mp3"}]}))
    try:
        assert client.get("/play/Sharing/track.mp3").status_code == 200
    finally:
        other.unlink()


@pytest.mark.parametrize("url", PUBLIC_PAGES + PUBLIC_FILES)
def test_the_owner_still_opens_a_withdrawn_mixtape(owner, mixtape, url):
    set_sharing(mixtape, {"withdrawn": True})

    assert owner.get(url).status_code == 200


def test_the_owner_is_told_the_mixtape_is_not_shared(owner, mixtape):
    set_sharing(mixtape, {"withdrawn": True})

    assert b'id="not-shared-notice"' in owner.get(f"/play/share/{SLUG}").data


def test_the_owner_is_not_told_so_while_it_is_shared(owner, mixtape):
    assert b'id="not-shared-notice"' not in owner.get(f"/play/share/{SLUG}").data


# -- The owner changes it ----------------------------------------------------------------


def test_the_owner_sees_whether_a_mixtape_is_shared(owner, mixtape):
    response = owner.get(f"/mixtapes/sharing/{SLUG}")

    assert response.get_json() == {"shared": True, "until": None}


def test_the_owner_withdraws_a_mixtape(owner, client, mixtape):
    response = owner.post(f"/mixtapes/sharing/{SLUG}", json={"term": None})

    assert response.get_json() == {"shared": False, "until": None, "reason": "withdrawn"}
    assert json.loads(mixtape.read_text())["sharing"] == {"withdrawn": True}


def test_withdrawing_is_no_change_to_the_mixtape(owner, mixtape):
    owner.post(f"/mixtapes/sharing/{SLUG}", json={"term": None})

    assert json.loads(mixtape.read_text())["updated_at"] == "2026-12-01T12:00:00"


@pytest.mark.parametrize("term", [t for t in TERMS if TERMS[t]])
def test_the_owner_shares_a_mixtape_for_a_time(owner, mixtape, term):
    state = owner.post(f"/mixtapes/sharing/{SLUG}", json={"term": term}).get_json()

    until = datetime.fromisoformat(state["until"])
    assert state["shared"]
    assert abs(until - (datetime.now() + timedelta(days=TERMS[term]))) < timedelta(minutes=1)


def test_the_owner_shares_a_withdrawn_mixtape_again_without_an_end(owner, mixtape):
    set_sharing(mixtape, {"withdrawn": True})

    state = owner.post(f"/mixtapes/sharing/{SLUG}", json={"term": "forever"}).get_json()

    assert state == {"shared": True, "until": None}
    assert "sharing" not in json.loads(mixtape.read_text())


def test_saving_the_mixtape_keeps_whether_it_is_shared(app, mixtape):
    set_sharing(mixtape, {"withdrawn": True})

    from mixtape_manager import MixtapeManager

    # As the editor saves it: the fields it sends replace those in the file, the rest stays

    manager = MixtapeManager(path_mixtapes=Path(app.config["MIXTAPE_DIR"]), collection=None)
    manager.update(SLUG, {"title": "Sharing test, again"})

    assert json.loads(mixtape.read_text())["sharing"] == {"withdrawn": True}


@pytest.mark.parametrize(
    "body", [{"term": "year"}, {"term": 7}, {}, "not json", None]
)
def test_a_request_the_owner_could_not_have_meant_is_refused(owner, mixtape, body):
    if body is None:
        response = owner.post(f"/mixtapes/sharing/{SLUG}")
    elif isinstance(body, str):
        response = owner.post(f"/mixtapes/sharing/{SLUG}", data=body)
    else:
        response = owner.post(f"/mixtapes/sharing/{SLUG}", json=body)

    assert response.status_code == 400
    assert "sharing" not in json.loads(mixtape.read_text())


def test_an_unknown_mixtape_is_not_found(owner):
    assert owner.get("/mixtapes/sharing/nothing").status_code == 404
    assert owner.post("/mixtapes/sharing/nothing", json={"term": None}).status_code == 404


def test_a_listener_cannot_change_it(client, mixtape):
    response = client.post(f"/mixtapes/sharing/{SLUG}", json={"term": None})

    assert response.status_code == 302
    assert "sharing" not in json.loads(mixtape.read_text())


def test_the_browse_page_shows_which_mixtapes_are_not_shared(owner, mixtape):
    set_sharing(mixtape, {"withdrawn": True})

    page = owner.get("/mixtapes/").data.decode()

    assert f'data-slug="{SLUG}"' in page
    assert "Not shared" in page
