from datetime import date

from dataflow.database import queries
from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv


def test_analytics(db, sample):
    assert not any(queries.totals(db).values())
    assert queries.monthly_revenue(db) == {}
    assert (
        queries.product_units(db)
        == queries.product_revenue(db)
        == queries.category_revenue(db)
        == []
    )
    result = process_sales_csv(sample)
    save_import(db, result)
    metrics = result.metrics
    totals = queries.totals(db)
    assert totals == {key: metrics[key] for key in totals}
    assert queries.product_units(db) == metrics["product_units"]
    assert queries.product_revenue(db) == metrics["product_revenue"]
    assert queries.category_revenue(db) == metrics["category_revenue"]
    assert queries.monthly_revenue(db) == metrics["monthly_revenue"]
    rows = queries.sales_between(db, date(2026, 1, 5), date(2026, 1, 7))
    assert [s["sale_id"] for s in rows] == ["S001", "S002", "S003"]
    assert rows[0]["filename"] == sample.name


def test_wide_product(db, tmp_path):
    path = tmp_path / "large.csv"
    path.write_text(
        "sale_id,date,product,category,quantity,unit_price\n"
        "01,2024-02-29,NA,Example,1000000,100000000\n"
    )
    save_import(db, process_sales_csv(path))
    assert queries.totals(db)["revenue"] == 10**14
    assert queries.product_revenue(db) == [("NA", 10**14)]
