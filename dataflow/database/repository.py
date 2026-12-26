"""Atomic persistence of validated import results."""

from dataclasses import dataclass

from psycopg import Connection
from psycopg.rows import dict_row

from ..etl.duplicates import same_sale
from ..etl.pipeline import ImportResult


@dataclass(frozen=True)
class SaveResult:
    import_id: int
    inserted_rows: int
    existing_ids: list[str]
    conflict_ids: list[str]


def _register(conn: Connection, result: ImportResult) -> int:
    return conn.execute(
        """
        INSERT INTO imports (filename, total_rows, valid_rows, invalid_rows,
                             duplicate_rows, conflict_rows)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
    """,
        (
            result.filename,
            result.total_rows,
            result.valid_rows,
            result.invalid_rows,
            result.duplicate_rows,
            result.conflict_rows,
        ),
    ).fetchone()[0]


def _insert(conn: Connection, import_id: int, sale: dict) -> str:
    inserted = conn.execute(
        """
        INSERT INTO sales (sale_id, import_id, sale_date, product, category, quantity, unit_price)
        VALUES (%(sale_id)s, %(import_id)s, %(date)s, %(product)s, %(category)s,
                %(quantity)s, %(unit_price)s)
        ON CONFLICT (sale_id) DO NOTHING RETURNING id
    """,
        dict(sale, import_id=import_id),
    ).fetchone()
    if inserted:
        return "inserted"

    # A new statement under READ COMMITTED sees the concurrent winner.
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT sale_id, sale_date AS date, product, category, quantity, unit_price
            FROM sales WHERE sale_id = %s FOR SHARE
        """,
            (sale["sale_id"],),
        )
        stored = cursor.fetchone()
    if stored is None:
        raise RuntimeError("La venta cambió durante la importación.")
    return "existing" if same_sale(stored, sale) else "conflict"


def save_import(conn: Connection, result: ImportResult) -> SaveResult:
    """Save one batch atomically, never replacing existing sales."""
    inserted = 0
    existing = []
    conflicts = []
    with conn.transaction():
        import_id = _register(conn, result)
        # Acquire unique keys in a consistent order across concurrent imports.
        for sale in sorted(result.records, key=lambda row: row["sale_id"]):
            outcome = _insert(conn, import_id, sale)
            if outcome == "inserted":
                inserted += 1
            elif outcome == "existing":
                existing.append(sale["sale_id"])
            else:
                conflicts.append(sale["sale_id"])
        status = "partial" if conflicts else result.status
        conn.execute(
            """
            UPDATE imports SET inserted_rows = %s, existing_rows = %s,
                db_conflict_rows = %s, status = %s WHERE id = %s
        """,
            (inserted, len(existing), len(conflicts), status, import_id),
        )
    return SaveResult(import_id, inserted, existing, conflicts)


def import_history(conn: Connection, limit: int = 20, offset: int = 0) -> list[dict]:
    """List the most recent import attempts that committed successfully."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            "SELECT * FROM imports ORDER BY imported_at DESC, id DESC LIMIT %s OFFSET %s",
            (limit, offset),
        )
        return cursor.fetchall()
