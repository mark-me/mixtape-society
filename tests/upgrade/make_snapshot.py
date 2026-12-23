"""Makes the data an earlier release leaves behind, for tests/test_upgrade.py.

Run by scripts/make-upgrade-snapshot.sh, with the code of that release on the path and in its
own environment: it sets up a small music library, starts that release's app, and makes
mixtapes, gift preferences and a backup through the app's own routes, as the owner would in
the browser. It writes to the folder it is given:

    music/        the music library the mixtapes are made from
    data/         DATA_ROOT as the release left it, without its audio cache and session key
    backup.zip    a backup the release made
    expected.json what that release showed: each mixtape's title, tracks, liner notes and cover,
                  which tracks showed an album cover, and the gift preferences

Only routes are used, no functions of the app, so the script works for the releases after this
one too, as long as their routes still take the same requests.
"""

import base64
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
# Only ever a release's own folder in tests/upgrade: the folder is replaced as a whole
if OUT.parent != Path(__file__).resolve().parent or not re.fullmatch(r"v\d+\.\d+\.\d+", OUT.name):
    sys.exit(f"Not a release folder in tests/upgrade: {OUT}")
PASSWORD = "upgrade-snapshot"
WORK = Path(tempfile.mkdtemp(prefix="upgrade-snapshot-"))
MUSIC = WORK / "music"
DATA = WORK / "data"

# Two albums: one in FLAC with a cover in its folder, one in MP3 without, and names with an
# accent, an ampersand and a space, as music libraries have
ALBUMS = {
    ("Tester", "First Album", "flac"): ["Opening", "Café Société", "Rock & Roll"],
    ("Owl", "Night Songs", "mp3"): ["Moonlight", "Dawn"],
}


def make_music() -> None:
    from PIL import Image

    for (artist, album, kind), titles in ALBUMS.items():
        folder = MUSIC / artist / album
        folder.mkdir(parents=True)
        for number, title in enumerate(titles, start=1):
            subprocess.run(
                [
                    "ffmpeg", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"sine=frequency={220 * number}:duration=2",
                    "-metadata", f"title={title}", "-metadata", f"artist={artist}",
                    "-metadata", f"album={album}", "-metadata", f"track={number}",
                    str(folder / f"{number:02d} {title}.{kind}"),
                ],
                check=True,
            )
        if kind == "flac":
            Image.new("RGB", (300, 300), "teal").save(folder / "cover.jpg")


def cover_data_url(colour: str) -> str:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (600, 600), colour).save(buffer, "JPEG")
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def main() -> None:
    make_music()
    os.environ.update(
        APP_ENV="development",
        PASSWORD=PASSWORD,
        DATA_ROOT=str(DATA),
        MUSIC_ROOT=str(MUSIC),
        HELP_DIR=str(WORK / "no-help"),
    )
    from app import create_app

    app = create_app()
    client = app.test_client()
    deadline = time.monotonic() + 60
    while not client.get("/indexing-status").get_json().get("done"):
        if time.monotonic() > deadline:
            sys.exit("The release didn't finish indexing the music")
        time.sleep(0.1)
    assert client.post("/auth/login", data={"password": PASSWORD}).status_code in (200, 302)

    def album(release_dir: str) -> list[dict]:
        answer = client.get("/editor/album_details", query_string={"release_dir": release_dir})
        tracks = answer.get_json()["tracks"]
        assert tracks, f"No tracks in {release_dir}"
        return tracks

    first, night = album("Tester/First Album"), album("Owl/Night Songs")

    def save(**mixtape) -> str:
        answer = client.post("/editor/save", json=mixtape)
        assert answer.status_code == 200, answer.get_data(as_text=True)
        return answer.get_json()["slug"]

    slugs = [
        # A cover, liner notes with a reference to a track, tracks from both albums
        save(
            title="Summer Drive",
            cover=cover_data_url("orange"),
            liner_notes="# For the road\n\nStart with **#2**, then turn it up.",
            tracks=first + night[:1],
        ),
        # No cover and no notes, and a title with characters a slug can't hold
        save(title="Café & Co's <best>", liner_notes="", tracks=night),
    ]
    # Saved, then changed: a new title and one track less
    edited = save(title="Draft", liner_notes="First go", tracks=first)
    save(slug=edited, title="Final cut", liner_notes="Second go", tracks=first[:2])
    slugs.append(edited)

    # Both gift preferences away from what a new installation starts with
    chosen = {"creator_name": "Sam", "default_unwrap_style": "elegant"}
    address = "/editor/gift_preferences"
    if client.get(address).status_code == 404:
        address = "/editor/preferences"  # in the releases up to v1.0.0
    preferences = client.post(address, json=chosen)
    assert preferences.status_code == 200, preferences.get_data(as_text=True)
    assert client.get(address).get_json().items() >= chosen.items()

    backup = client.get("/mixtapes/backup")
    assert backup.status_code == 200, backup.status_code

    # What this release shows of each mixtape, for the next releases to show the same
    expected = {"release": os.environ.get("SNAPSHOT_RELEASE", ""), "mixtapes": {}}
    for slug in slugs:
        stored = json.loads((DATA / "mixtapes" / f"{slug}.json").read_text())
        assert client.get(f"/play/share/{slug}").status_code == 200
        cover = DATA / "mixtapes" / stored["cover"] if stored.get("cover") else None
        expected["mixtapes"][slug] = {
            "title": stored["title"],
            "liner_notes": stored.get("liner_notes", ""),
            "tracks": [track["path"] for track in stored["tracks"]],
            # The cover as the owner uploaded it, the same bytes after the upgrade
            "cover": hashlib.sha256(cover.read_bytes()).hexdigest() if cover else None,
        }
        # The tracks this release showed with their album's cover
        expected["mixtapes"][slug]["track_covers"] = [
            track["path"]
            for track in stored["tracks"]
            if track.get("cover")
            and client.get(f"/covers/{track['cover'].split('/')[-1]}").status_code == 200
        ]
    expected["preferences"] = chosen

    # Written beside the folder first, so a run that stops halfway leaves the old snapshot whole
    new = OUT.with_name(f".{OUT.name}.new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir()
    shutil.copytree(MUSIC, new / "music")
    # The audio cache is the app's own work, made again from the music; logs aren't data; the
    # session key is a secret, which a new one replaces (the owner logs in again); the database
    # is copied whole below, as part of it may still be in its write-ahead log
    shutil.copytree(
        DATA,
        new / "data",
        ignore=shutil.ignore_patterns("cache", "logs", "*.log", "session_key", "*.db", "*.db-*"),
    )
    for database in DATA.glob("*.db"):
        with sqlite3.connect(database) as source, sqlite3.connect(new / "data" / database.name) as copy:
            source.backup(copy)
    (new / "backup.zip").write_bytes(backup.data)
    (new / "expected.json").write_text(json.dumps(expected, indent=2, ensure_ascii=False) + "\n")
    old = OUT.with_name(f".{OUT.name}.old")
    shutil.rmtree(old, ignore_errors=True)
    if OUT.exists():
        OUT.rename(old)
    new.rename(OUT)
    shutil.rmtree(old, ignore_errors=True)
    print(f"Snapshot written to {OUT}", flush=True)


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(WORK, ignore_errors=True)
    # The release may have started work in the background, such as making the audio cache
    os._exit(0)
