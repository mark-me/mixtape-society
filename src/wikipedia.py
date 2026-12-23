"""Background on an artist, album or track from Wikipedia, looked up when the owner asks for it."""

import json
import re
from dataclasses import asdict, dataclass
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

KINDS = ("artist", "album", "track")
MAX_ARTICLES = 5
# The start of an article, enough for a paragraph of the notes
MAX_TEXT_LENGTH = 1000
TIMEOUT_SECONDS = 5
MAX_ANSWER_BYTES = 1024 * 1024
# Wikipedia asks a program to say what it is and where to find its makers. It says nothing about
# who runs the app.
USER_AGENT = "MixtapeSociety (https://github.com/mark-me/mixtape-society)"

# What tags add to a name and an article's title doesn't have: "(Remastered 2009)", "- Live"
# and "feat. Someone" at the end
_ADDED_BY_TAGS = re.compile(
    r"\s*([(\[][^)\]]*[)\]]|\s-\s.*\b(remaster(ed)?|live|version|edit|mix)\b.*|\b(feat|ft)\.\s.*)\s*$",
    re.IGNORECASE,
)


class WikipediaUnavailable(Exception):
    """Wikipedia can't be reached, or gave an answer that is of no use."""


@dataclass(frozen=True)
class Article:
    """An article that may be the one the owner means."""

    title: str
    description: str
    text: str
    url: str


def _plain_name(name: str) -> str:
    """A name from the tags without what they add, and without the quotes that end a phrase."""
    name = " ".join(name.replace('"', " ").split())
    while (shorter := _ADDED_BY_TAGS.sub("", name)) and shorter != name:
        name = shorter
    return name


def _searches(kind: str, artist: str, album: str, track: str) -> list[str]:
    """The searches to try in turn, the most exact first."""
    artist, album, track = _plain_name(artist), _plain_name(album), _plain_name(track)
    if kind == "artist":
        # The album tells apart artists who share a name, and an artist named as a common word
        name, other = artist, album
    else:
        name, other = (album if kind == "album" else track), artist
    if not name:
        return []
    searches = [f'intitle:"{name}" "{other}"'] if other else []
    # A track or album without its artist finds others of that name: only an artist is looked
    # for by name alone
    searches.append(f'intitle:"{name}"' if kind == "artist" or not other else f'"{name}" "{other}"')
    return searches


def _shorten(text: str) -> str:
    """The first paragraph, ending at a sentence when it is too long."""
    text = " ".join(text.strip().split("\n", 1)[0].split())
    if len(text) <= MAX_TEXT_LENGTH:
        return text
    text = text[:MAX_TEXT_LENGTH]
    end = text.rfind(". ")
    return text[: end + 1] if end > 0 else text.rsplit(" ", 1)[0] + "…"


def _ask(language: str, search: str) -> list[Article]:
    query = urlencode({
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "generator": "search",
        "gsrsearch": search,
        "gsrlimit": MAX_ARTICLES,
        "prop": "extracts|description|info|pageprops",
        "exintro": 1,
        "explaintext": 1,
        "exlimit": "max",
        "inprop": "url",
        "ppprop": "disambiguation",
    })  # fmt: skip
    # The language is checked when the app starts, so the address is always one of Wikipedia's
    request = Request(
        f"https://{language}.wikipedia.org/w/api.php?{query}", headers={"User-Agent": USER_AGENT}
    )
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            answer = json.loads(response.read(MAX_ANSWER_BYTES))
        if "error" in answer:
            raise WikipediaUnavailable(str(answer["error"])[:200])
        pages = answer.get("query", {}).get("pages", [])
        return [
            Article(page["title"], page.get("description", ""), text, page["canonicalurl"])
            for page in sorted(pages, key=lambda page: page["index"])
            # A page that lists the meanings of a word is no background
            if "disambiguation" not in page.get("pageprops", {})
            and (text := _shorten(page.get("extract", "")))
        ]
    except (URLError, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise WikipediaUnavailable(str(error)) from error


def look_up(language: str, kind: str, artist: str = "", album: str = "", track: str = "") -> list[dict]:
    """
    Looks for the articles on an artist, album or track.

    Args:
        language: The language of Wikipedia, as in its address: "en" or "nl".
        kind: What to look up: "artist", "album" or "track".
        artist: The artist, as in the tags.
        album: The album; for an artist, one of theirs, to tell apart those who share a name.
        track: The title of the track.

    Returns:
        list[dict]: At most MAX_ARTICLES articles, the likeliest first, each with "title",
        "description", "text" and "url". Empty when there are none.

    Raises:
        WikipediaUnavailable: If Wikipedia can't be reached or its answer can't be read.
    """
    name = _plain_name({"artist": artist, "album": album, "track": track}[kind]).casefold()
    for search in _searches(kind, artist, album, track):
        if articles := _ask(language, search):
            # "Nirvana (band)" is about Nirvana, "Nevermind" only mentions it
            articles.sort(key=lambda article: _plain_name(article.title).casefold() != name)
            return [asdict(article) for article in articles]
    return []
