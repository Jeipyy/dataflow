"""Sales indicators in CLP for converted Python records."""

from collections.abc import Sequence
from decimal import Decimal, ROUND_HALF_UP, localcontext

from .sales_parser import ParsedSale

Sales = Sequence[ParsedSale]


def sale_amount(sale: ParsedSale) -> int:
    return sale["quantity"] * sale["unit_price"]


def total_sales(sales: Sales) -> int:
    return len(sales)


def total_units(sales: Sales) -> int:
    return sum(sale["quantity"] for sale in sales)


def total_revenue(sales: Sales) -> int:
    return sum(sale_amount(sale) for sale in sales)


def average_ticket(sales: Sales) -> Decimal:
    """Round the mean to two decimal places, half up."""
    if not sales:
        return Decimal("0.00")
    with localcontext() as context:
        context.prec = 40
        mean = Decimal(total_revenue(sales)) / total_sales(sales)
        return mean.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def product_count(sales: Sales) -> int:
    return len({sale["product"] for sale in sales})


def category_count(sales: Sales) -> int:
    return len({sale["category"] for sale in sales})


def units_by_product(sales: Sales) -> dict[str, int]:
    totals = {}
    for sale in sales:
        name = sale["product"]
        totals[name] = totals.get(name, 0) + sale["quantity"]
    return totals


def _revenue_by(sales: Sales, field: str) -> dict[str, int]:
    totals = {}
    for sale in sales:
        key = sale[field]
        if field == "date":
            key = key.isoformat()[:7]
        totals[key] = totals.get(key, 0) + sale_amount(sale)
    return totals


def revenue_by_product(sales: Sales) -> dict[str, int]:
    return _revenue_by(sales, "product")


def revenue_by_category(sales: Sales) -> dict[str, int]:
    return _revenue_by(sales, "category")


def revenue_by_month(sales: Sales) -> dict[str, int]:
    return dict(sorted(_revenue_by(sales, "date").items()))


def _rank(totals: dict[str, int]) -> list[tuple[str, int]]:
    """Rank by descending total, then ascending Unicode name."""
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))


def best_selling_products(sales: Sales) -> list[tuple[str, int]]:
    return _rank(units_by_product(sales))


def top_products_by_revenue(sales: Sales) -> list[tuple[str, int]]:
    return _rank(revenue_by_product(sales))


def top_categories_by_revenue(sales: Sales) -> list[tuple[str, int]]:
    return _rank(revenue_by_category(sales))


def summarize(sales: Sales) -> dict:
    """Return totals and rankings, including zero totals for empty input."""
    return {
        "sales": total_sales(sales),
        "units": total_units(sales),
        "revenue": total_revenue(sales),
        "average_ticket": average_ticket(sales),
        "products": product_count(sales),
        "categories": category_count(sales),
        "product_units": best_selling_products(sales),
        "product_revenue": top_products_by_revenue(sales),
        "category_revenue": top_categories_by_revenue(sales),
        "monthly_revenue": revenue_by_month(sales),
    }
