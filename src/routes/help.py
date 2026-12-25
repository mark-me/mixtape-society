from pathlib import Path

from flask import Blueprint, abort, redirect, send_from_directory, url_for
from werkzeug.security import safe_join

ONLINE = "https://mark-me.github.io/mixtape-society/"

# The help is the user guide alone (docs-site/build_help.py), so it has no front page of its
# own: /help/ goes to the guide's first page.
HOME = "user/getting-started/"

# What the help buttons in the app link to: a page of the user guide, below docs-site/docs and
# without ".md", and the id of a section on it. The ids are set in the guides ({#id} after a
# heading), so rewording a heading does not break a link; tests/test_help.py checks each one.
HELP_TOPICS: dict[str, tuple[str, str | None]] = {
    "creators": ("user/creators/index", None),
    "recipients": ("user/recipients/index", None),
    "mixtapes": ("user/creators/index", None),
    "editor.search": ("user/creators/editor", "search"),
    "editor.tracks": ("user/creators/editor", "tracks"),
    "editor.cover": ("user/creators/editor", "cover"),
    "editor.copy": ("user/creators/editor", "copy"),
    "editor.liner-notes": ("user/creators/editor", "liner-notes"),
    "editor.background": ("user/creators/editor", "background"),
    "share": ("user/creators/sharing", "quick-share"),
    "share.withdraw": ("user/creators/sharing", "withdraw"),
    "share.gift": ("user/creators/sharing", "gift"),
    "share.embed": ("user/creators/sharing", "embed"),
    "share.j-card": ("user/creators/sharing", "j-card"),
    "collection.statistics": ("user/creators/collection-management", "statistics"),
    "collection.resync": ("user/creators/collection-management", "resync"),
    "collection.audio-cache": ("user/creators/collection-management", "audio-cache"),
    "indexing": ("user/creators/collection-management", "indexing"),
    "player": ("user/recipients/player", None),
    "player.quality": ("user/recipients/player", "quality"),
    "player.playlist": ("user/recipients/player", "playlist"),
    "backup": ("user/creators/backup", "backup"),
    "backup.restore": ("user/creators/backup", "restore"),
}


def help_url(topic: str) -> str:
    """The address of the help on a topic, within the app.

    Args:
        topic: One of HELP_TOPICS, such as "editor.liner-notes".

    Returns:
        str: The page in the help, with the section's anchor.

    Raises:
        KeyError: For a topic that is not in HELP_TOPICS, so a mistyped one fails at once.
    """
    page, anchor = HELP_TOPICS[topic]
    folder = page.removesuffix("index") if page.endswith("/index") else f"{page}/"
    url = url_for("help.page", path=folder)
    return f"{url}#{anchor}" if anchor else url


def create_help_blueprint(help_dir: Path) -> Blueprint:
    """
    Creates the Flask blueprint that serves the user guide as the app's help.

    The Docker image carries the built guide, so the help always belongs to the version
    that runs and works without internet. Where no built guide is found, such as a local
    run before `docs-site/build_help.py`, the help is taken from GitHub Pages instead.

    Args:
        help_dir: Directory holding the built user guide.

    Returns:
        Blueprint: The configured Flask blueprint for the help pages.
    """
    help_pages = Blueprint("help", __name__)
    help_dir = Path(help_dir)

    # A global, not a context processor: the help_button macro (templates/_help.html) is
    # imported, and imported templates do not see the context.
    help_pages.record_once(lambda state: state.app.jinja_env.globals.update(help_url=help_url))

    @help_pages.route("/", defaults={"path": ""})
    @help_pages.route("/<path:path>")
    def page(path: str):
        """
        Serves a page of the help, from the built site or else from GitHub Pages.

        Args:
            path: The page, relative to the root of the help.

        Returns:
            Response: The requested file, or a redirect.
        """
        if not (help_dir / HOME / "index.html").is_file():
            return redirect(ONLINE + path)
        if path in ("", "index.html"):
            return redirect(url_for("help.page", path=HOME))
        if path.endswith("/"):
            path += "index.html"
        elif (inside := safe_join(str(help_dir), path)) is None:
            # Outside the site: not even whether it exists is told
            abort(404)
        elif Path(inside).is_dir():
            return redirect(url_for("help.page", path=f"{path}/"))
        elif path.endswith(".html") and not Path(inside).is_file():
            # An address from before each page was a folder, such as user/creators/editor.html
            folder = path.removesuffix(".html").removesuffix("index")
            folder = folder if folder.endswith("/") else f"{folder}/"
            if (help_dir / folder / "index.html").is_file():
                return redirect(url_for("help.page", path=folder))
        return send_from_directory(help_dir, path)

    return help_pages
