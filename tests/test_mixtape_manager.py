"""Tests for MixtapeManager: slugs, saving, updating, and reading with the collection's tags."""

import json
from pathlib import Path

import pytest

from mixtape_manager import MixtapeManager

TRACK = {"path": "Artist/Album/01 Song.flac", "artist": "Artist", "album": "Album", "track": "Song"}


class Collection:
    """Stands in for the music collection: the tags it has now, by path."""

    def __init__(self, tracks: dict[str, dict] | None = None):
        self.tracks = tracks or {}

    def get_track(self, path: Path) -> dict | None:
        return self.tracks.get(str(path))


@pytest.fixture
def manager(tmp_path) -> MixtapeManager:
    return MixtapeManager(path_mixtapes=tmp_path / "mixtapes", collection=Collection())


def _stored(manager: MixtapeManager, slug: str) -> dict:
    return json.loads((manager.path_mixtapes / f"{slug}.json").read_text(encoding="utf-8"))


# -- Slugs -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title, slug",
    [
        ("Summer Mix", "summer-mix"),
        ("Road_Trip  2026!", "road-trip-2026"),
        ("  --Rock & Roll--  ", "rock-roll"),
        ("夏の歌", "untitled"),
    ],
)
def test_the_slug_is_made_from_the_title(manager, title, slug):
    assert manager.save({"title": title, "tracks": [TRACK]}) == slug


def test_a_slug_already_taken_gets_a_number(manager):
    slugs = [manager.save({"title": "Same", "tracks": [TRACK]}) for _ in range(3)]

    assert slugs == ["same", "same-1", "same-2"]


def test_the_slug_stays_when_the_title_changes(manager):
    slug = manager.save({"title": "First title", "tracks": [TRACK]})

    assert manager.update(slug, {"title": "Second title"}) == slug
    assert _stored(manager, slug)["title"] == "Second title"
    assert not (manager.path_mixtapes / "second-title.json").exists()


# -- Saving and updating -----------------------------------------------------------------


def test_a_new_mixtape_gets_both_times_and_the_schema_version(manager):
    slug = manager.save({"title": "New", "tracks": [TRACK]})

    stored = _stored(manager, slug)
    assert stored["created_at"] == stored["updated_at"]
    assert stored["schema_version"] == MixtapeManager.CURRENT_SCHEMA_VERSION


def test_a_save_with_a_known_client_id_changes_that_mixtape(manager):
    slug = manager.save({"title": "Once", "tracks": [TRACK], "client_id": "abc"})

    again = manager.save({"title": "Once, changed", "tracks": [TRACK], "client_id": "abc"})

    assert again == slug
    assert [file.stem for file in manager.path_mixtapes.glob("*.json")] == [slug]
    assert _stored(manager, slug)["title"] == "Once, changed"


def test_an_update_changes_only_the_fields_the_editor_may_change(manager):
    slug = manager.save({"title": "Kept", "tracks": [TRACK], "client_id": "abc"})
    before = _stored(manager, slug)

    manager.update(slug, {"liner_notes": "New notes", "created_at": "1999-01-01T00:00:00", "sharing": {"withdrawn": True}})

    after = _stored(manager, slug)
    assert after["liner_notes"] == "New notes"
    assert after["created_at"] == before["created_at"]
    assert "sharing" not in after
    assert after["client_id"] == "abc"
    assert after["updated_at"] >= before["updated_at"]


def test_updating_a_mixtape_that_is_not_there_raises(manager):
    with pytest.raises(FileNotFoundError):
        manager.update("not-there", {"title": "x"})


# -- Reading -----------------------------------------------------------------------------


def test_reading_takes_the_tags_the_collection_has_now(tmp_path):
    retagged = {**TRACK, "track": "Song (Remastered)", "filename": "01 Song.flac", "duration": 200, "cover": "covers/a.jpg"}
    manager = MixtapeManager(path_mixtapes=tmp_path / "mixtapes", collection=Collection({TRACK["path"]: retagged}))
    slug = manager.save({"title": "Tags", "tracks": [dict(TRACK)]})

    track = manager.get(slug)["tracks"][0]

    assert track["track"] == "Song (Remastered)"
    assert track["duration"] == 200
    assert track["cover"] == "covers/a.jpg"


def test_reading_uses_the_file_when_a_track_is_not_in_the_collection(manager):
    slug = manager.save({"title": "Gone", "tracks": [dict(TRACK)]})

    mixtape = manager.get(slug)

    assert mixtape["slug"] == slug
    assert mixtape["tracks"][0]["track"] == "Song"


def test_a_mixtape_without_tracks_reads_as_none(manager):
    slug = manager.save({"title": "Empty", "tracks": []})

    assert manager.get(slug) is None


def test_an_old_mixtape_is_read_in_the_current_fields(manager):
    (manager.path_mixtapes / "old.json").write_text(
        json.dumps({"title": "Old", "saved_at": "2024-05-01T10:00:00", "tracks": [{"path": TRACK["path"], "title": "Song"}]}),
        encoding="utf-8",
    )

    mixtape = manager.get("old")

    assert mixtape["updated_at"] == "2024-05-01T10:00:00"
    assert "saved_at" not in mixtape
    assert mixtape["tracks"][0]["track"] == "Song"
    assert mixtape["liner_notes"] == ""
    assert mixtape["client_id"] is None
