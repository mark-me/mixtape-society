"""Smaller versions of the mixtapes' own covers, for the tiles on My Mixtapes.

A cover can be 1200 pixels wide, a tile is 120. A smaller cover is made from the cover the first
time it is asked for, and kept as <cover's name>_<size>.jpg. It gets the cover's time of change,
so when the owner gives the mixtape another cover the times differ, and it is made again.
"""

import os
import threading
from pathlib import Path

from PIL import Image

from common.logging import Logger, NullLogger

# Pixels on the shortest side: the tile, the tile on a sharp screen, and the tile on a phone,
# where it is as wide as the screen (css/browse_mixtapes.css)
SIZES = (120, 240, 600)


class SmallCovers:
    """Makes, keeps and removes the smaller versions of covers."""

    def __init__(self, directory: Path, max_pixels: int, logger: Logger | None = None) -> None:
        """
        Args:
            directory: Where the smaller covers are kept; made when the first one is.
            max_pixels: A cover with more pixels than this is not decoded.
            logger: Optional logger; a NullLogger if not given.
        """
        self.directory = directory
        self._max_pixels = max_pixels
        self._logger = logger or NullLogger()

    def get(self, cover: Path, size: int) -> Path | None:
        """A smaller version of a cover, made from it if there is none or the cover changed.

        It keeps the cover's shape, with its shortest side at the size, so it fills a tile that
        crops it. A cover smaller than that is never scaled up.

        Args:
            cover: The cover, in the covers folder.
            size: One of SIZES.

        Returns:
            Path | None: The file, or None if it can't be made.
        """
        if size not in SIZES:
            return None
        small = self._file(cover.stem, size)
        try:
            # Read before the cover is: one that changes meanwhile has another time afterwards
            changed = cover.stat().st_mtime_ns
            if small.is_file() and small.stat().st_mtime_ns == changed:
                return small
            self._make(cover, small, size, changed)
        except Exception as e:  # Pillow raises many kinds, for images it cannot read
            self._logger.warning(f"Could not make the small cover {small.name}: {e}")
            return None
        return small

    def remove(self, name: str) -> None:
        """Removes the smaller versions of a cover.

        Args:
            name: The cover's file name without its extension.
        """
        for size in SIZES:
            self._file(name, size).unlink(missing_ok=True)

    def _file(self, name: str, size: int) -> Path:
        return self.directory / f"{Path(name).name}_{size}.jpg"

    def _make(self, cover: Path, small: Path, size: int, changed: int) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        # Moved into place once written in full, so a request at the same time never reads half
        partial = small.with_name(f".{os.getpid()}.{threading.get_ident()}.partial")
        try:
            with Image.open(cover) as image:
                width, height = image.size
                if width * height > self._max_pixels:
                    raise ValueError(f"{width}x{height} pixels is too large")
                scale = min(1, size / min(width, height))
                box = (max(1, round(width * scale)), max(1, round(height * scale)))
                image.convert("RGB").resize(box, Image.Resampling.LANCZOS).save(
                    partial, "JPEG", quality=85, optimize=True
                )
            os.utime(partial, ns=(changed, changed))
            os.replace(partial, small)
        finally:
            partial.unlink(missing_ok=True)
