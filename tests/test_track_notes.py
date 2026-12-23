"""A mixtape's track can have a note: short, plain text, kept in the mixtape's file."""

import json
import os
from pathlib import Path

import pytest

MIXTAPES = Path(os.environ["DATA_ROOT"]) / "mixtapes"


@pytest.fixture
def save(owner):
    """Saves a mixtape of one track with this note; returns the response."""
    slugs = []

    def _save(slug=None, **track):
        response = owner.post(
            "/editor/save",
            json={"title": "Noted Tape", "slug": slug, "tracks": [{"path": "a.mp3", "track": "A", **track}]},
        )
        if response.status_code == 200:
            slugs.append(response.get_json()["slug"])
        return response

    yield _save
    for slug in slugs:
        (MIXTAPES / f"{slug}.json").unlink(missing_ok=True)


def _kept(response) -> dict:
    """The track as the mixtape's file has it."""
    slug = response.get_json()["slug"]
    return json.loads((MIXTAPES / f"{slug}.json").read_text())["tracks"][0]


def test_a_note_is_kept_as_one_line(save):
    assert _kept(save(note="  We danced\nto this. "))["note"] == "We danced to this."


@pytest.mark.parametrize("track", [{}, {"note": ""}, {"note": " \n "}, {"note": None}])
def test_a_track_without_a_note_gets_no_field(save, track):
    assert "note" not in _kept(save(**track))


def test_an_emptied_note_goes(save):
    slug = save(note="Not for long").get_json()["slug"]

    assert "note" not in _kept(save(slug=slug, note=""))


def test_a_note_has_a_largest_length(save):
    assert _kept(save(note="é" * 280))["note"] == "é" * 280

    refused = save(note="é" * 281)
    assert refused.status_code == 400
    assert "280" in refused.get_json()["error"]


@pytest.mark.parametrize("note", [42, ["text"], {"a": 1}])
def test_a_note_that_is_not_text_is_refused(save, note):
    assert save(note=note).status_code == 400


def test_the_player_gets_the_note_as_text(save, client):
    slug = save(note='"><img src=x onerror=alert(1)>').get_json()["slug"]

    page = client.get(f"/play/share/{slug}").get_data(as_text=True)

    assert "<img src=x" not in page
    assert 'data-note="&#34;&gt;&lt;img src=x onerror=alert(1)&gt;"' in page


def test_a_track_without_a_note_looks_as_before(save, client):
    slug = save().get_json()["slug"]

    assert "data-note" not in client.get(f"/play/share/{slug}").get_data(as_text=True)
