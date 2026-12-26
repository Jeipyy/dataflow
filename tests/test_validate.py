from copy import deepcopy
from datetime import date

import pytest

from dataflow.etl.extract import SourceRow, extract
from dataflow.etl.transform import add_amounts, transform
from dataflow.etl.validate import validate


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("date", "2026-02-29", "calendar"),
        ("date", "20260101", "format"),
        ("quantity", "-1", "integer"),
        ("quantity", "0", "range"),
        ("quantity", "2.0", "integer"),
        ("quantity", "01", "integer"),
        ("quantity", "1_000", "integer"),
        ("quantity", "1000001", "range"),
        ("unit_price", "100000001", "range"),
        ("unit_price", "9" * 5000, "range"),
        ("unit_price", "$100", "integer"),
        ("unit_price", "1.500", "integer"),
        ("unit_price", "0", "range"),
        ("unit_price", "-2", "integer"),
        ("unit_price", "+2", "integer"),
        ("sale_id", "x" * 65, "length"),
        ("sale_id", " ", "blank"),
        ("category", None, "missing"),
        ("product", "a\x00b", "nul"),
        ("category", "", "empty"),
    ],
)
def test_invalid(raw, field, value, code):
    row = SourceRow(4, 8, {**raw[0], field: value}, 6)
    (error,) = validate(row)
    assert (error.record, error.line, error.field, error.code) == (4, 8, field, code)


def test_normalization(raw):
    fields = dict(
        raw[0],
        sale_id=" 001 ",
        product=" Árbol   azul ",
        date="2024-02-29",
        category=" Óptica  nueva ",
        quantity=" 3 ",
    )
    row = SourceRow(2, 4, fields, 6)
    before = deepcopy(row)
    assert not validate(row)
    sale = transform(row)
    assert sale["product"] == "Árbol azul" and sale["category"] == "Óptica nueva"
    assert sale["sale_id"] == "001" and sale["date"] == date(2024, 2, 29)
    assert add_amounts([sale])[0]["amount"] == 45000
    assert "amount" not in sale and row == before


def test_equivalence(sample, sales):
    rows = extract(sample)
    assert not any(validate(r) for r in rows)
    results = add_amounts([transform(r) for r in rows])
    for actual, expected in zip(results, sales, strict=True):
        assert expected.items() <= actual.items()
        assert actual["amount"] == expected["quantity"] * expected["unit_price"]
