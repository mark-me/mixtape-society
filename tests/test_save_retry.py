"""A save of a new mixtape that is sent again, as when its answer got lost, makes no second mixtape."""

import os
from pathlib import Path

import pytest

MIXTAPES = Path(os.environ["DATA_ROOT"]) / "mixtapes"


@pytest.fixture
def saved():
    slugs = []
    yield slugs
    for slug in slugs:
        (MIXTAPES / f"{slug}.json").unlink(missing_ok=True)


def _save(owner, title, client_id):
    response = owner.post(
        "/editor/save",
        json={"title": title, "tracks": [{"path": "a.mp3"}], "client_id": client_id},
    )
    assert response.status_code == 200
    return response.get_json()


def test_a_retried_first_save_updates_the_mixtape_it_made(owner, saved):
    first = _save(owner, "Retry Tape", "c0ffee-1")
    saved.append(first["slug"])
    before = set(MIXTAPES.glob("*.json"))

    again = _save(owner, "Retry Tape, renamed", "c0ffee-1")

    assert again["slug"] == first["slug"]
    assert again["client_id"] == "c0ffee-1"
    assert set(MIXTAPES.glob("*.json")) == before


def test_another_new_mixtape_is_made_apart(owner, saved):
    first = _save(owner, "Tape One", "id-one")
    second = _save(owner, "Tape One", "id-two")
    saved.extend([first["slug"], second["slug"]])

    assert first["slug"] != second["slug"]


@pytest.mark.parametrize("client_id", [None, "", 42, "x" * 101])
def test_an_id_that_is_not_one_is_left_out(owner, saved, client_id):
    first = _save(owner, "Odd Id Tape", client_id)
    second = _save(owner, "Odd Id Tape", client_id)
    saved.extend([first["slug"], second["slug"]])

    assert first["slug"] != second["slug"]
    assert first["client_id"] is None
