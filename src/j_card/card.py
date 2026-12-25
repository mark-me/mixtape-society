"""Draws a J-card, the paper inlay of a cassette case, as a PDF of one page to print and fold."""

import io
import math
from dataclasses import dataclass, field
from pathlib import Path

import cairocffi as cairo
import qrcode
from PIL import Image, ImageOps

from .lettering import Lettering
from .plain_notes import plain_notes

# Everything is in millimetres; a sheet lies on its side
PAPERS = {"a4": (297.0, 210.0), "letter": (279.4, 215.9)}
MM = 72 / 25.4  # Points in a millimetre
PT = 25.4 / 72  # Millimetres in a point

# The panels from left to right, as they lie before folding. Each panel that folds behind the
# front is a little narrower than the one before it.
HEIGHT = 101.6
FLAP = 27.0
SPINE = 12.7
FRONT = 65.0
INSIDE = 63.5
NOTES = 62.5
TOP = 20.0
MARGIN = 4.0

QR_SIZE = 27.0
SMALLEST = 5.5 * PT  # Smaller print can't be read
LINE = 1.3  # The height of a line, in sizes

BLACK = (0, 0, 0)
GREY = (0.45, 0.45, 0.45)


@dataclass
class Card:
    """What goes on a J-card."""

    title: str
    tracks: list[dict]
    url: str
    cover: Path
    side_b: int | None = None
    notes: str = ""
    to: str = ""
    sender: str = ""
    paper: str = "a4"
    # What the owner should know before printing: "tracks" or "notes" when those are cut off,
    # "characters" when some can't be printed. Filled in by draw_j_card().
    notices: list[str] = field(default_factory=list)


def draw_j_card(card: Card) -> bytes:
    """
    Draws the card on a sheet of paper.

    Args:
        card: What goes on it; its ``notices`` are filled in.

    Returns:
        bytes: The PDF.
    """
    return _Sheet(card).pdf()


