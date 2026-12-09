"""Tests for what the documentation build does not check itself."""

import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SITE = ROOT / "docs-site"
DOCS = SITE / "docs"


def _pages(entries) -> list[str]:
    found = []
    for entry in entries:
        if isinstance(entry, str):
            found.append(entry)
        else:
            for value in entry.values():
                found += _pages(value) if isinstance(value, list) else [value]
    return found


def test_the_navigation_names_every_page_and_only_pages_that_exist():
    config = tomllib.loads((SITE / "zensical.toml").read_text(encoding="utf-8"))

    on_disk = sorted(page.relative_to(DOCS).as_posix() for page in DOCS.rglob("*.md"))

    assert sorted(_pages(config["project"]["nav"])) == on_disk


def test_every_image_on_a_page_exists():
    missing = []
    for page in DOCS.rglob("*.md"):
        text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
        text = re.sub(r"`[^`\n]*`", "", text)
        for target in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", text):
            if not re.match(r"[a-z]+:", target) and not (page.parent / target).is_file():
                missing.append(f"{page.relative_to(DOCS)}: {target}")

    assert missing == []


def test_the_help_needs_nothing_from_the_internet():
    config = tomllib.loads((SITE / "zensical.toml").read_text(encoding="utf-8"))["project"]
    stylesheet = DOCS / "stylesheets" / "extra.css"

    assert config["theme"]["font"] is False
    assert all((DOCS / script).is_file() for script in config["extra_javascript"])
    assert "javascripts/vendor/mermaid.min.js" in config["extra_javascript"]
    fonts = re.findall(r'url\("([^"]+)"\)', stylesheet.read_text(encoding="utf-8"))
    assert fonts
    assert all((stylesheet.parent / font).is_file() for font in fonts)


def test_the_image_puts_its_version_at_the_foot_of_the_help(tmp_path):
    # The Dockerfile edits the copyright line of zensical.toml before it builds the help; this runs
    # that same command on a copy, so a reworded line that it no longer matches fails here
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("bash is not installed")
    dockerfile = (ROOT / "docker" / "Dockerfile").read_text()
    edit = re.search(r"&& (sed -i .*? zensical\.toml) \\\n", dockerfile)
    assert edit, "the sed command on zensical.toml was not found in the Dockerfile"
    shutil.copy(SITE / "zensical.toml", tmp_path / "zensical.toml")

    subprocess.run([bash, "-c", edit.group(1)], cwd=tmp_path, env={"APP_VERSION": "0.9.5+test.1"}, check=True)

    copyright = tomllib.loads((tmp_path / "zensical.toml").read_text())["project"]["copyright"]
    original = tomllib.loads((SITE / "zensical.toml").read_text())["project"]["copyright"]
    assert copyright == f"{original} · version 0.9.5+test.1"
