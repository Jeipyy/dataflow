from dataflow.etl.pipeline import process_sales_csv
from dataflow.etl.table import FIELDS
from dataflow.metrics import summarize


def test_sample(sample, sales):
    result = process_sales_csv(sample)
    assert result == process_sales_csv(sample)
    assert result.filename == sample.name and result.status == "ok"
    assert result.valid_rows == result.total_rows == 20
    assert not result.errors and result.metrics == summarize(sales)
    assert result.records[0]["line"] == 2


def test_mixed(tmp_path):
    path = tmp_path / "mix.csv"
    path.write_text(
        ",".join(FIELDS)
        + """
001,2026-02-30, ,Y,0,5
 001 ,2026-02-01,A  B,Y,1,5
001,2026-02-01,A B,Y,1,5
001,2026-02-01,A B,Y,1,6
001,2026-02-01,A B,Y,1,5
ABC,2026-01-01,NA,null,1,5
abc,2026-01-01,NA,null,1,5
short,1
long,2,3,4,5,6,7
""",
        encoding="utf8",
    )
    result = process_sales_csv(path)
    assert result.status == "partial"
    assert result.total_rows == 9 and result.valid_rows == 3
    assert result.invalid_rows == 3 and result.duplicate_rows == 2 and result.conflict_rows == 1
    assert [s["sale_id"] for s in result.records] == ["001", "ABC", "abc"]
    assert result.metrics["revenue"] == 15
    assert [e.code for e in result.errors] == [
        "calendar",
        "blank",
        "range",
        "duplicate",
        "conflict",
        "duplicate",
        "width",
        "width",
    ]
    assert result.errors[-1].sale_id == "long"


def test_all_invalid(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(",".join(FIELDS) + "\n,,,,,\n\n")
    result = process_sales_csv(path)
    assert result.total_rows == result.invalid_rows == 2
    assert result.status == "rejected" and result.metrics["revenue"] == 0
    assert len(result.errors) == 7 and not result.records
