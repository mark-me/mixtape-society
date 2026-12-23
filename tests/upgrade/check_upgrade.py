"""Starts this version of the app on the data an earlier release left, and says what it shows.

Run by tests/test_upgrade.py in a process of its own, as the app reads its folders from the
environment when it starts, the way an upgrade starts a new version on the old data:

    python check_upgrade.py <music folder> <data folder> <backup.zip>

It looks through the routes, as a listener and as the owner, and prints what it saw as JSON,
for the test to hold against what the release showed (expected.json). The one thing it takes
from inside the app is the job that indexes the music at the start, to wait for it.
"""

import hashlib
import json
import os
import re
import sys
import time
from html import unescape
from pathlib import Path
from urllib.parse import unquote

MUSIC, DATA, BACKUP = (Path(arg).resolve() for arg in sys.argv[1:4])
PASSWORD = "upgrade-check"

os.environ.update(
    APP_ENV="development",
    PASSWORD=PASSWORD,
    DATA_ROOT=str(DATA),
    MUSIC_ROOT=str(MUSIC),
    HELP_DIR=str(DATA.parent / "no-help"),
)

import musiclib.reader  # noqa: E402  (the environment comes first)
from app import create_app  # noqa: E402

# The job that indexes or resyncs the music when the app starts writes its status file only
# once it runs, so the status alone can say "done" before it began: the check waits for the job
startup_jobs = []


class StartupJob(musiclib.reader.Thread):
    def start(self) -> None:
        startup_jobs.append(self)
        super().start()


musiclib.reader.Thread = StartupJob


def preloaded(page: str) -> dict:
    block = re.search(r'<script type="application/json" id="preloaded-mixtape">(.*?)</script>', page, re.S)
    return json.loads(block.group(1))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> dict:
    app = create_app()
    listener = app.test_client()
    owner = app.test_client()
    owner.environ_base["REMOTE_ADDR"] = "10.0.0.2"

    if not startup_jobs:
        return {"error": "the app started no job to index or resync the music"}
    for job in startup_jobs:
        job.join(timeout=60)
    deadline = time.monotonic() + 60
    while not listener.get("/indexing-status").get_json().get("done"):
        if time.monotonic() > deadline:
            return {"error": "indexing didn't finish"}
        time.sleep(0.1)
    login = owner.post("/auth/login", data={"password": PASSWORD})
    seen: dict = {"login": login.status_code, "mixtapes": {}}

    def cover(mixtape: dict) -> str | None:
        """The mixtape's cover as the app serves it, or why it doesn't."""
        if not mixtape["cover"]:
            return None
        answer = owner.get(mixtape["cover"])
        return sha256(answer.data) if answer.status_code == 200 else f"status {answer.status_code}"

    slugs = sorted(path.stem for path in (DATA / "mixtapes").glob("*.json"))
    browse = owner.get("/mixtapes/").get_data(as_text=True)
    seen["browse"] = [slug for slug in slugs if f'data-slug="{slug}"' in browse]

    for slug in slugs:
        editor = owner.get(f"/editor/{slug}")
        mixtape = preloaded(editor.get_data(as_text=True))
        player = listener.get(f"/play/share/{slug}")
        page = player.get_data(as_text=True)
        tracks = [track["path"] for track in mixtape["tracks"]]
        streams = {}
        for path in tracks:
            medium = listener.get(f"/play/{path}", query_string={"quality": "medium"})
            original = listener.get(f"/play/{path}", query_string={"quality": "original"})
            streams[path] = {
                # Made from the music, so not the file's bytes: audio, and not empty
                "medium": [medium.status_code, medium.mimetype.split("/")[0], len(medium.data) > 0],
                "original": [original.status_code, original.data == (MUSIC / path).read_bytes()],
            }
        track_covers = {}
        for track in mixtape["tracks"]:
            if not track.get("cover"):
                track_covers[track["path"]] = None
                continue
            # The release's cover cache isn't in the snapshot, so they are made again from the music
            answer = listener.get(f"/covers/{track['cover'].split('/')[-1]}")
            track_covers[track["path"]] = [answer.status_code, answer.mimetype.split("/")[0]]
        seen["mixtapes"][slug] = {
            "editor": editor.status_code,
            "title": mixtape["title"],
            "liner_notes": mixtape["liner_notes"],
            "tracks": tracks,
            "cover": cover(mixtape),
            "player": player.status_code,
            "player_tracks": [
                unquote(unescape(path)).removeprefix("/play/")
                for path in re.findall(r'class="list-group-item track-item[^"]*"\s+data-path="([^"]*)"', page)
            ],
            "pages": {
                name: listener.get(f"/play/{name}/{slug}").status_code
                for name in ["gift-playful", "gift-elegant", "embed"]
            },
            # Each track as the player asks for it first, and as it is
            "streams": streams,
            "sharing": owner.get(f"/mixtapes/sharing/{slug}").get_json(),
            "track_covers": track_covers,
        }

    seen["preferences"] = owner.get("/editor/gift_preferences").get_json()

    # A backup the release made: a mixtape deleted since comes back from it as it was, and so do
    # the gift preferences, as they are back to what a new installation starts with
    restored = next((slug for slug in slugs if seen["mixtapes"][slug]["cover"]), slugs[0])
    seen["deleted"] = owner.post(f"/mixtapes/delete/{restored}").status_code
    seen["gone"] = {
        "editor": owner.get(f"/editor/{restored}").status_code,
        "player": listener.get(f"/play/share/{restored}").status_code,
        "browse": f'data-slug="{restored}"' in owner.get("/mixtapes/").get_data(as_text=True),
    }
    seen["reset"] = owner.post(
        "/editor/gift_preferences", json={"creator_name": "", "default_unwrap_style": "playful"}
    ).status_code
    with BACKUP.open("rb") as backup:
        seen["restore"] = owner.post(
            "/mixtapes/backup/restore", data={"backup": (backup, "backup.zip")}
        ).status_code
    # What the browse page reports, as the restore left it for that page
    with owner.session_transaction() as session:
        outcomes = [message for category, message in session.get("_flashes", []) if category == "restore"]
    seen["outcome"] = json.loads(outcomes[-1]) if outcomes else None
    back = preloaded(owner.get(f"/editor/{restored}").get_data(as_text=True))
    seen["restored"] = {
        "slug": restored,
        "title": back["title"],
        "liner_notes": back["liner_notes"],
        "tracks": [track["path"] for track in back["tracks"]],
        "cover": cover(back),
        "preferences": owner.get("/editor/gift_preferences").get_json(),
    }
    return seen


if __name__ == "__main__":
    print(json.dumps(main()), flush=True)
    # The app may have started work in the background, such as making the audio cache
    os._exit(0)
