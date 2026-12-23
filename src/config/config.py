# src/config/config.py
from pathlib import Path
import os
import re
from dotenv import load_dotenv

# Load .env from project root only in development (not in Docker)
if os.getenv("APP_ENV", "development") != "production":
    project_root = Path(__file__).parent.parent.parent  # src/config → project root
    load_dotenv(project_root / ".env")

BASE_DIR = Path(__file__).parent.parent  # src/


def _paths_under(data_root: Path) -> dict[str, Path]:
    """The paths the app works out from its data root."""
    mixtape_dir = data_root / "mixtapes"
    return {
        "DB_PATH": data_root / "collection.db",
        "MIXTAPE_DIR": mixtape_dir,
        "COVER_DIR": mixtape_dir / "covers",
        "AUDIO_CACHE_DIR": data_root / "cache" / "audio",
    }


def _gigabytes(name: str) -> int | None:
    """A setting in gigabytes as a number of bytes, or None when it is not set or 0."""
    value = os.getenv(name) or "0"
    try:
        size = float(value)
    except ValueError:
        size = -1
    if not 0 <= size < float("inf"):
        raise ValueError(f"{name} is a number of gigabytes, such as 20, not {value!r}")
    return int(size * 1024**3) or None


def _wikipedia_language() -> str | None:
    """The language of the Wikipedia the editor may look things up in, or None when it is off."""
    value = os.getenv("WIKIPEDIA_LANGUAGE", "").strip().lower()
    # It becomes part of the address: nothing but a language code
    if value and not re.fullmatch(r"[a-z]{2,12}(-[a-z]{2,12}){0,3}", value):
        raise ValueError(f"WIKIPEDIA_LANGUAGE is a language code, such as en or nl, not {value!r}")
    return value or None


class BaseConfig:
    """Base configuration shared by all application environments.

    This configuration defines paths, credentials, and caching settings that
    control how the app accesses music, stores data, and manages audio cache.
    """
    # 1. Music library location
    MUSIC_ROOT = Path(os.getenv("MUSIC_ROOT", "/music"))

    # 2. NEW: Single data root for everything the app writes
    DATA_ROOT = Path(
        os.getenv(
            "DATA_ROOT",
            # Fallback only used in local dev if no .env and no env var
            BASE_DIR.parent / "collection-data"
        )
    )

    # Derived paths — never override these directly. A subclass that sets its own DATA_ROOT
    # gets them worked out again from it (see __init_subclass__).
    DB_PATH = _paths_under(DATA_ROOT)["DB_PATH"]
    MIXTAPE_DIR = _paths_under(DATA_ROOT)["MIXTAPE_DIR"]
    COVER_DIR = _paths_under(DATA_ROOT)["COVER_DIR"]
    AUDIO_CACHE_DIR = _paths_under(DATA_ROOT)["AUDIO_CACHE_DIR"]

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if "DATA_ROOT" in cls.__dict__:
            for name, path in _paths_under(cls.DATA_ROOT).items():
                setattr(cls, name, path)

    # Keep password handling clean
    PASSWORD = os.getenv("PASSWORD", "dev-password")

    # Reverse proxies in front of the app (Traefik, Nginx, Caddy, Tailscale Funnel ...). Leave
    # at 0 when the app is reached directly, or visitors could make up their own address.
    TRUSTED_PROXIES = int(os.getenv("TRUSTED_PROXIES") or 0)

    # The largest request body the app reads, such as a mixtape with its cover. Larger ones are
    # refused before they are read; a route can allow more with security.allow_upload.
    MAX_CONTENT_LENGTH = 64 * 1024 * 1024

    # Session cookie. Secure is opt-in: many installs run on plain HTTP in a home network,
    # where a Secure cookie would make logging in impossible.
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE") == "1"

    # The built user guide (docs-site/build_help.py), served as the help under /help/
    HELP_DIR = Path(os.getenv("HELP_DIR", BASE_DIR.parent / "help"))

    # The language of Wikipedia for background in the liner notes, or None: nothing is looked up
    WIKIPEDIA_LANGUAGE = _wikipedia_language()

    # Audio caching settings
    # The largest size of the audio cache in bytes, or None for no limit
    AUDIO_CACHE_MAX_BYTES = _gigabytes("AUDIO_CACHE_MAX_GB")
    AUDIO_CACHE_PRECACHE_ON_UPLOAD = True
    # Every quality the player offers but the original, so each plays at the even volume.
    # "cassette" is the tape sound of the player's cassette mode. Per track they are made in
    # this order: the default and cassette mode first.
    AUDIO_CACHE_PRECACHE_QUALITIES = ["medium", "cassette", "high", "low"]


    @classmethod
    def ensure_dirs(cls):
        """Create all required data and cache directories if they do not exist.

        This method prepares the filesystem so the application can safely store
        databases, mixtapes, covers, and cached audio files.
        """
        cls.DATA_ROOT.mkdir(parents=True, exist_ok=True)
        cls.MIXTAPE_DIR.mkdir(parents=True, exist_ok=True)
        cls.COVER_DIR.mkdir(parents=True, exist_ok=True)
        cls.AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)


class DevelopmentConfig(BaseConfig):
    """Development configuration used when running the app locally.

    This configuration enables debugging and uses local defaults suitable for
    iterative development.
    """
    DEBUG = True
    PASSWORD = os.getenv("PASSWORD", "dev-password")


class TestConfig(BaseConfig):
    """Test configuration tailored for running the application's automated tests.

    This configuration isolates test data and music paths to avoid affecting
    development or production environments.
    """
    PASSWORD = "test-password"
    DATA_ROOT = Path("/tmp/mixtape-test-data")  # isolated for tests
    MUSIC_ROOT = Path("/tmp/test-music")


class ProductionConfig(BaseConfig):
    """Production configuration for running the app in deployed environments.

    This configuration relies solely on environment variables and disables
    development-focused settings like debugging.
    """
    DEBUG = False
    # In production we trust only environment variables (set via docker-compose)
    PASSWORD = os.getenv("PASSWORD")