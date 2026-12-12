"""The cache of album covers: found in the music folder, optimised, and kept in sizes for the player.

A cover is kept as <slug>.jpg, where the slug is made from the album's folder. The player also
asks for square sizes of it, as <slug>_512x512.jpg and so on, for the lock screen and car
systems; those are made from the cached cover when first asked for.
"""

import hashlib
import io
import os
import re
import shutil
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from PIL import Image
from tinytag import TinyTag

from common.logging import Logger, NullLogger

from ._extractor import CollectionExtractor

# The square sizes the player asks for (static/js/player/playerUtils.js)
SIZES = (96, 128, 192, 256, 384, 512)
VALID_SIZES = tuple(f"{side}x{side}" for side in SIZES)

FALLBACK = "_fallback.jpg"
_FALLBACK_SOURCE = Path(__file__).parent.parent / "static" / "images" / "default_cover.jpg"

# Image files in an album's folder that hold its cover, in order of preference
_COVER_NAMES = ("cover.jpg", "folder.jpg", "album.jpg", "front.jpg", "cover.png", "folder.png")

# A cached cover: at most this many pixels a side, and this many bytes
_MAX_SIDE = 800
_QUALITY = 85
_MAX_BYTES = 500 * 1024

_VARIANT = re.compile(r"^(?P<slug>.+)_(?P<size>(?P<side>\d+)x(?P=side))\.jpg$")


