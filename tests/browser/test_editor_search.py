"""The owner searches the library in the editor, and sees where else in a result the search matches."""

import pytest
from playwright.sync_api import Page, expect

from conftest import INJECTED_TITLE


@pytest.fixture
def editor(context, page: Page, app_url: str, owner_cookies) -> Page:
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/editor/")
    return page


def test_an_album_says_how_many_of_its_tracks_match(editor: Page):
    # "night" starts the album Night Songs, and its track Night Train
    editor.fill("#searchInput", "night")

    album = editor.locator('[data-raw-album="Night Songs"].bg-album')
    expect(album.locator(".search-reasons")).to_have_text("1 matching track")


def test_a_search_finds_words_by_how_they_start(editor: Page):
    # "se" starts the track Second; inside "Browser" it is no match, so the album stays out
    editor.fill("#searchInput", "se")

    track = editor.locator("li", has=editor.locator('.preview-btn[data-title="Second"]'))
    expect(track.locator("mark")).to_have_text(["Se"])  # in the title only, not in "Browser"
    expect(editor.locator('[data-raw-album="Browser Album"].bg-album')).to_have_count(0)


def test_a_result_with_nothing_else_that_matches_has_no_reasons(editor: Page):
    editor.fill("#searchInput", "tester")

    artist = editor.locator('[data-raw-artist="Tester"].bg-artist')
    expect(artist.locator("mark")).to_have_text("Tester")
    expect(artist.locator(".search-reasons")).to_have_count(0)


def test_names_from_the_tags_are_shown_as_text(editor: Page):
    # "owl moon" finds the track by its title, and marks the artist Owl in it too
    editor.fill("#searchInput", "owl moon")

    track = editor.locator("#results li", has=editor.locator(".preview-btn"))
    expect(track.locator("strong")).to_have_text(INJECTED_TITLE)
    expect(track.locator("mark")).to_have_text(["Owl", "Moon", "Owl"])
    assert editor.locator('#results img[src="x"]').count() == 0
    assert editor.evaluate("window.injected") is None

    # The preview player shows the names, not the marked-up HTML
    track.locator(".preview-btn").click()
    expect(editor.locator("#now-playing-artist")).to_have_text("Owl • Night Songs")
