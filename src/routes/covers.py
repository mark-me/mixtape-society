from flask import Blueprint, abort, send_from_directory

from musiclib import MusicCollectionUI


def create_covers_blueprint(collection: MusicCollectionUI) -> Blueprint:
    """
    Creates the Flask blueprint for serving cached album cover images.

    Distinct from the `og` blueprint (routes/logo_on_cover.py), which composites
    a logo onto a cover for social-share images — this blueprint only serves
    the plain cached covers, at their original size or a size made from them.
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

    return covers
