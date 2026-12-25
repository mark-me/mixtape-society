"""The J-card: a PDF of one page with the paper inlay of a cassette case, for the owner."""

import json
from pathlib import Path

import pypdfium2
import pytest
import zxingcpp

from j_card.card import HEIGHT, QR_SIZE, TOP
from j_card.lettering import Lettering
from j_card.plain_notes import plain_notes

SLUG = "card-test"
POINTS = 72 / 25.4  # In a millimetre
TRACKS = [{"track": f"Song {i}", "artist": f"Band {i}", "album": "X", "path": f"C/{i}.mp3"}
          for i in range(1, 7)]  # fmt: skip


@pytest.fixture
def make(app, owner):
    """Makes the card of a mixtape with these fields; returns the response."""
    path = Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json"

    def _make(asked=None, **fields):
        path.write_text(json.dumps({"title": "Late Night Drive", "tracks": TRACKS, **fields}))
        return owner.post(f"/j-card/{SLUG}", json=asked or {})

    yield _make
    path.unlink(missing_ok=True)


def _page(response):
    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    document = pypdfium2.PdfDocument(response.data)
    assert len(document) == 1
    return document[0]


def _text(response) -> str:
    # A name that runs over two lines counts as one text
    return " ".join(_page(response).get_textpage().get_text_range().split())


def _notices(response) -> list[str]:
    return response.headers["X-J-Card-Notices"].split()


def test_the_card_has_the_title_and_the_tracks(make):
    response = make()

    text = _text(response)
    assert text.count("Late Night Drive") == 2  # On the front and the spine
    assert "1. Song 1 – Band 1" in text and "6. Song 6 – Band 6" in text
    assert "Side A" not in text and "From" not in text and "To " not in text
    assert _notices(response) == []


def test_the_sides_are_on_the_card(make):
    text = _text(make(side_b=4))

    assert text.index("Side A") < text.index("4. Song 4") < text.index("Side B") < text.index("5. Song 5")


def test_the_names_are_on_the_card_and_not_in_the_mixtape(app, make):
    text = _text(make({"to": "Sam & Kim", "from": "Alex"}))

    assert "Sam & Kim" in text and "Alex" in text
    assert "Alex" not in (Path(app.config["MIXTAPE_DIR"]) / f"{SLUG}.json").read_text()


def test_the_liner_notes_are_only_there_when_asked_for(make):
    notes = "Begins with **#1**, see [this](https://example.com)"

    assert "Begins" not in _text(make(liner_notes=notes))
    assert "Begins with 1. Song 1 — Band 1, see this" in _text(make({"notes": True}, liner_notes=notes))


@pytest.mark.parametrize(("paper", "size"), [("a4", (297, 210)), ("letter", (279.4, 215.9)), (["a4"], (297, 210))])
def test_the_page_has_the_size_of_the_paper(make, paper, size):
    assert _page(make({"paper": paper})).get_size() == pytest.approx([mm * POINTS for mm in size], abs=0.1)


@pytest.mark.parametrize("paper", ["a4", "letter"])
def test_the_qr_code_scans_and_opens_the_share_link(make, paper):
    page = _page(make({"paper": paper, "notes": True}, liner_notes="Notes"))

    scale = 200 / 72  # 200 dots an inch, less than a printer has
    codes = zxingcpp.read_barcodes(page.render(scale=scale).to_pil())

    assert [code.text for code in codes] == [f"http://localhost/play/share/{SLUG}"]
    corners = codes[0].position
    width = (corners.top_right.x - corners.top_left.x) / scale / POINTS
    assert width == pytest.approx(QR_SIZE, abs=0.5) and width >= 25


LONG = "An endless name that never stops " * 12


@pytest.mark.parametrize("side_b", [None, 40])
def test_everything_stays_inside_the_card(make, side_b):
    tracks = [{"track": f"{i} {LONG}", "artist": LONG, "path": f"C/{i}.mp3"} for i in range(80)]
    response = make(
        {"to": LONG, "from": "W" * 300, "notes": True, "paper": "letter"},
        title="W" * 200, tracks=tracks, side_b=side_b, liner_notes=f"{LONG}\n\n" * 40,
    )  # fmt: skip

    assert _notices(response) == ["tracks", "notes"]
    page = _page(response)
    text = page.get_textpage()
    left = (279.4 - (27 + 12.7 + 65 + 63.5 + 62.5)) / 2
    for i in range(text.count_chars()):
        x1, y1, x2, y2 = (at / POINTS for at in text.get_charbox(i))
        top, bottom = 215.9 - y2, 215.9 - y1
        if top > TOP + HEIGHT + 10:
            continue  # The instructions below the card
        assert left < x1 and x2 < 279.4 - left and TOP < top and bottom < TOP + HEIGHT, text.get_text_range(i, 1)


def test_other_scripts_are_printed_and_what_cannot_be_is_reported(make):
    response = make(title="Привет 夜 한국 🎧 שלום")

    text = _text(response)
    assert "Привет 夜 한국" in text and "🎧" not in text
    assert _notices(response) == ["characters"]


def test_a_joined_accent_is_no_missing_character():
    lettering = Lettering()

    assert lettering.clean("Beyonce\u0301 \u2764\ufe0f") == "Beyoncé ❤"
    assert not lettering.missing


def test_a_text_without_spaces_is_broken_over_lines():
    lettering = Lettering()

    lines = lettering.wrap("夜のドライブに合う曲を集めました", 10, 60)

    assert len(lines) > 1 and all(lettering.width(line, 10) <= 60 for line in lines)
    assert "".join(lines) == "夜のドライブに合う曲を集めました"


@pytest.mark.parametrize(
    ("notes", "text"),
    [
        ("# Title\n\nSome *slanted* and __bold__ `code`", "Title\n\nSome slanted and bold code"),
        ("![pic](a.png)Seen [here](https://x.y/#1)", "Seen here"),
        ("> Quoted\n> — [Wikipedia](https://x.y)", "Quoted\n— Wikipedia"),
        ("- one\n* two\n\n---\n\nend", "• one\n• two\n\nend"),
        ("#1-2 and \\#1, not #9", "1. Song 1 — Band 1 → 2. Song 2 — Band 2 and #1, not #9"),
        ("snake_case_name, 2 * 3 * 4, \\*starred\\*", "snake_case_name, 2 * 3 * 4, *starred*"),
        ("<b>bold</b> 1 < 2", "bold 1 < 2"),
    ],
)
def test_liner_notes_become_plain_text(notes, text):
    assert plain_notes(notes, TRACKS) == text


def test_the_card_is_for_the_owner_of_an_existing_mixtape(make, app, owner):
    make()
    listener = app.test_client()

    assert listener.post(f"/j-card/{SLUG}", json={}).mimetype != "application/pdf"
    assert "j-card" not in listener.get(f"/play/share/{SLUG}").get_data(as_text=True)
    assert owner.post("/j-card/no-such-mixtape", json={}).status_code == 404


@pytest.mark.parametrize("asked", [[], "x", {"to": 5, "from": None, "notes": "yes", "paper": "a0"}])
def test_an_odd_request_gives_a_plain_card(make, asked):
    assert "Late Night Drive" in _text(make(asked))
