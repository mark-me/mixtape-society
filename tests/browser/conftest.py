"""
A running app with a mixtape of three short tracks, and a browser to open it in.

These tests drive a real browser, as some faults in the player only show there. They need the
browser dependency group and a browser for Playwright:

    uv sync --group browser
    uv run python -m playwright install chromium
    uv run python -m pytest tests/browser

MIXTAPE_BROWSER picks the browser: chromium (the default) or firefox.

A test that fails leaves a trace in test-results/browser (MIXTAPE_TRACES names another folder):
the page at every step, its console and its requests. Open it with

    uv run python -m playwright show-trace test-results/browser/<test>.zip

CI keeps the traces of a failed run as an artifact of that run. To run the tests as CI does,
slow and without a sound card, use scripts/browser-tests-like-ci.sh.

Rules learned from tests that passed here and failed in CI, where the machine is slower and
Firefox has no sound card:

- Wait for something the app itself shows, such as a play button that is enabled; never for
  the network to go quiet (networkidle): a service worker and audio keep it busy.
- Don't catch a moment by polling from the test: CI may look too late. Let the page note it,
  with an event listener, and ask for the note (see test_crossfade.py).
- Pause the player while a test sets something up: the audio plays on in real time, and a slow
  browser may reach the next track, or the end of the mixtape, before the test is ready.
- Don't count on the last seconds of a track: Firefox without a sound card skips the last two
  seconds or so of it.
- Before a test that failed in CI is changed, make it show what happened: the trace, or a log
  the page keeps. A guess costs a CI run.

The libraries the pages load from a CDN come from copies in tests/browser/cdn, so an outage of
the CDN doesn't fail the tests; tests/test_cdn_copies.py checks that the copies are the files
the pages ask for. Google's Cast library is left out: a test that casts puts a stand-in in its
place. Routes answer the pages, and in Chromium the service worker too. Firefox doesn't let a
route answer for a service worker, so there the CDN hosts go through a proxy (cdn_proxy.py)
that answers them from the same copies. The routes go while a test is offline: with a route in
place, Firefox doesn't let the service worker answer a reload.
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import Error, Page, sync_playwright

from cdn_proxy import CdnProxy, answer_from

REPO = Path(__file__).resolve().parents[2]
PASSWORD = "browser-test-password"
SLUG = "browser-test"
# Where the app under test keeps its data, once app_url has started it
APP_DATA: dict[str, Path] = {}
# Long enough for a crossfade (a quarter of the track) to begin well before the end: Firefox
# without a sound card, as in CI, skips the last two seconds or so of a track
SECONDS = 16
TRACKS = ["First", "Second", "Third"]
# A title that would run a script if a page put it in as HTML
INJECTED_TITLE = 'Owl Moonlight <img src=x onerror="window.injected=true">'
# The album's cover as the collection keeps it: its folder, with "/" as "_"
ALBUM_COVER = "covers/Tester_Browser Album.jpg"


def _make_tracks(folder: Path) -> list[dict]:
    """Writes the tracks as FLAC files, each a tone of its own, and returns them as a mixtape has them."""
    folder.mkdir(parents=True)
    Image.new("RGB", (600, 600), "crimson").save(folder / "cover.jpg")
    tracks = []
    for number, title in enumerate(TRACKS, start=1):
        name = f"{number:02d} {title}.flac"
        subprocess.run(
            [
                "ffmpeg", "-loglevel", "error", "-f", "lavfi",
                "-i", f"sine=frequency={220 * number}:duration={SECONDS}",
                "-metadata", f"title={title}", "-metadata", "artist=Tester",
                "-metadata", "album=Browser Album", "-metadata", f"track={number}",
                str(folder / name),
            ],
            check=True,
        )  # fmt: skip
        tracks.append({
            "artist": "Tester",
            "album": "Browser Album",
            "track": title,
            "duration": f"0:{SECONDS:02d}",
            "path": f"Tester/Browser Album/{name}",
            "filename": name,
            "cover": ALBUM_COVER,
        })  # fmt: skip
    return tracks


def _make_search_album(folder: Path) -> None:
    """An album for the editor's search, in no mixtape: its name is in a track title, and one
    title holds HTML, as a file's tags can."""
    folder.mkdir(parents=True)
    for number, title in enumerate(["Night Train", "Morning", INJECTED_TITLE], start=1):
        subprocess.run(
            [
                "ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=330:duration=1",
                "-metadata", f"title={title}", "-metadata", "artist=Owl",
                "-metadata", "album=Night Songs", "-metadata", f"track={number}",
                str(folder / f"{number:02d}.flac"),
            ],
            check=True,
        )  # fmt: skip


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_mixtape(url: str, server: subprocess.Popen, log: Path) -> None:
    """Waits until the player page lists the tracks: the app indexes the music first."""
    # Straight to the app, not through a proxy the environment may name
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + 60
    last = None
    while time.monotonic() < deadline:
        if server.poll() is not None:
            pytest.fail(f"The app stopped:\n{log.read_text()}")
        try:
            with opener.open(url, timeout=5) as response:
                page = response.read().decode()
            if all(f'data-title="{title}"' in page for title in TRACKS):
                return
            last = "the page lists no tracks yet"
        except OSError as error:
            last = repr(error)
        time.sleep(0.5)
    pytest.fail(f"The mixtape did not show up in time ({last}):\n{log.read_text()}")


