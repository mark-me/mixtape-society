"""Starts this version of the app on the data an earlier release left, and says what it shows.

Run by tests/test_upgrade.py in a process of its own, as the app reads its folders from the
environment when it starts, the way an upgrade starts a new version on the old data:

    python check_upgrade.py <music folder> <data folder> <backup.zip>

It looks only through the routes, as a listener and as the owner, and prints what it saw as
JSON, for the test to hold against what the release showed (expected.json).
"""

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

from app import create_app  # noqa: E402  (the environment comes first)


def preloaded(page: str) -> dict:
    block = re.search(r'<script type="application/json" id="preloaded-mixtape">(.*?)</script>', page, re.S)
    return json.loads(block.group(1))


def main() -> dict:
    app = create_app()
    listener = app.test_client()
    owner = app.test_client()
    owner.environ_base["REMOTE_ADDR"] = "10.0.0.2"

    # The app indexes the music when it starts on a database it doesn't know, or resyncs it
    deadline = time.monotonic() + 60
    while not listener.get("/indexing-status").get_json().get("done"):
        if time.monotonic() > deadline:
            return {"error": "indexing didn't finish"}
        time.sleep(0.1)
    login = owner.post("/auth/login", data={"password": PASSWORD})
    seen: dict = {"login": login.status_code, "mixtapes": {}}

    slugs = sorted(path.stem for path in (DATA / "mixtapes").glob("*.json"))
    browse = owner.get("/mixtapes/").get_data(as_text=True)
    seen["browse"] = [slug for slug in slugs if f'data-slug="{slug}"' in browse]

    for slug in slugs:
        editor = owner.get(f"/editor/{slug}")
        mixtape = preloaded(editor.get_data(as_text=True))
        player = listener.get(f"/play/share/{slug}")
        page = player.get_data(as_text=True)
        tracks = [track["path"] for track in mixtape["tracks"]]
        seen["mixtapes"][slug] = {
            "editor": editor.status_code,
            "title": mixtape["title"],
            "liner_notes": mixtape["liner_notes"],
            "tracks": tracks,
            "cover": bool(mixtape["cover"]),
            "player": player.status_code,
            "player_tracks": [
                unquote(unescape(path)).removeprefix("/play/")
                for path in re.findall(r'class="list-group-item track-item[^"]*"\s+data-path="([^"]*)"', page)
            ],
            "pages": {
                name: listener.get(f"/play/{name}/{slug}").status_code
                for name in ["gift-playful", "gift-elegant", "embed"]
            },
            # Each track as the player asks for it, and as it is
            "streams": {
                path: [
                    listener.get(f"/play/{path}", query_string={"quality": quality}).status_code
                    for quality in ["medium", "original"]
                ]
                for path in tracks
            },
            "sharing": owner.get(f"/mixtapes/sharing/{slug}").get_json(),
            # The album covers: the release's cover cache isn't in the snapshot, so they are
            # made again from the music
            "track_covers": sorted({
                listener.get(f"/covers/{track['cover'].split('/')[-1]}").status_code
                for track in mixtape["tracks"]
                if track.get("cover")
            }),
        }
        if mixtape["cover"]:
            seen["mixtapes"][slug]["cover_file"] = owner.get(mixtape["cover"]).status_code

    seen["creator_name"] = owner.get("/editor/preferences").get_json().get("creator_name")

    # A backup the release made: a mixtape deleted since comes back from it as it was
    restored = next((slug for slug in slugs if seen["mixtapes"][slug]["cover"]), slugs[0])
    seen["deleted"] = owner.post(f"/mixtapes/delete/{restored}").status_code
    with BACKUP.open("rb") as backup:
        seen["restore"] = owner.post(
            "/mixtapes/backup/restore", data={"backup": (backup, "backup.zip")}
        ).status_code
    back = preloaded(owner.get(f"/editor/{restored}").get_data(as_text=True))
    seen["restored"] = {
        "slug": restored,
        "title": back["title"],
        "tracks": [track["path"] for track in back["tracks"]],
        "cover": bool(back["cover"]),
    }
    return seen


if __name__ == "__main__":
    print(json.dumps(main()), flush=True)
    # The app may have started work in the background, such as making the audio cache
    os._exit(0)
