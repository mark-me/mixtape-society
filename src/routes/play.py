import json
import mimetypes
import os
import re
from io import BytesIO
from pathlib import Path

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    jsonify,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from PIL import Image, ImageOps

from audio_cache import AudioCache, QualityLevel
from auth import check_auth, require_auth
from common.logging import Logger, NullLogger
from mixtape_manager import MixtapeManager
from mixtape_manager.portability import m3u_playlist
from mixtape_manager.sharing import is_shared, share_state
from security import allow_framing


# The qualities a track can be streamed in; see stream_audio
QUALITIES = ("high", "medium", "low", "cassette", "original")

# The sizes of a mixtape's home-screen icon: 180 for iOS (which scales it down for other
# devices), 192 and 512 for the manifest, as Android asks for them
ICON_SIZES = (180, 192, 512)


def create_play_blueprint(
    mixtape_manager: MixtapeManager,
    path_audio_cache: Path,
    logger: Logger | None = None,
) -> Blueprint:
    """
    Creates and configures the Flask blueprint for mixtape playback and audio streaming.

    Sets up routes for streaming audio files with optional transcoding/caching,
    handling HTTP range requests, and rendering public mixtape playback pages.

    Args:
        mixtape_manager (MixtapeManager): The manager instance for retrieving mixtape data.
        logger (Logger): The logger instance for error reporting.

    Returns:
        Blueprint: The configured Flask blueprint for playback and streaming.
    """
    play = Blueprint("play", __name__)

    logger: Logger = logger or NullLogger()

    mimetypes.add_type("audio/flac", ".flac")
    mimetypes.add_type("audio/mp4", ".m4a")
    mimetypes.add_type("audio/aac", ".aac")
    mimetypes.add_type("audio/ogg", ".ogg")

    # Initialize audio cache
    cache_dir = path_audio_cache
    audio_cache = AudioCache(cache_dir, logger)

    @play.route("/<path:file_path>")
    def stream_audio(file_path: str) -> Response:
        """
        Streams an audio file from the music directory to the client.

        Supports optional quality parameter for transcoded versions. Validates the file path,
        determines the correct MIME type, and supports HTTP range requests for seeking.

        Query Parameters:
            quality: Quality level - "high" (256k), "medium" (192k), "low" (128k), "original",
                or "cassette" (the sound of a TDK D90 tape, for the player's cassette mode)

        Without a login, only tracks in a saved mixtape can be streamed; the owner can stream
        any file in the collection, as the editor does to preview tracks.

        Args:
            file_path: The relative path to the audio file within the music directory.

        Returns:
            Response: The Flask response object streaming the audio file or an error response.
        """
        original_path = _resolve_and_validate_path(file_path)
        if not check_auth() and not _is_shared(original_path):
            # Not found rather than forbidden, so a visitor can't tell which files exist
            abort(404)

        quality = _quality_asked()

        # Until the cassette version is made, play what medium would play (its cached version,
        # or the original until that is made too), without the tape sound; it must not be kept
        # under the cassette address, or the tape sound would never come.
        stand_in = quality == "cassette" and not audio_cache.is_cached(original_path, quality)
        if stand_in:
            logger.warning(f"No cassette version of {original_path.name} yet, playing as medium")
            quality = "medium"

        # Determine which file to serve (cached or original)
        serve_path = _get_serving_path(original_path, quality, audio_cache, logger)

        if serve_path != original_path:
            audio_cache.mark_used(serve_path)

        # One answer for a whole file and a part of one (the Range the player asks for as it plays
        # and seeks): Werkzeug streams the part from the file in chunks, rather than reading it into
        # memory, and answers a range it cannot give with 416.
        response = send_file(
            serve_path,
            mimetype=_guess_mime_type(serve_path),
            download_name=serve_path.name,
            conditional=True,
            etag=True,
        )
        response.headers["Accept-Ranges"] = "bytes"
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Expose-Headers"] = (
            "Content-Type, Accept-Encoding, Range, Content-Range"
        )
        response.headers["Cache-Control"] = "no-store" if stand_in else "public, max-age=3600"
        return response

    def _quality_asked() -> QualityLevel:
        """
        The quality a request asks for with ?quality=, medium for none or one not known.

        The value given back is one of QUALITIES itself, not the text the request sent: it
        goes into the name of a cached file, and CodeQL then sees that nothing from the
        request does.
        """
        asked = request.args.get("quality", "medium")
        return next((quality for quality in QUALITIES if quality == asked), "medium")

    def _get_serving_path(
        original_path: Path, quality: QualityLevel, cache: AudioCache, log: Logger
    ) -> Path:
        """
        Determine which file path to serve based on quality and cache availability.

        Args:
            original_path: Path to the original audio file.
            quality: Requested quality level.
            cache: AudioCache instance.
            log: Logger instance.

        Returns:
            Path to the file that should be served.
        """
        # If original quality or format doesn't need transcoding, serve original
        if quality == "original" or not cache.should_transcode(original_path, quality):
            return original_path

        # Check if cached version exists
        if cache.is_cached(original_path, quality):
            cached_path = cache.get_cache_path(original_path, quality)
            log.debug(f"Serving cached {quality} version: {cached_path.name}")
            return cached_path

        # Default behavior: serve original and log that cache should be generated
        log.warning(
            f"Cache miss for {original_path.name} at {quality} quality. "
            f"Consider pre-caching this file."
        )

        return original_path

    def _is_shared(full_path: Path) -> bool:
        """
        Checks whether a music file is a track in one of the mixtapes that are shared now.

        Args:
            full_path: The resolved path to the music file.

        Returns:
            bool: True if a shared mixtape contains it.
        """
        path_music = Path(current_app.config["MUSIC_ROOT"]).resolve()
        relative = full_path.relative_to(path_music).as_posix()
        return relative in mixtape_manager.shared_track_paths()

    def _resolve_and_validate_path(file_path: str) -> Path:
        """
        Resolves and validates the requested file path within the music directory.

        Ensures the file is within the allowed music root and exists as a file.

        Args:
            file_path: The relative path to the audio file within the music directory.

        Returns:
            Path: The resolved and validated Path object for the requested file.

        Raises:
            403: If the file is outside the music root directory.
            404: If the file does not exist.
        """
        # realpath follows '..' and links before the check, so neither can lead outside. The
        # file is only used inside the check: CodeQL does not know that abort() always raises.
        # No file has a null byte in its name, and realpath refuses one.
        if "\0" in file_path:
            abort(404)
        path_music = os.path.realpath(current_app.config["MUSIC_ROOT"])
        full_path = os.path.realpath(os.path.join(path_music, file_path))
        if full_path.startswith(os.path.join(path_music, "")):
            if os.path.isfile(full_path):
                return Path(full_path)
            abort(404)
        abort(403)

    def _guess_mime_type(full_path: Path) -> str:
        """
        Determines the MIME type for a given file path.

        Args:
            full_path: The Path object representing the file.

        Returns:
            str: The MIME type string for the file.
        """
        mime_type, _ = mimetypes.guess_type(str(full_path))
        if mime_type:
            return mime_type

        suffix = full_path.suffix.lower()

        return {
            ".webp": "image/webp",
            ".avif": "image/avif",
            ".heic": "image/heic",
            ".heif": "image/heif",
            ".svg": "image/svg+xml",
            ".svgz": "image/svg+xml",
            ".flac": "audio/flac",
            ".m4a": "audio/mp4",
            ".aac": "audio/aac",
            ".ogg": "audio/ogg",
            ".oga": "audio/ogg",
            ".opus": "audio/ogg",
            ".mp3": "audio/mpeg",
        }.get(suffix, "application/octet-stream")

    def _listeners_may_open(mixtape: dict) -> bool:
        """
        Tells whether this visitor may open a mixtape: anyone while it is shared, and the owner
        always.

        Args:
            mixtape: The mixtape.

        Returns:
            bool: True if the visitor may open it.
        """
        return check_auth() or is_shared(mixtape)

    def _not_shared_page() -> tuple[str, int, dict]:
        """
        The page a listener gets for a mixtape that is no longer shared.

        410 Gone rather than 404: the link was right, and the service worker forgets the copy
        of the page it kept, so it isn't shown offline either. Browsers keep a 410 unless told
        not to, and would go on showing it after the owner shares the mixtape again.
        """
        return render_template("not_shared.html"), 410, {"Cache-Control": "no-store"}

    def _not_shared() -> Response:
        """The answer for a playlist or manifest of a mixtape that is no longer shared."""
        return Response(status=410, headers={"Cache-Control": "no-store"})

    @play.route("/share/<slug>")
    def public_play(slug: str) -> Response:
        """
        Renders the public mixtape playback page for a given slug.

        Retrieves the mixtape by slug and displays it for public playback,
        or returns a 404 error if not found.

        Args:
            slug: The unique identifier for the mixtape.

        Returns:
            Response: The Flask response object containing the rendered mixtape playback page.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared_page()
        return render_template(
            "play_mixtape.html", mixtape=mixtape, public=True, share=share_state(mixtape)
        )

    @play.route("/embed/<slug>")
    @allow_framing
    def embed(slug: str) -> Response:
        """
        Renders a small player for a mixtape, made to be shown in a frame on another site.

        Any site may frame it. It plays a mixtape only while it is shared, for the owner too: in
        a frame on another site the browser doesn't send the login cookie.

        Args:
            slug: The unique identifier for the mixtape.

        Returns:
            Response: The embedded player, 410 when the mixtape isn't shared, or 404.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not is_shared(mixtape):
            return render_template("embed_mixtape.html", mixtape=None), 410, {"Cache-Control": "no-store"}
        return render_template("embed_mixtape.html", mixtape=mixtape)

    @play.route("/share/<slug>/playlist.m3u8")
    def playlist(slug: str) -> Response:
        """
        Sends a mixtape as an M3U playlist, to play it in another player (VLC, mpv, foobar2000).

        Each track is a link to its stream here, so the playlist plays on any device that can
        reach this server, for the owner and for listeners alike: a mixtape's tracks may be
        streamed without a login.

        Args:
            slug: The unique identifier for the mixtape.

        Returns:
            Response: The playlist as a UTF-8 .m3u8 download, or 404 if there is no such mixtape.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared()
        text = m3u_playlist(
            mixtape, lambda path: url_for("play.stream_audio", file_path=path, _external=True)
        )
        name = " ".join(re.sub(r"[^\w\s-]", "", mixtape.get("title") or "").split()) or slug
        response = send_file(
            BytesIO(text.encode("utf-8")),
            mimetype="audio/x-mpegurl",
            as_attachment=True,
            download_name=f"{name}.m3u8",
        )
        response.headers["Cache-Control"] = "no-cache"
        return response

    @play.route("/share/<slug>/offline.json")
    def offline(slug: str) -> Response:
        """
        Lists what a listener downloads to play a mixtape offline: each track's address, as the
        player asks for it, and how many bytes it is.

        The size is that of the file the server sends: the version made for the quality when
        there is one, else the original, which may be much larger. A track in cassette quality
        whose tape sound isn't made yet is not ready: the server sends a stand-in for it that
        can't be kept.

        Query Parameters:
            quality: The quality the player plays, as for streaming; medium if not given.

        Args:
            slug: The unique identifier for the mixtape.

        Returns:
            Response: JSON with "quality", "size" (all tracks) and "tracks", each with "url",
            "size" and "ready"; 404 if there is no such mixtape, 410 if it isn't shared.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared()
        quality = _quality_asked()
        path_music = os.path.realpath(current_app.config["MUSIC_ROOT"])
        tracks = []
        for track in mixtape.get("tracks") or []:
            path = track.get("path") if isinstance(track, dict) else None
            if not isinstance(path, str):
                continue
            # As in _resolve_and_validate_path: realpath follows '..' and links before the check,
            # and the file is only used inside it, where CodeQL sees the check. A track outside
            # the music or no longer there is left out: the player can't play it either.
            full_path = os.path.realpath(os.path.join(path_music, path))
            if full_path.startswith(os.path.join(path_music, "")) and os.path.isfile(full_path):
                original_path = Path(full_path)
                ready = quality != "cassette" or audio_cache.is_cached(original_path, quality)
                serve_path = _get_serving_path(
                    original_path, quality if ready else "medium", audio_cache, NullLogger()
                )
                tracks.append({
                    "url": url_for("play.stream_audio", file_path=path, quality=quality),
                    "size": serve_path.stat().st_size,
                    "ready": ready,
                })  # fmt: skip
        response = jsonify({
            "quality": quality,
            "size": sum(track["size"] for track in tracks),
            "tracks": tracks,
        })  # fmt: skip
        response.headers["Cache-Control"] = "no-store"
        return response

    @play.route("/gift-playful/<slug>")
    def gift_playful(slug: str) -> Response:
        """
        Renders the playful gift mixtape reveal page for a given slug.

        Shows interactive gift reveal experience before playback,
        or returns a 404 error if mixtape not found.

        Query parameters:
            to: Recipient name
            from: Sender name
            note: Personal gift message

        Args:
            slug: The unique identifier for the mixtape.

        Returns:
            Response: The Flask response object containing the rendered gift page.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared_page()

        # Get gift personalization from URL parameters
        receiver_name = request.args.get('to', '')
        gift_note = request.args.get('note', '')
        from_name = request.args.get('from', '')

        return render_template(
            "gift-playful.html",
            mixtape=mixtape,
            slug=slug,
            receiver_name=receiver_name,
            gift_note=gift_note,
            from_name=from_name,
            is_gift=True,
        )

    @play.route("/gift-elegant/<slug>")
    def gift_elegant(slug: str) -> Response:
        """
        Renders the elegant gift mixtape reveal page for a given slug.

        Shows interactive gift reveal experience before playback,
        or returns a 404 error if mixtape not found.

        Query parameters:
            to: Recipient name
            from: Sender name
            note: Personal gift message

        Args:
            slug: The unique identifier for the mixtape.

        Returns:
            Response: The Flask response object containing the rendered gift page.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared_page()

        # Get gift personalization from URL parameters
        receiver_name = request.args.get('to', '')
        gift_note = request.args.get('note', '')
        from_name = request.args.get('from', '')

        return render_template(
            "gift-elegant.html",
            mixtape=mixtape,
            slug=slug,
            receiver_name=receiver_name,
            gift_note=gift_note,
            from_name=from_name,
            is_gift=True,
        )

    @play.route("/share/<slug>/manifest.json")
    def mixtape_manifest(slug: str) -> Response:
        """
        Generates a dynamic PWA manifest for a specific mixtape.

        This allows each mixtape to be installed as its own PWA with
        the correct title, icon, and start URL.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared()
        # The cover, or the default cover, cut to a square of each size: a cover needn't be
        # square, and Android stretches or crops an icon that isn't the size it says. Only these,
        # or Android may pick the app's icon instead.
        def icon(size: int, purpose: str) -> dict:
            return {
                "src": url_for("play.mixtape_icon", slug=slug, size=size),
                "sizes": f"{size}x{size}",
                "type": "image/png",
                "purpose": purpose,
            }

        manifest = {
            "name": mixtape.get("title", "Mixtape"),
            "short_name": mixtape.get("title", "Mixtape")[:12],
            "description": f"A mixtape with {len(mixtape.get('tracks', []))} tracks",
            "start_url": f"/play/share/{slug}",
            "scope": "/play/",
            "display": "standalone",
            "background_color": "#198754",
            "theme_color": "#198754",
            "orientation": "portrait-primary",
            # A cover fills its square, so Android may cut it to its own shape (maskable)
            "icons": [icon(192, "any"), icon(512, "any"), icon(512, "maskable")],
        }

        return Response(
            json.dumps(manifest, indent=2),
            mimetype="application/manifest+json",
            headers={"Cache-Control": "public, max-age=3600"},
        )

    @play.route("/share/<slug>/icon-<int:size>.png")
    def mixtape_icon(slug: str, size: int) -> Response:
        """
        The home-screen icon of a mixtape: its cover, or the default cover without one, cut to
        a square of one of ICON_SIZES pixels; another size is not found.

        The player page names the 180-pixel one for iOS, which doesn't read the
        manifest's icons; the manifest names the others. A cover needn't be square, and iOS
        fills a transparent part with black, so the icon is an opaque square.
        """
        if size not in ICON_SIZES:
            abort(404)
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404)
        if not _listeners_may_open(mixtape):
            return _not_shared()

        default_cover = Path(current_app.static_folder) / "images" / "default_cover.jpg"
        cover = None
        if mixtape.get("cover"):
            cover = Path(current_app.config["COVER_DIR"]) / Path(mixtape["cover"]).name
        icon = BytesIO()
        try:
            image = Image.open(cover if cover and cover.is_file() else default_cover)
        except (OSError, Image.UnidentifiedImageError):
            logger.warning(f"Cover of {slug} could not be read; its icon is the default cover")
            image = Image.open(default_cover)
        with image:
            square = ImageOps.fit(image.convert("RGB"), (size, size), Image.LANCZOS)
        square.save(icon, format="PNG")
        icon.seek(0)
        # Short: the owner can change the cover, and a device fetches the icon when it is added
        return send_file(icon, mimetype="image/png", max_age=3600)

    @play.route("/covers/<filename>")
    def serve_cover(filename: str) -> Response:
        """
        Serves a cover image file from the covers directory.

        A mixtape's cover is `<slug>.jpg`. Like the mixtape's other files, it answers 410 to a
        listener once the mixtape is no longer shared; the owner still gets it.

        Args:
            filename: The name of the cover image file to serve.

        Returns:
            Response: The Flask response object containing the requested file.
        """
        mixtape = mixtape_manager.get(Path(filename).stem)
        if mixtape and not _listeners_may_open(mixtape):
            return _not_shared()
        return send_from_directory(current_app.config["COVER_DIR"], filename)

    # Admin/utility endpoints for cache management

    @play.route("/admin/cache/stats")
    @require_auth
    def cache_stats() -> dict:
        """
        Get statistics about the audio cache.

        Returns:
            JSON with cache size, its limit (null without one) and file count.
        """
        cache_size = audio_cache.get_cache_size()
        file_count = len(list(audio_cache.cache_dir.rglob("*.mp3")))

        return {
            "cache_size_bytes": cache_size,
            "cache_size_mb": round(cache_size / (1024 * 1024), 2),
            "max_size_bytes": current_app.config["AUDIO_CACHE_MAX_BYTES"],
            "cached_files": file_count,
        }

    @play.route("/admin/cache/clear", methods=["POST"])
    @require_auth
    def clear_cache() -> dict:
        """
        Clear the audio cache.

        Query Parameters:
            older_than_days: Optional, only delete files older than this many days.

        Returns:
            JSON with number of deleted files.
        """
        older_than = request.args.get("older_than_days", type=int)
        deleted = audio_cache.clear_cache(older_than_days=older_than)

        return {
            "deleted_files": deleted,
            "message": f"Cleared {deleted} cached files",
        }

    return play
