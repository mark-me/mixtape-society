"""An update doesn't break what you have: this version opens the data of every earlier release.

Each folder in tests/upgrade is the data a release left behind (scripts/make-upgrade-snapshot.sh
makes one for each release). The test starts this version of the app on a copy of it and checks
that every mixtape opens and plays as that release showed it, with its cover, liner notes and
sharing; that the gift preferences are kept; and that a backup the release made restores.

A change to how a mixtape is stored that leaves the data of a release behind fails here: it
needs a migration.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

UPGRADE = Path(__file__).parent / "upgrade"
ROOT = Path(__file__).parent.parent
SRC = ROOT / "src"
CHANGELOG = ROOT / "docs-site" / "docs" / "project" / "changelog.md"
PARTS = ["music", "data", "backup.zip", "expected.json"]
SNAPSHOTS = sorted(path for path in UPGRADE.iterdir() if path.is_dir() and path.name.startswith("v"))


@pytest.fixture(scope="module", params=SNAPSHOTS, ids=[path.name for path in SNAPSHOTS])
def upgraded(request, tmp_path_factory) -> tuple[dict, dict]:
    """What this version shows on a release's data, and what the release showed.

    Once for each release: the tests below only read it.
    """
    snapshot = request.param
    if not all((snapshot / part).exists() for part in PARTS):
        pytest.fail(f"{snapshot.name} is not a whole snapshot: make it again")
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    tmp_path = tmp_path_factory.mktemp(snapshot.name)
    # A copy: the app writes to its data, and migrates it
    shutil.copytree(snapshot / "music", tmp_path / "music")
    shutil.copytree(snapshot / "data", tmp_path / "data")
    result = subprocess.run(
        [sys.executable, str(UPGRADE / "check_upgrade.py"), tmp_path / "music", tmp_path / "data", snapshot / "backup.zip"],
        cwd=SRC,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr[-3000:]
    seen = json.loads(result.stdout.strip().splitlines()[-1])
    assert "error" not in seen, seen
    return seen, json.loads((snapshot / "expected.json").read_text())


def test_the_latest_release_has_a_snapshot():
    latest = re.search(r"^## .*\b(v\d+\.\d+\.\d+)(?: \{#v\d+\})?\s*$", CHANGELOG.read_text(encoding="utf-8"), re.M)
    assert latest, "No release in the changelog"
    release = latest.group(1)
    assert UPGRADE / release in SNAPSHOTS, (
        f"No snapshot of {release} in tests/upgrade: make it with scripts/make-upgrade-snapshot.sh {release} HEAD"
    )


def test_every_snapshot_is_whole():
    for snapshot in SNAPSHOTS:
        missing = [part for part in PARTS if not (snapshot / part).exists()]
        assert not missing, f"{snapshot.name} lacks {', '.join(missing)}: make it again"


def test_every_mixtape_opens_as_the_release_showed_it(upgraded):
    seen, expected = upgraded

    assert seen["login"] == 302
    assert seen["browse"] == sorted(expected["mixtapes"])
    for slug, was in expected["mixtapes"].items():
        now = seen["mixtapes"][slug]
        assert now["editor"] == 200, slug
        assert now["title"] == was["title"], slug
        assert now["liner_notes"] == was["liner_notes"], slug
        assert now["tracks"] == was["tracks"], slug


def test_every_mixtape_plays_for_a_listener(upgraded):
    seen, expected = upgraded

    for slug, was in expected["mixtapes"].items():
        now = seen["mixtapes"][slug]
        assert now["player"] == 200, slug
        assert now["player_tracks"] == was["tracks"], slug
        assert now["pages"] == {"gift-playful": 200, "gift-elegant": 200, "embed": 200}, slug
        for path, stream in now["streams"].items():
            # At the quality the player asks for first: audio made from the file
            assert stream["medium"] == [200, "audio", True], (slug, path)
            # As it is: the file itself
            assert stream["original"] == [200, True], (slug, path)
        # A mixtape saved before sharing could end is shared, without an end
        assert now["sharing"] == {"shared": True, "until": None}, slug


def test_the_covers_still_show(upgraded):
    seen, expected = upgraded

    for slug, was in expected["mixtapes"].items():
        now = seen["mixtapes"][slug]
        # The owner's own cover, byte for byte
        assert now["cover"] == was["cover"], slug
        # Every track that showed its album's cover still does
        for path in was["track_covers"]:
            assert now["track_covers"][path] == [200, "image"], (slug, path)


def test_the_gift_preferences_are_kept(upgraded):
    seen, expected = upgraded

    assert {key: seen["preferences"].get(key) for key in expected["preferences"]} == expected["preferences"]


def test_a_backup_of_the_release_restores(upgraded):
    seen, expected = upgraded
    slug = seen["restored"]["slug"]
    was = expected["mixtapes"][slug]

    # The mixtape is gone first, so the restore is what brings it back
    assert seen["deleted"] == 200
    assert seen["gone"] == {"editor": 404, "player": 404, "browse": False}
    assert seen["reset"] == 200
    assert seen["restore"] == 302
    assert seen["outcome"]["restored"] == [was["title"]]
    others = {mixtape["title"] for other, mixtape in expected["mixtapes"].items() if other != slug}
    assert set(seen["outcome"]["skipped"]) == others
    assert seen["outcome"]["missing_tracks"] == {}
    assert seen["outcome"]["preferences_restored"] is True
    restored = seen["restored"]
    assert restored["title"] == was["title"]
    assert restored["liner_notes"] == was["liner_notes"]
    assert restored["tracks"] == was["tracks"]
    assert restored["cover"] == was["cover"]
    assert {key: restored["preferences"].get(key) for key in expected["preferences"]} == expected["preferences"]
