"""Filtered dashboard backed by one consistent database snapshot."""

from decimal import ROUND_HALF_UP, Decimal

from flask import Blueprint, render_template

from ..database import queries
from ..database.repository import import_history
from . import clp, get_db
from .errors import error_page
from .filters import filters

dashboard = Blueprint("dashboard", __name__)
MONTHS = "Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split()


def _spark(values):
    low, high = min(values), max(values)
    return (
        " ".join(
            f"{i * 90 / (len(values) - 1):.2f},{28 - 24 * (n - low) / (high - low):.2f}"
            if high != low
            else f"{i * 90 / (len(values) - 1):.2f},16"
            for i, n in enumerate(values)
        )
        if len(values) > 1
        else ""
    )


def _charts(monthly, groups, total):
    series = []
    for month, revenue, count, units, ticket in monthly:
        year, number = month.split("-")
        series.append(
            dict(
                month=month,
                label=MONTHS[int(number) - 1],
                year=year,
                value=str(revenue),
                amount=clp(revenue),
                sales=str(count),
                units=str(units),
                ticket=clp(ticket),
            )
        )
    categories = []
    for label, value in groups:
        share = (Decimal(value) * 100 / total).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        categories.append(
            dict(
                label=label,
                value=str(value),
                amount=clp(value),
                share=str(share).replace(".", ",") + " %",
            )
        )
    return dict(months=series, groups=categories)


@dashboard.get("/dashboard")
def overview():
    try:
        selected = filters()
    except ValueError as exc:
        return error_page(400, str(exc))
    conn = get_db()
    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    stats = queries.totals(conn, selected)
    monthly = queries.monthly_metrics(conn, selected)
    groups = queries.category_revenue(conn, selected)
    return render_template(
        "dashboard.html",
        title="Dashboard",
        selected=selected,
        stats=stats,
        categories=queries.categories(conn),
        latest=conn.execute("SELECT max(sale_date) FROM sales").fetchone()[0],
        units=queries.product_units(conn, filters=selected),
        products=queries.product_revenue(conn, filters=selected),
        charts=_charts(monthly, groups, stats["revenue"]),
        sparks=[_spark(column) for column in list(zip(*monthly))[1:]],
        recent=import_history(conn, 5),
    )
