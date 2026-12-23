"""The owner copies a mixtape on My Mixtapes and goes on with the copy in the editor."""

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SLUG


@pytest.fixture
def owner(context, page: Page, app_url: str, owner_cookies):
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/mixtapes/")
    yield page
    (APP_DATA["root"] / "mixtapes" / "for-sam.json").unlink(missing_ok=True)
    (APP_DATA["root"] / "mixtapes" / "covers" / "for-sam.jpg").unlink(missing_ok=True)


def test_the_copy_opens_in_the_editor_and_is_not_shared(owner: Page, app_url: str):
    owner.click(f'.btn-copy[data-slug="{SLUG}"]')
    title = owner.locator("#copyMixtapeTitle")
    expect(title).to_be_visible()
    original = owner.locator(f'.btn-copy[data-slug="{SLUG}"]').get_attribute("data-title")
    expect(title).to_have_value(f"{original} (copy)")

    title.fill("For Sam")
    title.press("Enter")

    owner.wait_for_url(f"{app_url}/editor/for-sam")
    expect(owner.locator("#playlist-title")).to_have_value("For Sam")
    expect(owner.locator("#playlist .playlist-item")).to_have_count(3)

    owner.goto(f"{app_url}/mixtapes/")
    expect(owner.locator('.share-badge[data-slug="for-sam"]')).to_contain_text("Not shared")


def test_the_owner_can_try_again_after_a_failure(owner: Page):
    owner.route("**/mixtapes/copy/*", lambda route: route.fulfill(status=500, json={"error": "No"}))
    owner.click(f'.btn-copy[data-slug="{SLUG}"]')
    owner.locator("#copyMixtapeTitle").fill("For Sam")
    owner.click("#copyMixtapeForm [type=submit]")

    expect(owner.get_by_text("Could not copy the mixtape")).to_be_visible()
    expect(owner.locator("#copyMixtapeForm [type=submit]")).to_be_enabled()
