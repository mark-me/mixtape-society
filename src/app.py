import logging
import os
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, Response, jsonify, redirect, render_template, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from audio_cache import AudioCache, CacheWorker
from auth import check_auth, derive_session_key
from config import BaseConfig, DevelopmentConfig, ProductionConfig, TestConfig
from logtools import get_logger, setup_logging
from mixtape_manager import MixtapeManager
from musiclib import DatabaseCorruptionError, MusicCollectionUI, get_indexing_status
from routes import (
    create_authentication_blueprint,
    create_browser_blueprint,
    create_covers_blueprint,
    create_editor_blueprint,
    create_help_blueprint,
    create_j_card_blueprint,
    create_og_cover_blueprint,
    create_play_blueprint,
    create_qr_blueprint,
    create_system_blueprint,
)
from security import register_csp_reports, register_security, trust_proxies
from utils import get_version


def create_app() -> Flask:
    config_cls = get_configuration()
    if not config_cls.PASSWORD:
        raise RuntimeError("The PASSWORD environment variable must be set")

    # === Create Flask app ===
    app = Flask(__name__)

    app.secret_key = derive_session_key(config_cls.DATA_ROOT, config_cls.PASSWORD)
    app.config.from_object(config_cls)
    register_security(app)
    trust_proxies(app, config_cls.TRUSTED_PROXIES)
    CORS(
        app,
        resources={
            r"/*": {
                "origins": "*",  # Allow all origins (adjust if you need restriction)
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": [
                    "Content-Type",
                    "Authorization",
                    "X-Requested-With",
                    "Accept",
                    "Origin",
                    "Access-Control-Request-Method",
                    "Access-Control-Request-Headers",
                    "Range",  # Important for audio seeking
                ],
                "expose_headers": [
                    "Content-Type",
                    "Content-Length",
                    "Content-Range",
                    "Accept-Ranges",
                ],
                "supports_credentials": False,
                "max_age": 3600,  # Cache preflight for 1 hour
            }
        },
    )

    # Counts are kept in memory: the image runs one gunicorn worker, so every request sees the
    # same counts, and losing them on a restart doesn't matter for a per-minute login limit.
    # Running several workers would give each its own counts; that needs a shared storage.
    limiter = Limiter(
        get_remote_address,
        storage_uri="memory://",
    )
    limiter.init_app(app=app)
    register_csp_reports(app, limiter)

    logger_setup(config=config_cls)
    # Setup Flask logging
    if "gunicorn" in str(type(app)).lower() or "gunicorn" in sys.modules:
        # Only the root gets Gunicorn's handlers: app.logger, which is also the logger of this
        # module, passes its records on to the root, so handlers of its own wrote each line twice.
        gunicorn_logger = logging.getLogger("gunicorn.error")
        app.logger.setLevel(gunicorn_logger.level)
        logging.root.handlers = gunicorn_logger.handlers
        logging.root.setLevel(gunicorn_logger.level)

    logger = get_logger(name=__name__)

    # === Start collection extraction ===
    collection = MusicCollectionUI(
        music_root=config_cls.MUSIC_ROOT, db_path=config_cls.DB_PATH, logger=logger
    )

    # Initialize audio cache
    audio_cache = AudioCache(
        cache_dir=app.config["AUDIO_CACHE_DIR"], logger=logger, max_bytes=app.config["AUDIO_CACHE_MAX_BYTES"]
    )
    app.audio_cache = audio_cache

    mixtape_manager = MixtapeManager(
        path_mixtapes=config_cls.MIXTAPE_DIR, collection=collection
    )

    # Mixtapes saved before a quality was cached (such as the cassette sound) get it in the
    # background, one file at a time, so playback keeps the server's attention.
    threading.Thread(
        target=CacheWorker(audio_cache, logger).regenerate_outdated_cache,
        args=(
            saved_track_paths(mixtape_manager, config_cls.MUSIC_ROOT, logger),
            config_cls.AUDIO_CACHE_PRECACHE_QUALITIES,
        ),
        daemon=True,
    ).start()

    @app.errorhandler(DatabaseCorruptionError)
    def handle_database_corruption(e: DatabaseCorruptionError) -> tuple[Response, int]:
        """Handles database corruption errors and returns a structured JSON response.
        Logs the error and informs the client that the music library database must be rebuilt.

        Args:
            e: The DatabaseCorruptionError instance that was raised.

        Returns:
            tuple[Response, int]: A JSON response describing the error and the HTTP 500 status code.
        """
        logger.error(f"Database corruption detected: {e}")

        # Detect if AJAX request
        is_ajax = (
            request.headers.get("X-Requested-With") == "XMLHttpRequest"
            or request.headers.get("Accept", "").startswith("application/json")
            or request.is_json
        )

        if is_ajax:
            return jsonify(
                {
                    "error": "database_corrupted",
                    "message": "The music library database needs to be rebuilt.",
                    "requires_reset": True,
                }
            ), 500
        else:
            return render_template("database_error.html"), 500

    @app.before_request
    def check_indexing_before_request():
        """Check if indexing is in progress and redirect authenticated users."""

        logger.debug(f"🔍 CHECK: {request.path}")
        bypass_paths = [
            "/static",
            "/play",
            "/indexing-status",
            "/check-database-health",
            "/csp-report",
            "/help",
        ]

        for path in bypass_paths:
            if request.path.startswith(path):
                logger.debug(f"  ↪ BYPASS: {path}")
                return None

        is_auth = check_auth()
        logger.debug(f"  Auth: {is_auth}")
        if not is_auth:
            return None

        status = get_indexing_status(config_cls.DATA_ROOT, logger=logger)
        logger.debug(f"  Status: {status}")

        if status and status["status"] in ("rebuilding", "resyncing"):
            return render_template("indexing.html", status=status)

        return None

    @app.route("/")
    def landing() -> Response:
        """
        Renders the landing page, indexing progress, or redirects authenticated users.

        Checks for ongoing indexing and shows progress if active. If no indexing and authenticated, redirects to mixtapes. Otherwise, shows the login page.

        Returns:
            Response: The appropriate rendered template or redirect.
        """
        status = get_indexing_status(config_cls.DATA_ROOT, logger=app.logger)
        if status and status["status"] in ("rebuilding", "resyncing"):
            return render_template("indexing.html", status=status)
        if check_auth():
            return redirect("/mixtapes")
        return render_template("landing.html")

    # === Context Processors ===

    @app.context_processor
    def inject_version() -> dict:
        """
        Injects the application version into the template context.

        This allows templates to access the current app version using the 'app_version' variable.

        Returns:
            dict: A dictionary with the application version under the key 'app_version'.
        """
        return {"app_version": get_version()}

    @app.context_processor
    def inject_now() -> dict:
        """
        Injects the current UTC datetime into the template context.

        This allows templates to access the current time using the 'now' variable.

        Returns:
            dict: A dictionary with the current UTC datetime under the key 'now'.
        """
        return {"now": datetime.now(timezone.utc)}

    @app.context_processor
    def inject_auth_status() -> dict:
        """
        Injects the authentication status into the template context.

        This allows templates to conditionally render content based on whether
        the user is authenticated.

        Returns:
            dict: A dictionary with the authentication status under 'is_authenticated'.
        """
        return {"is_authenticated": check_auth()}

    @app.context_processor
    def inject_indexing_status() -> dict:
        """
        Injects the current indexing status into the template context.

        This allows templates to know if indexing is in progress and conditionally
        disable UI elements.

        Returns:
            dict: A dictionary with the indexing status flag under 'is_indexing'.
        """
        status = get_indexing_status(config_cls.DATA_ROOT, logger=app.logger)
        is_indexing = status and status["status"] in ("rebuilding", "resyncing")
        return {"is_indexing": is_indexing}

    @app.template_filter("to_datetime")
    def to_datetime_filter(s, fmt="%Y-%m-%d %H:%M:%S"):
        """
        Converts a string timestamp into a datetime object for template usage. Provides a robust parser that supports a custom format and ISO 8601 strings.

        Attempts to parse the input string using the provided format first, then falls back to ISO format parsing if needed. Returns None when the input is empty or falsy.

        Args:
            s: The input timestamp string to convert.
            fmt: The expected datetime format string used for initial parsing.

        Returns:
            datetime | None: A datetime object if parsing succeeds, otherwise None for empty input.
        """
        if not s:
            return None
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            # Fallback: try ISO format
            return datetime.fromisoformat(s.replace("Z", "+00:00"))

    # === Blueprints ===
    app.register_blueprint(
        create_authentication_blueprint(logger=logger, limiter=limiter),
        url_prefix="/auth",
    )
    app.register_blueprint(
        create_browser_blueprint(
            mixtape_manager=mixtape_manager,
            func_processing_status=get_indexing_status,
            logger=logger,
        ),
        url_prefix="/mixtapes",
    )
    app.register_blueprint(
        create_play_blueprint(
            mixtape_manager=mixtape_manager,
            path_audio_cache=app.config["AUDIO_CACHE_DIR"],
            logger=logger,
        ),
        url_prefix="/play",
    )
    app.register_blueprint(
        create_editor_blueprint(collection=collection, logger=logger),
        url_prefix="/editor",
    )
    app.register_blueprint(
        create_og_cover_blueprint(
            path_logo=Path(__file__).parent / "static" / "images" / "logo.svg",
            mixtape_manager=mixtape_manager,
            logger=logger,
        ),
        url_prefix="/og",
    )
    app.register_blueprint(
        create_qr_blueprint(mixtape_manager=mixtape_manager, logger=logger)
    )
    app.register_blueprint(
        create_j_card_blueprint(mixtape_manager=mixtape_manager, logger=logger)
    )
    app.register_blueprint(
        create_system_blueprint(
            collection=collection,
            data_root=config_cls.DATA_ROOT,
            limiter=limiter,
            logger=logger,
        )
    )
    app.register_blueprint(
        create_covers_blueprint(collection=collection)
    )

    app.register_blueprint(
        create_help_blueprint(help_dir=config_cls.HELP_DIR), url_prefix="/help"
    )

    return app