@pytest.fixture(scope="session")
def app_url(tmp_path_factory) -> str:
    root = tmp_path_factory.mktemp("browser")
    music, data = root / "music", root / "data"
    APP_DATA["root"] = data
    tracks = _make_tracks(music / "Tester" / "Browser Album")
    _make_search_album(music / "Owl" / "Night Songs")
    (data / "mixtapes" / "covers").mkdir(parents=True)
    Image.new("RGB", (800, 800), "teal").save(data / "mixtapes" / "covers" / f"{SLUG}.jpg")
    (data / "mixtapes" / f"{SLUG}.json").write_text(
        json.dumps({
            "title": "Browser test",
            "liner_notes": "Made by the **browser tests**, starting with #1",
            "created_at": "2026-01-01T12:00:00",
            "updated_at": "2026-01-01T12:00:00",
            "cover": f"covers/{SLUG}.jpg",
            "tracks": tracks,
        })  # fmt: skip
    )

    port = _free_port()
    env = {
        **os.environ,
        "WIKIPEDIA_LANGUAGE": "en",
        "APP_ENV": "production",
        "PASSWORD": PASSWORD,
        "MUSIC_ROOT": str(music),
        "DATA_ROOT": str(data),
        "PYTHONPATH": str(REPO / "src"),
    }
    log = root / "app.log"
    with log.open("w") as out:
        server = subprocess.Popen(
            [sys.executable, "-m", "gunicorn", "--bind", f"127.0.0.1:{port}", "--threads", "8", "src.app:create_app()"],
            cwd=REPO,
            env=env,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_for_mixtape(f"{url}/play/share/{SLUG}", server, log)
        yield url
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.fixture(scope="session")
def browser(tmp_path_factory):
    with sync_playwright() as playwright:
        kind = getattr(playwright, os.environ.get("MIXTAPE_BROWSER", "chromium"))
        firefox = kind.name == "firefox"
        # Firefox doesn't let a test answer for a service worker: there the CDN hosts go through a
        # proxy that answers them from the copies
        proxy = CdnProxy(tmp_path_factory.mktemp("cdn-proxy"), answer_from(CDN_COPIES)) if firefox else None
        # Audio may play without a click first, as it would after the listener pressed play
        launched = kind.launch(
            **({"firefox_user_prefs": {"media.autoplay.default": 0, **proxy.firefox_prefs()}} if firefox else {}),
            **({"args": ["--autoplay-policy=no-user-gesture-required"]} if kind.name == "chromium" else {}),
        )
        # Every context a test makes, also one of its own, gets the CDN copies. The proxy's
        # certificate is made for the run, so Firefox is told not to mind that nobody vouches for it
        new_context = launched.new_context
        launched.new_context = lambda **options: _without_the_cdn(
            new_context(**options, **({"ignore_https_errors": True} if firefox else {}))
        )
        yield launched
        launched.close()
        if proxy:
            proxy.close()


CDN_COPIES = Path(__file__).parent / "cdn"
CDN_HOSTS = ["https://cdn.jsdelivr.net/**", "https://cdnjs.cloudflare.com/**"]
CAST_LIBRARY = "https://www.gstatic.com/cv/js/sender/**"


def _serve_cdn_copies(route) -> None:
    copy = CDN_COPIES / route.request.url.split("://", 1)[1].split("?", 1)[0]
    if copy.is_file():
        route.fulfill(path=copy, headers={"Access-Control-Allow-Origin": "*"})
    else:
        # Not kept here: tests/test_cdn_copies.py names what is missing
        route.abort()


def _route_the_cdn(context) -> None:
    for pattern in CDN_HOSTS:
        context.route(pattern, _serve_cdn_copies)
    context.route(CAST_LIBRARY, lambda route: route.fulfill(content_type="text/javascript", body=""))


def _without_the_cdn(context):
    """Answers the pages' requests to a CDN from the copies, and leaves the Cast library out."""
    _route_the_cdn(context)
    # With a route in place Firefox doesn't let the service worker answer a reload, so offline
    # the page would not load. Offline nothing reaches the CDN anyway: the routes go meanwhile
    set_offline = context.set_offline

    def set_offline_without_routes(offline: bool) -> None:
        if offline:
            context.unroute_all()
        set_offline(offline)
        if not offline:
            _route_the_cdn(context)

    context.set_offline = set_offline_without_routes
    return context


TRACES = Path(os.environ.get("MIXTAPE_TRACES") or REPO / "test-results" / "browser")
FAILED = pytest.StashKey[bool]()


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call):
    """Notes on the test whether it failed, for the trace to be kept."""
    report = yield
    if report.failed:
        item.stash[FAILED] = True
    return report


