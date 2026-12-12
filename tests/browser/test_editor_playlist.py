"""The owner builds the mixtape's track list in the editor."""

import pytest
from playwright.sync_api import Page, expect


@pytest.fixture
def editor(context, page: Page, app_url: str, owner_cookies) -> Page:
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/editor/")
    return page


def test_the_track_count_keeps_its_brackets_when_a_track_is_added(editor: Page):
    expect(editor.locator("#playlist-count")).to_have_text("(0)")
    # "se" finds the track Second
    editor.fill("#searchInput", "se")

    track = editor.locator("li", has=editor.locator('.preview-btn[data-title="Second"]'))
    track.locator(".add-btn").click()

    expect(editor.locator("#playlist-count")).to_have_text("(1)")
