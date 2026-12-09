"""Tests for streaming a track: the whole of it, or the part the player asks for as it plays and seeks."""

import json
import os
from pathlib import Path

import pytest

MUSIC = Path(os.environ["MUSIC_ROOT"])
BODY = bytes(range(256)) * 40  # 10240 bytes, each position telling where it is
TRACK = "/play/Streaming/track.mp3?quality=original"


@pytest.fixture
def track(app):
    folder = MUSIC / "Streaming"
    folder.mkdir(exist_ok=True)
    (folder / "track.mp3").write_bytes(BODY)
    mixtape = Path(app.config["MIXTAPE_DIR"]) / "streaming-test.json"
    mixtape.write_text(json.dumps({"title": "Streaming", "tracks": [{"path": "Streaming/track.mp3"}]}))
    yield
    mixtape.unlink(missing_ok=True)
    (folder / "track.mp3").unlink()
    folder.rmdir()


def test_the_whole_track(client, track):
    response = client.get(TRACK)

    assert response.status_code == 200
    assert response.data == BODY
    assert response.headers["Accept-Ranges"] == "bytes"
    assert response.headers["Cache-Control"] == "public, max-age=3600"


@pytest.mark.parametrize(
    ("asked", "start", "end"),
    [
        ("bytes=0-99", 0, 99),
        ("bytes=100-", 100, len(BODY) - 1),
        # The last 500 bytes, as players ask for to read tags at the end of a file
        ("bytes=-500", len(BODY) - 500, len(BODY) - 1),
        # Past the end: what there is, rather than an error
        ("bytes=10000-99999", 10000, len(BODY) - 1),
    ],
)
def test_a_part_of_the_track(client, track, asked, start, end):
    response = client.get(TRACK, headers={"Range": asked})

    assert response.status_code == 206
    assert response.data == BODY[start : end + 1]
    assert response.headers["Content-Range"] == f"bytes {start}-{end}/{len(BODY)}"
    assert response.headers["Content-Length"] == str(end - start + 1)
    assert response.headers["Access-Control-Allow-Origin"] == "*"


def test_a_part_past_the_end_cannot_be_given(client, track):
    response = client.get(TRACK, headers={"Range": f"bytes={len(BODY)}-"})

    assert response.status_code == 416


def test_a_part_is_streamed_from_the_file_not_read_into_memory(app, track):
    # The player asks for "bytes=0-", the whole file, each time a track starts: read at once,
    # a large track would take its full size in memory for every listener
    with app.test_request_context(TRACK, headers={"Range": "bytes=0-"}):
        response = app.full_dispatch_request()
        try:
            assert response.status_code == 206
            assert response.is_streamed
        finally:
            response.close()
