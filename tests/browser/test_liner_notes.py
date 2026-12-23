"""The owner opens a mixtape that has liner notes, to go on writing them."""

import json

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SLUG

WRITTEN = "written-tape"


@pytest.fixture
def written(app_url: str):
    """A mixtape with liner notes."""
    folder = APP_DATA["root"] / "mixtapes"
    mixtape = json.loads((folder / f"{SLUG}.json").read_text())
    mixtape["title"] = "Written tape"
    mixtape["liner_notes"] = "For the long drive"
    file = folder / f"{WRITTEN}.json"
    file.write_text(json.dumps(mixtape))
    yield file
    file.unlink()


def test_the_notes_show_without_a_click_in_the_field(page: Page, app_url: str, owner_cookies, written):
    page.context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/editor/{WRITTEN}")

    page.click("#notes-tab")
    expect(page.locator("#markdown-preview")).to_contain_text("For the long drive")
    page.click("#write-tab")

    expect(page.locator("#write-pane .CodeMirror-code")).to_have_text("For the long drive")
