import csv
import io

import pytest

from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv
from dataflow.web.export import safe_text


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@", "\t", "\r", "\n", "  =", "\ufeff", "\x01", "＠"])
def test_formula(prefix):
    assert safe_text(prefix + "1") == "'" + prefix + "1"
    assert safe_text("A-B") == "A-B"


def rows(client, query=""):
    response = client.get("/sales/export.csv" + query)
    assert response.status_code == 200
    assert response.headers["Content-Disposition"] == "attachment; filename=dataflow-ventas.csv"
    assert response.cache_control.no_store
    return list(csv.DictReader(io.StringIO(response.text)))


def test_export(web_client, db, sample):
    assert not rows(web_client)
    save_import(db, process_sales_csv(sample))
    result = rows(web_client, "?page=2&size=10&sort=date_asc")
    assert len(result) == 20 and result[0]["sale_id"] == "S001"
    assert result[0]["product"] == "Mouse Inalámbrico"
    assert [r["sale_id"] for r in rows(web_client, "?category=Monitores&start=2026-02-01"
                                      "&end=2026-02-28&q=s008")] == ["S008"]
    db.execute("""UPDATE sales SET product='=1,"a"', category='@test', sale_id='-id'
                  WHERE sale_id='S001'""")
    row = rows(web_client, "?q=-id")[0]
    assert (row["sale_id"], row["product"], row["category"]) == ("'-id", "'=1,\"a\"", "'@test")
    assert db.execute("SELECT category FROM sales WHERE sale_id='-id'").fetchone()[0] == "@test"
    for query in ("?sort=invalid", "?start=no", "?q=%00"):
        assert web_client.get("/sales/export.csv" + query).status_code == 400
