"""The editor's search: it finds words by how they start, and tells, under an artist or album,
how many of its albums and tracks match too."""

import os
import subprocess
from pathlib import Path

import pytest

from musiclib._extractor import CollectionExtractor
from musiclib.ui import MusicCollectionUI


def _song(path: Path, title: str, artist: str, album: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-metadata", f"title={title}", "-metadata", f"artist={artist}", "-metadata", f"album={album}",
         "-y", str(path)],
        check=True,
    )  # fmt: skip


@pytest.fixture(scope="module")
def collection(tmp_path_factory):
    root = tmp_path_factory.mktemp("search")
    music, db = root / "music", root / "collection.db"
    _song(music / "Love" / "Forever" / "01.mp3", "Love Me", "Love", "Forever")
    _song(music / "Love" / "Forever" / "02.mp3", "Lovely Day", "Love", "Forever")
    _song(music / "Love" / "Forever" / "03.mp3", "Other", "Love", "Forever")
    _song(music / "Love" / "Forever" / "04.mp3", "Glove Box", "Love", "Forever")
    _song(music / "Band" / "Love Songs" / "01.mp3", "Love Again", "Band", "Love Songs")
    _song(music / "Band" / "Love Songs" / "02.mp3", "Nothing", "Band", "Love Songs")
    _song(music / "Band" / "Love Songs" / "03.mp3", "Gloves Off", "Band", "Love Songs")
    _song(music / "Tester" / "Browser Album" / "01.mp3", "Second", "Tester", "Browser Album")
    _song(music / "Tester" / "Other Album" / "01.mp3", "Seven", "Tester", "Other Album")
    _song(music / "Beyonce" / "Dangerously" / "01.mp3", "Déjà Vu", "Beyoncé", "Dangerously")
    _song(music / "Tags" / "Html" / "01.mp3", "<b>Bold</b> & <img src=x>", "Tags & Co", "Html")
    extractor = CollectionExtractor(music, db)
    extractor.rebuild()
    extractor.stop()

    collection = MusicCollectionUI(music_root=music, db_path=db)
    yield collection
    collection.close()


def _result(results: list[dict], kind: str, key: str, name: str) -> dict:
    return next(r for r in results if r["type"] == kind and r[key] == name)


def _found(results: list[dict]) -> set[tuple[str, str]]:
    return {(r["type"], r["tracks"][0]["track"] if r["type"] == "track" else r["raw_album"]) for r in results if r["type"] != "artist"}


def test_a_search_finds_a_word_by_how_it_starts(collection):
    # "se" starts Second and Seven; inside "Browser" it is no match, so the album doesn't
    # show up in place of its track
    assert _found(collection.search_highlighting("se")) == {("track", "Second"), ("track", "Seven")}


def test_letters_inside_a_word_find_nothing(collection):
    assert collection.search_highlighting("ser") == []
    assert collection.search_highlighting("ove") == []


def test_only_the_start_of_a_word_is_marked(collection):
    track = _result(collection.search_highlighting("se"), "track", "raw_album", "Browser Album")

    assert track["highlighted_tracks"][0]["highlighted"] == "<mark>Se</mark>cond"
    assert track["album"] == "Browser Album"


def test_a_search_finds_a_name_without_its_accents(collection):
    # As the search index does: "beyonce" finds Beyoncé, and "séc" finds Second
    artist = _result(collection.search_highlighting("beyonce"), "artist", "raw_artist", "Beyoncé")
    track = _result(collection.search_highlighting("deja"), "track", "raw_artist", "Beyoncé")

    assert artist["artist"] == "<mark>Beyoncé</mark>"
    assert track["highlighted_tracks"][0]["highlighted"] == "<mark>Déjà</mark> Vu"
    assert ("track", "Second") in _found(collection.search_highlighting("séc"))


def test_names_from_the_tags_are_escaped_and_only_the_marks_are_html(collection):
    # The editor puts the names in the page as HTML, and a file's tags can hold anything
    track = _result(collection.search_highlighting("bold"), "track", "raw_album", "Html")

    assert track["highlighted_tracks"][0]["highlighted"] == (
        "&lt;b&gt;<mark>Bold</mark>&lt;/b&gt; &amp; &lt;img src=x&gt;"
    )
    assert track["artist"] == "Tags &amp; Co"
    assert track["raw_artist"] == "Tags & Co"


