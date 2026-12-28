"""Build the user guide alone, as the help the app serves under /help/.

The image carries this build, so the help describes the version that runs and works offline.
It is the site of zensical.toml with only the user guide: its pages, the pictures, scripts and
stylesheets they use, and its part of the navigation, without tabs; the foot of each page says
which version of the app it belongs to. The project and developer pages stay on GitHub Pages:
a link from the guide to one of them goes to GitHub Pages. The build fails when a page would
load something from outside the app.

    uv run python build_help.py [--strict] [--version <version>] [<site_dir>]

The site goes to <site_dir>, ../help by default. Run from this folder.
"""

import argparse
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE / "docs"
# What the help holds: the user guide's pages, and the pictures, scripts and stylesheets.
PARTS = ("user", "images", "javascripts", "stylesheets")
GUIDE = "Getting Started"


def help_config(config: dict, docs_dir: Path, site_dir: Path, version: str) -> dict:
    """The site's configuration, for the help.

    Without tabs: the site's tabs are its guides, and the help holds one, so the tabs would be
    the user guide's groups, each showing only its own pages in the sidebar.

    Args:
        config: zensical.toml as read.
        docs_dir: The folder with the copy of the user guide.
        site_dir: The folder to build into.
        version: The version of the app, for the foot of each page.

    Returns:
        The configuration.
    """
    project = dict(config["project"])
    project["nav"] = next(item[GUIDE] for item in project["nav"] if GUIDE in item)
    project["docs_dir"] = docs_dir.name
    project["site_dir"] = site_dir.name
    project["site_description"] = "The Mixtape Society user guide"
    project["copyright"] = f"{project['copyright']} · version {version}"
    project.pop("site_url", None)
    project.pop("edit_uri", None)
    # With the address of the repository, the theme asks GitHub for its stars on each page.
    project.pop("repo_url", None)
    project.pop("repo_name", None)
    theme = dict(project.get("theme", {}))
    theme["features"] = [f for f in theme.get("features", []) if not f.startswith("navigation.tabs")]
    project["theme"] = theme
    # The API pages read the docstrings from src/; the help has none, but the plugin still
    # wants a path that exists: the repository, as in zensical.toml.
    plugins = json.loads(json.dumps(project.get("plugins", {})))
    handler = plugins.get("mkdocstrings", {}).get("handlers", {}).get("python")
    if handler is not None:
        handler["paths"] = [str(HERE.parent)]
    project["plugins"] = plugins
    return {**config, "project": project}


# A link in Markdown to another page: ](page.md), ](page.md#id).
_PAGE_LINK = re.compile(r"\]\((?!https?:|mailto:|#)([^)\s#]+\.md)(#[^)\s]*)?\)")


def online_links(text: str, page: str, config: dict) -> str:
    """A page's text, with each link to a page that is not in the help pointing to GitHub Pages.

    Args:
        text: The page's Markdown.
        page: Its path below docs/, such as ``user/creators/faq.md``.
        config: zensical.toml as read.

    Returns:
        The text; links within the help are kept as they are.
    """
    online = config["project"]["site_url"]
    directory_urls = config["project"].get("use_directory_urls", True)

    def replace(match: re.Match) -> str:
        target = posixpath.normpath(posixpath.join(posixpath.dirname(page), match.group(1)))
        if target.split("/")[0] in PARTS:
            return match.group(0)
        address = target.removesuffix(".md")
        if directory_urls:
            address = address.removesuffix("index") if address.endswith("/index") else address + "/"
        else:
            address += ".html"
        return f"]({online}{address}{match.group(2) or ''})"

    return _PAGE_LINK.sub(replace, text)


def to_toml(config: dict) -> str:
    """The configuration as TOML: a table per top-level key, everything in it inline.

    Args:
        config: The configuration.

    Returns:
        The TOML; JSON's strings, numbers and booleans are TOML's too.
    """

    def value(v) -> str:
        if isinstance(v, dict):
            return "{ " + ", ".join(f"{json.dumps(k)} = {value(x)}" for k, x in v.items()) + " }"
        if isinstance(v, list):
            return "[" + ", ".join(value(x) for x in v) + "]"
        return json.dumps(v)

    lines = []
    for table, items in config.items():
        lines.append(f"[{table}]")
        lines += [f"{json.dumps(k)} = {value(v)}" for k, v in items.items()]
    return "\n".join(lines) + "\n"


# What makes a page load something from outside: a script or stylesheet from another site, a
# font from Google, or the link to the repository, for which the theme asks GitHub.
_OUTSIDE = re.compile(
    r'<(?:script|link)[^>]+(?:src|href)="(?:https?:)?//[^"]+"|fonts\.googleapis|data-md-component="source"'
)


def outside_resources(site_dir: Path) -> list[str]:
    """The pages of the built help that would load something from outside.

    Args:
        site_dir: The built help.

    Returns:
        Each page with what it loads, such as ``user/x/index.html: <script src="https://…"``.
    """
    found = []
    for page in sorted(site_dir.rglob("*.html")):
        for match in sorted(set(_OUTSIDE.findall(page.read_text(encoding="utf-8")))):
            found.append(f"{page.relative_to(site_dir)}: {match}")
    return found


def build(site_dir: Path, version: str = "dev", strict: bool = False) -> None:
    """Build the help into a folder, from a copy of the user guide's pages.

    Args:
        site_dir: Where the help goes; what is there is replaced.
        version: The version of the app, for the foot of each page.
        strict: Fail on a warning, as the site's own build does.
    """
    config = tomllib.loads((HERE / "zensical.toml").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        docs_dir = Path(tmp) / "docs"
        for part in PARTS:
            shutil.copytree(DOCS / part, docs_dir / part)
        for page in docs_dir.rglob("*.md"):
            name = page.relative_to(docs_dir).as_posix()
            page.write_text(online_links(page.read_text(encoding="utf-8"), name, config), encoding="utf-8")
        # Zensical builds only into a folder within its project: here, then moved.
        built = Path(tmp) / "site"
        config_file = Path(tmp) / "zensical.toml"
        config_file.write_text(to_toml(help_config(config, docs_dir, built, version)), encoding="utf-8")
        command = [sys.executable, "-m", "zensical", "build", "--clean", "-f", str(config_file)]
        subprocess.run(command + (["--strict"] if strict else []), check=True, cwd=tmp)
        if found := outside_resources(built):
            raise SystemExit("The help would load from outside the app:\n" + "\n".join(found))
        shutil.rmtree(site_dir, ignore_errors=True)
        shutil.copytree(built, site_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the user guide as the app's help.")
    parser.add_argument("site_dir", nargs="?", type=Path, default=HERE.parent / "help")
    parser.add_argument("--version", default="dev")
    parser.add_argument("--strict", action="store_true")
    arguments = parser.parse_args()
    build(arguments.site_dir, arguments.version, arguments.strict)
