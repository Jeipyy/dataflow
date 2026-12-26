"""Filtered dashboard backed by one consistent database snapshot."""

from flask import Blueprint, render_template

from ..database import queries
from ..database.repository import import_history
from . import get_db
from .errors import error_page
from .filters import filters

dashboard = Blueprint("dashboard", __name__)


@dashboard.get("/dashboard")
def overview():
    try:
        selected = filters()
    except ValueError as exc:
        return error_page(400, str(exc))
    conn = get_db()
    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    return render_template(
        "dashboard.html", title="Resumen de ventas", selected=selected,
        categories=queries.categories(conn), stats=queries.totals(conn, selected),
        units=queries.product_units(conn, filters=selected),
        products=queries.product_revenue(conn, filters=selected),
        groups=queries.category_revenue(conn, selected),
        months=queries.monthly_revenue(conn, selected),
        recent=import_history(conn, 5),
    )
