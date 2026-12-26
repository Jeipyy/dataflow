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
