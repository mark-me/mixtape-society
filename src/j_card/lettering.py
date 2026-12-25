"""Measures and draws text with Cairo, with a second font for what the first one lacks."""

import re
import unicodedata

import cairocffi as cairo

# In order of preference; a font that isn't installed is passed over. The image has the first
# two (docker/Dockerfile): DejaVu for Latin, Greek and Cyrillic, WenQuanYi for Chinese, Japanese
# and Korean. Noto is what a desktop often has for those.
FONTS = ("DejaVu Sans", "WenQuanYi Micro Hei", "Noto Sans CJK JP")

# A line may end after each of these, as they are written without spaces
_NO_SPACES = r"[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]"


class Lettering:
    """
    One weight of the card's lettering.

    A character that none of the fonts has is left out and kept in ``missing``, rather than
    printed as an empty box. So are Hebrew and Arabic: Cairo alone would print them backwards.
    """

    def __init__(self, bold: bool = False):
        weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
        self._faces = [cairo.ToyFontFace(name, weight=weight) for name in FONTS]
        options = cairo.FontOptions(
            hint_style=cairo.HINT_STYLE_NONE, hint_metrics=cairo.HINT_METRICS_OFF
        )
        # Measured large, and scaled down: the widths are then the same at every size
        self._scaled = [
            cairo.ScaledFont(face, cairo.Matrix(100, 0, 0, 100), cairo.Matrix(), options)
            for face in self._faces
        ]
        self._known: dict[str, tuple[int, float] | None] = {}
        self.missing: set[str] = set()

    def _look_up(self, char: str) -> tuple[int, float] | None:
        """The font that has a character, and its width there at size 1."""
        if char not in self._known:
            self._known[char] = None
            if unicodedata.bidirectional(char) not in ("R", "AL"):
                for index, font in enumerate(self._scaled):
                    if font.text_to_glyphs(0, 0, char, with_clusters=False)[0][0]:
                        self._known[char] = index, font.text_extents(char)[4] / 100
                        break
        return self._known[char]

    def clean(self, text: str) -> str:
        """The text with only what can be printed, on one line."""
        kept = []
        for char in " ".join(unicodedata.normalize("NFC", text).split()):
            # Joiners and such, which have no shape of their own; some fonts have them even so
            if unicodedata.category(char) in ("Cc", "Cf") or "\ufe00" <= char <= "\ufe0f":
                continue
            if self._look_up(char):
                kept.append(char)
            else:
                self.missing.add(char)
        return " ".join("".join(kept).split())

    def width(self, text: str, size: float) -> float:
        """The width of cleaned text."""
        return sum(self._look_up(char)[1] for char in text) * size

    def cut(self, text: str, size: float, width: float) -> str:
        """The text, or as much of it as fits with "…" at the end."""
        if self.width(text, size) <= width:
            return text
        while text and self.width(f"{text}…", size) > width:
            text = text[:-1]
        return f"{text.rstrip()}…"

    def wrap(self, text: str, size: float, width: float) -> list[str]:
        """The text over lines of at most this width; a word longer than a line is broken."""
        lines, line = [], ""
        for part in re.findall(rf"{_NO_SPACES}|\s+|(?:(?!{_NO_SPACES})\S)+", text):
            if self.width((line + part).rstrip(), size) <= width:
                line += part
                continue
            if line.strip():
                lines.append(line.strip())
            line = part.lstrip()
            while self.width(line, size) > width and len(line) > 1:
                end = 1
                while self.width(line[: end + 1], size) <= width:
                    end += 1
                lines.append(line[:end])
                line = line[end:]
        if line.strip():
            lines.append(line.strip())
        return lines

    def draw(self, context: cairo.Context, text: str, x: float, y: float, size: float) -> None:
        """Draws cleaned text, with its baseline at y."""
        context.set_font_size(size)
        while text:
            index = self._look_up(text[0])[0]
            end = next(
                (i for i, char in enumerate(text) if self._look_up(char)[0] != index), len(text)
            )
            context.set_font_face(self._faces[index])
            context.move_to(x, y)
            context.show_text(text[:end])
            x += self.width(text[:end], size)
            text = text[end:]
