"""Tabular operations on validated sales."""

import pandas as pd

FIELDS = ("sale_id", "date", "product", "category", "quantity", "unit_price")
MAX_ROWS = 50_000
MAX_QUANTITY = 1_000_000
MAX_PRICE = 100_000_000


def sales_frame(records: list[dict]) -> pd.DataFrame:
    """Build a new table without inferring missing strings or timestamps."""
    if len(records) > MAX_ROWS:
        raise ValueError("Demasiadas ventas para una tabla.")
    frame = pd.DataFrame(records, columns=FIELDS, dtype=object)
    for field, maximum in (("quantity", MAX_QUANTITY), ("unit_price", MAX_PRICE)):
        if not all(type(n) is int and 1 <= n <= maximum for n in frame[field]):
            raise ValueError(f"Valor fuera de rango en {field}.")
        frame[field] = frame[field].astype("int64")
    # The three limits bound even a full batch to 5e18 CLP.
    frame["amount"] = frame["quantity"] * frame["unit_price"]
    return frame