def saved_track_paths(
    mixtape_manager: MixtapeManager, music_root: Path, logger: logging.Logger
) -> list[Path]:
    """
    Lists the music files of all saved mixtapes that exist on disk.

    A mixtape file that can't be read, or a track without a path, is skipped: what this list is
    for, filling the audio cache, is not worth the app failing to start.

    Args:
        mixtape_manager: Manager of the saved mixtapes.
        music_root: Root directory of the music collection.
        logger: Logger for what is skipped.

    Returns:
        list[Path]: The paths of the music files.
    """
    try:
        mixtapes = mixtape_manager.list_all()
    except Exception as e:
        logger.warning(f"Could not list mixtapes to fill the audio cache: {e}")
        return []

    paths = []
    for mixtape in mixtapes:
        tracks = mixtape.get("tracks") if isinstance(mixtape, dict) else None
        if not isinstance(tracks, list):
            continue
        for track in tracks:
            if isinstance(track, dict) and isinstance(track.get("path"), str):
                path = music_root / track["path"]
                if path.exists():
                    paths.append(path)
    return paths


def get_configuration() -> BaseConfig:
    """
    Determines and returns the appropriate configuration class for the current environment.

    Selects the configuration based on the APP_ENV environment variable,
    ensures necessary directories exist, and returns the configuration object.

    Returns:
        BaseConfig: The configuration object for the current environment.
    """
    CONFIG_MAP = {
        "development": DevelopmentConfig,
        "test": TestConfig,
        "production": ProductionConfig,
    }

    ENV = os.getenv("APP_ENV", "development")

    config = CONFIG_MAP.get(ENV, DevelopmentConfig)
    config.ensure_dirs()
    return config


def logger_setup(config):
    log_dir = config.DATA_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    setup_logging(
        dir_output=str(log_dir),
        base_file="app.log",
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


def serve() -> None:
    """
    Starts Flask's development server on port 5000; the image runs Gunicorn instead.

    Debug mode, whose debugger runs any code it is sent, is only on with FLASK_DEBUG=1, and
    then the server listens on this computer only.
    """
    debug = os.environ.get("FLASK_DEBUG") == "1"
    app = create_app()
    app.run(debug=debug, use_reloader=False, host="127.0.0.1" if debug else "0.0.0.0", port=5000)


if __name__ == "__main__":
    serve()
