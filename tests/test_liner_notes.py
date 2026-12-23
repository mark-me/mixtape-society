"""Tests for the track references (#1, #2-4) in liner notes, in the player and in the editor's preview.

Both use common/linerNotes.js, which is JavaScript, so node runs it; without node the
tests that render are skipped.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).parent.parent / "src" / "static" / "js"
RENDERER = JS / "common" / "linerNotes.js"

# As editor/ui.js saves them, and so as the player and the editor's playlist have them
TRACKS = [
    {"artist": "Sam Cooke", "album": "Live at the Harlem Square Club", "track": "Feel It", "path": "a/1.flac"},
    {"artist": "Sam Cooke", "album": "Live at the Harlem Square Club", "track": "Chain Gang", "path": "a/2.flac"},
    {"artist": "Sam Cooke", "album": "Live at the Harlem Square Club", "track": "Cupid", "path": "a/3.flac"},
]


def _render(text, tracks=TRACKS) -> str:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = (
        f"import {{ renderTrackReferences }} from {json.dumps(RENDERER.as_uri())};"
        f"process.stdout.write(renderTrackReferences({json.dumps(text)}, {json.dumps(tracks)}));"
    )
    return subprocess.run(
        [node, "--input-type=module", "-e", script], capture_output=True, text=True, check=True
    ).stdout


@pytest.mark.parametrize("user", ["player/linerNotes.js", "editor/editorNotes.js", "player/giftLinerNotes.js"])
def test_the_player_the_editor_and_the_gifts_use_the_same_renderer(user):
    # Each had a copy of its own, so a fix to one missed the other, and the editor's previews
    # left the track references out
    source = (JS / user).read_text()
    assert re.search(r"""import \{ renderLinerNotes \} from ['"]\.\./common/linerNotes\.js['"]""", source)
    assert "function renderTrackReferences" not in source
    assert "marked.parse" not in source


def test_no_other_script_has_a_renderer_of_its_own():
    copies = [
        str(path.relative_to(JS))
        for path in JS.rglob("*.js")
        if "function renderTrackReferences" in path.read_text() and path != RENDERER
    ]
    assert not copies, copies


def test_a_reference_names_the_track_and_its_artist():
    assert _render("Listen to #2") == "Listen to **2. Chain Gang — Sam Cooke**"


def test_a_range_names_each_track():
    assert _render("#1-3") == "1. Feel It — Sam Cooke → 2. Chain Gang — Sam Cooke → 3. Cupid — Sam Cooke"


def test_a_reference_past_the_last_track_stays_as_written():
    assert _render("#4") == "#4"


def test_a_backslash_keeps_a_reference_as_written():
    assert _render(r"Their \#1 hit, \#1-2 and #1") == r"Their \#1 hit, \#1-2 and **1. Feel It — Sam Cooke**"


def test_without_tracks_the_text_stays_as_written():
    assert _render("Listen to #1", tracks=[]) == "Listen to #1"


def test_the_notes_get_their_references_then_markdown_then_sanitizing():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    # Stand-ins for the page's marked and DOMPurify that show what each got
    script = (
        "globalThis.marked = { parse: (s) => `<md>${s}</md>` };"
        "globalThis.DOMPurify = { sanitize: (s) => `<safe>${s}</safe>` };"
        f"const {{ renderLinerNotes }} = await import({json.dumps(RENDERER.as_uri())});"
        f"process.stdout.write(renderLinerNotes('Listen to #3', {json.dumps(TRACKS)}));"
    )
    result = subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True, check=True)

    assert result.stdout == "<safe><md>Listen to **3. Cupid — Sam Cooke**</md></safe>"
