"""Tests for the app's log under Gunicorn, as the Docker image runs it."""

import os
import subprocess
import sys
from pathlib import Path
from threading import Timer

ROOT = Path(__file__).parent.parent


def test_each_line_is_logged_once_under_gunicorn(tmp_path):
    # app.logger is also the logger of src/app.py; with Gunicorn's handlers of its own, as well
    # as on the root it passes its records to, every line came out twice.
    (tmp_path / "music").mkdir()
    env = {
        **os.environ,
        "MUSIC_ROOT": str(tmp_path / "music"),
        "DATA_ROOT": str(tmp_path / "data"),
        "PASSWORD": "test",
        "APP_ENV": "production",
        "PYTHONPATH": str(ROOT / "src"),
    }
    server = subprocess.Popen(
        [sys.executable, "-m", "gunicorn", "--bind", f"unix:{tmp_path / 'app.sock'}",
         "--control-socket", str(tmp_path / "gunicorn.ctl"), "src.app:create_app()"],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    lines = []
    # Stops the server, and so the reading below, if the line never comes
    give_up = Timer(30, server.terminate)
    give_up.start()
    try:
        for line in server.stdout:
            lines.append(line)
            if "All caches are up-to-date" in line:
                break
    finally:
        give_up.cancel()
        server.terminate()
        server.wait(timeout=10)

    rebuilds = [line for line in lines if "Starting full rebuild" in line]
    assert len(rebuilds) == 1, "".join(lines)
