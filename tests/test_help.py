"""Tests for the help: the documentation site within the app, and its links in the menu."""

import re
from pathlib import Path

import pytest
from flask import Flask, render_template

from routes.help import HELP_TOPICS, ONLINE, create_help_blueprint, help_url

ROOT = Path(__file__).parent.parent


@pytest.fixture
def site(tmp_path):
    site = tmp_path / "site"
    (site / "user").mkdir(parents=True)
    (site / "user" / "getting-started").mkdir()
    (site / "user" / "getting-started" / "index.html").write_text("start")
    (site / "user" / "creators" / "editor").mkdir(parents=True)
    (site / "user" / "creators" / "editor" / "index.html").write_text("editor")
    (site / "user" / "index.html").write_text("user")
    (tmp_path / "secret.txt").write_text("secret")
    return site


def _client(help_dir):
    app = Flask(__name__)
    app.register_blueprint(create_help_blueprint(help_dir=help_dir), url_prefix="/help")
    return app.test_client()


def test_the_built_site_is_served(site):
    client = _client(site)

    assert client.get("/help/user/getting-started/").data == b"start"
    assert client.get("/help/user/index.html").data == b"user"
    assert client.get("/help/nothing.html").status_code == 404


def test_the_help_starts_at_the_first_page_of_the_user_guide(site):
    client = _client(site)

    assert client.get("/help/").headers["Location"] == "/help/user/getting-started/"
    assert client.get("/help/index.html").headers["Location"] == "/help/user/getting-started/"


def test_an_address_from_before_each_page_was_a_folder_goes_to_the_page(site):
    client = _client(site)

    assert client.get("/help/user/creators/editor.html").headers["Location"] == "/help/user/creators/editor/"
    assert client.get("/help/user/getting-started.html").headers["Location"] == "/help/user/getting-started/"
    assert client.get("/help/user/nothing.html").status_code == 404


def test_a_folder_goes_to_its_page_so_relative_links_work(site):
    client = _client(site)

    assert client.get("/help/user").headers["Location"] == "/help/user/"
    assert client.get("/help/user/").data == b"user"


def test_nothing_outside_the_site_is_served(site):
    assert _client(site).get("/help/%2e%2e/secret.txt").status_code == 404


def test_a_folder_outside_the_site_is_not_given_away(site, tmp_path):
    (tmp_path / "elsewhere").mkdir()

    assert _client(site).get("/help/%2e%2e/elsewhere").status_code == 404


def test_without_a_built_site_the_help_comes_from_github_pages(tmp_path):
    response = _client(tmp_path / "none").get("/help/user/index.html")

    assert response.headers["Location"] == f"{ONLINE}user/index.html"


def test_the_help_needs_no_login(client):
    assert client.get("/help/").status_code == 302
    assert client.get("/help/").headers["Location"] == ONLINE


GUIDES = ROOT / "docs-site" / "docs"
TEMPLATES = ROOT / "src" / "templates"


@pytest.mark.parametrize("topic", sorted(HELP_TOPICS))
def test_each_help_topic_points_at_a_page_and_section_of_the_guide(topic):
    # The sections have ids of their own ({#id} after the heading), so rewording a heading keeps
    # the link; removing or renaming an id fails here instead of in front of a user
    page, anchor = HELP_TOPICS[topic]
    guide = GUIDES / f"{page}.md"

    assert guide.is_file(), page
    if anchor:
        assert re.search(rf"^#+ .*\{{#{re.escape(anchor)}\}}\s*$", guide.read_text(), re.M), f"{page}#{anchor}"


def _topics_in_templates() -> set[str]:
    found = set()
    for template in TEMPLATES.rglob("*.html"):
        found |= set(re.findall(r"""help_(?:button|url)\(\s*['"]([^'"]+)['"]""", template.read_text()))
    return found


def test_the_templates_only_ask_for_help_topics_that_exist():
    assert _topics_in_templates() - set(HELP_TOPICS) == set()


def test_each_help_topic_is_used_by_a_template():
    assert set(HELP_TOPICS) - _topics_in_templates() == set()


def test_a_help_url_is_the_page_and_section_within_the_app():
    app = Flask(__name__)
    app.register_blueprint(create_help_blueprint(help_dir=Path("nowhere")), url_prefix="/help")

    with app.test_request_context():
        assert help_url("editor.liner-notes") == "/help/user/creators/editor/#liner-notes"
        assert help_url("player") == "/help/user/recipients/player/"
        with pytest.raises(KeyError):
            help_url("no.such.topic")


def test_the_editor_links_to_the_help_on_each_of_its_parts(owner):
    page = owner.get("/editor/").get_data(as_text=True)

    for anchor in ("search", "tracks", "cover", "liner-notes"):
        assert f'href="/help/user/creators/editor/#{anchor}"' in page
    assert 'href="/help/user/creators/sharing/#gift"' in page
    assert 'href="/help/user/creators/collection-management/#resync"' in page


def test_a_help_link_opens_in_a_new_tab_and_has_a_name(owner):
    page = owner.get("/editor/").get_data(as_text=True)
    links = re.findall(r'<a class="help-link[^"]*"[^>]*>', page)

    assert links
    for link in links:
        assert 'target="_blank"' in link and 'rel="noopener noreferrer"' in link
        assert 'title="Help with' in link


def test_the_player_links_to_the_help_for_listeners(app):
    mixtape = {"slug": "s", "title": "T", "cover": None, "liner_notes": "", "tracks": []}
    with app.test_request_context("/play/share/s"):
        page = render_template("play_mixtape.html", mixtape=mixtape, public=True)

    assert 'href="/help/user/recipients/player/"' in page
    assert 'href="/help/user/recipients/player/#quality"' in page


def test_the_menu_links_to_the_help_within_the_app(client):
    assert 'href="/help/user/recipients/"' in client.get("/").get_data(as_text=True)


def test_the_owner_gets_the_creators_help(owner):
    assert 'href="/help/user/creators/"' in owner.get("/mixtapes/").get_data(as_text=True)


@pytest.mark.parametrize(
    ("template", "extra"),
    [
        ("play_mixtape.html", {"public": True}),
        ("gift-playful.html", {"slug": "s", "is_gift": True}),
        ("gift-elegant.html", {"slug": "s", "is_gift": True}),
    ],
)
def test_a_listeners_page_gives_the_listeners_help_even_to_the_owner(app, template, extra):
    # The owner often looks at a shared mixtape while logged in; the help in the menu is
    # about the page, so it is the listeners' help there
    mixtape = {"slug": "s", "title": "T", "cover": None, "liner_notes": "", "tracks": []}
    with app.test_request_context("/play/share/s"):
        page = render_template(template, mixtape=mixtape, is_authenticated=True, **extra)

    assert 'href="/help/user/recipients/"' in page
    assert 'href="/help/user/creators/"' not in page