@pytest.fixture
def context(browser, request):
    """A browser context that records a trace, kept when the test fails."""
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    context.tracing.start(screenshots=True, snapshots=True)
    yield context
    if request.node.stash.get(FAILED, False):
        TRACES.mkdir(parents=True, exist_ok=True)
        name = "".join(c if c.isalnum() or c in "-_" else "-" for c in request.node.name)
        trace = TRACES / f"{os.environ.get('MIXTAPE_BROWSER', 'chromium')}-{name}.zip"
        context.tracing.stop(path=trace)
        print(f"Trace of the failed test: {trace}")
    else:
        context.tracing.stop()
    context.close()


@pytest.fixture(scope="session")
def owner_cookies(browser, app_url: str) -> list:
    """The owner's login, made once for all tests.

    The app allows 5 login attempts a minute from one address, and every test comes from
    the same one: logging in for each test would be refused once the tests run fast enough.
    """
    context = browser.new_context()
    try:
        page = context.new_page()
        page.goto(f"{app_url}/")
        page.fill("input[name=password]", PASSWORD)
        page.press("input[name=password]", "Enter")
        page.wait_for_url("**/mixtapes/**")
        return context.cookies()
    finally:
        context.close()


@pytest.fixture
def page(context, request) -> Page:
    """A page that fails the test when one of its scripts throws."""
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield page
    if errors:
        # The context is closed after this: it keeps the trace of a test that failed here too
        request.node.stash[FAILED] = True
    assert not errors, f"Errors in the page: {errors}"


def settle(page: Page) -> None:
    """
    Waits until the service worker runs the player page, and loads the page once more.

    On a first visit the service worker installs and takes over the page while it is open.
    Loaded again, the page is run by the service worker from the start, as for a listener who
    has been there before, and what a test does no longer races with the install.
    """
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if page.evaluate("() => navigator.serviceWorker.controller !== null"):
                break
        except Error:
            pass  # The page was reloading
        page.wait_for_timeout(100)
    else:
        pytest.fail("The service worker did not take over the player page")
    for attempt in range(3):
        try:
            page.reload()
            break
        except Error:
            # Another navigation came in between; the next try waits for it to end
            page.wait_for_timeout(500)
    wait_until_ready(page)


def wait_until_ready(page: Page) -> None:
    """Waits until the player can play: its scripts enable the play button once they are set up."""
    page.wait_for_selector("#big-play-btn:not([disabled])", timeout=15_000)


def open_player(page: Page, url: str) -> Page:
    page.goto(url)
    settle(page)
    return page


def audio_state(page: Page) -> dict:
    return page.evaluate(
        """() => {
            const audio = document.getElementById('main-player');
            return {
                src: decodeURIComponent((audio.getAttribute('src') || '').split('?')[0].split('/').pop()),
                paused: audio.paused,
                time: audio.currentTime,
                active: document.querySelector('.track-item.active')?.dataset.title || null,
            };
        }"""
    )


def wait_until_playing(page: Page, title: str, after: float = 0.3) -> None:
    """Waits until the track plays: its audio loaded and the time moving on past `after` seconds."""
    page.wait_for_function(
        """([title, after]) => {
            const audio = document.getElementById('main-player');
            return !audio.paused && audio.currentTime > after
                && document.querySelector('.track-item.active')?.dataset.title === title;
        }""",
        arg=[title, after],
        timeout=15_000,
    )


@pytest.fixture
def player(page: Page, app_url: str) -> Page:
    """The mixtape's player, opened by a listener with the link."""
    return open_player(page, f"{app_url}/play/share/{SLUG}")


def open_sleep_timer(player: Page) -> None:
    """Opens the sleep timer dialog, and waits until it is open."""
    player.click("#sleep-timer-btn")
    # Bootstrap ignores a click that would close the dialog while it is still opening
    deadline = time.monotonic() + 5
    while player.evaluate(
        "() => { const modal = document.getElementById('sleepTimerModal');"
        " const dialog = modal && bootstrap.Modal.getInstance(modal);"
        " return !dialog || dialog._isTransitioning !== false; }"
    ):
        if time.monotonic() > deadline:
            pytest.fail("The sleep timer dialog didn't open")
        time.sleep(0.1)
