"""The owner lets My Mixtapes pick a mixtape at random."""

import json
import re

import pytest
from playwright.sync_api import Page, expect

from conftest import APP_DATA, SLUG

PLAYER = re.compile(r"/play/share/([^/#?]+)#play$")


@pytest.fixture
def owner(context, page: Page, app_url: str, owner_cookies):
    """My Mixtapes with two more mixtapes, one of them not shared."""
    folder = APP_DATA["root"] / "mixtapes"
    mixtape = json.loads((folder / f"{SLUG}.json").read_text())
    added = [folder / "shelf-one.json", folder / "shelf-two.json"]
    added[0].write_text(json.dumps(mixtape | {"title": "Shelf one"}))
    added[1].write_text(json.dumps(mixtape | {"title": "Shelf two", "sharing": {"withdrawn": True}}))
    context.add_cookies(owner_cookies)
    page.goto(f"{app_url}/mixtapes/")
    yield page
    for file in added:
        file.unlink()


def pick(owner: Page) -> str:
    """Clicks Random, and returns the slug of the mixtape whose player opens."""
    owner.click("#randomBtn")
    owner.wait_for_url(PLAYER)
    expect(owner.locator("#big-play-btn")).to_be_visible()
    return PLAYER.search(owner.url)[1]


def test_random_never_opens_the_same_mixtape_twice_in_a_row(owner: Page, app_url: str):
    picks = []
    for _ in range(6):
        picks.append(pick(owner))
        owner.goto(f"{app_url}/mixtapes/")

    assert set(picks) <= {SLUG, "shelf-one", "shelf-two"}
    assert all(one != next_one for one, next_one in zip(picks, picks[1:]))


def test_random_picks_from_what_the_search_shows(owner: Page, app_url: str):
    picks = []
    for _ in range(4):
        owner.fill("#searchInput", "shelf")
        picks.append(pick(owner))
        owner.goto(f"{app_url}/mixtapes/")

    # Two show, and never the same twice: they take turns, the one that isn't shared too
    assert picks[:2] == picks[2:]
    assert set(picks) == {"shelf-one", "shelf-two"}


def test_random_opens_the_only_one_again_and_waits_when_none_show(owner: Page, app_url: str):
    for _ in range(2):
        owner.fill("#searchInput", "shelf one")
        assert pick(owner) == "shelf-one"
        owner.goto(f"{app_url}/mixtapes/")

    owner.fill("#searchInput", "no such title")
    expect(owner.locator("#randomBtn")).to_be_disabled()
    owner.click("#clearSearch")
    expect(owner.locator("#randomBtn")).to_be_enabled()
