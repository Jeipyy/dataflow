"""Command-line entry point. Writes require --save."""

import argparse
import sys

from .etl.extract import FileError
from .etl.pipeline import ImportResult, process_sales_csv


def _show(result: ImportResult) -> None:
    stats = result.metrics
    print(f"Archivo: {result.filename!r} | Recibidas: {result.total_rows}")
    print(
        f"Válidas: {result.valid_rows} | Inválidas: {result.invalid_rows} | "
        f"Duplicados: {result.duplicate_rows} | Conflictos: {result.conflict_rows}"
    )
    print(
        f"Unidades: {stats['units']} | Ingresos: {stats['revenue']} CLP | "
        f"Ticket promedio: {stats['average_ticket']} CLP"
    )
    print(f"Productos: {stats['products']} | Categorías: {stats['categories']}")
    for key, label in [
        ("product_units", "Más vendido (unidades)"),
        ("product_revenue", "Producto líder (CLP)"),
        ("category_revenue", "Categoría líder (CLP)"),
    ]:
        if stats[key]:
            name, value = stats[key][0]
            print(f"{label}: {name!r} ({value})")
    print(f"Incidencias: {len(result.errors)}")
    for problem in result.errors[:10]:
        print(
            f"Registro {problem.record}, línea {problem.line}, {problem.field}: {problem.message}"
        )
    if len(result.errors) > 10:
        print("Se muestran las primeras 10 incidencias.")


def _save(result: ImportResult) -> int:
    import psycopg

    from .database.connection import ConfigurationError, connect
    from .database.repository import save_import

    try:
        with connect() as conn:
            saved = save_import(conn, result)
    except ConfigurationError as exc:
        print(str(exc), file=sys.stderr)
        return 4
    except psycopg.Error:
        print(
            "Error de PostgreSQL. Revisa la conexión, el esquema y los permisos.", file=sys.stderr
        )
        return 4
    print(
        f"Importación {saved.import_id} | Insertadas: {saved.inserted_rows} | "
        f"Existentes: {len(saved.existing_ids)} | Conflictos en BD: {len(saved.conflict_ids)}"
    )
    return 3 if saved.conflict_ids or result.errors else 0


def main(argv: list[str] | None = None) -> int:
    """Process one file and optionally store its accepted sales."""
    parser = argparse.ArgumentParser(description="Procesa ventas de un CSV en pesos chilenos.")
    parser.add_argument("file", help="Ruta al archivo de ventas")
    parser.add_argument("--save", action="store_true", help="Guardar ventas válidas en PostgreSQL")
    args = parser.parse_args(argv)
    try:
        result = process_sales_csv(args.file)
    except FileError as exc:
        print(f"Error de archivo: {exc}", file=sys.stderr)
        return 2
    _show(result)
    if args.save:
        return _save(result)
    return 3 if result.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
