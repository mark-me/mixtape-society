"""The owner shares a mixtape, as a link or as a gift, and a listener opens it."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, expect

from conftest import SLUG, open_player, settle, wait_until_playing

# Keeps what the page copies, as the clipboard can't be read in every browser
RECORD_COPIES = """
Object.defineProperty(navigator, 'clipboard', {
    value: { writeText: async (text) => { window.__copied = text; } },
    configurable: true,
});
"""


@pytest.fixture
def owner(context, page: Page, app_url: str, owner_cookies) -> Page:
    context.add_init_script(RECORD_COPIES)
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/mixtapes/")
    return page


def open_share_dialog(owner: Page) -> None:
    owner.click(f'.qr-share-btn[data-slug="{SLUG}"]')
    expect(owner.locator("#qrShareModal")).to_be_visible()


def copied_link(owner: Page) -> str:
    owner.click("#qr-copy-link-btn")
    owner.wait_for_function("() => window.__copied")
    return owner.evaluate("() => window.__copied")


def test_the_share_dialog_shows_a_qr_code(owner: Page):
    open_share_dialog(owner)

    qr = owner.locator("#qr-code-img")
    expect(qr).to_be_visible()
    owner.wait_for_function("() => document.getElementById('qr-code-img').naturalWidth > 0")


def test_a_listener_plays_the_shared_link(owner: Page, browser, app_url: str):
    open_share_dialog(owner)
    link = copied_link(owner)
    assert link == f"{app_url}/play/share/{SLUG}"

    # Someone else, who has never logged in
    listener_context = browser.new_context()
    try:
        listener = listener_context.new_page()
        open_player(listener, link)
        listener.click("#big-play-btn")
        wait_until_playing(listener, "First")
    finally:
        listener_context.close()


def test_a_gift_is_unwrapped_and_played(owner: Page, browser):
    open_share_dialog(owner)
    owner.click("#gift-share-tab")
    owner.fill("#gift-receiver-name-modal", "Sam")
    owner.fill("#gift-note-modal", "For the long drive")
    link = copied_link(owner)
    assert "/play/gift-playful/" in link and "to=Sam" in link

    listener_context = browser.new_context()
    try:
        listener = listener_context.new_page()
        errors = []
        listener.on("pageerror", lambda error: errors.append(str(error)))
        listener.goto(link)
        expect(listener.locator(".receiver")).to_have_text("For Sam")

        # The box keeps bouncing, so it is never still enough for an ordinary click
        listener.click("#gift-image", force=True)
        listener.locator("#cover-reveal").click()
        expect(listener.locator("#message-screen")).to_contain_text("For the long drive")
        listener.click("#play-btn")

        listener.wait_for_url(f"**/play/share/{SLUG}**")
        settle(listener)
        listener.click("#big-play-btn")
        wait_until_playing(listener, "First")
        assert not errors, f"Errors in the page: {errors}"
    finally:
        listener_context.close()


@pytest.mark.parametrize("style", ["playful", "elegant"])
def test_a_gift_shows_its_liner_notes_as_the_player_does(page: Page, app_url: str, style: str):
    page.goto(f"{app_url}/play/gift-{style}/{SLUG}")

    notes = page.locator("#gift-liner-notes")
    expect(notes.locator("strong").first).to_have_text("browser tests")
    expect(notes).to_contain_text("starting with 1. First — Tester")
    expect(notes).not_to_contain_text("**")


def test_a_downloaded_gift_qr_code_opens_the_gift_with_its_names(owner: Page):
    open_share_dialog(owner)
    owner.click("#gift-share-tab")
    owner.fill("#gift-creator-name-modal", "Mark")
    owner.fill("#gift-receiver-name-modal", "Sam & Kim")
    owner.fill("#gift-note-modal", "For the long drive")
    owner.check("#style-elegant-modal")
    owner.click("#generate-gift-qr")
    expect(owner.locator("#gift-qr-code-img")).to_be_visible()

    with owner.expect_request("**/qr/**/download?**") as download:
        owner.click("#qr-download-btn")

    asked = parse_qs(urlsplit(download.value.url).query)
    assert asked["type"] == ["gift-elegant"]
    assert (asked["from"], asked["to"], asked["note"]) == (["Mark"], ["Sam & Kim"], ["For the long drive"])


def test_the_owner_withdraws_the_link_and_shares_it_again(owner: Page, browser, app_url: str):
    link = f"{app_url}/play/share/{SLUG}"
    listener_context = browser.new_context()
    try:
        open_share_dialog(owner)
        expect(owner.locator("#share-status")).to_contain_text("anyone with the link")

        owner.click("#share-withdraw")
        expect(owner.locator("#share-status")).to_contain_text("Not shared")
        expect(owner.locator(f'.share-badge[data-slug="{SLUG}"]')).to_contain_text("Not shared")

        listener = listener_context.new_page()
        response = listener.goto(link)
        assert response.status == 410
        expect(listener.locator("#not-shared")).to_be_visible()

        owner.select_option("#share-term", "week")
        owner.click("#share-apply")
        expect(owner.locator("#share-status")).to_contain_text("Shared until")
        expect(owner.locator(f'.share-badge[data-slug="{SLUG}"]')).to_contain_text("Shared until")

        open_player(listener, link)
        listener.click("#big-play-btn")
        wait_until_playing(listener, "First")
    finally:
        listener_context.close()
        # The other tests share this mixtape: it is shared without an end again
        owner.request.post(f"{app_url}/mixtapes/sharing/{SLUG}", data={"term": "forever"})


@pytest.mark.parametrize("style", ["playful", "elegant"])
def test_a_gift_opened_before_is_not_shown_once_the_link_is_withdrawn(
    owner: Page, browser, app_url: str, style: str
):
    gift = f"{app_url}/play/gift-{style}/{SLUG}?to=Sam"
    listener_context = browser.new_context()
    try:
        listener = listener_context.new_page()
        # A listener who has been here before: the service worker runs their pages
        open_player(listener, f"{app_url}/play/share/{SLUG}")
        listener.goto(gift)
        expect(listener.locator(".receiver")).to_have_text("For Sam")

        owner.request.post(f"{app_url}/mixtapes/sharing/{SLUG}", data={"term": None})
        response = listener.goto(gift)

        assert response.status == 410
        expect(listener.locator("#not-shared")).to_be_visible()
    finally:
        listener_context.close()
        # The other tests share this mixtape: it is shared without an end again
        owner.request.post(f"{app_url}/mixtapes/sharing/{SLUG}", data={"term": "forever"})


# A share menu of the device's own, as phones have: keeps what it was asked to share, or closes
# without a choice, as when the owner changes their mind
SHARE_MENU = """
window.__shared = [];
Object.defineProperty(navigator, 'share', {
    value: async (data) => {
        window.__shared.push(data);
        if (window.__closeShareMenu) throw new DOMException('Share canceled', 'AbortError');
    },
    configurable: true,
});
"""


def test_the_share_menu_shares_the_link_or_the_gift(owner: Page, app_url: str):
    owner.add_init_script(SHARE_MENU)
    owner.reload()
    open_share_dialog(owner)
    owner.click("#qr-native-share-btn")
    owner.wait_for_function("() => window.__shared.length === 1")

    owner.click("#gift-share-tab")
    owner.fill("#gift-receiver-name-modal", "Sam")
    owner.click("#qr-native-share-btn")
    owner.wait_for_function("() => window.__shared.length === 2")

    shared = owner.evaluate("() => window.__shared")
    assert shared[0] == {"url": f"{app_url}/play/share/{SLUG}"}
    assert "/play/gift-playful/" in shared[1]["url"] and "to=Sam" in shared[1]["url"]
    # The same links Copy Link gives
    assert copied_link(owner) == shared[1]["url"]


def test_closing_the_share_menu_without_a_choice_shows_no_error(owner: Page):
    owner.add_init_script(SHARE_MENU + "window.__closeShareMenu = true;")
    owner.reload()
    open_share_dialog(owner)
    owner.click("#qr-native-share-btn")
    owner.wait_for_function("() => window.__shared.length === 1")

    owner.wait_for_timeout(300)
    expect(owner.locator("#toast-container .toast")).to_have_count(0)


def test_without_a_share_menu_the_dialog_offers_only_its_own_buttons(owner: Page):
    owner.add_init_script("delete Navigator.prototype.share; delete navigator.share;")
    owner.reload()
    open_share_dialog(owner)

    expect(owner.locator("#qr-copy-link-btn")).to_be_visible()
    expect(owner.locator("#qr-native-share-btn")).to_be_hidden()


def test_the_embed_tab_gives_the_code_for_another_site(owner: Page, app_url: str):
    open_share_dialog(owner)
    owner.click("#embed-share-tab")

    code = owner.locator("#embed-code")
    expect(code).to_have_value(re.compile(rf'^<iframe src="{re.escape(app_url)}/play/embed/{SLUG}" '))
    # Copy Link and Download QR belong to the other tabs
    expect(owner.locator("#share-footer")).to_be_hidden()

    owner.click("#embed-copy-btn")
    owner.wait_for_function("() => window.__copied")
    assert owner.evaluate("() => window.__copied") == code.input_value()

    # The preview is the embedded player itself
    expect(owner.frame_locator("#embed-preview").locator("#embed-play")).to_be_visible()

    owner.click("#regular-share-tab")
    expect(owner.locator("#share-footer")).to_be_visible()
    # The preview is unloaded, so a preview that played stops
    expect(owner.locator("#embed-preview")).to_have_attribute("src", "about:blank")


def test_a_copy_that_fails_says_so(owner: Page):
    # No clipboard, and the old way of copying says false rather than throwing
    owner.add_init_script("""
        Object.defineProperty(navigator, 'clipboard', {
            value: { writeText: async () => { throw new DOMException('Not allowed', 'NotAllowedError'); } },
            configurable: true,
        });
        document.execCommand = () => false;
    """)
    owner.reload()
    open_share_dialog(owner)

    owner.click("#qr-copy-link-btn")

    expect(owner.locator("#toast-container .toast")).to_contain_text("Failed to copy link")
