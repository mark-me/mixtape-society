"""Liner notes as plain text, for paper: no Markdown, links or pictures, and #1 as the track."""

import re

# Stands in for a character with a backslash before it, so that it is no longer Markdown
_ESCAPED = 0xE000


def plain_notes(notes: str, tracks: list[dict]) -> str:
    """
    The text of liner notes without their Markdown.

    Args:
        notes: The liner notes as the owner wrote them.
        tracks: The mixtape's tracks, for references such as #1 and #2-4.

    Returns:
        str: The text, with an empty line between paragraphs at most.
    """
    text = notes.replace("\r\n", "\n")
    text = re.sub(r"\\([!-/:-@\[-`{-~])", lambda match: chr(_ESCAPED + ord(match[1])), text)
    text = re.sub(r"<!--.*?-->|</?[a-zA-Z][^>]*>", "", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\](\([^)]*\)|\[[^\]]*\])", "", text)
    text = re.sub(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])", r"\1", text)
    text = re.sub(r"<https?://[^>]*>", "", text)

    lines = []
    for line in text.split("\n"):
        line = re.sub(r"^\s*(>\s?)+", "", line)
        if re.fullmatch(r"\s*([-*_=]\s*){3,}|\s*```.*", line):
            line = ""
        line = re.sub(r"^\s*#{1,6}\s+", "", line)
        line = re.sub(r"^\s*[-*+]\s+", "• ", line)
        lines.append(line.strip())
    text = "\n".join(lines)

    text = re.sub(r"(\*\*\*|\*\*|\*|~~|`+)(?=\S)(.+?)(?<=\S)\1", r"\2", text)
    text = re.sub(r"(?<!\w)(___|__|_)(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", text)

    text = _with_track_names(text, tracks)
    text = re.sub(r"[\ue021-\ue07e]", lambda match: chr(ord(match[0]) - _ESCAPED), text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _with_track_names(text: str, tracks: list[dict]) -> str:
    """Fills in track references, as common/linerNotes.js does for the player."""

    def name(number: int) -> str:
        track = tracks[number - 1]
        return f"{number}. {track.get('track', '')} — {track.get('artist', '')}"

    def fill_in(match: re.Match) -> str:
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= len(tracks):
            return match[0]
        return " → ".join(name(number) for number in range(first, last + 1))

    return re.sub(r"#(\d+)(?:-(\d+))?", fill_in, text)
