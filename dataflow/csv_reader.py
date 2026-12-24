import csv
from pathlib import Path


def read_sales_csv(
    file_path: str | Path,
) -> list[dict[str | None, str | list[str] | None]]:
    """Read sales rows in file order, using the CSV header as dictionary keys."""
    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        return list(reader)
