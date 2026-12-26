"""Paginated sales and import history."""

from urllib.parse import urlencode

from flask import Blueprint, render_template, request

from ..database import queries
from ..database.repository import import_history
from . import get_db
from .errors import error_page
from .export import download
from .filters import filters

browse = Blueprint("browse", __name__)


def _pagination():
    page = request.args.get("page", "1")
    size = request.args.get("size", "20")
    if not page.isascii() or not page.isdigit() or len(page) > 8 or int(page) < 1:
        raise ValueError("Número de página incorrecto.")
    if size not in ("10", "20", "50"):
        raise ValueError("Elige 10, 20 o 50 registros por página.")
    return int(page), int(size)


def _links(page, size, total):
    def link(number):
        return request.path + "?" + urlencode(dict(request.args, page=number))

    return {
        "page": page,
        "size": size,
        "total": total,
        "pages": (total + size - 1) // size,
        "previous": link(page - 1) if page > 1 else None,
        "next_page": link(page + 1) if page * size < total else None,
    }


def _sort():
    sort = request.args.get("sort", "date_desc")
    if sort not in queries.SORTS:
        raise ValueError("Orden incorrecto.")
    return sort


@browse.get("/sales/export.csv")
def export_sales():
    try:
        selected, sort = filters(search=True), _sort()
    except ValueError as exc:
        return error_page(400, str(exc))
    return download(get_db(), selected, sort)


@browse.get("/sales")
def sales():
    try:
        selected = filters(search=True)
        page, size = _pagination()
        sort = _sort()
    except ValueError as exc:
        return error_page(400, str(exc))
    conn = get_db()
    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    categories = queries.categories(conn)
    total = queries.count_sales(conn, selected)
    records = queries.sales_page(conn, selected, sort, size, (page - 1) * size)
    return render_template(
        "sales.html",
        title="Ventas",
        records=records,
        selected=selected,
        categories=categories,
        sort=sort,
        **_links(page, size, total),
    )


@browse.get("/imports")
def history():
    try:
        page, size = _pagination()
    except ValueError as exc:
        return error_page(400, str(exc))
    conn = get_db()
    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    total = conn.execute("SELECT count(*) FROM imports").fetchone()[0]
    records = import_history(conn, size, (page - 1) * size)
    return render_template(
        "history.html", title="Importaciones", records=records, **_links(page, size, total)
    )
