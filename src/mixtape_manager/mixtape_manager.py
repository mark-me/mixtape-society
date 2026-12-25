import json
import os
import posixpath
import re
import shutil
from base64 import b64decode
from datetime import datetime
from io import BytesIO
from pathlib import Path

from PIL import Image

from common.logging import Logger, NullLogger
from musiclib import MusicCollection

from .sharing import is_shared, share_state, sharing_for
from .small_covers import SmallCovers

# A cover with more pixels than this is refused before it is decoded: a small file can unpack
# into an image far too large for memory. 50 million is more than any camera photo.
MAX_COVER_PIXELS = 50_000_000


# The longest file name the usual file systems (ext4, btrfs, APFS, NTFS) allow
MAX_FILE_NAME_BYTES = 255


# The tapes a maker can choose, in minutes. The editor's tapeLength.js knows the same.
TAPE_LENGTHS = (60, 90)


def valid_tape_length(minutes: object) -> int | None:
    """The minutes on a tape the maker can choose, or None, for no limit, for anything else."""
    return minutes if isinstance(minutes, int) and minutes in TAPE_LENGTHS else None


def valid_side_b(side_b: object, tracks: object) -> int | None:
    """
    Where side B of a mixtape starts, if both sides then have a track.

    Args:
        side_b: The place in the list of the first track of side B, counted from 0.
        tracks: The mixtape's tracks.

    Returns:
        int | None: That place, or None for a mixtape without sides.
    """
    if isinstance(side_b, int) and not isinstance(side_b, bool) and isinstance(tracks, list):
        if 0 < side_b < len(tracks):
            return side_b
    return None


