from pathlib import Path
from urllib.parse import unquote, urlencode

from flask import Blueprint, Response, abort, current_app, request, url_for

from auth import check_auth
from common.logging import Logger, NullLogger
from mixtape_manager import MixtapeManager
from mixtape_manager.sharing import is_shared
from qr_generator import generate_mixtape_qr, generate_mixtape_qr_with_cover


def create_qr_blueprint(
    mixtape_manager: MixtapeManager, logger: Logger | None = None
) -> Blueprint:
    """
    Creates Flask blueprint for QR code generation.

    Args:
        mixtape_manager: MixtapeManager instance for retrieving mixtape data
        logger: Logger instance for error reporting

    Returns:
        Blueprint: Configured Flask blueprint for QR endpoints
    """
    qr = Blueprint("qr", __name__)
    logger: Logger = logger or NullLogger()

    def _not_shared(mixtape: dict) -> Response | None:
        """410 for a visitor without a login when the mixtape isn't shared, as its other files.

        The code would show the title and the cover, which the page of a withdrawn mixtape
        no longer gives away. The owner gets the code of every mixtape.
        """
        if check_auth() or is_shared(mixtape):
            return None
        return Response(status=410, headers={"Cache-Control": "no-store"})

    def _size(default: int, largest: int) -> int:
        """The request's ``size`` between 1 and ``largest``; the default when it isn't a number."""
        size = request.args.get("size", default, type=int)
        return max(1, min(size, largest))

    @qr.route("/qr/<slug>.png")
    def generate_qr(slug: str) -> Response:
        """
        Generate a simple QR code PNG for a mixtape share URL.

        Query parameters:
            size: QR code size in pixels (default 400, max 800)
            logo: Include logo in center (default true)
            type: URL type - 'share' for public player or 'gift-playful'/'gift-elegant' for gift experience (default 'share')
            to: Gift recipient name (for gift URLs)
            from: Gift sender name (for gift URLs)
            note: Gift personal message (for gift URLs)

        Args:
            slug: The mixtape slug identifier (URL-encoded)

        Returns:
            Response: PNG image of the QR code
        """
        # URL decode the slug (handles spaces and special characters)
        slug = unquote(slug)

        # Verify mixtape exists
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404, description="Mixtape not found")
        if refused := _not_shared(mixtape):
            return refused

        # Get parameters
        size = _size(400, 800)
        include_logo = request.args.get("logo", "true").lower() != "false"
        url_type = request.args.get("type", "share")

        # Generate QR code
        try:
            # Get logo path if requested
            logo_path = None
            if include_logo:
                logo_path = Path(current_app.static_folder) / "images" / "logo.svg"
                if not logo_path.exists():
                    logo_path = Path(current_app.static_folder) / "images" / "logo.png"
                    if not logo_path.exists():
                        logo_path = None

            share_url = _get_url(slug=slug, url_type=url_type)

            qr_bytes = generate_mixtape_qr(
                url=share_url,
                title=mixtape.get("title", "Mixtape"),
                logo_path=logo_path,
                size=size,
            )

            # Create filename based on type
            filename_type = "gift" if url_type.startswith("gift") else "qr"
            filename = f"{slug}-{filename_type}.png"

            response = Response(qr_bytes, mimetype="image/png")
            # Private: the owner gets codes a listener may not, so no shared cache keeps them
            response.headers["Cache-Control"] = "private, max-age=3600"
            response.headers["Content-Disposition"] = f'inline; filename="{filename}"'

            return response

        except ImportError as e:
            logger.error(f"QR code generation failed - library not installed: {e}")
            abort(
                500,
                description="QR code generation not available. Install qrcode library.",
            )
        except Exception as e:
            logger.exception(f"QR code generation failed: {e}")
            abort(500, description="Failed to generate QR code")

    def _get_url(slug: str, url_type: str = "") -> str:
        """The link the QR code opens: the share link, or a gift link.

        A gift link carries the names and the note of the request's ``to``, ``from`` and
        ``note``, as the gift page reads them, so a code opens the gift as the owner made it.
        """
        if url_type == "gift-playful":
            endpoint = "play.gift_playful"
        elif url_type == "gift-elegant":
            endpoint = "play.gift_elegant"
        else:
            return url_for("play.public_play", slug=slug, _external=True)

        gift = {key: request.args[key] for key in ("to", "from", "note") if request.args.get(key)}
        url = url_for(endpoint, slug=slug, _external=True)
        return f"{url}?{urlencode(gift)}" if gift else url

    @qr.route("/qr/<slug>/download")
    def download_qr(slug: str) -> Response:
        """
        Download enhanced QR code with cover art and title.

        Query parameters:
            size: QR code size in pixels (default 800, max 1200)
            include_cover: Include mixtape cover art (default true)
            include_title: Include mixtape title banner (default true)
            type: URL type - 'share' for public player or 'gift-playful'/'gift-elegant' for gift experience (default 'share')
            to: Gift recipient name (for gift URLs)
            from: Gift sender name (for gift URLs)
            note: Gift personal message (for gift URLs)

        Args:
            slug: The mixtape slug identifier (URL-encoded)

        Returns:
            Response: PNG image as downloadable attachment
        """
        # URL decode the slug (handles spaces and special characters)
        slug = unquote(slug)

        # Verify mixtape exists
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404, description="Mixtape not found")
        if refused := _not_shared(mixtape):
            return refused

        # Get parameters
        qr_size = _size(800, 1200)
        include_cover = request.args.get("include_cover", "true").lower() != "false"
        include_title = request.args.get("include_title", "true").lower() != "false"
        url_type = request.args.get("type", "share")

        try:
            # Get logo path
            logo_path = Path(current_app.static_folder) / "images" / "logo.svg"
            if not logo_path.exists():
                logo_path = Path(current_app.static_folder) / "images" / "logo.png"
                if not logo_path.exists():
                    logo_path = None

            # Get cover path if requested
            cover_path = None
            if include_cover and mixtape.get("cover"):
                cover_filename = mixtape["cover"].split("/")[-1]
                cover_path = Path(current_app.config["COVER_DIR"]) / cover_filename
                if not cover_path.exists():
                    cover_path = None

            # Generate enhanced QR code
            share_url = _get_url(slug=slug, url_type=url_type)
            qr_bytes = generate_mixtape_qr_with_cover(
                url=share_url,
                title=mixtape.get("title", "Mixtape"),
                cover_path=cover_path,
                logo_path=logo_path,
                qr_size=qr_size,
                include_title=include_title,
            )

            # Sanitize title for filename
            title = mixtape.get("title", "mixtape")
            safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in title)

            # Create filename based on type
            type_suffix = "gift" if url_type.startswith("gift") else "mixtape"
            filename = f"{safe_title}-{type_suffix}-qr-code.png"

            response = Response(qr_bytes, mimetype="image/png")
            response.headers["Content-Disposition"] = (
                f'attachment; filename="{filename}"'
            )

            return response

        except ImportError as e:
            logger.error(f"QR code generation failed - library not installed: {e}")
            abort(
                500,
                description="QR code generation not available. Install qrcode library.",
            )
        except Exception as e:
            logger.exception(f"QR code download failed: {e}")
            abort(500, description="Failed to generate QR code")

    return qr