def test_an_artist_says_how_many_of_its_albums_and_tracks_match(collection):
    # Not Glove Box: "love" is inside a word there
    artist = _result(collection.search_highlighting("love"), "artist", "raw_artist", "Love")

    assert [r["text"] for r in artist["reasons"]] == ["1 matching album", "2 matching tracks"]


def test_an_album_says_how_many_of_its_tracks_match(collection):
    # Not Gloves Off: "love" is inside a word there
    album = _result(collection.search_highlighting("love"), "album", "raw_album", "Love Songs")

    assert [r["text"] for r in album["reasons"]] == ["1 matching track"]


def test_a_result_whose_name_alone_matches_has_no_reasons(collection):
    # The name is marked in the result; saying so again adds nothing
    artist = _result(collection.search_highlighting("band"), "artist", "raw_artist", "Band")

    assert artist["reasons"] == []


def test_a_track_has_no_reasons(collection):
    results = collection.search_highlighting("nothing")

    assert _result(results, "track", "raw_artist", "Band")["reasons"] == []


@pytest.fixture(scope="module")
def crowded(tmp_path_factory):
    """More tracks starting with "se" than one search fetches, with the longest title ranked last."""
    root = tmp_path_factory.mktemp("crowded")
    music, db = root / "music", root / "collection.db"
    for number in range(8):
        _song(music / "Sea" / "Waves" / f"{number:02d}.mp3", f"Sea {number}", "Sea", "Waves")
    _song(music / "Sea" / "Waves" / "99.mp3", "Second Song With A Much Longer Title", "Sea", "Waves")
    extractor = CollectionExtractor(music, db)
    extractor.rebuild()
    extractor.stop()

    collection = MusicCollectionUI(music_root=music, db_path=db)
    yield collection
    collection.close()


def _tracks(results: list[dict]) -> list[str]:
    return [r["tracks"][0]["track"] for r in results if r["type"] == "track"]


def test_typing_on_finds_what_the_whole_word_finds(crowded):
    # Typed in one go, "sec" finds the track; typed on from "se", whose search stopped before
    # that track, it must too
    at_once = _tracks(crowded.search_highlighting("sec", limit=1))
    crowded.search_highlighting("se", limit=1)
    typed_on = _tracks(crowded.search_highlighting("sec", limit=1))

    assert at_once == typed_on == ["Second Song With A Much Longer Title"]


# -- The tracks added most recently, which the editor shows before a search ----------------


@pytest.fixture
def dated(tmp_path):
    """A library whose files have dates: the oldest first in the alphabet, the newest last."""
    music, db = tmp_path / "music", tmp_path / "collection.db"
    for day, name in enumerate(["Oldest", "Middle", "New & <i>shiny</i>"], start=1):
        song = music / "Artist" / "Album" / f"{day}.mp3"
        _song(song, name, "Artist", "Album")
        os.utime(song, (day * 86_400, day * 86_400))
    extractor = CollectionExtractor(music, db)
    extractor.rebuild()
    extractor.stop()
    collection = MusicCollectionUI(music_root=music, db_path=db)
    yield collection
    collection.close()


def test_the_recently_added_tracks_come_newest_first(dated):
    assert [t["track"] for t in dated.recently_added()] == ["New & <i>shiny</i>", "Middle", "Oldest"]
    assert [t["track"] for t in dated.recently_added(limit=1)] == ["New & <i>shiny</i>"]


def test_a_recently_added_track_is_a_track_as_the_search_finds_it(dated):
    recent = next(r for r in dated.recently_added_results() if r["tracks"][0]["track"] == "Middle")
    found = next(r for r in dated.search_highlighting("track:middle") if r["type"] == "track")

    assert recent["tracks"] == found["tracks"]
    assert recent.keys() == found.keys()


def test_names_of_recently_added_tracks_are_escaped(dated):
    marked = dated.recently_added_results(limit=1)[0]["highlighted_tracks"][0]["highlighted"]

    assert marked == "New &amp; &lt;i&gt;shiny&lt;/i&gt;"


def test_the_editor_gets_the_recently_added_tracks(owner, monkeypatch):
    # The library of the shared app is empty
    assert owner.get("/editor/recently_added").get_json() == []

    monkeypatch.setattr(MusicCollectionUI, "recently_added", lambda *a, **k: 1 / 0)
    failed = owner.get("/editor/recently_added")
    assert failed.status_code == 500 and "error" in failed.get_json()


def test_the_recently_added_tracks_are_for_the_owner(client):
    assert client.get("/editor/recently_added").status_code in (302, 401)
