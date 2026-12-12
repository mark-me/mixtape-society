"""An update doesn't break what you have: this version opens the data of every earlier release.

Each folder in tests/upgrade is the data a release left behind (scripts/make-upgrade-snapshot.sh
makes one at each release). The test starts this version of the app on a copy of it and checks
that every mixtape opens and plays as that release showed it, with its cover, liner notes and
sharing; that the gift preferences are kept; and that a backup the release made restores.

A change to how a mixtape is stored that leaves the data of a release behind fails here: it
needs a migration.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

UPGRADE = Path(__file__).parent / "upgrade"
SRC = Path(__file__).parent.parent / "src"
SNAPSHOTS = sorted(path for path in UPGRADE.iterdir() if (path / "expected.json").is_file())


@pytest.fixture(scope="module", params=SNAPSHOTS, ids=[path.name for path in SNAPSHOTS])
def upgraded(request, tmp_path_factory) -> tuple[dict, dict]:
    """What this version shows on a release's data, and what the release showed.

    Once for each release: the tests below only read it.
    """
    snapshot = request.param
    tmp_path = tmp_path_factory.mktemp(snapshot.name)
    # A copy: the app writes to its data, and migrates it
    shutil.copytree(snapshot / "music", tmp_path / "music")
    shutil.copytree(snapshot / "data", tmp_path / "data")
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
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


def test_there_is_a_snapshot_of_the_latest_release():
    assert SNAPSHOTS, "No snapshot in tests/upgrade: make one with scripts/make-upgrade-snapshot.sh"


def test_every_mixtape_opens_as_the_release_showed_it(upgraded):
    seen, expected = upgraded

    assert seen["login"] == 302
    assert seen["browse"] == sorted(expected["mixtapes"])
    for slug, was in expected["mixtapes"].items():
        now = seen["mixtapes"][slug]
        assert now["editor"] == 200, slug
        assert {key: now[key] for key in was} == was, slug


def test_every_mixtape_plays_for_a_listener(upgraded):
    seen, expected = upgraded

    for slug, was in expected["mixtapes"].items():
        now = seen["mixtapes"][slug]
        assert now["player"] == 200, slug
        assert now["player_tracks"] == was["tracks"], slug
        assert now["pages"] == {"gift-playful": 200, "gift-elegant": 200, "embed": 200}, slug
        # Each track, at the quality the player asks for first and as it is
        assert all(statuses == [200, 200] for statuses in now["streams"].values()), (slug, now["streams"])
        # A mixtape saved before sharing could end is shared, without an end
        assert now["sharing"] == {"shared": True, "until": None}, slug


def test_the_covers_still_show(upgraded):
    seen, expected = upgraded

    for slug, was in expected["mixtapes"].items():
        now = seen["mixtapes"][slug]
        if was["cover"]:
            assert now["cover_file"] == 200, slug
        assert now["track_covers"] in ([], [200]), slug


def test_the_gift_preferences_are_kept(upgraded):
    seen, expected = upgraded

    assert seen["creator_name"] == expected["creator_name"]


def test_a_backup_of_the_release_restores(upgraded):
    seen, expected = upgraded
    slug = seen["restored"]["slug"]
    was = expected["mixtapes"][slug]

    assert seen["deleted"] == 200
    assert seen["restore"] == 302
    assert seen["restored"] == {"slug": slug, "title": was["title"], "tracks": was["tracks"], "cover": was["cover"]}
