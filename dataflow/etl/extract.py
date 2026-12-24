"""Read bounded CSV input before mapping headers to values."""

import csv
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

from .table import FIELDS, MAX_ROWS

MAX_BYTES = 5 * 1024 * 1024


class FileError(ValueError):
    """The file cannot be processed reliably."""


@dataclass(frozen=True)
class SourceRow:
    number: int
    line: int
    values: dict[str, str]
    width: int


def _header(fields: list[str]) -> list[str]:
    names = [field.strip() for field in fields]
    if not names or not all(names):
        raise FileError("Encabezado ausente o vacío.")
    if len(set(names)) != len(names):
        raise FileError("Hay columnas duplicadas en el encabezado.")
    missing = sorted(set(FIELDS) - set(names))
    extra = sorted(set(names) - set(FIELDS))
    if missing or extra:
        raise FileError(f"Esquema incorrecto. Faltan: {missing}. Sobran: {extra}.")
    return names


def extract(file_path: str | Path) -> list[SourceRow]:
    """Keep logical row numbers and the first physical line of each row."""
    path = Path(file_path)
    if not path.is_file():
        raise FileError("El archivo no existe o no es un archivo regular.")
    try:
        with path.open("rb") as source:
            data = source.read(MAX_BYTES + 1)
    except OSError as exc:
        raise FileError("No se pudo abrir o leer el archivo.") from exc
    if len(data) > MAX_BYTES:
        raise FileError("El archivo supera los 5 MiB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise FileError("La codificación debe ser UTF-8.") from exc

    reader = csv.reader(StringIO(text, newline=""), strict=True)
    rows = []
    try:
        header = _header(next(reader, []))
        line = reader.line_num + 1
        for number, fields in enumerate(reader, 1):
            if number > MAX_ROWS:
                raise FileError(f"El archivo supera los {MAX_ROWS} registros.")
            # Never process a partial mapping from an irregular row.
            values = dict(zip(header, fields)) if len(fields) == len(header) else {}
            if not values and len(fields) > header.index("sale_id"):
                values["sale_id"] = fields[header.index("sale_id")]
            rows.append(SourceRow(number, line, values, len(fields)))
            line = reader.line_num + 1
    except csv.Error as exc:
        raise FileError(f"Sintaxis CSV o campo inválido en línea {reader.line_num}.") from exc
    if not rows:
        raise FileError("El archivo no contiene ventas.")
    return rows
