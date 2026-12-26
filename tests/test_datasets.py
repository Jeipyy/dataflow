from dataflow.etl.pipeline import process_sales_csv
from scripts.generate_demo_data import generate


def test_reproducible(sample, tmp_path):
    demo = sample.with_name("sales_demo.csv")
    generated = tmp_path / "copy.csv"
    generate(generated)
    assert generated.read_bytes() == demo.read_bytes()
    result = process_sales_csv(demo)
    assert result.valid_rows == result.total_rows == 1000
    assert len(result.metrics["monthly_revenue"]) == 12
    assert all(s["sale_id"].startswith("D") for s in result.records)


def test_invalid_sample(sample):
    r = process_sales_csv(sample.with_name("sales_invalid.csv"))
    assert (r.total_rows, r.valid_rows, r.invalid_rows, r.duplicate_rows, r.conflict_rows) == (
        12,
        3,
        6,
        2,
        1,
    )
    assert r.metrics["revenue"] == 113000
