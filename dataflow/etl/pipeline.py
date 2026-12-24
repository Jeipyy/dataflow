"""Process one sales file without database access."""

from dataclasses import dataclass
from pathlib import Path

from ..metrics import summarize
from .duplicates import classify
from .extract import extract
from .transform import add_amounts, transform
from .validate import Issue, issue, validate


@dataclass
class ImportResult:
    filename: str
    total_rows: int
    invalid_rows: int
    duplicate_rows: int
    conflict_rows: int
    records: list[dict]
    errors: list[Issue]
    metrics: dict

    @property
    def valid_rows(self) -> int:
        return len(self.records)

    @property
    def status(self) -> str:
        if not self.records:
            return "rejected"
        return "partial" if self.errors else "ok"


def process_sales_csv(file_path: str | Path) -> ImportResult:
    """Keep the first valid occurrence of each ID and account for every row."""
    rows = extract(file_path)
    accepted = {}
    errors = []
    invalid = duplicates = conflicts = 0
    for row in rows:
        problems = validate(row)
        if problems:
            errors.extend(problems)
            invalid += 1
            continue

        sale = transform(row)
        kind = classify(sale, accepted)
        if kind == "valid":
            accepted[sale["sale_id"]] = sale
        elif kind == "duplicate":
            duplicates += 1
            errors.append(issue(row, "sale_id", kind, "Venta repetida."))
        else:
            conflicts += 1
            errors.append(issue(row, "sale_id", kind, "Identificador con datos distintos."))

    records = add_amounts(list(accepted.values()))
    if len(records) + invalid + duplicates + conflicts != len(rows):
        raise RuntimeError("El recuento de registros no coincide.")
    return ImportResult(
        filename=Path(file_path).name,
        total_rows=len(rows),
        invalid_rows=invalid,
        duplicate_rows=duplicates,
        conflict_rows=conflicts,
        records=records,
        errors=errors,
        metrics=summarize(records),
    )
