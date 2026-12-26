import pytest

from dataflow.database.repository import import_history


def test_confirmation(web_client, db, preview, sample, tmp_path):
    body = sample.read_bytes().replace(b"Cable HDMI", b"<script>alert(1)</script>")
    page, form = preview(web_client, body)
    assert not import_history(db)
    assert "&lt;script&gt;" in page.text and "<script>" not in page.text
    assert "S001" not in web_client.get_cookie("session").value
    form["quantity"] = "1000"
    response = web_client.post("/upload/confirm", data=form)
    assert response.status_code == 303
    assert "Insertadas: 20" in web_client.get(response.location).text
    assert web_client.post("/upload/confirm", data=form).status_code == 410
    assert len(import_history(db)) == 1
    assert db.execute("SELECT sum(quantity) FROM sales").fetchone()[0] == 48
    assert not list(tmp_path.iterdir())
    assert "&lt;script&gt;" in web_client.get("/dashboard").text
    _, form = preview(web_client, sample.read_bytes())
    receipt = web_client.post("/upload/confirm", data=form, follow_redirects=True)
    assert "Existentes: 17" in receipt.text and "Conflictos en la base: 3" in receipt.text
    assert len(import_history(db)) == 2


@pytest.mark.parametrize("source", ["sales_sample.csv", "sales_invalid.csv", "sales_demo.csv"])
def test_two_concurrent_confirmations(web_client, db, preview, sample, tmp_path, source):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    _, form = preview(web_client, sample.with_name(source).read_bytes())
    cookie = web_client.get_cookie("session")
    ready = Barrier(2, timeout=10)

    def submit():
        client = web_client.application.test_client()
        client.set_cookie("session", cookie.value)
        ready.wait()
        return client.post("/upload/confirm", data=form).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(submit) for _ in range(2)]
        assert sorted(f.result() for f in futures) == [303, 410]
    assert len(import_history(db)) == 1
    assert not list(tmp_path.iterdir())


def test_partial_and_rejected(web_client, db, sample, preview, token):
    import io

    mixed = sample.with_name("sales_invalid.csv").read_bytes()
    page, form = preview(web_client, mixed)
    assert "Válidas: 3" in page.text
    response = web_client.post("/upload/confirm", data=form, follow_redirects=True)
    assert "Insertadas: 3" in response.text and "Inválidas: 6" in response.text
    assert "$37.666,67" in web_client.get("/dashboard").text
    rejected = mixed.splitlines()[0] + b"\n,,,,,\n"
    csrf = token(web_client)
    result = web_client.post("/upload", data={
        "csrf_token": csrf, "file": (io.BytesIO(rejected), "bad.csv")
    })
    assert result.status_code == 422
    assert web_client.post("/upload/confirm", data=form).status_code == 410
    assert len(import_history(db)) == 1