class MixtapeManager:
    """Manages mixtape files and their associated cover images.

    Provides functionality to create, update, delete, list, and retrieve mixtapes stored on disk.
    """

    CURRENT_SCHEMA_VERSION = 2

    # Allowed field names for updates
    ALLOWED_UPDATE_FIELDS = [
        "title",
        "tracks",
        "liner_notes",
        "cover",
        "side_b",
        "tape_length",
        "client_id",
        "schema_version",
    ]
    # Of those, the ones that None empties; None leaves the others as they are
    FIELDS_NONE_EMPTIES = ("cover", "side_b", "tape_length")

    def __init__(
        self,
        path_mixtapes: Path,
        collection: MusicCollection,
        logger: Logger | None = None,
    ) -> None:
        """Initializes the MixtapeManager with paths for mixtapes and covers.

        Sets up the directory structure for storing mixtape JSON files and cover images.

        Args:
            path_mixtapes (Path): Path to the directory where mixtapes are stored.
            collection (MusicCollection): Access to the collection's metadata
            logger (Logger): Optional logger instance for logging actions.
        """
        self._logger: Logger = logger or NullLogger()
        self.path_mixtapes: Path = path_mixtapes
        # Per mixtape file its "sharing" field and track paths, and the state of the files
        # they were read from
        self._tracks_by_mixtape: list[tuple[dict, frozenset[str]]] = []
        self._shared_tracks_read_from: tuple | None = None
        self.path_cover: Path = path_mixtapes / "covers"
        self.path_mixtapes.mkdir(exist_ok=True)
        self.path_cover.mkdir(exist_ok=True)
        self.collection = collection
        self._small_covers = SmallCovers(
            path_mixtapes.parent / "cache" / "mixtape-covers", MAX_COVER_PIXELS, self._logger
        )

    @staticmethod
    def _file_in(folder: Path, slug: str, suffix: str) -> Path | None:
        """The file of a mixtape in a folder, or None if the slug would lead out of it.

        A slug can come from a request, such as the editor's save. realpath follows '..' and
        links first, and only a file right in the folder is taken. A slug no file can have is
        None too: one with a null byte, which realpath refuses, or a name longer than the file
        system allows, which looking it up refuses.

        Args:
            folder: The mixtapes folder, or its covers folder.
            slug: The mixtape's slug.
            suffix: ".json" or ".jpg".

        Returns:
            Path | None: The file, which need not exist yet.
        """
        name = f"{slug}{suffix}"
        if "\0" in name or len(os.fsencode(name)) > MAX_FILE_NAME_BYTES:
            return None
        root = os.path.realpath(folder)
        path = os.path.realpath(os.path.join(root, name))
        # startswith is the check CodeQL knows; dirname keeps out a file in a folder below
        if not path.startswith(root + os.sep) or os.path.dirname(path) != root:
            return None
        return Path(path)

    def _json_file(self, slug: str) -> Path:
        """The JSON file of a mixtape; FileNotFoundError if the slug would lead out of the folder."""
        if (path := self._file_in(self.path_mixtapes, slug, ".json")) is None:
            raise FileNotFoundError(f"Mixtape with slug '{slug}' not found.")
        return path

    def _sanitize_title(self, title: str) -> str:
        """Convert title to a URL-safe slug."""
        # Convert to lowercase
        slug = title.lower()

        # Replace spaces and underscores with hyphens
        slug = re.sub(r'[\s_]+', '-', slug)

        # Remove non-alphanumeric characters (except hyphens)
        slug = re.sub(r'[^a-z0-9-]', '', slug)

        # Remove duplicate hyphens
        slug = re.sub(r'-+', '-', slug)

        # Strip leading/trailing hyphens
        slug = slug.strip('-')

        return slug or "untitled"

    def _generate_unique_slug(
        self, base_slug: str, current_slug: str | None = None
    ) -> str:
        """Generates a unique slug for a mixtape based on the provided base slug.

        Ensures the slug does not conflict with existing mixtape files, allowing reuse of the current slug if updating.

        Args:
            base_slug (str): The base string to use for the slug.
            current_slug (str | None): The current slug, if updating an existing mixtape.

        Returns:
            str: A unique slug string.
        """
        if not base_slug:
            base_slug = "untitled"

        slug = base_slug
        counter = 1
        while True:
            json_path = self._json_file(slug)
            if not json_path.exists() or (current_slug and slug == current_slug):
                return slug
            slug = f"{base_slug}-{counter}"
            counter += 1

    def save(self, mixtape_data: dict) -> str:
        """Creates a new mixtape or updates an existing one based on client identity.

        Reuses an existing mixtape when a matching client_id is found, otherwise generates a fresh mixtape entry.

        Args:
            mixtape_data (dict): Dictionary containing mixtape information, including optional client_id, title, and tracks.

        Returns:
            str: The slug of the created or updated mixtape.
        """
        client_id = mixtape_data.get("client_id")
        now = datetime.now().isoformat()

        if existing := self._find_by_client_id(client_id):
            slug = existing["slug"]
            self._logger.info(
                f"Found existing mixtape for client_id {client_id}, updating slug {slug}"
            )
            return self.update(slug, mixtape_data)

        # New creation
        mixtape_data["schema_version"] = self.CURRENT_SCHEMA_VERSION
        title = mixtape_data.get("title", "Untitled Mixtape")
        base_slug = self._sanitize_title(title)
        slug = self._generate_unique_slug(base_slug)

        # Preserve the client_id in the saved data
        if client_id:
            mixtape_data["client_id"] = client_id

        # Set both timestamps on first save
        mixtape_data["created_at"] = now
        mixtape_data["updated_at"] = now

        return self._save_with_slug(mixtape_data=mixtape_data, title=title, slug=slug)

    def copy(self, slug: str, title: str) -> str:
        """Makes a new mixtape with the tracks, liner notes and cover of another.

        The copy is a mixtape of its own: it has its own slug, made from its title, and its own
        cover file. It isn't shared until the owner shares it.

        Args:
            slug (str): The slug of the mixtape to copy.
            title (str): The title of the copy.

        Returns:
            str: The slug of the copy.

        Raises:
            FileNotFoundError: If a mixtape with the given slug does not exist.
        """
        mixtape_data = self._load_existing_mixtape(slug)
        # What belongs to the original only. With its client_id, a save of the one could end up
        # in the other
        for field in ("client_id", "slug", "saved_at"):
            mixtape_data.pop(field, None)
        now = datetime.now().isoformat()
        mixtape_data |= {
            "title": title,
            "created_at": now,
            "updated_at": now,
            "sharing": sharing_for(None),
        }
        new_slug = self._generate_unique_slug(self._sanitize_title(title))
        mixtape_data["cover"] = self._copy_cover(mixtape_data.get("cover"), new_slug)
        return self._save_with_slug(mixtape_data=mixtape_data, title=title, slug=new_slug)

    def _copy_cover(self, cover: str | None, slug: str) -> str | None:
        """Copies a mixtape's cover for another mixtape; None when there is none to copy."""
        source = self._file_in(self.path_cover, Path(cover).stem, ".jpg") if cover else None
        target = self._file_in(self.path_cover, slug, ".jpg")
        if source is None or target is None or not source.is_file():
            return None
        shutil.copyfile(source, target)
        return f"covers/{target.name}"

    def _find_by_client_id(self, client_id: str | None) -> dict | None:
        """Finds the first mixtape associated with a given client identifier.

        Scans stored mixtapes to locate a matching client_id and returns its data in a convenient format.

        Args:
            client_id (str): The identifier used to associate a client with a mixtape.

        Returns:
            dict | None: The mixtape data including its slug if found, otherwise None.
        """
        if not client_id:
            return None

        for file in self.path_mixtapes.glob("*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("client_id") == client_id:
                    data["slug"] = file.stem
                    return data
            except (json.JSONDecodeError, OSError) as e:
                self._logger.warning(f"Skipping corrupted mixtape file {file}: {e}")
                continue
        return None

    def update(self, slug: str, updated_data: dict) -> str:
        """Updates an existing mixtape's data while preserving key metadata.

        Loads the stored mixtape, applies changes only to allowed fields, maintains backward compatibility, and
        refreshes the update timestamp before saving.

        Args:
            slug (str): The slug of the mixtape to update.
            updated_data (dict): A dictionary of fields to update on the mixtape.

        Returns:
            str: The slug of the updated mixtape.

        Raises:
            FileNotFoundError: If a mixtape with the given slug does not exist.
        """
        existing_data = self._load_existing_mixtape(slug)
        updated_data = self._preserve_client_id(existing_data, updated_data)
        existing_data = self._apply_allowed_updates(existing_data, updated_data)
        existing_data = self._ensure_required_fields(existing_data)
        existing_data["updated_at"] = datetime.now().isoformat()

        return self._save_with_slug(
            mixtape_data=existing_data, title=existing_data["title"], slug=slug
        )

    def _load_existing_mixtape(self, slug: str) -> dict:
        """Loads existing mixtape data for the given slug.

        Reads the mixtape JSON file from disk and returns its contents as a dictionary.

        Args:
            slug (str): The slug of the mixtape to load.

        Returns:
            dict: The loaded mixtape data.

        Raises:
            FileNotFoundError: If a mixtape with the given slug does not exist.
        """
        old_json_path = self._json_file(slug)
        if not old_json_path.exists():
            raise FileNotFoundError(f"Mixtape with slug '{slug}' not found.")

        with open(old_json_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _preserve_client_id(self, existing_data: dict, updated_data: dict) -> dict:
        """Ensures client_id is preserved when not provided in updated data.

        Copies the client_id from the existing mixtape data if it is missing in the updated payload.

        Args:
            existing_data (dict): The currently stored mixtape data.
            updated_data (dict): The incoming mixtape update payload.

        Returns:
            dict: The updated data with client_id preserved when applicable.
        """
        if "client_id" not in updated_data and "client_id" in existing_data:
            updated_data["client_id"] = existing_data["client_id"]
        return updated_data

    def _apply_allowed_updates(self, existing_data: dict, updated_data: dict) -> dict:
        """Applies only allowed field updates to an existing mixtape.

        Iterates over a whitelist of fields and updates them when present, avoiding unintended null overwrites.

        Args:
            existing_data (dict): The currently stored mixtape data.
            updated_data (dict): The incoming mixtape update payload.

        Returns:
            dict: The mixtape data with allowed fields updated.
        """
        for field in self.ALLOWED_UPDATE_FIELDS:
            if field in updated_data:
                if updated_data[field] is not None or field in self.FIELDS_NONE_EMPTIES:
                    existing_data[field] = updated_data[field]
        return existing_data

    def _ensure_required_fields(self, existing_data: dict) -> dict:
        """Ensures required and backward-compatible fields are present on a mixtape.

        Sets default values for core fields such as the title and the liner notes when missing.

        Args:
            existing_data (dict): The mixtape data to normalize.

        Returns:
            dict: The mixtape data with all required fields populated.
        """
        existing_data["title"] = existing_data.get("title", "Untitled Mixtape")
        if "liner_notes" not in existing_data:
            existing_data["liner_notes"] = ""

        return existing_data

    def _save_with_slug(self, mixtape_data: dict, title: str, slug: str) -> str:
        """Saves mixtape data and its cover image using a specific slug.

        Persists the mixtape JSON file and optional cover image to disk so it can be retrieved later.

        Args:
            mixtape_data (dict): The mixtape metadata and track information to be stored.
            title (str): The human-readable title of the mixtape used for logging.
            slug (str): The filesystem-safe identifier used as the mixtape filename.

        Returns:
            str: The slug under which the mixtape was saved.
        """
        json_path = self._json_file(slug)

        # A mixtape without sides or tape has no such field, as those made before there were any
        for field in ("side_b", "tape_length"):
            if mixtape_data.get(field) is None:
                mixtape_data.pop(field, None)

        if cover_value := mixtape_data.pop("cover", None):
            if cover_value.startswith("data:image"):
                try:
                    if path_cover := self._process_cover(
                        cover_data=cover_value, slug=slug
                    ):
                        mixtape_data["cover"] = path_cover
                except Exception as e:
                    self._logger.error(f"Failed to save new cover for {slug}: {e}")
            else:
                mixtape_data["cover"] = cover_value

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(mixtape_data, f, indent=2, ensure_ascii=False)

        self._logger.info(f"Saved mixtape '{title}' as '{slug}'")
        return slug

    def _process_cover(self, cover_data: str, slug: str) -> str | None:
        """
        Processes and saves a cover image from base64-encoded data.

        Decodes the image data, resizes the image, and saves it as a JPEG file in the covers directory.
        Returns the relative path to the saved cover image, or None if processing fails.

        Args:
            cover_data (str): The base64-encoded image data string.
            slug (str): The unique identifier for the mixtape.

        Returns:
            str | None: The relative path to the saved cover image, or None if processing fails.
        """
        if not cover_data or not cover_data.startswith("data:image"):
            return None
        try:
            _, b64data = cover_data.split(",", 1)
            image = Image.open(BytesIO(b64decode(b64data)))
            # Opening reads only the header, so the size is known before the pixels are decoded
            width, height = image.size
            if width * height > MAX_COVER_PIXELS:
                self._logger.warning(f"Cover for {slug} refused: {width}x{height} pixels is too large")
                return None

            # Convert to RGB mode for JPEG compatibility
            # Handle transparency by adding white background
            if image.mode in ("RGBA", "LA", "P"):
                # Create white background
                background = Image.new("RGB", image.size, (255, 255, 255))
                if image.mode == "P":
                    image = image.convert("RGBA")
                # Paste image on white background using alpha channel as mask
                if image.mode in ("RGBA", "LA"):
                    background.paste(image, mask=image.split()[-1])
                else:
                    background.paste(image)
                image = background
            elif image.mode != "RGB":
                image = image.convert("RGB")

            image = self._cover_resize(image=image)
            file_cover = self._file_in(self.path_cover, slug, ".jpg")
            if file_cover is None:
                return None
            image.save(file_cover, "JPEG", quality=95, optimize=True)
            return f"covers/{file_cover.name}"
        except Exception as e:
            self._logger.exception(f"Could not save the cover of {slug}: {e}")
            return None

    def _cover_resize(self, image: Image, new_width: int = 1200) -> Image:
        """
        Resizes the given image to a specified width while maintaining aspect ratio.

        Calculates the new height to preserve the image's proportions and resizes using high-quality Lanczos filtering.
        If the image width is 1200 or smaller, the original image is returned unchanged.

        Args:
            image (Image): The PIL Image object to resize.
            new_width (int): The desired width of the resized image (default is 1200).

        Returns:
            Image: The resized PIL Image object, or the original if width <= new_width.
        """
        width, height = image.size
        if width <= new_width:
            return image
        new_height = int(height * (new_width / width))
        image = image.resize((new_width, new_height), Image.LANCZOS)
        return image

    def delete(self, slug: str) -> None:
        """
        Deletes a mixtape and its associated cover image by slug.

        Removes the mixtape JSON file and cover image from disk if they exist, and the smaller
        versions of the cover.

        Args:
            slug (str): The slug of the mixtape to delete.
        """
        for name in {slug, self._cover_name(slug)}:
            if self._file_in(self.path_cover, name, ".jpg") is not None:
                self._small_covers.remove(name)
        for path in (
            self._file_in(self.path_mixtapes, slug, ".json"),
            self._file_in(self.path_cover, slug, ".jpg"),
        ):
            if path is not None:
                path.unlink(missing_ok=True)

    def _cover_name(self, slug: str) -> str:
        """The name of a mixtape's cover without its extension: the slug, but older mixtapes can differ."""
        try:
            cover = self._load_existing_mixtape(slug).get("cover")
        except (OSError, ValueError, AttributeError):
            cover = None
        return Path(cover).stem if isinstance(cover, str) and cover else slug

    def small_cover(self, name: str, size: int) -> Path | None:
        """
        Returns a cover at a smaller size, or the cover itself if that can't be made.

        Args:
            name: The cover's file name without its extension: the slug, but older mixtapes can differ.
            size: One of small_covers.SIZES.

        Returns:
            Path | None: The file, or None if there is no such cover.
        """
        cover = self._file_in(self.path_cover, name, ".jpg")
        if cover is None or not cover.is_file():
            return None
        return self._small_covers.get(cover, size) or cover

    def shared_track_paths(self) -> frozenset[str]:
        """
        Returns the paths of the tracks in the mixtapes that are shared now, relative to the
        music root.

        These are the files someone without a login may stream. The mixtapes are read again
        only when a file is added, changed or removed; whether each is shared is judged at
        every call, as a mixtape shared for a time stops being shared without a change.

        Returns:
            frozenset[str]: The normalized track paths.
        """
        files = sorted(self.path_mixtapes.glob("*.json"))
        state = tuple((file.name, *self._file_state(file)) for file in files)
        if state != self._shared_tracks_read_from:
            by_mixtape = []
            for file in files:
                try:
                    data = json.loads(file.read_text(encoding="utf-8"))
                    tracks = data.get("tracks")
                except (OSError, ValueError, AttributeError):
                    continue
                paths = frozenset(
                    posixpath.normpath(track["path"])
                    for track in (tracks if isinstance(tracks, list) else [])
                    if isinstance(track, dict) and isinstance(track.get("path"), str)
                )
                by_mixtape.append(({"sharing": data.get("sharing")}, paths))
            self._tracks_by_mixtape = by_mixtape
            self._shared_tracks_read_from = state
        now = datetime.now()
        return frozenset().union(
            *(paths for sharing, paths in self._tracks_by_mixtape if is_shared(sharing, now))
        )

    def share_state_of(self, slug: str) -> dict | None:
        """
        Tells whether a mixtape is shared now, from its file alone.

        Args:
            slug: The mixtape's slug.

        Returns:
            dict | None: As sharing.share_state gives it, or None if there is no such mixtape.
        """
        path = self._file_in(self.path_mixtapes, slug, ".json")
        if path is None:
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return share_state(data if isinstance(data, dict) else {})

    def set_sharing(self, slug: str, term: str | None) -> dict:
        """
        Shares a mixtape for a time, or withdraws it.

        This is not a change to the mixtape itself, so its time of change stays as it is.

        Args:
            slug: The mixtape's slug.
            term: A key of sharing.TERMS to share it for that long, or None to withdraw it.

        Returns:
            dict: Whether it is shared now, as sharing.share_state gives it.

        Raises:
            FileNotFoundError: If there is no such mixtape.
            ValueError: If the term is not one of sharing.TERMS.
        """
        data = self._load_existing_mixtape(slug)
        sharing = sharing_for(term)
        if sharing is None:
            data.pop("sharing", None)
        else:
            data["sharing"] = sharing
        self._save_with_slug(mixtape_data=data, title=data.get("title", slug), slug=slug)
        return share_state(data)

    @staticmethod
    def _file_state(file: Path) -> tuple[int, int]:
        """
        Returns what tells whether a file changed: its modification time and size.

        Args:
            file: The file.

        Returns:
            tuple[int, int]: Modification time in nanoseconds and size, or (0, 0) if it is gone.
        """
        try:
            stat = file.stat()
        except OSError:
            return (0, 0)
        return (stat.st_mtime_ns, stat.st_size)

    def list_all(self) -> list[dict]:
        """
        Lists all mixtapes stored on disk.

        Returns a list of dictionaries containing mixtape data, sorted by update or save time.

        Returns:
            list[dict]: List of all mixtape data dictionaries.
        """
        mixtapes = []
        for file in self.path_mixtapes.glob("*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                self._logger.warning(f"Skipping corrupted mixtape file {file}: {e}")
                continue

            slug = file.stem
            data["slug"] = slug
            if "liner_notes" not in data:
                data["liner_notes"] = ""
            if "client_id" not in data:
                data["client_id"] = None

            # Normalize timestamps (will also handle legacy saved_at)
            data = self._normalize_timestamps(data)

            mixtapes.append(data)

        # Sort by most recently updated first
        mixtapes.sort(
            key=lambda x: x.get("updated_at") or x.get("created_at") or "", reverse=True
        )
        return mixtapes

    def get(self, slug: str) -> dict | None:
        """Retrieves a single mixtape by its slug if it exists and is valid.

        Loads the mixtape from disk, validates its tracks against the collection, and normalizes optional fields.

        Args:
            slug (str): The slug identifier of the mixtape to retrieve.

        Returns:
            dict | None: The validated and normalized mixtape data, or None if the mixtape is missing or invalid.
        """
        path = self._file_in(self.path_mixtapes, slug, ".json")
        if path is None or not path.exists():
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            self._logger.error(f"Failed to read mixtape {slug}: {e}")
            return None

        try:
            data_verified, has_changed = self._verify_against_collection(data=data)
            if data_verified:
                data_verified = self._verify_mixtape_metadata(data=data_verified)
                data_verified["slug"] = slug
                return data_verified
            else:
                return None
        except Exception as e:
            # Database unavailable (corruption, indexing, etc.)
            # Just use the mixtape data as-is from the JSON file
            self._logger.warning(
                f"Could not verify mixtape {slug} against collection: {e}. "
                f"Using cached data from JSON."
            )

        # Always normalize metadata
        data = self._verify_mixtape_metadata(data=data)
        data["slug"] = slug
        return data

    def _verify_against_collection(self, data: dict) -> tuple[dict, bool | None]:
        """Verifies and refreshes mixtape track metadata against the music collection.

        Compares each track entry with current collection data and updates fields when differences are detected.

        Args:
            data (dict): The mixtape data dictionary containing a "tracks" list to validate.

        Returns:
            tuple[dict, bool | None]: A tuple of the updated tracks list and a flag indicating whether any changes
            were made, or (False, None) if there are no tracks to verify.
        """
        if not (tracks := data["tracks"]):
            return False, None
        has_changes = False
        for track in tracks:
            track_collection = self.collection.get_track(path=Path(track["path"]))
            keys = [
                "filename",
                "artist",
                "album",
                "track",
                "duration",
                "cover",
            ]
            for key in keys:
                if key not in track or track[key] != track_collection.get(key):
                    has_changes = True
                    track[key] = track_collection.get(key)
        return data, has_changes

    def _verify_mixtape_metadata(self, data: dict) -> dict:
        """Normalizes and completes metadata fields for a mixtape.

        Converts legacy structures, ensures optional fields are present, and standardizes timestamps for consistency.

        Args:
            data (dict): The raw mixtape data dictionary to validate and normalize.

        Returns:
            dict: The updated mixtape data dictionary with normalized metadata and timestamps.
        """
        data = self._convert_old_mixtape(data)
        if "liner_notes" not in data:
            data["liner_notes"] = ""
        if "client_id" not in data:
            data["client_id"] = None

        # A file changed by hand, or a save by an older version with fewer tracks
        if "side_b" in data and valid_side_b(data["side_b"], data.get("tracks")) is None:
            del data["side_b"]
        if "tape_length" in data and valid_tape_length(data["tape_length"]) is None:
            del data["tape_length"]

        data = self._normalize_timestamps(data)

        return data

    def _normalize_timestamps(self, data: dict) -> dict:
        """Normalizes timestamp fields on mixtape data for consistency.

        Fills in missing created_at and updated_at values and migrates legacy fields to the current schema.

        Args:
            data (dict): The mixtape data dictionary whose timestamps should be normalized.

        Returns:
            dict: The updated mixtape data dictionary with normalized timestamps.
        """
        now = datetime.now().isoformat()

        # Migrate legacy saved_at -> updated_at
        if "saved_at" in data and "updated_at" not in data:
            data["updated_at"] = data.pop("saved_at")
        if "created_at" not in data:
            data["created_at"] = None
        if "updated_at" not in data:
            data["updated_at"] = data["created_at"] or now

        return data

    def _convert_old_mixtape(self, data: dict) -> dict:
        """Converts legacy mixtape data into the current schema.

        Renames outdated track fields so older mixtapes can be handled consistently with newer ones.

        Args:
            data (dict): The raw mixtape data dictionary that may use legacy field names.

        Returns:
            dict: The updated mixtape data dictionary using the current field names.
        """
        for track in data.get("tracks", []):
            if "title" in track:
                track["track"] = track.pop("title")
        return data
