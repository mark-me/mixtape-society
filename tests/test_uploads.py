"""Tests for the upload limits: a request too large for its route is refused before it is read."""

import base64
import io
import json
import zipfile

from PIL import Image

import mixtape_manager.mixtape_manager as mixtape_module
from mixtape_manager import MixtapeManager

RESTORE = "browse_mixtapes.restore"


def _png_data_url(size: tuple[int, int]) -> str:
    out = io.BytesIO()
    Image.new("RGB", size, "blue").save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def _backup() -> io.BytesIO:
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("backup.json", json.dumps({"format": "mixtape-society-backup", "version": 1}))
        zf.writestr("mixtapes/upload-limit.json", json.dumps({"title": "Upload limit", "tracks": []}))
    archive.seek(0)
    return archive


def test_the_app_has_an_upload_limit(app):
    assert app.config["MAX_CONTENT_LENGTH"] == 64 * 1024 * 1024


def test_a_save_too_large_is_refused_before_it_is_read(owner, app, monkeypatch):
    monkeypatch.setitem(app.config, "MAX_CONTENT_LENGTH", 2 * 1024 * 1024)

    response = owner.post("/editor/save", json={"title": "Big", "tracks": [{"path": "x" * 3 * 1024 * 1024}]})

    assert response.status_code == 413
    assert response.get_json() == {"error": "The upload is too large: the app takes at most 2 MB"}


def test_the_limit_comes_before_the_login(client, app, monkeypatch):
    monkeypatch.setitem(app.config, "MAX_CONTENT_LENGTH", 1000)

    response = client.post("/editor/save", data=b"x" * 2000, content_type="application/octet-stream")

    assert response.status_code == 413
    assert response.mimetype == "text/plain"


def test_a_backup_may_be_larger_than_the_app_limit(owner, app, monkeypatch):
    monkeypatch.setitem(app.config, "MAX_CONTENT_LENGTH", 100)
    try:
        response = owner.post(
            "/mixtapes/backup/restore", data={"backup": (_backup(), "backup.zip")}, follow_redirects=True
        )

        assert response.status_code == 200
        assert "Restored 1 mixtape:</strong> Upload limit" in response.get_data(as_text=True)
    finally:
        (app.config["MIXTAPE_DIR"] / "upload-limit.json").unlink(missing_ok=True)


def test_a_backup_too_large_is_shown_on_the_browse_page(owner, app, monkeypatch):
    monkeypatch.setattr(app.view_functions[RESTORE], "max_upload_bytes", 100)

    response = owner.post(
        "/mixtapes/backup/restore", data={"backup": (_backup(), "backup.zip")}, follow_redirects=True
    )

    assert response.status_code == 200
    assert "This backup is larger than the app accepts" in response.get_data(as_text=True)
    assert not (app.config["MIXTAPE_DIR"] / "upload-limit.json").exists()


def test_a_cover_with_too_many_pixels_is_not_decoded(tmp_path, monkeypatch):
    manager = MixtapeManager(path_mixtapes=tmp_path / "mixtapes", collection=None)
    monkeypatch.setattr(mixtape_module, "MAX_COVER_PIXELS", 30 * 30)

    assert manager._process_cover(_png_data_url((40, 40)), "too-big") is None
    assert not (manager.path_cover / "too-big.jpg").exists()
    assert manager._process_cover(_png_data_url((30, 30)), "fits") == "covers/fits.jpg"
