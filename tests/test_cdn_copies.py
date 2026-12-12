"""The browser tests answer the pages' CDN requests from copies: they must be the files asked for."""

import base64
import hashlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
COPIES = ROOT / "tests" / "browser" / "cdn"
CDN = r"https://(?:cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/[^\"'\s)]+"


def _copy(url: str) -> Path:
    return COPIES / url.split("://", 1)[1].split("?", 1)[0]


def _asked_for() -> set[str]:
    sources = [*(ROOT / "src" / "templates").rglob("*.html"), ROOT / "src" / "service-worker.js"]
    return {url for source in sources for url in re.findall(CDN, source.read_text(encoding="utf-8"))}


def _integrity() -> list[tuple[str, str, str]]:
    found = []
    for template in (ROOT / "src" / "templates").rglob("*.html"):
        for tag in re.findall(r"<(?:script|link)\b[^>]*>", template.read_text(encoding="utf-8"), flags=re.IGNORECASE):
            url = re.search(r'(?:src|href)="(https://[^"]+)"', tag, flags=re.IGNORECASE)
            integrity = re.search(r'integrity="(sha\d+)-([^"]+)"', tag, flags=re.IGNORECASE)
            if url and integrity:
                found.append((url.group(1), integrity.group(1), integrity.group(2)))
    return found


def test_every_cdn_file_the_app_asks_for_has_a_copy():
    asked = _asked_for()

    assert asked
    assert [url for url in sorted(asked) if not _copy(url).is_file()] == []


@pytest.mark.parametrize("url, algorithm, digest", _integrity())
def test_a_copy_is_the_file_its_page_trusts(url, algorithm, digest):
    data = _copy(url).read_bytes()

    assert base64.b64encode(hashlib.new(algorithm, data).digest()).decode() == digest


def test_the_icon_fonts_have_copies():
    css = COPIES / "cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css"
    fonts = re.findall(r'url\("?(?:\./)?(fonts/[^")?]+)', css.read_text(encoding="utf-8"))

    assert fonts
    assert [font for font in fonts if not (css.parent / font).is_file()] == []
