from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv


def test_dashboard(web_client, db, sample):
    assert "Todavía no hay ventas" in web_client.get("/dashboard").text
    save_import(db, process_sales_csv(sample))
    page = web_client.get("/", follow_redirects=True)
    assert page.status_code == 200
    for value in [
        "$2.000.000",
        "$100.000",
        "$670.000",
        "$450.000",
        "Mouse Inalámbrico",
        "Monitor 24 pulgadas",
        "2026-02",
        "$757.000",
        sample.name,
    ]:
        assert value in page.text
    page = web_client.get("/dashboard?category=Monitores&start=2026-02-01&end=2026-02-28")
    assert "$220.000" in page.text and "2026-01" not in page.text
    assert "Monitor 24 pulgadas" not in page.text and "Mouse Inalámbrico" not in page.text
    assert "No hay ventas" in web_client.get("/dashboard?start=2027-01-01").text
