"""The owner sees the size of the audio cache in the Collection dialog, and empties it."""

import pytest
from playwright.sync_api import Page, expect

GB = 1024**3


@pytest.fixture
def cache(context, page: Page, app_url: str, owner_cookies) -> dict:
    """The answers of the server about its cache: emptying the real one would take the versions
    other tests play. tests/test_audio_cache_limit.py checks what the server does."""
    state = {"cache_size_bytes": int(3.25 * GB), "max_size_bytes": 20 * GB, "cached_files": 400}

    def clear(route):
        state.update(cache_size_bytes=0, cached_files=0)
        route.fulfill(json={"deleted_files": 400})

    context.add_cookies(owner_cookies)
    page.route("**/play/admin/cache/stats", lambda route: route.fulfill(json=state))
    page.route("**/play/admin/cache/clear", clear)
    page.goto(f"{app_url}/mixtapes/")
    return state


def open_dialog(page: Page) -> None:
    page.click('[data-bs-target="#collectionStatsModal"]')
    expect(page.locator("#statsContent")).to_be_visible()


def test_the_owner_empties_the_audio_cache(page: Page, cache: dict):
    open_dialog(page)
    expect(page.locator("#statsAudioCache")).to_have_text("3.3 GB of 20 GB")

    page.click("#emptyCacheBtn")
    expect(page.locator("#emptyCacheModal")).to_be_visible()
    page.click("#confirmEmptyCacheBtn")

    # Back in the dialog, with the new size and nothing left to empty
    expect(page.locator("#emptyCacheModal")).to_be_hidden()
    expect(page.locator("#collectionStatsModal")).to_be_visible()
    expect(page.locator("#statsAudioCache")).to_have_text("0 MB of 20 GB")
    expect(page.locator("#emptyCacheBtn")).to_be_disabled()


def test_without_a_limit_the_dialog_shows_the_size_alone(page: Page, cache: dict):
    cache.update(max_size_bytes=None, cache_size_bytes=300 * 1024**2)
    open_dialog(page)

    expect(page.locator("#statsAudioCache")).to_have_text("300 MB")
