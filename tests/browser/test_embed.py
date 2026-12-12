"""The embedded player, shown in a frame on another site."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import Frame, Page, expect

from conftest import SLUG


@pytest.fixture
def other_site():
    """Another site: a page of its own, on localhost, that frames the address in its path.

    The browser counts localhost as another site than the app's 127.0.0.1. It is a real server,
    as Chromium lets no page it can't place on this machine frame a local address.
    """

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            src = self.path.removeprefix("/frame?")
            body = f'<!DOCTYPE html><iframe id="embed" src="{src}" width="480" height="420"></iframe>'
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://localhost:{server.server_port}"
    server.shutdown()


def _framed(page: Page, other_site: str, src: str) -> Frame:
    """Opens the other site's page that shows `src` in a frame, and gives the frame."""
    page.goto(f"{other_site}/frame?{src}")
    return page.frame_locator("#embed")


def _playing_in(page: Page, title: str) -> None:
    frame = next(f for f in page.frames if f != page.main_frame and "/play/embed/" in f.url)
    frame.wait_for_function(
        """(title) => {
            const audio = document.getElementById('embed-audio');
            return !audio.paused && audio.currentTime > 0.3
                && document.querySelector('.embed-track.active')?.dataset.title === title;
        }""",
        arg=title,
        timeout=15_000,
    )


def test_another_site_plays_the_mixtape_in_a_frame(page: Page, app_url: str, other_site: str):
    embed = _framed(page, other_site, f"{app_url}/play/embed/{SLUG}")

    embed.locator("#embed-play").click()
    _playing_in(page, "First")
    expect(embed.locator("#embed-play")).to_have_attribute("aria-label", "Pause")

    embed.locator("#embed-next").click()
    _playing_in(page, "Second")
    expect(embed.locator("#embed-now")).to_contain_text("Second")

    embed.locator(".embed-track", has_text="Third").click()
    _playing_in(page, "Third")


def test_another_site_cannot_frame_the_player_page(page: Page, app_url: str, other_site: str):
    _framed(page, other_site, f"{app_url}/play/share/{SLUG}")
    page.wait_for_timeout(1_500)

    # The browser refuses the page and leaves the frame with an error of its own: Chromium's
    # chrome-error page, Firefox's without an address. (Playwright can't look inside a frame
    # Firefox refused, so the test checks where the frame is.)
    frames = [frame.url for frame in page.frames if frame != page.main_frame]
    assert len(frames) == 1
    assert not frames[0].startswith(app_url)


def _embed_frame(page: Page):
    return next(f for f in page.frames if f != page.main_frame and "/play/embed/" in f.url)


def test_after_the_last_track_the_player_stops_and_says_play(page: Page, app_url: str, other_site: str):
    embed = _framed(page, other_site, f"{app_url}/play/embed/{SLUG}")
    embed.locator(".embed-track", has_text="Third").click()
    _playing_in(page, "Third")

    frame = _embed_frame(page)
    frame.evaluate("() => { const audio = document.getElementById('embed-audio'); audio.currentTime = audio.duration - 0.5; }")
    frame.wait_for_function("() => document.getElementById('embed-audio').ended", timeout=10_000)

    expect(embed.locator("#embed-play")).to_have_attribute("aria-label", "Play")
    expect(embed.locator(".embed-track.active")).to_have_attribute("data-title", "Third")


def test_a_track_that_cant_be_played_says_so(page: Page, app_url: str, other_site: str):
    page.route("**/play/Tester/**", lambda route: route.fulfill(status=500))
    embed = _framed(page, other_site, f"{app_url}/play/embed/{SLUG}")

    embed.locator("#embed-play").click()

    expect(embed.locator("#embed-now")).to_have_text("This track can't be played now")
    expect(embed.locator("#embed-play")).to_have_attribute("aria-label", "Play")


def test_the_controls_fit_a_narrow_frame(page: Page, app_url: str):
    # A full-width embed on a small phone
    page.set_viewport_size({"width": 320, "height": 420})
    page.goto(f"{app_url}/play/embed/{SLUG}")

    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 0
    for control in ["#embed-prev", "#embed-play", "#embed-next", "#embed-seek", "#embed-time"]:
        box = page.locator(control).bounding_box()
        assert box["x"] + box["width"] <= 320, control
