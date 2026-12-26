"""Compare the demo's reference journeys with PostgreSQL queries and persistence."""

from datetime import date

from dataflow.database import queries
from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv
from scripts.build_public_demo import ROOT, datasets


def test_demo_matches_postgres(db):
    examples = datasets()
    demo = examples["demo"]

    def save(item):
        return save_import(db, process_sales_csv(ROOT / "data/sample" / item["filename"]))

    assert save(demo).inserted_rows == 1000
    metrics = demo["metrics"]
    assert queries.monthly_revenue(db) == metrics["monthly_revenue"]
    assert queries.category_revenue(db) == metrics["category_revenue"]
    assert queries.product_units(db) == metrics["product_units"]
    assert queries.product_revenue(db) == metrics["product_revenue"]

    def check(filters, expected):
        totals = queries.totals(db, filters)
        assert (totals["sales"], totals["units"], totals["revenue"]) == expected

    check(queries.Filters(), (1000, 2350, 106510000))
    check(queries.Filters(category="Monitores"), (147, 185, 31250000))
    check(queries.Filters(date(2026, 2, 1), date(2026, 2, 28), "Monitores"), (3, 5, 750000))
    check(queries.Filters(date(2026, 12, 2), date(2026, 12, 31)), (124, 298, 13725000))
    assert save(examples["invalid"]).inserted_rows == 3
    assert len(save(examples["invalid"]).existing_ids) == 3
    check(queries.Filters(), (1003, 2354, 106623000))
