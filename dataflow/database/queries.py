"""Read-only sales analytics for PostgreSQL."""

from datetime import date

from psycopg import Connection
from psycopg.rows import dict_row


def totals(conn: Connection) -> dict:
    """Return CLP totals with the same rounding policy as Python."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT count(*) AS sales, coalesce(sum(quantity::numeric), 0) AS units,
                   coalesce(sum(quantity::numeric * unit_price), 0) AS revenue,
                   coalesce(round(avg(quantity::numeric * unit_price), 2), 0.00) AS average_ticket,
                   count(DISTINCT product) AS products, count(DISTINCT category) AS categories
            FROM sales
        """)
        row = cursor.fetchone()
    row["units"] = int(row["units"])
    row["revenue"] = int(row["revenue"])
    return row


def product_units(conn: Connection, limit: int = 10) -> list[tuple]:
    return conn.execute("""
        SELECT product, sum(quantity::numeric) AS units FROM sales
        GROUP BY product ORDER BY units DESC, product LIMIT %s
    """, (limit,)).fetchall()


def product_revenue(conn: Connection, limit: int = 10) -> list[tuple]:
    return conn.execute("""
        SELECT product, sum(quantity::numeric * unit_price) AS revenue FROM sales
        GROUP BY product ORDER BY revenue DESC, product LIMIT %s
    """, (limit,)).fetchall()


def category_revenue(conn: Connection) -> list[tuple]:
    return conn.execute("""
        SELECT category, sum(quantity::numeric * unit_price) AS revenue FROM sales
        GROUP BY category ORDER BY revenue DESC, category
    """).fetchall()


def monthly_revenue(conn: Connection) -> dict:
    return dict(conn.execute("""
        SELECT to_char(sale_date, 'YYYY-MM') AS month, sum(quantity::numeric * unit_price)
        FROM sales GROUP BY month ORDER BY month
    """).fetchall())


def sales_between(conn: Connection, start: date, end: date) -> list[dict]:
    """Return sales and source filenames in an inclusive calendar range."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT s.sale_id, s.sale_date AS date, s.product, s.category,
                   s.quantity, s.unit_price, i.filename
            FROM sales AS s JOIN imports AS i ON i.id = s.import_id
            WHERE s.sale_date BETWEEN %s AND %s
            ORDER BY s.sale_date, s.sale_id
        """, (start, end))
        return cursor.fetchall()
