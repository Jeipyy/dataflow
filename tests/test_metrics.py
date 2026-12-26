from copy import deepcopy
from datetime import date
from decimal import Decimal

from dataflow import metrics


def test_reference(sales):
    before = deepcopy(sales)
    result = metrics.summarize(sales)
    assert sales == before
    assert [result[k] for k in ("sales", "units", "products", "categories")] == [20, 48, 10, 5]
    assert result["revenue"] == 2000000 and result["average_ticket"] == 100000
    assert result["product_units"][0] == ("Mouse Inalámbrico", 14)
    assert result["product_revenue"][0] == ("Monitor 24 pulgadas", 450000)
    assert dict(result["category_revenue"]) == {
        "Monitores": 670000,
        "Almacenamiento": 550000,
        "Periféricos": 345000,
        "Componentes": 327000,
        "Accesorios": 108000,
    }
    assert result["monthly_revenue"] == {"2026-01": 506000, "2026-02": 757000, "2026-03": 737000}


def test_empty():
    assert not any(metrics.summarize([]).values())


def test_ties_and_years(sales):
    a = dict(sales[0], product="A")
    b = dict(a, date=date(2025, 1, 1), product="B")
    assert metrics.average_ticket([a]) == 45000
    assert metrics.best_selling_products([b, a]) == [("A", 3), ("B", 3)]
    assert metrics.revenue_by_month([a, b]) == {"2025-01": 45000, "2026-01": 45000}


def test_half_up(sales):
    row = dict(sales[0], quantity=1, unit_price=1)
    assert metrics.average_ticket([row] * 7 + [dict(row, unit_price=2)]) == Decimal("1.13")
