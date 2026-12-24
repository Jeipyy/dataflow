from copy import deepcopy

import pytest

from dataflow.etl.table import MAX_PRICE, MAX_QUANTITY, MAX_ROWS, sales_frame
from dataflow.metrics import revenue_by_category, total_revenue


def test_table(sales):
    original = deepcopy(sales)
    frame = sales_frame(sales)
    assert frame["amount"].sum() == total_revenue(sales)
    assert frame.groupby("category")["amount"].sum().to_dict() == revenue_by_category(sales)
    assert frame.drop(columns="amount").to_dict("records") == original == sales
    assert sales_frame([]).empty


def test_literal_text(sales):
    sale = dict(sales[0], sale_id="001", product="NA", category="null")
    assert sales_frame([sale]).drop(columns="amount").to_dict("records") == [sale]


def test_limits(sales):
    sale = dict(sales[0], quantity=MAX_QUANTITY, unit_price=MAX_PRICE)
    assert sales_frame([sale] * MAX_ROWS)["amount"].sum() == 5 * 10**18
    with pytest.raises(ValueError):
        sales_frame([dict(sale, unit_price=MAX_PRICE + 1)])
    with pytest.raises(ValueError):
        sales_frame([sale] * (MAX_ROWS + 1))
