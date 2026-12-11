"""The owner searches the library in the editor, and sees where else in a result the search matches."""

import pytest
from playwright.sync_api import Page, expect

from conftest import PASSWORD


@pytest.fixture
def editor(page: Page, app_url: str) -> Page:
    page.goto(f"{app_url}/")
    page.fill("input[name=password]", PASSWORD)
    page.press("input[name=password]", "Enter")
    page.wait_for_url("**/mixtapes/**")
    page.goto(f"{app_url}/editor/")
    return page


def test_an_album_says_how_many_of_its_tracks_match(editor: Page):
    # "se" is in Browser Album, and in the title of its track Second
    editor.fill("#searchInput", "se")

    album = editor.locator('[data-raw-album="Browser Album"].bg-album')
    expect(album.locator(".search-reasons")).to_have_text("1 matching track")


def test_a_result_with_nothing_else_that_matches_has_no_reasons(editor: Page):
    editor.fill("#searchInput", "tester")

    artist = editor.locator('[data-raw-artist="Tester"].bg-artist')
    expect(artist.locator("mark")).to_have_text("Tester")
    expect(artist.locator(".search-reasons")).to_have_count(0)
