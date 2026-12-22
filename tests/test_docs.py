"""Tests for what the documentation build does not check itself."""

import importlib.util
import re
import tomllib
from pathlib import Path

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


def _build_help():
    spec = importlib.util.spec_from_file_location("build_help", SITE / "build_help.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_help_is_the_user_guide_with_its_version_at_the_foot(tmp_path):
    build_help = _build_help()
    config = tomllib.loads((SITE / "zensical.toml").read_text(encoding="utf-8"))

    project = build_help.help_config(config, tmp_path / "docs", tmp_path / "site", "1.2.0+test.1")["project"]

    assert project["copyright"] == f"{config['project']['copyright']} · version 1.2.0+test.1"
    assert all(page.startswith("user/") for page in _pages(project["nav"]))
    assert not any(feature.startswith("navigation.tabs") for feature in project["theme"]["features"])
    assert "site_url" not in project


def test_a_link_from_the_help_to_a_page_outside_it_goes_to_github_pages():
    build_help = _build_help()
    config = tomllib.loads((SITE / "zensical.toml").read_text(encoding="utf-8"))
    online = config["project"]["site_url"]
    text = "[a](../../project/decisions.md#d15) [b](editor.md#tracks) [c](https://example.org/x.md)"

    result = build_help.online_links(text, "user/creators/faq.md", config)

    assert f"[a]({online}project/decisions" in result
    assert "#d15)" in result
    assert "[b](editor.md#tracks)" in result
    assert "[c](https://example.org/x.md)" in result


def test_the_help_starts_at_the_first_page_of_the_guide():
    from routes.help import HOME

    config = tomllib.loads((SITE / "zensical.toml").read_text(encoding="utf-8"))
    first = _pages(_build_help().help_config(config, DOCS, SITE, "dev")["project"]["nav"])[0]

    assert HOME == first.removesuffix(".md") + "/"


# Set by the image or for development, not by who runs the app (developer/stability.md).
_NOT_A_SETTING = {"APP_VERSION", "HELP_DIR", "FLASK_DEBUG"}


def test_every_environment_variable_the_app_reads_is_described():
    read = set()
    for source in (ROOT / "src").rglob("*.py"):
        code = source.read_text(encoding="utf-8")
        read |= set(re.findall(r"""environ(?:\.get)?[(\[]\s*["']([A-Z][A-Z0-9_]+)["']""", code))
        read |= set(re.findall(r"""getenv\(\s*["']([A-Z][A-Z0-9_]+)["']""", code))
    configuration = (DOCS / "developer" / "configuration.md").read_text(encoding="utf-8")
    installation = (DOCS / "user" / "creators" / "installation.md").read_text(encoding="utf-8")

    assert {"MUSIC_ROOT", "DATA_ROOT", "PASSWORD"} <= read, "the pattern no longer matches the code"
    assert sorted(name for name in read if f"`{name}`" not in configuration) == []
    assert sorted(name for name in read - _NOT_A_SETTING if f"`{name}`" not in installation) == []


def test_an_old_address_of_the_site_goes_to_its_page(tmp_path):
    spec = importlib.util.spec_from_file_location("old_addresses", SITE / "old_addresses.py")
    old_addresses = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old_addresses)
    for page in ("user/creators/editor", "user/creators", "developer/intro"):
        (tmp_path / page).mkdir(parents=True, exist_ok=True)
        (tmp_path / page / "index.html").write_text("page")
    (tmp_path / "index.html").write_text("home")

    old_addresses.write(tmp_path)

    assert 'url=editor/"' in (tmp_path / "user" / "creators" / "editor.html").read_text()
    assert 'url=../developer/intro/"' in (tmp_path / "development" / "intro.html").read_text()
    assert (tmp_path / "user" / "creators" / "index.html").read_text() == "page"
    assert (tmp_path / "index.html").read_text() == "home"


def test_the_home_page_opens_with_the_banner_of_the_readme():
    # The site cannot reach outside its own folder, so it has a copy: a new banner goes to both.
    assert (DOCS / "images" / "banner.png").read_bytes() == (ROOT / "assets" / "banner@2x.png").read_bytes()
    page = re.sub(r"\A---\n.*?\n---\n", "", (DOCS / "index.md").read_text(encoding="utf-8"), flags=re.S)
    heading, first, *_ = [line for line in page.splitlines() if line.strip()]
    # The heading is hidden, as the picture holds the title; the picture is what follows it at once.
    assert re.fullmatch(r"# Mixtape Society \{ [^}]*\.home-title\b[^}]*\}", heading), heading
    assert re.fullmatch(r"!\[[^\]]+\]\(images/banner\.png\)\{ [^}]*\.home-banner\b[^}]*\}", first), first
