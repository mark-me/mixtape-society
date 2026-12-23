"""The owner adds background from Wikipedia to the liner notes. The test answers for the server."""

import json

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SLUG

ARTICLE = {
    "title": "Tester (band)",
    "description": "A band <img src=x onerror=\"window.injected=true\">",
    "text": "Tester *is* a band <img src=x onerror=\"window.injected=true\"> with a #1 hit.",
    "url": "https://en.wikipedia.org/wiki/Tester_(band)",
}


@pytest.fixture
def notes(context, page: Page, app_url: str, owner_cookies):
    """The editor on the liner notes of a mixtape, with the dialog open."""
    folder = APP_DATA["root"] / "mixtapes"
    file = folder / "background-tape.json"
    file.write_text((folder / f"{SLUG}.json").read_text())
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/editor/background-tape")
    page.click("#notes-tab")
    page.click("#write-tab")
    page.click("button.bi-wikipedia")
    expect(page.locator("#backgroundModal")).to_be_visible()
    yield page
    file.unlink()


def _answer(page: Page, asked: list, status: int = 200, **body) -> None:
    def fulfil(route):
        asked.append(route.request.url)
        route.fulfill(status=status, content_type="application/json", body=json.dumps(body))

    page.route("**/editor/background_info*", fulfil)


def test_the_owner_adds_an_article_with_its_source(notes: Page):
    asked = []
    _answer(notes, asked, articles=[ARTICLE])
    # The artist and album once, though every track has them
    expect(notes.locator("#background-subject option")).to_have_text(
        ["Tester", "Browser Album – Tester", "First – Tester", "Second – Tester", "Third – Tester"]
    )
    assert not asked

    notes.click("#background-form button")
    expect(notes.locator(".background-article a")).to_have_text("Tester (band)")
    notes.click(".background-article button")
    expect(notes.locator("#backgroundModal")).to_be_hidden()

    assert len(asked) == 1
    assert "kind=artist&artist=Tester&album=Browser+Album" in asked[0]
    notes.click("#preview-tab")
    preview = notes.locator("#markdown-preview")
    # As text: no bold track in the place of #1, no emphasis and no picture
    expect(preview.locator("blockquote")).to_contain_text(ARTICLE["text"])
    expect(preview.locator("img")).to_have_count(0)
    links = preview.locator("blockquote a")
    expect(links).to_have_text(["Tester (band)", "CC BY-SA 4.0"])
    expect(links.first).to_have_attribute("href", "https://en.wikipedia.org/wiki/Tester_%28band%29")
    assert notes.evaluate("() => window.injected") is None


def test_the_editor_says_when_nothing_is_found(notes: Page):
    _answer(notes, [], articles=[])
    notes.click("#background-form button")
    expect(notes.locator("#background-status")).to_contain_text("has nothing on this")


def test_the_editor_says_when_wikipedia_does_not_answer(notes: Page):
    _answer(notes, [], status=502, error="Wikipedia can't be reached")
    notes.click("#background-form button")
    expect(notes.locator("#background-status")).to_contain_text("doesn't answer now")
    expect(notes.locator(".background-article")).to_have_count(0)
