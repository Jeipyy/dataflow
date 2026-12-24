"""Normalize validated rows and retain their source coordinates."""

from ..sales_parser import parse_sale
from .extract import SourceRow
from .table import sales_frame


def transform(row: SourceRow) -> dict:
    """Convert a validated row without editing its raw values."""
    clean = {key: value.strip() for key, value in row.values.items()}
    for key in ("product", "category"):
        clean[key] = " ".join(clean[key].split())
    sale = parse_sale(clean)
    return {**sale, "record": row.number, "line": row.line}


def add_amounts(records: list[dict]) -> list[dict]:
    """Attach vectorized CLP amounts to independent records."""
    amounts = sales_frame(records)["amount"].tolist()
    return [dict(row, amount=amount) for row, amount in zip(records, amounts, strict=True)]
