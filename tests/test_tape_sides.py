"""A mixtape can have a side A and a side B: its file keeps where side B starts."""

import json
import os
import re
from pathlib import Path

import pytest

MIXTAPES = Path(os.environ["DATA_ROOT"]) / "mixtapes"


def _tracks(count: int) -> list[dict]:
    return [{"path": f"{n}.mp3", "track": f"Track {n}"} for n in range(count)]


@pytest.fixture
def save(owner):
    """Saves a mixtape of three tracks, or as many as asked; returns its slug."""
    slugs = set()

    def _save(slug=None, count=3, **fields):
        response = owner.post(
            "/editor/save", json={"title": "Sided Tape", "slug": slug, "tracks": _tracks(count), **fields}
        )
        assert response.status_code == 200
        slugs.add(response.get_json()["slug"])
        return response.get_json()["slug"]

    yield _save
    for slug in slugs:
        (MIXTAPES / f"{slug}.json").unlink(missing_ok=True)


def _file(slug: str) -> dict:
    return json.loads((MIXTAPES / f"{slug}.json").read_text())


def _sides(client, slug: str) -> list[str]:
    """The headings and the sides of the tracks, in the order of the player's list."""
    page = client.get(f"/play/share/{slug}").get_data(as_text=True)
    return re.findall(r'side-heading">(Side [AB])<|data-side="([AB])"', page)


def test_the_place_where_side_b_starts_is_kept(save, client):
    slug = save(side_b=1)

    assert _file(slug)["side_b"] == 1
    assert ["".join(found) for found in _sides(client, slug)] == ["Side A", "A", "Side B", "B", "B"]


@pytest.mark.parametrize("side_b", [None, 0, 3, -1, True, 1.5, "1", [1]])
def test_a_place_that_leaves_a_side_empty_gives_no_sides(save, client, side_b):
    slug = save(side_b=side_b)

    assert "side_b" not in _file(slug)
    assert _sides(client, slug) == []


def test_a_mixtape_without_sides_gets_no_field(save):
    assert "side_b" not in _file(save())


def test_the_sides_go_when_the_owner_takes_them_away(save):
    slug = save(side_b=1)

    save(slug=slug, side_b=None)

    assert "side_b" not in _file(slug)


def test_a_file_whose_side_b_no_longer_fits_opens_without_sides(save, owner):
    # As an editor that was open during the update leaves it: fewer tracks, and no word on sides
    slug = save(side_b=2)
    save(slug=slug, count=2)

    assert _sides(owner, slug) == []
    assert '"side_b": null' in owner.get(f"/editor/{slug}").get_data(as_text=True)


def test_a_copy_has_the_same_sides(save, owner):
    slug = save(side_b=2)

    response = owner.post(f"/mixtapes/copy/{slug}", json={"title": "Copied Sides"})

    copy = response.get_json()["slug"]
    try:
        assert _file(copy)["side_b"] == 2
    finally:
        (MIXTAPES / f"{copy}.json").unlink()
