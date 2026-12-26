"""Read-only sales analytics for PostgreSQL."""

from dataclasses import dataclass
from datetime import date

from psycopg import Connection
from psycopg.rows import dict_row


@dataclass(frozen=True)
class Filters:
    start: date | None = None
    end: date | None = None
    category: str | None = None
    term: str = ""

    def params(self):
        return (
            self.start,
            self.start,
            self.end,
            self.end,
            self.category,
            self.category,
            self.term,
            self.term,
            self.term,
        )


# Only constant SQL fragments are composed. Search terms are literal substrings.
SELECTED = """
    WITH selected AS (
        SELECT * FROM sales
        WHERE (%s::date IS NULL OR sale_date >= %s)
          AND (%s::date IS NULL OR sale_date <= %s)
          AND (%s::text IS NULL OR category = %s)
          AND (%s::text = '' OR strpos(lower(product), lower(%s)) > 0
               OR strpos(lower(sale_id), lower(%s)) > 0)
    )
"""


def categories(conn: Connection) -> list[str]:
    return [row[0] for row in conn.execute("SELECT DISTINCT category FROM sales ORDER BY category")]


def totals(conn: Connection, filters=Filters()) -> dict:
    """Return CLP totals with the same rounding policy as Python."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            SELECTED
            + """
            SELECT count(*) AS sales, coalesce(sum(quantity::numeric), 0) AS units,
                   coalesce(sum(quantity::numeric * unit_price), 0) AS revenue,
                   coalesce(round(avg(quantity::numeric * unit_price), 2), 0.00) AS average_ticket,
                   count(DISTINCT product) AS products, count(DISTINCT category) AS categories
            FROM selected
        """,
            filters.params(),
        )
        row = cursor.fetchone()
    row["units"] = int(row["units"])
    row["revenue"] = int(row["revenue"])
    return row


def product_units(conn: Connection, limit: int = 10, filters=Filters()) -> list[tuple]:
    return conn.execute(
        SELECTED
        + """
        SELECT product, sum(quantity::numeric) AS units FROM selected
        GROUP BY product ORDER BY units DESC, product LIMIT %s
    """,
        (*filters.params(), limit),
    ).fetchall()


def product_revenue(conn: Connection, limit: int = 10, filters=Filters()) -> list[tuple]:
    return conn.execute(
        SELECTED
        + """
        SELECT product, sum(quantity::numeric * unit_price) AS revenue FROM selected
        GROUP BY product ORDER BY revenue DESC, product LIMIT %s
    """,
        (*filters.params(), limit),
    ).fetchall()


def category_revenue(conn: Connection, filters=Filters()) -> list[tuple]:
    return conn.execute(
        SELECTED
        + """
        SELECT category, sum(quantity::numeric * unit_price) AS revenue FROM selected
        GROUP BY category ORDER BY revenue DESC, category
    """,
        filters.params(),
    ).fetchall()


def monthly_metrics(conn: Connection, filters=Filters()) -> list[tuple]:
    return conn.execute(
        SELECTED
        + """
        SELECT to_char(sale_date, 'YYYY-MM') AS month, sum(quantity::numeric * unit_price),
               count(*), sum(quantity::numeric), round(avg(quantity::numeric * unit_price), 2)
        FROM selected GROUP BY month ORDER BY month
    """,
        filters.params(),
    ).fetchall()


def monthly_revenue(conn: Connection, filters=Filters()) -> dict:
    return {row[0]: row[1] for row in monthly_metrics(conn, filters)}


def sales_between(conn: Connection, start: date, end: date) -> list[dict]:
    """Return sales and source filenames in an inclusive calendar range."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT s.sale_id, s.sale_date AS date, s.product, s.category,
                   s.quantity, s.unit_price, i.filename
            FROM sales AS s JOIN imports AS i ON i.id = s.import_id
            WHERE s.sale_date BETWEEN %s AND %s
            ORDER BY s.sale_date, s.sale_id
        """,
            (start, end),
        )
        return cursor.fetchall()


SORTS = {
    "date_desc": "sale_date DESC",
    "date_asc": "sale_date ASC",
    "amount_desc": "amount DESC",
    "amount_asc": "amount ASC",
}


def count_sales(conn: Connection, filters: Filters) -> int:
    return conn.execute(SELECTED + "SELECT count(*) FROM selected", filters.params()).fetchone()[0]


def sales_page(conn: Connection, filters: Filters, sort: str, limit: int, offset: int):
    """Use only predefined ordering fragments and a unique tie breaker."""
    statement = (
        SELECTED
        + """
        SELECT sale_id, sale_date AS date, product, category, quantity, unit_price,
               quantity::numeric * unit_price AS amount
        FROM selected ORDER BY """
        + SORTS[sort]
        + ", sale_id LIMIT %s OFFSET %s"
    )
    with conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(statement, (*filters.params(), limit, offset)).fetchall()
