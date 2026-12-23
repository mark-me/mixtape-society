"""The editor's own routes never take the address of a mixtape, whatever its title."""

import os
import re
from pathlib import Path

import pytest

MIXTAPES = Path(os.environ["DATA_ROOT"]) / "mixtapes"


@pytest.mark.parametrize("title", ["Search", "Preferences", "Save", "Progress", "Gift preferences"])
def test_a_mixtape_named_as_a_route_opens_in_the_editor(owner, title):
    saved = owner.post("/editor/save", json={"title": title, "tracks": [{"path": "a.mp3"}]}).get_json()
    try:
        response = owner.get(saved["url"])

        assert response.status_code == 200
        assert f'"title": "{title}"' in response.get_data(as_text=True)
    finally:
        (MIXTAPES / f"{saved['slug']}.json").unlink(missing_ok=True)


def test_no_page_of_the_editor_has_a_name_a_slug_can_have(app):
    names = [
        rule.rule.removeprefix("/editor/")
        for rule in app.url_map.iter_rules()
        if rule.rule.startswith("/editor/") and "GET" in rule.methods
    ]

    assert "search_library" in names
    assert [name for name in names if re.fullmatch(r"[a-z0-9-]+", name)] == []
