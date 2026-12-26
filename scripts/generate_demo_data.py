"""Generate a reproducible year of fictional technology sales."""

import csv
from calendar import monthrange
from datetime import date
from pathlib import Path
from random import Random

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "data/sample"
MONTHLY_SALES = (65, 55, 100, 70, 75, 90, 75, 70, 65, 90, 115, 130)


def generate(destination: Path) -> None:
    """Use the reference catalog with seasonal demand and small order sizes."""
    rng = Random(2026)
    with (SAMPLE_DIR / "sales_sample.csv").open(encoding="utf8", newline="") as source:
        catalog = list(csv.DictReader(source))
    with destination.open("w", encoding="utf8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["sale_id", "date", "product", "category", "quantity", "unit_price"])
        number = 0
        for month, count in enumerate(MONTHLY_SALES, 1):
            last = monthrange(2026, month)[1]
            days = sorted(rng.randint(1, last) for _ in range(count))
            for day in days:
                number += 1
                item = rng.choice(catalog)
                price = int(item["unit_price"])
                sizes = (1, 1, 1, 2) if price >= 100000 else (1, 1, 2, 2, 3, 4, 5)
                writer.writerow(
                    [
                        f"D{number:04}",
                        date(2026, month, day),
                        item["product"],
                        item["category"],
                        rng.choice(sizes),
                        price,
                    ]
                )


if __name__ == "__main__":
    generate(SAMPLE_DIR / "sales_demo.csv")
