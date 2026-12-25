"""The owner makes a J-card in the share dialog."""

import json

import pytest
from playwright.sync_api import Page, expect

from conftest import SLUG


@pytest.fixture
def dialog(context, page: Page, app_url: str, owner_cookies) -> Page:
    """The share dialog, open on the J-card tab."""
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/mixtapes/")
    page.click(f'.qr-share-btn[data-slug="{SLUG}"]')
    page.click("#j-card-share-tab")
    expect(page.locator("#j-card-form")).to_be_visible()
    return page


def test_the_card_is_downloaded_as_asked_for(dialog: Page):
    dialog.fill("#j-card-to", "Sam")
    dialog.fill("#j-card-from", "Alex")
    dialog.check("#j-card-with-notes")
    dialog.select_option("#j-card-paper", "letter")

    with dialog.expect_request("**/j-card/**") as asked, dialog.expect_download() as download:
        dialog.click("#j-card-download")

    assert json.loads(asked.value.post_data) == {
        "to": "Sam", "from": "Alex", "notes": True, "paper": "letter",
    }  # fmt: skip
    assert download.value.suggested_filename == f"{SLUG}-j-card.pdf"
    assert download.value.path().read_bytes().startswith(b"%PDF")
    expect(dialog.locator("#j-card-notices")).to_be_empty()
    # The buttons for the link and the QR code belong to other tabs
    expect(dialog.locator("#share-footer")).to_be_hidden()
    dialog.click("#regular-share-tab")
    expect(dialog.locator("#share-footer")).to_be_visible()


def test_the_dialog_says_what_does_not_fit(dialog: Page):
    def answer(route):
        route.fulfill(
            body=b"%PDF-1.7",
            headers={"Content-Type": "application/pdf", "X-J-Card-Notices": "tracks characters"},
        )

    dialog.route("**/j-card/**", answer)
    dialog.click("#j-card-download")

    notices = dialog.locator("#j-card-notices p")
    expect(notices).to_have_count(2)
    expect(notices.first).to_contain_text("Not all tracks fit")


def test_the_dialog_says_that_the_code_needs_a_shared_mixtape(dialog: Page):
    warning = dialog.locator("#j-card-not-shared")
    expect(warning).to_be_hidden()

    dialog.click("#regular-share-tab")
    dialog.click("#share-withdraw")
    expect(dialog.locator("#share-status")).to_contain_text("Not shared")
    try:
        dialog.click("#j-card-share-tab")
        expect(warning).to_be_visible()
    finally:
        dialog.click("#regular-share-tab")
        dialog.click("#share-apply")
        expect(dialog.locator("#share-withdraw")).to_be_visible()
