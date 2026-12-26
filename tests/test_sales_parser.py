from copy import deepcopy
from datetime import date

import pytest

from dataflow.sales_parser import parse_sale, parse_sales


def test_conversion(raw):
    before = deepcopy(raw)
    sales = parse_sales(raw)
    assert (
        sales[0]
        == parse_sale(raw[0])
        == {
            "sale_id": "S001",
            "date": date(2026, 1, 5),
            "product": "Mouse Inalámbrico",
            "category": "Periféricos",
            "quantity": 3,
            "unit_price": 15000,
        }
    )
    assert len(sales) == 20 and sales[-1]["sale_id"] == "S020"
    assert sales[-1]["date"] == date(2026, 3, 30)
    assert (sales[-1]["date"] - sales[0]["date"]).days == 84
    for row, sale in zip(raw, sales):
        assert row is not sale
        assert [type(v) for v in sale.values()] == [str, date, str, str, int, int]
        assert {k: str(v) for k, v in sale.items()} == row
    sales[0]["quantity"] = 99
    assert raw == before and parse_sales([]) == []


@pytest.mark.parametrize(
    "field,value,error",
    [
        ("date", "2026-02-30", ValueError),
        ("quantity", "abc", ValueError),
        ("unit_price", "x", ValueError),
        ("product", None, TypeError),
        (None, ["extra"], ValueError),
    ],
)
def test_bad_input(raw, field, value, error):
    with pytest.raises(error):
        parse_sales([raw[0], {**raw[1], field: value}])


def test_missing_key():
    with pytest.raises(KeyError):
        parse_sale({})


@pytest.mark.parametrize("quantity", ["0", "-2"])
def test_conversion_only(raw, quantity):
    assert parse_sale(dict(raw[0], quantity=quantity))["quantity"] == int(quantity)