class _Sheet:
    def __init__(self, card: Card):
        self.card = card
        self.plain = Lettering()
        self.bold = Lettering(bold=True)
        self.title = self.bold.clean(card.title)
        self.notes = [
            self.plain.clean(line) for line in plain_notes(card.notes, card.tracks).split("\n")
        ]

        self.paper = PAPERS[card.paper]
        panels = [FLAP, SPINE, FRONT, INSIDE] + ([NOTES] if any(self.notes) else [])
        self.left = (self.paper[0] - sum(panels)) / 2
        # Where each panel starts, and where the last one ends
        self.edges = [self.left + sum(panels[:i]) for i in range(len(panels) + 1)]

        self.buffer = io.BytesIO()
        self.surface = cairo.PDFSurface(self.buffer, self.paper[0] * MM, self.paper[1] * MM)
        self.context = cairo.Context(self.surface)
        self.context.scale(MM, MM)

    def pdf(self) -> bytes:
        flap, spine, front, inside = self.edges[:4]
        self._draw_front(front)
        self._draw_spine(front)
        self._draw_flap(spine)
        self._draw_inside(inside)
        if any(self.notes):
            self._draw_notes(self.edges[4])
        self._draw_guides()

        if self.plain.missing or self.bold.missing:
            self.card.notices.append("characters")
        self.surface.finish()
        return self.buffer.getvalue()

    # -- The panels --------------------------------------------------------------------------

    def _draw_front(self, x: float) -> None:
        """The cover, with the title below it."""
        self._draw_cover(x, TOP, FRONT)

        width, height = FRONT - 2 * MARGIN, HEIGHT - FRONT - 2 * MARGIN
        size = 18 * PT
        while (
            len(lines := self.bold.wrap(self.title, size, width)) * size * LINE > height
            and size > 9 * PT
        ):
            size -= 0.5 * PT
        lines = self._first_lines(self.bold, lines, int(height / (size * LINE)), size, width)[0]
        y = TOP + FRONT + (HEIGHT - FRONT - len(lines) * size * LINE) / 2
        for line in lines:
            centered = x + (FRONT - self.bold.width(line, size)) / 2
            self._write(self.bold, line, centered, y, size)
            y += size * LINE

    def _draw_spine(self, right: float) -> None:
        """The title, to be read with the front of the case up."""
        with self._turned(right):
            self._write_one_line(self.bold, self.title, SPINE / 2, 13 * PT)

    def _draw_flap(self, right: float) -> None:
        names = [("To", self.card.to), ("From", self.card.sender)]
        names = [(label, self.plain.clean(name)) for label, name in names]
        names = [(label, name) for label, name in names if name]
        with self._turned(right):
            for i, (label, name) in enumerate(names):
                middle = FLAP * (i + 0.5) / len(names)
                self._write(self.plain, label, MARGIN, middle - 4 * PT * LINE, 8 * PT, GREY)
                self._write_one_line(self.plain, name, middle, 14 * PT, MARGIN + 14)

    def _draw_inside(self, x: float) -> None:
        """The tracks, with the QR code below them."""
        code_y = TOP + HEIGHT - MARGIN - QR_SIZE
        self._draw_qr(x + INSIDE - MARGIN - QR_SIZE, code_y)
        width = INSIDE - 3 * MARGIN - QR_SIZE
        y = code_y + QR_SIZE - 2 * 8 * PT * LINE
        for line in self.plain.wrap("Scan to play this mixtape", 8 * PT, width):
            self._write(self.plain, line, x + MARGIN, y, 8 * PT, GREY)
            y += 8 * PT * LINE

        height = code_y - TOP - 2 * MARGIN
        self._draw_tracks(x + MARGIN, TOP + MARGIN, INSIDE - 2 * MARGIN, height)

    def _draw_tracks(self, x: float, y: float, width: float, height: float) -> None:
        lines = [
            (self.plain, f"{number}. {self.plain.clean(track.get('track') or '')}"
                         f" – {self.plain.clean(track.get('artist') or '')}")
            for number, track in enumerate(self.card.tracks, start=1)
        ]  # fmt: skip
        side_b = self.card.side_b
        if side_b:
            sides = [
                [(self.bold, "Side A"), *lines[:side_b]],
                [(self.bold, "Side B"), *lines[side_b:]],
            ]
            column = [*sides[0], (self.plain, ""), *sides[1]]
        else:
            half = math.ceil(len(lines) / 2)
            sides = [lines[:half], lines[half:]]
            column = lines

        columns = [column]
        if len(column) * SMALLEST * LINE > height:
            columns = sides
            width = (width - MARGIN / 2) / 2

        # As large as the longest column allows. A long name makes it smaller too, down to 7
        # points, or the smallest in two columns; after that the name is cut off
        smallest = 7 * PT if len(columns) == 1 else SMALLEST
        size = min(9 * PT, height / LINE / max(map(len, columns)))
        while size > smallest and any(
            font.width(text, size) > width for part in columns for font, text in part
        ):
            size -= 0.25 * PT
        size = max(size, SMALLEST)

        room = int(height / (size * LINE) + 0.001)
        for part in columns:
            if len(part) > room:
                left_out = len(part) - room + 1
                part = [*part[: room - 1], (self.plain, f"… and {left_out} more")]
                self._notice("tracks")
            for i, (font, text) in enumerate(part):
                self._write(font, font.cut(text, size, width), x, y + i * size * LINE, size)
            x += width + MARGIN / 2

    def _draw_notes(self, x: float) -> None:
        width, height = NOTES - 2 * MARGIN, HEIGHT - 2 * MARGIN
        size = 9 * PT
        while True:
            lines = [
                line for text in self.notes for line in self.plain.wrap(text, size, width) or [""]
            ]
            if len(lines) * size * LINE <= height or size <= SMALLEST:
                break
            size = max(size - 0.25 * PT, SMALLEST)
        room = int(height / (size * LINE) + 0.001)
        lines, cut_off = self._first_lines(self.plain, lines, room, size, width)
        if cut_off:
            self._notice("notes")
        for i, line in enumerate(lines):
            self._write(self.plain, line, x + MARGIN, TOP + MARGIN + i * size * LINE, size)

    def _draw_guides(self) -> None:
        """Where to cut and fold, and a line to check the size with."""
        context = self.context
        context.set_line_width(0.2)
        context.set_source_rgb(*GREY)
        context.rectangle(self.left, TOP, self.edges[-1] - self.left, HEIGHT)
        context.stroke()
        # The folds stick out, so they still show where the cover is dark
        context.set_dash([1.5, 1.5])
        for x in self.edges[1:-1]:
            context.move_to(x, TOP - 6)
            context.line_to(x, TOP + HEIGHT + 6)
        context.stroke()
        context.set_dash([])

        y = TOP + HEIGHT + 18
        context.move_to(self.left, y - 1.5)
        context.line_to(self.left, y + 1.5)
        context.move_to(self.left, y)
        context.line_to(self.left + 50, y)
        context.move_to(self.left + 50, y - 1.5)
        context.line_to(self.left + 50, y + 1.5)
        context.stroke()
        for i, line in enumerate(
            (
                "This line is 5 cm long when the page is printed at 100%. The card then fits a cassette case.",
                "Cut along the solid line. Fold along the dashed lines, each time away from the print.",
            )
        ):
            self._write(self.plain, line, self.left, y + 4 + i * 5, 9 * PT, GREY)

    # -- Drawing -----------------------------------------------------------------------------

    def _notice(self, notice: str) -> None:
        if notice not in self.card.notices:
            self.card.notices.append(notice)

    def _turned(self, right: float) -> cairo.Context:
        """A panel turned a quarter: x then runs down it, and y from its right edge to the left."""
        context = self.context

        class Turned:
            def __enter__(self):
                context.save()
                context.translate(right, TOP)
                context.rotate(math.pi / 2)

            def __exit__(self, *_):
                context.restore()

        return Turned()

    def _write(
        self, font: Lettering, text: str, x: float, top: float, size: float, color=BLACK
    ) -> None:
        """Writes a line of text whose height starts at top."""
        self.context.set_source_rgb(*color)
        font.draw(self.context, text, x, top + size, size)

    def _write_one_line(
        self, font: Lettering, text: str, middle: float, size: float, x: float = MARGIN
    ) -> None:
        """Writes text along a turned panel: smaller when it is long, then cut off."""
        width = HEIGHT - x - MARGIN
        while font.width(text, size) > width and size > 7 * PT:
            size -= 0.5 * PT
        self._write(font, font.cut(text, size, width), x, middle - size * LINE / 2, size)

    @staticmethod
    def _first_lines(
        font: Lettering, lines: list[str], room: int, size: float, width: float
    ) -> tuple[list[str], bool]:
        """The lines there is room for, with "…" when that isn't all, and whether it isn't."""
        if len(lines) <= room:
            return lines, False
        last = lines[room - 1]
        while last and font.width(f"{last}…", size) > width:
            last = last[:-1]
        return [*lines[: room - 1], f"{last.rstrip()}…"], True

    def _draw_cover(self, x: float, y: float, size: float) -> None:
        pixels = 768  # 300 dots an inch
        with Image.open(self.card.cover) as image:
            image = ImageOps.fit(image.convert("RGB"), (pixels, pixels))
        jpeg = io.BytesIO()
        image.save(jpeg, "JPEG", quality=90)
        surface = cairo.ImageSurface(
            cairo.FORMAT_RGB24, pixels, pixels, bytearray(image.tobytes("raw", "BGRX"))
        )
        # The PDF then holds the JPEG, which is far smaller than the pixels
        surface.set_mime_data("image/jpeg", jpeg.getvalue())
        context = self.context
        context.save()
        context.translate(x, y)
        context.scale(size / pixels, size / pixels)
        context.set_source_surface(surface)
        context.paint()
        context.restore()

    def _draw_qr(self, x: float, y: float) -> None:
        """The code in black and without a logo: at this size, every bit helps a phone."""
        code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
        code.add_data(self.card.url)
        code.make(fit=True)
        matrix = code.get_matrix()
        module = QR_SIZE / len(matrix)
        self.context.set_source_rgb(*BLACK)
        for row, cells in enumerate(matrix):
            for column, dark in enumerate(cells):
                if dark:
                    self.context.rectangle(x + column * module, y + row * module, module, module)
        # In one go: apart, a viewer shows thin white lines between the squares
        self.context.fill()
