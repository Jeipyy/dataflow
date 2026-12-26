"""Field checks for one raw sale."""

import re
from dataclasses import dataclass
from datetime import date

from .extract import SourceRow
from .table import FIELDS, MAX_PRICE, MAX_QUANTITY


@dataclass(frozen=True)
class Issue:
    record: int
    line: int
    sale_id: str | None
    field: str
    code: str
    message: str
    value: str | None = None


def issue(row: SourceRow, field: str, code: str, message: str) -> Issue:
    identifier = (row.values.get("sale_id") or "").strip()
    value = row.values.get(field)
    return Issue(
        row.number,
        row.line,
        identifier[:64] or None,
        field,
        code,
        message,
        value[:80] if isinstance(value, str) else None,
    )


def _check(field: str, value: str | None) -> tuple[str, str] | None:
    if value is None:
        return "missing", "Falta el campo."
    if value == "":
        return "empty", "El campo está vacío."
    text = value.strip()
    if not text:
        return "blank", "El campo solo contiene espacios."
    if "\x00" in text:
        return "nul", "El carácter nulo no está permitido."
    if field == "sale_id" and len(text) > 64:
        return "length", "El identificador supera los 64 caracteres."
    if field == "date":
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            return "format", "Usa el formato AAAA-MM-DD."
        try:
            date.fromisoformat(text)
        except ValueError:
            return "calendar", "La fecha no existe."
    if field in ("quantity", "unit_price"):
        if not re.fullmatch(r"0|[1-9][0-9]*", text):
            return "integer", "Usa dígitos sin signos, separadores ni ceros iniciales."
        maximum = MAX_QUANTITY if field == "quantity" else MAX_PRICE
        if len(text) > len(str(maximum)) or not 1 <= int(text) <= maximum:
            return "range", f"El valor debe estar entre 1 y {maximum}."
    return None


def validate(row: SourceRow) -> list[Issue]:
    """Report every invalid field, or a single structural error."""
    if row.width != len(FIELDS):
        return [issue(row, "row", "width", f"Se esperaban 6 campos y llegaron {row.width}.")]
    errors = []
    for field in FIELDS:
        problem = _check(field, row.values.get(field))
        if problem:
            errors.append(issue(row, field, *problem))
    return errors
