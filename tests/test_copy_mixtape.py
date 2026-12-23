"""The owner copies a mixtape: the copy starts the same, and is a mixtape of its own from then on."""

import json
import os
from pathlib import Path

import pytest
from PIL import Image

MIXTAPES = Path(os.environ["DATA_ROOT"]) / "mixtapes"
COVERS = MIXTAPES / "covers"
SLUG = "copy-original"
TRACKS = [{"path": "a.mp3", "track": "A", "note": "Our song"}, {"path": "b.mp3", "track": "B"}]


@pytest.fixture(autouse=True)
def original(app):
    before = {*MIXTAPES.glob("*.json"), *COVERS.glob("*.jpg")}
    COVERS.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (300, 300), "teal").save(COVERS / f"{SLUG}.jpg")
    file = MIXTAPES / f"{SLUG}.json"
    file.write_text(json.dumps({
        "title": "Original",
        "liner_notes": "For *you*",
        "tracks": TRACKS,
        "cover": f"covers/{SLUG}.jpg",
        "client_id": "the-original",
        "created_at": "2025-01-01T12:00:00",
        "updated_at": "2025-01-02T12:00:00",
        "schema_version": 2,
    }))  # fmt: skip
    yield file
    for made in {*MIXTAPES.glob("*.json"), *COVERS.glob("*.jpg")} - before:
        made.unlink()


def _copy(owner, title="Variant", slug=SLUG):
    return owner.post(f"/mixtapes/copy/{slug}", json={"title": title})


def _read(slug) -> dict:
    return json.loads((MIXTAPES / f"{slug}.json").read_text())


def test_a_copy_has_the_tracks_notes_and_cover(owner):
    answer = _copy(owner, "  Variant ").get_json()

    assert answer == {"slug": "variant", "url": "/editor/variant"}
    copy = _read("variant")
    assert (copy["title"], copy["liner_notes"], copy["tracks"]) == ("Variant", "For *you*", TRACKS)
    assert copy["cover"] == "covers/variant.jpg"
    assert (COVERS / "variant.jpg").read_bytes() == (COVERS / f"{SLUG}.jpg").read_bytes()
    assert copy["created_at"] == copy["updated_at"] > "2026"
    assert owner.get(answer["url"]).status_code == 200


def test_the_original_stays_as_it_is(owner, original):
    before = original.read_bytes()

    _copy(owner)

    assert original.read_bytes() == before


def test_a_copy_is_not_shared_until_the_owner_shares_it(owner, app):
    _copy(owner)
    listener = app.test_client()

    assert listener.get("/play/share/variant").status_code == 410
    assert listener.get(f"/play/share/{SLUG}").status_code == 200

    owner.post("/mixtapes/sharing/variant", json={"term": "forever"})
    owner.post(f"/mixtapes/sharing/{SLUG}", json={"term": None})

    assert listener.get("/play/share/variant").status_code == 200
    assert listener.get(f"/play/share/{SLUG}").status_code == 410


def test_changing_and_deleting_the_copy_leaves_the_original(owner, original):
    before = original.read_bytes()
    _copy(owner)

    changed = {"slug": "variant", "title": "Changed", "tracks": [{"path": "c.mp3"}], "client_id": None}
    assert owner.post("/editor/save", json=changed).status_code == 200
    owner.post("/mixtapes/delete/variant")

    assert original.read_bytes() == before
    assert (COVERS / f"{SLUG}.jpg").exists()
    assert not (COVERS / "variant.jpg").exists()


def test_deleting_the_original_leaves_the_copy(owner):
    _copy(owner)

    owner.post(f"/mixtapes/delete/{SLUG}")

    assert (COVERS / "variant.jpg").exists()
    assert _read("variant")["tracks"] == TRACKS


def test_a_late_save_of_the_original_does_not_reach_the_copy(owner, original):
    # A save sent again finds its mixtape by the client_id: a copy with the same one could be found
    _copy(owner)

    assert "client_id" not in _read("variant")


def test_a_copy_with_the_same_title_gets_a_number(owner):
    assert _copy(owner, "Copy original").get_json()["slug"] == f"{SLUG}-1"


@pytest.mark.parametrize("cover", [None, "covers/gone.jpg", "covers/../../secret.jpg"])
def test_a_mixtape_without_a_cover_to_copy(owner, original, cover):
    original.write_text(json.dumps(json.loads(original.read_text()) | {"cover": cover}))

    _copy(owner)

    assert "cover" not in _read("variant")


@pytest.mark.parametrize("title", [None, "", "   ", 7, "x" * 201])
def test_a_copy_needs_a_title(owner, title):
    assert _copy(owner, title).status_code == 400


def test_a_mixtape_that_is_not_there(owner):
    assert _copy(owner, slug="no-such-tape").status_code == 404


def test_a_listener_can_not_copy(client):
    assert _copy(client).status_code == 302
    assert not (MIXTAPES / "variant.json").exists()
