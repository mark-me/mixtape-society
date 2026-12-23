"""Background from Wikipedia for the liner notes. Nothing here asks Wikipedia itself."""

import io
import json
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pytest

import wikipedia
from config.config import _wikipedia_language


def _page(title, index=1, extract="Some text.", **more):
    url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
    return {"title": title, "index": index, "extract": extract, "canonicalurl": url, **more}


@pytest.fixture
def asked(monkeypatch):
    """Answers in the place of Wikipedia, one after the other; returns the requests it got."""
    requests = []

    def _answer(*answers):
        left = list(answers)

        def urlopen(request, timeout):
            requests.append(request)
            answer = left.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(answer if isinstance(answer, bytes) else json.dumps(answer).encode())

        monkeypatch.setattr(wikipedia, "urlopen", urlopen)
        return requests

    return _answer


@pytest.fixture
def turned_on(app, monkeypatch):
    monkeypatch.setitem(app.config, "WIKIPEDIA_LANGUAGE", "nl")


def _found(*pages):
    return {"query": {"pages": list(pages)}}


def _search(request) -> str:
    return parse_qs(urlsplit(request.full_url).query)["gsrsearch"][0]


def test_it_is_off_until_the_owner_turns_it_on(owner, app, monkeypatch, asked):
    monkeypatch.setitem(app.config, "WIKIPEDIA_LANGUAGE", None)
    requests = asked()

    assert owner.get("/editor/background_info?kind=artist&artist=Low").status_code == 404
    assert "backgroundModal" not in owner.get("/editor/").get_data(as_text=True)
    assert not requests


def test_a_listener_can_not_look_things_up(client, turned_on, asked):
    requests = asked()

    assert client.get("/editor/background_info?kind=artist&artist=Low").status_code == 302
    assert not requests


def test_the_owner_gets_the_articles(owner, turned_on, asked):
    requests = asked(_found(_page("Low (band)", description="Indie band", extract="Low was a band.\nMore.")))

    response = owner.get("/editor/background_info?kind=artist&artist=Low&album=Hey+What")

    assert response.get_json() == {
        "articles": [{
            "title": "Low (band)",
            "description": "Indie band",
            "text": "Low was a band.",
            "url": "https://en.wikipedia.org/wiki/Low_(band)",
        }]
    }  # fmt: skip
    assert urlsplit(requests[0].full_url).netloc == "nl.wikipedia.org"
    assert _search(requests[0]) == 'intitle:"Low" "Hey What"'


def test_the_editor_page_has_the_dialog_when_it_is_on(owner, turned_on):
    assert "backgroundModal" in owner.get("/editor/").get_data(as_text=True)


def test_another_kind_is_refused(owner, turned_on, asked):
    asked()
    assert owner.get("/editor/background_info?kind=label&artist=Low").status_code == 400


@pytest.mark.parametrize(
    "answer",
    [
        URLError("no internet"),
        TimeoutError(),
        HTTPError("https://en.wikipedia.org", 429, "Too Many Requests", {}, None),
        b"<html>not json</html>",
        b"[]",
        {"error": {"code": "cirrussearch-too-busy-error"}},
        {"query": {"pages": [{"title": "Half a page"}]}},
    ],
)
def test_a_failure_of_wikipedia_does_no_harm(owner, turned_on, asked, answer):
    asked(answer)

    response = owner.get("/editor/background_info?kind=artist&artist=Low")

    assert response.status_code == 502
    assert "Wikipedia" in response.get_json()["error"]


def test_a_looser_search_follows_when_nothing_is_found(asked):
    requests = asked({"batchcomplete": True}, _found(_page("Dummy (album)")))

    articles = wikipedia.look_up("en", "album", artist="Portishead", album="Dummy")

    assert [article["title"] for article in articles] == ["Dummy (album)"]
    assert [_search(request) for request in requests] == ['intitle:"Dummy" "Portishead"', '"Dummy" "Portishead"']


def test_nothing_found_is_an_empty_list(asked):
    asked({}, {})
    assert wikipedia.look_up("en", "track", artist="Nobody", track="Nothing") == []


def test_without_a_name_nothing_is_asked(asked):
    requests = asked()
    assert wikipedia.look_up("en", "track", artist="Low") == []
    assert not requests


def test_the_article_named_so_comes_first_and_lists_of_meanings_are_left_out(asked):
    asked(_found(
        _page("Nirvana (band)", 3),
        _page("Nevermind", 1),
        _page("Nirvana (disambiguation)", 2, pageprops={"disambiguation": ""}),
        _page("No text", 4, extract=""),
    ))  # fmt: skip

    articles = wikipedia.look_up("en", "artist", artist="Nirvana", album="Nevermind")

    assert [article["title"] for article in articles] == ["Nirvana (band)", "Nevermind"]


@pytest.mark.parametrize(
    ("name", "plain"),
    [
        ("OK Computer (Remastered 2009) [Deluxe]", "OK Computer"),
        ("Wonderwall - Remastered 2014", "Wonderwall"),
        ("Empire State of Mind feat. Alicia Keys", "Empire State of Mind"),
        ("(What's the Story) Morning Glory?", "(What's the Story) Morning Glory?"),
        ("Jay-Z - The Black Album", "Jay-Z - The Black Album"),
        ('"Heroes"', "Heroes"),
        ("(Untitled)", "(Untitled)"),
    ],
)
def test_what_tags_add_is_left_out_of_the_search(name, plain):
    assert wikipedia._plain_name(name) == plain


def test_a_long_paragraph_ends_at_a_sentence():
    text = wikipedia._shorten("A sentence of some length. " * 60)

    assert len(text) <= wikipedia.MAX_TEXT_LENGTH
    assert text.endswith("length.")


def test_the_request_says_nothing_about_the_owner(asked):
    requests = asked(_found(_page("Low")))

    wikipedia.look_up("en", "artist", artist="Low")

    assert dict(requests[0].header_items()) == {"User-agent": wikipedia.USER_AGENT}


@pytest.mark.parametrize(("value", "language"), [("", None), (" ", None), ("NL", "nl"), ("zh-min-nan", "zh-min-nan")])
def test_the_setting_is_a_language(monkeypatch, value, language):
    monkeypatch.setenv("WIKIPEDIA_LANGUAGE", value)
    assert _wikipedia_language() == language


@pytest.mark.parametrize("value", ["1", "true/", "evil.example.com#", "en.wikipedia.org"])
def test_a_setting_that_is_no_language_stops_the_app(monkeypatch, value):
    monkeypatch.setenv("WIKIPEDIA_LANGUAGE", value)
    with pytest.raises(ValueError, match="WIKIPEDIA_LANGUAGE"):
        _wikipedia_language()