class CoverCache:
    """Finds, optimises and keeps the covers of the albums in a music folder."""

    def __init__(self, music_root: Path, directory: Path, logger: Logger | None = None) -> None:
        """
        Args:
            music_root: The music folder the albums are in.
            directory: Where the covers are kept.
            logger: Optional logger; a NullLogger if not given.
        """
        self.music_root = Path(music_root)
        self.directory = Path(directory)
        self._logger = logger or NullLogger()
        self.directory.mkdir(parents=True, exist_ok=True)
        self._set_up_fallback()

    # ---- What the app asks for ----------------------------------------------------------

    def get_cover(self, release_dir: str) -> str:
        """The cover of an album, as "covers/<name>", made from its folder if not cached yet.

        Args:
            release_dir: The album's folder, relative to the music folder.

        Returns:
            str: The cover's path under covers/, or the fallback cover's if the album has none.
        """
        if not release_dir or self._album_folder(release_dir) is None:
            return f"covers/{FALLBACK}"
        slug = self.slug(release_dir)
        if self._cover(slug).exists() or self._extract(release_dir, self._cover(slug)):
            return f"covers/{slug}.jpg"
        return f"covers/{FALLBACK}"

    def get_cover_sizes(self, release_dir: str) -> dict[str, str]:
        """Each size of an album's cover, as "covers/<name>", made if not cached yet.

        Args:
            release_dir: The album's folder, relative to the music folder.

        Returns:
            dict[str, str]: Size ("96x96") to path under covers/: the size, or the cover itself if
            that size could not be made, or the fallback cover if the album has none.
        """
        cover = self.get_cover(release_dir)
        if cover == f"covers/{FALLBACK}":
            return dict.fromkeys(VALID_SIZES, cover)
        slug = self.slug(release_dir)
        return {
            size: f"covers/{variant.name}" if (variant := self._variant(slug, size)) else cover
            for size in VALID_SIZES
        }

    def get_or_create_cover(self, release_dir: str, size: str | None = None) -> Path | None:
        """The file of an album's cover, or of one of its sizes, made if not cached yet.

        Args:
            release_dir: The album's folder, relative to the music folder.
            size: One of VALID_SIZES, or None for the cover itself.

        Returns:
            Path | None: The file in the cache, or None for no album.
        """
        if not release_dir or self._album_folder(release_dir) is None:
            return None
        relative = self.get_cover(release_dir) if size is None else self.get_cover_sizes(release_dir).get(size)
        return self.directory / Path(relative).name if relative else None

    def find(self, filename: str) -> Path | None:
        """A file in the cache by its name, as the player asks for it.

        A size of a cached cover that is not there yet (<slug>_512x512.jpg) is made from it.

        Args:
            filename: The file's name, from the request.

        Returns:
            Path | None: The file, or None if it is not there and cannot be made, or the name
            would lead out of the cache.
        """
        path = self._inside(filename)
        if path is None:
            return None
        if path.is_file():
            return path
        match = _VARIANT.match(filename)
        if match and match["size"] in VALID_SIZES:
            return self._variant(match["slug"], match["size"])
        return None

    def slug(self, release_dir: str) -> str:
        """The name an album's cover is kept under, made from its folder.

        Args:
            release_dir: The album's folder, relative to the music folder.

        Returns:
            str: Letters, digits, "-", "_" and spaces; long names end in a hash, so they stay unique.
        """
        clean = (
            "".join(c if c.isalnum() or c in "-_ /" else "_" for c in release_dir)
            .strip("/")
            .replace("/", "_")
        )
        if len(clean) > 200:
            clean = f"{clean[:100]}_{hashlib.md5(release_dir.encode()).hexdigest()[:8]}"
        return clean

    # ---- Files in the cache -------------------------------------------------------------

    def _cover(self, slug: str) -> Path:
        return self.directory / f"{slug}.jpg"

    def _inside(self, name: str) -> Path | None:
        """The path of a file name in the cache, or None if it would lead out of it."""
        root = os.path.realpath(self.directory)
        path = os.path.realpath(os.path.join(root, name))
        return Path(path) if path.startswith(root + os.sep) else None

    def _variant(self, slug: str, size: str) -> Path | None:
        """A size of a cached cover, made from it if it is not there yet.

        Returns:
            Path | None: The file, or None if the cover is not cached or the size cannot be made.
        """
        variant = self._inside(f"{slug}_{size}.jpg")
        cover = self._inside(f"{slug}.jpg")
        if variant is None or cover is None:
            return None
        if variant.is_file():
            return variant
        if not cover.is_file():
            return None

        side = int(size.split("x")[0])
        try:
            with Image.open(cover) as image:
                image.thumbnail((side, side), Image.Resampling.LANCZOS)
                with _written_in_place(variant) as partial:
                    image.convert("RGB").save(partial, "JPEG", quality=85 if side >= 256 else 80, optimize=True)
        except OSError as e:
            self._logger.warning(f"Could not make the {size} size of {cover.name}: {e}")
            return None
        self._logger.debug(f"Made the {size} size of {cover.name}")
        return variant

    def _set_up_fallback(self) -> None:
        """Puts the app's default cover in the cache, for albums without one."""
        fallback = self.directory / FALLBACK
        if fallback.exists():
            return
        try:
            shutil.copy2(_FALLBACK_SOURCE, fallback)
        except OSError as e:
            self._logger.warning(f"Could not copy the fallback cover from {_FALLBACK_SOURCE}: {e}")

    # ---- Covers from the music folder ---------------------------------------------------

    def _album_folder(self, release_dir: str) -> Path | None:
        """The path of an album's folder, or None if it would lead out of the music folder.

        Tracks right in the music folder have "./" as their folder, so the music folder itself counts.
        """
        root = os.path.realpath(self.music_root)
        path = os.path.realpath(os.path.join(root, release_dir))
        return Path(path) if path == root or path.startswith(root + os.sep) else None

    def _extract(self, release_dir: str, target: Path) -> bool:
        """Finds an album's cover, in an image file in its folder or else in one of its tracks.

        Returns:
            bool: True if a cover was found and kept as target.
        """
        folder = self._album_folder(release_dir)
        if folder is None or not folder.is_dir():
            self._logger.warning(f"Release directory not found in the music folder: {release_dir}")
            return False

        for name in _COVER_NAMES:
            image_file = folder / name
            if image_file.exists() and self._keep(image_file, target):
                self._logger.debug(f"Processed cover from {image_file} for {release_dir}")
                return True

        for track in folder.iterdir():
            if track.suffix.lower() not in CollectionExtractor.SUPPORTED_EXTS:
                continue
            try:
                embedded = TinyTag.get(str(track), image=True).images.any
                image_data = embedded.data if embedded else None
            except Exception as e:  # TinyTag raises many kinds, for files it cannot read
                self._logger.warning(f"Failed to extract from {track}: {e}")
                continue
            if image_data and self._keep(io.BytesIO(image_data), target):
                self._logger.debug(f"Extracted and processed embedded cover from {track} for {release_dir}")
                return True

        self._logger.info(f"No cover found for {release_dir}")
        return False

    def _keep(self, source: Path | io.BytesIO, target: Path) -> bool:
        """Keeps an image as a cover: in RGB, at most _MAX_SIDE a side, and at most _MAX_BYTES.

        Returns:
            bool: True if it was kept, False if it could not be read or written.
        """
        try:
            with Image.open(source) as opened:
                image = _rgb(opened)
                if max(image.size) > _MAX_SIDE:
                    image.thumbnail((_MAX_SIDE, _MAX_SIDE), Image.Resampling.LANCZOS)
                with _written_in_place(target) as partial:
                    quality = _QUALITY
                    image.save(partial, "JPEG", quality=quality, optimize=True)
                    while partial.stat().st_size > _MAX_BYTES and quality > 50:
                        quality -= 10
                        image.save(partial, "JPEG", quality=quality, optimize=True)
        except Exception as e:  # Pillow raises many kinds, for images it cannot read
            self._logger.error(f"Failed to process cover from {source}: {e}")
            return False
        self._logger.debug(f"Saved cover: {image.size[0]}x{image.size[1]}, quality={quality}")
        return True


def _rgb(image: Image.Image) -> Image.Image:
    """An image in RGB (or greyscale), with transparency on white."""
    if image.mode in ("RGB", "L"):
        return image.copy()
    if image.mode == "RGBA":
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[3])
        return background
    return image.convert("RGB")


@contextmanager
def _written_in_place(target: Path) -> Iterator[Path]:
    """Gives a temporary file next to target, moved into its place only once written in full.

    A request at the same time so never reads half a cover, and a failed write leaves nothing.
    """
    partial = target.with_name(f".{target.name}.{os.getpid()}.{threading.get_ident()}.partial")
    try:
        yield partial
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
