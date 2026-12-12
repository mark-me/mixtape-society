"""A mixtape's slug can come from a request: it must not lead out of the mixtapes folder."""

import json
import os
from pathlib import Path

import pytest

from mixtape_manager import MixtapeManager

DATA_ROOT = Path(os.environ["DATA_ROOT"])
OUTSIDE = DATA_ROOT / "outside.json"
ORIGINAL = {"title": "Not a mixtape of the app", "tracks": [{"path": "x.mp3"}]}


@pytest.fixture
def outside():
    """A JSON file next to the mixtapes folder, that looks like a mixtape."""
    OUTSIDE.write_text(json.dumps(ORIGINAL), encoding="utf-8")
    yield OUTSIDE
    OUTSIDE.unlink(missing_ok=True)
    (DATA_ROOT / "outside.jpg").unlink(missing_ok=True)


def test_saving_with_a_slug_out_of_the_folder_changes_nothing_there(owner, outside):
    response = owner.post(
        "/editor/save",
        json={"slug": "../outside", "title": "Changed", "tracks": [{"path": "y.mp3"}]},
    )

    assert response.status_code in (400, 404)
    assert json.loads(outside.read_text(encoding="utf-8")) == ORIGINAL


@pytest.mark.parametrize("slug", ["../outside", "../../outside", "covers/../../outside", "/tmp/outside", "", "a/b"])
def test_the_manager_refuses_a_slug_out_of_the_folder(tmp_path, slug):
    manager = MixtapeManager(path_mixtapes=tmp_path / "mixtapes", collection=None)
    (tmp_path / "outside.json").write_text(json.dumps(ORIGINAL), encoding="utf-8")

    assert manager.get(slug) is None
    assert manager.share_state_of(slug) is None
    with pytest.raises((FileNotFoundError, ValueError)):
        manager.update(slug, {"title": "Changed"})
    with pytest.raises((FileNotFoundError, ValueError)):
        manager.set_sharing(slug, None)
    manager.delete(slug)

    assert json.loads((tmp_path / "outside.json").read_text(encoding="utf-8")) == ORIGINAL
