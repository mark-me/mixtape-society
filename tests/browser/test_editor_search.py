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
    expect(track).to_have_count(1)  # Until the search answers, the recently added tracks show
    expect(track.locator("strong")).to_have_text(INJECTED_TITLE)
    expect(track.locator("mark")).to_have_text(["Owl", "Moon", "Owl"])
    assert editor.locator('#results img[src="x"]').count() == 0
    assert editor.evaluate("window.injected") is None

    # The preview player shows the names, not the marked-up HTML
    track.locator(".preview-btn").click()
    expect(editor.locator("#now-playing-artist")).to_have_text("Owl • Night Songs")


def test_a_slow_answer_to_an_earlier_search_does_not_replace_a_newer_one(editor: Page):
    held = []
    editor.route("**/editor/search_library?q=night", lambda route: held.append(route))
    editor.fill("#searchInput", "night")
    for _ in range(50):
        if held:
            break
        editor.wait_for_timeout(100)
    assert held, "The search for 'night' was not held back"

    editor.fill("#searchInput", "tester")
    expect(editor.locator('[data-raw-artist="Tester"].bg-artist')).to_be_visible()

    # The answer to "night" comes in only now
    for route in held:
        try:
            route.continue_()
        except Exception:
            pass  # The page broke the request off already
    editor.wait_for_timeout(1000)

    expect(editor.locator('[data-raw-artist="Tester"].bg-artist')).to_be_visible()
    expect(editor.locator('[data-raw-album="Night Songs"].bg-album')).to_have_count(0)


def test_without_a_search_the_recently_added_tracks_show(editor: Page):
    heading = editor.locator("#results h5")
    expect(heading).to_have_text("Recently added")
    # Every track of the library, as it holds fewer than 50
    expect(editor.locator("#results .add-btn")).to_have_count(6)
    assert editor.evaluate("window.injected") is None

    editor.locator("#results li", has=editor.locator('[data-title="Second"]')).locator(".add-btn").click()
    expect(editor.locator("#playlist-count")).to_have_text("(1)")

    # A search takes their place, one letter is no search yet, and clearing it brings them back
    editor.fill("#searchInput", "tester")
    expect(editor.locator('[data-raw-artist="Tester"].bg-artist')).to_be_visible()
    editor.fill("#searchInput", "t")
    expect(editor.locator("#results")).to_have_text("Type at least 2 characters to start searching…")
    editor.click("#clearSearch")
    expect(heading).to_have_text("Recently added")
