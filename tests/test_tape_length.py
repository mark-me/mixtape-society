"""A mixtape can have a tape length, C60 or C90, which its file keeps and only the editor shows."""

import json
import os
import re
from pathlib import Path

import pytest

from mixtape_manager.mixtape_manager import TAPE_LENGTHS

MIXTAPES = Path(os.environ["DATA_ROOT"]) / "mixtapes"
SRC = Path(__file__).parent.parent / "src"


@pytest.fixture
def save(owner):
    """Saves a mixtape of one track; returns its slug."""
    slugs = set()

    def _save(slug=None, **fields):
        response = owner.post(
            "/editor/save",
            json={"title": "Taped", "slug": slug, "tracks": [{"path": "a.mp3", "track": "A"}], **fields},
        )
        assert response.status_code == 200
        slugs.add(response.get_json()["slug"])
        return response.get_json()["slug"]

    yield _save
    for slug in slugs:
        (MIXTAPES / f"{slug}.json").unlink(missing_ok=True)


def _file(slug: str) -> dict:
    return json.loads((MIXTAPES / f"{slug}.json").read_text())


@pytest.mark.parametrize("minutes", TAPE_LENGTHS)
def test_the_tape_is_kept_for_the_editor(save, owner, minutes):
    slug = save(tape_length=minutes)

    assert _file(slug)["tape_length"] == minutes
    assert f'"tape_length": {minutes}' in owner.get(f"/editor/{slug}").get_data(as_text=True)


@pytest.mark.parametrize("minutes", [None, 0, 61, True, 60.5, "60", [60]])
def test_anything_else_is_no_limit(save, minutes):
    assert "tape_length" not in _file(save(tape_length=minutes))


def test_a_mixtape_without_a_tape_gets_no_field(save):
    assert "tape_length" not in _file(save())


def test_the_tape_goes_when_the_owner_chooses_no_limit(save):
    slug = save(tape_length=60)

    save(slug=slug, tape_length=None)

    assert "tape_length" not in _file(slug)


def test_a_listener_does_not_get_the_tape(save, client):
    slug = save(tape_length=60)

    assert "tape_length" not in client.get(f"/play/share/{slug}").get_data(as_text=True)


def test_a_copy_has_the_same_tape(save, owner):
    response = owner.post(f"/mixtapes/copy/{save(tape_length=90)}", json={"title": "Copied Tape"})

    copy = response.get_json()["slug"]
    try:
        assert _file(copy)["tape_length"] == 90
    finally:
        (MIXTAPES / f"{copy}.json").unlink()


def test_the_editor_and_the_server_know_the_same_tapes():
    script = (SRC / "static/js/editor/tapeLength.js").read_text()
    template = (SRC / "templates/editor.html").read_text()

    known = re.search(r"TAPE_LENGTHS = \[([\d, ]+)\]", script)
    assert known and tuple(map(int, known.group(1).split(","))) == TAPE_LENGTHS
    offered = re.findall(r'<option value="(\d+)">C(\d+)', template)
    assert offered == [(str(minutes), str(minutes)) for minutes in TAPE_LENGTHS]
