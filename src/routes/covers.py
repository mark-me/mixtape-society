from urllib.parse import unquote

from flask import Blueprint, abort, jsonify, request, send_from_directory

from musiclib import MusicCollectionUI
from musiclib.covers import FALLBACK, VALID_SIZES


def create_covers_blueprint(collection: MusicCollectionUI) -> Blueprint:
    """
    Creates the Flask blueprint for serving cached album cover images.

    Distinct from the `og` blueprint (routes/logo_on_cover.py), which composites
    a logo onto a cover for social-share images — this blueprint only serves
    the plain cached covers, at their original size or a generated variant.
    Finding, optimising and sizing covers is the collection's CoverCache's work.

    Args:
        collection: The shared MusicCollectionUI instance covers are read from. Its cache is
            looked up on each request, as a reload of the collection replaces it.

    Returns:
        Blueprint: The configured Flask blueprint for cover routes.
    """
    covers = Blueprint("covers", __name__)

    @covers.route("/covers/<filename>")
    def serve_album_cover(filename):
        """
        Serves extracted album cover images from the cached covers directory, and the sizes of
        them the player asks for (<slug>_512x512.jpg), which are made on the first request.
        Includes explicit CORS and caching headers for car system compatibility.
        """
        # Security: restrict to .jpg (or .jpeg/.png if you extend extraction)
        if not filename.lower().endswith((".jpg", ".jpeg", ".png")):
            abort(404)

        cache = collection.covers
        path = cache.find(filename)
        if path is None:
            abort(404)

        response = send_from_directory(cache.directory, path.name)

        # Add explicit headers for car systems (Android Auto, CarPlay, etc.)
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        response.headers["Access-Control-Max-Age"] = "3600"
        response.headers["Cache-Control"] = "public, max-age=86400"  # Cache for 24 hours
        response.headers["Cross-Origin-Resource-Policy"] = "cross-origin"

        return response

    @covers.route("/api/covers/<path:release_dir_encoded>")
    def serve_cover_by_size(release_dir_encoded):
        """
        Serves cover art with optional size parameter for Android Auto and responsive clients.
        Supports ?size=WxH query parameter (e.g., ?size=256x256).
        Generates size variants on-demand and caches them for future requests.

        Args:
            release_dir_encoded: URL-encoded release directory path

        Query Parameters:
            size: Optional size in format WxH (e.g., 256x256), one of VALID_SIZES.

        Returns:
            Image file from cache directory
        """
        cache = collection.covers
        release_dir = unquote(release_dir_encoded)
        requested_size = request.args.get("size", "").lower()

        if not requested_size:
            # No size specified, return main cover (existing behavior)
            cover_path = cache.get_or_create_cover(release_dir)
            if cover_path:
                return send_from_directory(cache.directory, cover_path.name)
            abort(404)

        if requested_size not in VALID_SIZES:
            return jsonify({"error": "Invalid size parameter", "valid_sizes": list(VALID_SIZES)}), 400

        cover_path = cache.get_or_create_cover(release_dir, size=requested_size)
        if cover_path:
            return send_from_directory(cache.directory, cover_path.name)

        # Final fallback
        return send_from_directory(cache.directory, FALLBACK)

    return covers
