import io
import os
from pathlib import Path

import pytest

from dataflow import create_app
from dataflow.config import settings


@pytest.mark.parametrize(
    "name,value",
    [
        ("UPLOAD_TTL", "0"),
        ("UPLOAD_TTL", "-5"),
        ("MAX_CONTENT_LENGTH", "bad-input"),
        ("MAX_CONTENT_LENGTH", "0"),
        ("SECRET_KEY", "  "),
    ],
)
def test_invalid_settings(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name) as exc:
        settings()
    assert "bad-input" not in str(exc.value)


def test_local_security_headers(tmp_path):
    client = create_app({"UPLOAD_DIR": tmp_path}).test_client()
    response = client.get("/upload")
    assert response.cache_control.no_store
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    cookie = client.get_cookie("session")
    assert cookie.http_only and cookie.same_site == "Lax"
    assert client.get("/dashboard", base_url="http://invalid.example").status_code == 400


def test_upload_outside_static(token, sample, tmp_path):
    client = create_app({"UPLOAD_DIR": tmp_path}).test_client()
    csrf = token(client)
    client.application.config["UPLOAD_DIR"] = Path(client.application.static_folder)
    page = client.post(
        "/upload", data={"csrf_token": csrf, "file": (io.BytesIO(sample.read_bytes()), "a.csv")}
    )
    assert page.status_code == 500
    assert "Public upload directory" not in page.text


def test_unexpected_extra_file(token, sample, tmp_path):
    client = create_app({"UPLOAD_DIR": tmp_path}).test_client()
    response = client.post(
        "/upload",
        data={
            "csrf_token": token(client),
            "file": (io.BytesIO(sample.read_bytes()), "sales.csv"),
            "extra": (io.BytesIO(b"test"), "second.csv"),
        },
    )
    assert response.status_code == 400
    assert not list(tmp_path.iterdir())


def test_preview_replacement(tmp_path, sample, preview):
    client = create_app({"UPLOAD_DIR": tmp_path}).test_client()
    _, old = preview(client, sample.read_bytes())
    previous = next(tmp_path.iterdir())
    page, current = preview(client, sample.read_bytes())
    assert not previous.exists()
    assert page.cache_control.no_store
    if os.name == "posix":
        assert next(tmp_path.iterdir()).stat().st_mode & 0o077 == 0
    assert client.post("/upload/confirm", data=old).status_code == 410
    assert client.post("/upload/cancel", data=current).status_code == 303
    assert not list(tmp_path.iterdir())
