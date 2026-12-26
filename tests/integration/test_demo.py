from psycopg import sql

from dataflow.database.queries import totals
from scripts.demo import load_demo


def test_demo_database(db, web_client, monkeypatch):
    namespace = db.execute("SELECT current_schema()").fetchone()[0] + "_demo"
    db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(namespace)))
    db.execute("SELECT set_config('search_path', %s, false)", (namespace,))
    assert load_demo(db).inserted_rows == 1000
    assert totals(db) == {
        "sales": 1000,
        "units": 2350,
        "revenue": 106510000,
        "average_ticket": 106510,
        "products": 10,
        "categories": 5,
    }
    monkeypatch.setenv("PGOPTIONS", "-c search_path=" + namespace)
    page = web_client.get("/dashboard")
    assert page.status_code == 200
    for value in ("$106.510.000", ">$106.510<", ">2350<", ">1000<"):
        assert value in page.text
