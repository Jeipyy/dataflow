"""Compare normalized business fields only."""

from .table import FIELDS


def same_sale(first: dict, second: dict) -> bool:
    return all(first[key] == second[key] for key in FIELDS)


def classify(sale: dict, accepted: dict[str, dict]) -> str:
    """Compare with the first valid sale for an exact, case-sensitive ID."""
    first = accepted.get(sale["sale_id"])
    if first is None:
        return "valid"
    return "duplicate" if same_sale(first, sale) else "conflict"
