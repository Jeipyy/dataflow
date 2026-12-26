import io
import os

import pytest

from dataflow import create_app
from dataflow.etl.extract import MAX_BYTES


@pytest.fixture
def client(tmp_path):
    return create_app({"TESTING": True, "UPLOAD_DIR": tmp_path}).test_client()


def test_form_and_csrf(client, sample):
    assert "multipart/form-data" in client.get("/upload").text
    assert (
        client.post(
            "/upload", data={"file": (io.BytesIO(sample.read_bytes()), sample.name)}
        ).status_code
        == 400
    )
    assert client.post("/upload/confirm").status_code == 400
    assert client.post("/upload/cancel").status_code == 400
    assert client.get("/upload/confirm").status_code == 405
    assert client.get("/upload/result").status_code == 404


@pytest.mark.parametrize(
    "name,content,status",
    [
        ("none", None, 400),
        ("empty.csv", b"", 400),
        ("a.xls", b"x", 400),
        ("bad.csv", b"x,x\n1,2", 400),
        ("bad.csv", bytes([255]), 400),
        ("big.csv", b"a" * (MAX_BYTES + 1), 413),
        ("larger.csv", b"a" * (7 * 1024**2), 413),
        ("all.csv", b"sale_id,date,product,category,quantity,unit_price\n,,,,,\n", 422),
    ],
    ids=[
        "missing",
        "empty",
        "extension",
        "duplicate",
        "encoding",
        "file-limit",
        "http-limit",
        "invalid",
    ],
)
def test_rejected(client, tmp_path, token, name, content, status):
    data = {"csrf_token": token(client)}
    if content is not None:
        data["file"] = (io.BytesIO(content), name)
    response = client.post("/upload", data=data)
    assert response.status_code == status
    assert "Confirmar importación" not in response.text
    assert not list(tmp_path.iterdir())


def test_session_cancel_and_cleanup(client, tmp_path, token, preview, sample):
    response, form = preview(client, sample.read_bytes())
    assert "Válidas: 20" in response.text and "$2.000.000" in response.text
    assert len(list(tmp_path.iterdir())) == 1
    other = client.application.test_client()
    forged = dict(form, csrf_token=token(other))
    assert other.post("/upload/confirm", data=forged).status_code == 410
    assert other.post("/upload/cancel", data=forged).status_code == 410
    assert client.post("/upload/cancel", data=form).status_code == 303
    assert client.post("/upload/confirm", data=form).status_code == 410
    assert not list(tmp_path.iterdir())


def test_expired_or_modified(client, tmp_path, preview, sample):
    _, form = preview(client, sample.read_bytes())
    os.utime(next(tmp_path.iterdir()), (1, 1))
    assert client.post("/upload/confirm", data=form).status_code == 410
    _, form = preview(client, sample.read_bytes())
    next(tmp_path.iterdir()).write_bytes(b"altered")
    assert client.post("/upload/confirm", data=form).status_code == 410
    assert not list(tmp_path.iterdir())


def test_mixed_preview(client, preview, sample):
    response, _ = preview(client, sample.with_name("sales_invalid.csv").read_bytes())
    assert "Inválidas: 6" in response.text and "Incidencias (11)" in response.text
    assert "$113.000" in response.text and "La fecha no existe" in response.text


def test_multiple_files_rejected(client, token, sample):
    files = [(io.BytesIO(sample.read_bytes()), sample.name) for _ in range(2)]
    response = client.post("/upload", data={"csrf_token": token(client), "file": files})
    assert response.status_code == 400
    assert "un solo archivo" in response.text
