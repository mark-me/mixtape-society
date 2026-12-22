"""Keep the site's old addresses working, after the site was built.

Until version 1.0.0 each page was a file, such as user/creators/editor.html, and the developer
pages were under development/. Now each page is a folder, such as user/creators/editor/, and
those pages are under developer/. Links to the old addresses are in issues, release notes and
bookmarks, so each old address gets a small page that sends the reader on, with the section
of the page they asked for.

    uv run python old_addresses.py [<site_dir>]

<site_dir> is site by default. Run from this folder, after zensical build.
"""

import argparse
import html
import posixpath
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The folder the developer pages were in, and the one they are in now.
RENAMED = ("development/", "developer/")

_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>This page has moved</title>
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}" + location.hash);</script>
</head>
<body>
<p>This page has moved to <a href="{target}">{target}</a>.</p>
</body>
</html>
"""


def old_addresses(site_dir: Path) -> dict[str, str]:
    """The old address of each page, and where it is now.

    Args:
        site_dir: The built site.

    Returns:
        Each old address, such as ``development/intro.html``, with the page it goes to, such
        as ``developer/intro/``; both relative to the site's root.
    """
    moved = {}
    for index in sorted(site_dir.rglob("index.html")):
        folder = index.parent.relative_to(site_dir).as_posix()
        if folder == ".":
            continue
        page = f"{folder}/"
        olds = [f"{folder}.html"]
        if page.startswith(RENAMED[1]):
            before = RENAMED[0] + page.removeprefix(RENAMED[1])
            olds += [f"{before.removesuffix('/')}.html", f"{before}index.html"]
        for old in olds:
            if not (site_dir / old).exists():
                moved[old] = page
    return moved


def write(site_dir: Path) -> int:
    """Write a page for each old address into the built site.

    Args:
        site_dir: The built site.

    Returns:
        How many pages were written.
    """
    moved = old_addresses(site_dir)
    for old, page in moved.items():
        target = posixpath.relpath(page, posixpath.dirname(old) or ".") + "/"
        file = site_dir / old
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(_PAGE.format(target=html.escape(target, quote=True)), encoding="utf-8")
    return len(moved)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Keep the site's old addresses working.")
    parser.add_argument("site_dir", nargs="?", type=Path, default=HERE / "site")
    print(f"{write(parser.parse_args().site_dir)} old addresses kept")
