from collections.abc import Iterable
from datetime import date

RawSale = dict[str | None, str | list[str] | None]
ParsedSale = dict[str, str | date | int]


def _text(sale: RawSale, field: str) -> str:
    value = sale[field]
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    return value


def parse_sale(sale: RawSale) -> ParsedSale:
    """Return a new sale with its date, quantity and unit price converted."""
    if None in sale:
        raise ValueError("Unexpected extra CSV fields")

    return {
        "sale_id": _text(sale, "sale_id"),
        "date": date.fromisoformat(_text(sale, "date")),
        "product": _text(sale, "product"),
        "category": _text(sale, "category"),
        "quantity": int(_text(sale, "quantity")),
        "unit_price": int(_text(sale, "unit_price")),
    }


def parse_sales(sales: Iterable[RawSale]) -> list[ParsedSale]:
    """Convert sales in input order without modifying the original records."""
    parsed_sales = []
    for sale in sales:
        parsed_sales.append(parse_sale(sale))
    return parsed_sales
