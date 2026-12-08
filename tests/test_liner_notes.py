"""Tests for the track references (#1, #2-4) in liner notes, in the player and in the editor's preview.

Both renderers are JavaScript, so node runs them; without node the tests are skipped.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).parent.parent / "src" / "static" / "js"
RENDERERS = [JS / "player" / "linerNotes.js", JS / "editor" / "utils.js"]

# As editor/ui.js saves them, and so as the player and the editor's playlist have them
TRACKS = [
    {"artist": "Sam Cooke", "album": "Live at the Harlem Square Club", "track": "Feel It", "path": "a/1.flac"},
    {"artist": "Sam Cooke", "album": "Live at the Harlem Square Club", "track": "Chain Gang", "path": "a/2.flac"},
    {"artist": "Sam Cooke", "album": "Live at the Harlem Square Club", "track": "Cupid", "path": "a/3.flac"},
]


def _render(renderer: Path, text: str) -> str:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    # editor/utils.js sets up its modal when it loads: a stand-in for the page and Bootstrap will do
    script = (
        "globalThis.document = { getElementById: () => null };"
        "globalThis.bootstrap = { Modal: class {} };"
        f"const {{ renderTrackReferences }} = await import({json.dumps(renderer.as_uri())});"
        f"process.stdout.write(renderTrackReferences({json.dumps(text)}, {json.dumps(TRACKS)}));"
    )
    return subprocess.run(
        [node, "--input-type=module", "-e", script], capture_output=True, text=True, check=True
    ).stdout


@pytest.mark.parametrize("renderer", RENDERERS, ids=lambda p: p.parent.name)
def test_a_reference_names_the_track_and_its_artist(renderer):
    assert _render(renderer, "Listen to #2") == "Listen to **2. Chain Gang — Sam Cooke**"


@pytest.mark.parametrize("renderer", RENDERERS, ids=lambda p: p.parent.name)
def test_a_range_names_each_track(renderer):
    assert _render(renderer, "#1-3") == "1. Feel It — Sam Cooke → 2. Chain Gang — Sam Cooke → 3. Cupid — Sam Cooke"


@pytest.mark.parametrize("renderer", RENDERERS, ids=lambda p: p.parent.name)
def test_a_reference_past_the_last_track_stays_as_written(renderer):
    assert _render(renderer, "#4") == "#4"
