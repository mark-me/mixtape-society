import io
from pathlib import Path

from flask import Blueprint, Response, abort, current_app, request, send_file, url_for

from auth import require_auth
from common.logging import Logger, NullLogger
from j_card import PAPERS, Card, draw_j_card
from mixtape_manager import MixtapeManager

MAX_NAME_LENGTH = 100


def create_j_card_blueprint(
    mixtape_manager: MixtapeManager, logger: Logger | None = None
) -> Blueprint:
    """
    Creates the Flask blueprint for J-cards, the paper inlay of a cassette case.

    Args:
        mixtape_manager: Where the mixtapes are read from.
        logger: Logger instance for error reporting.

    Returns:
        Blueprint: The blueprint with the route that makes a card.
    """
    j_card = Blueprint("j_card", __name__)
    logger: Logger = logger or NullLogger()

    @j_card.route("/j-card/<slug>", methods=["POST"])
    @require_auth
    def make_j_card(slug: str) -> Response:
        """
        Makes the J-card of a mixtape, as a PDF of one page.

        Takes JSON, all of it optional: ``to`` and ``from``, the names on the card; ``notes``,
        true to print the liner notes; ``paper``, "a4" or "letter". A POST, so that the names
        stay out of the logs a server keeps of the addresses asked for.

        Args:
            slug: The mixtape's slug.

        Returns:
            Response: The PDF. Its header ``X-J-Card-Notices`` names what the owner should know
            before printing: ``tracks`` or ``notes`` that are cut off, ``characters`` left out.
        """
        mixtape = mixtape_manager.get(slug)
        if not mixtape:
            abort(404, description="Mixtape not found")

        asked = request.get_json(silent=True)
        asked = asked if isinstance(asked, dict) else {}

        def name(key: str) -> str:
            value = asked.get(key)
            return value[:MAX_NAME_LENGTH] if isinstance(value, str) else ""

        paper = asked.get("paper")
        card = Card(
            title=mixtape.get("title") or "Mixtape",
            tracks=mixtape["tracks"],
            url=url_for("play.public_play", slug=slug, _external=True),
            cover=_cover_of(mixtape),
            side_b=mixtape.get("side_b"),
            notes=(mixtape.get("liner_notes") or "") if asked.get("notes") is True else "",
            to=name("to"),
            sender=name("from"),
            paper=paper if isinstance(paper, str) and paper in PAPERS else "a4",
        )
        try:
            pdf = draw_j_card(card)
        except Exception as e:
            logger.exception(f"J-card of {slug} could not be made: {e}")
            abort(500, description="Failed to make the J-card")

        response = send_file(
            io.BytesIO(pdf),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"{slug}-j-card.pdf",
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-J-Card-Notices"] = " ".join(card.notices)
        return response

    def _cover_of(mixtape: dict) -> Path:
        """The mixtape's cover, or the app's default cover without one."""
        if cover := mixtape.get("cover"):
            path = Path(current_app.config["COVER_DIR"]) / cover.split("/")[-1]
            if path.is_file():
                return path
        return Path(current_app.static_folder) / "images" / "default_cover.jpg"

    return j_card
