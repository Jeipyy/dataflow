"""Spreadsheet-safe CSV without changing the stored sales."""

import csv
import unicodedata
from io import TextIOWrapper
from tempfile import SpooledTemporaryFile

from flask import send_file

from ..database.queries import SELECTED, SORTS


def safe_text(value):
    for char in value:
        if unicodedata.category(char) in {"Cc", "Cf"} or char in "=+-@＝＋－＠":
            return "'" + value
        if not char.isspace():
            break
    return value


def download(conn, selected, sort):
    # Finish the query before sending headers, so database failures remain HTTP errors.
    output = SpooledTemporaryFile(max_size=1024 * 1024)
    try:
        text = TextIOWrapper(output, encoding="utf-8", newline="")
        writer = csv.writer(text, quoting=csv.QUOTE_ALL)
        writer.writerow(("sale_id", "date", "product", "category", "quantity", "unit_price"))
        with conn.cursor(name="export_sales") as cursor:
            cursor.itersize = 500
            cursor.execute(
                SELECTED
                + """
                SELECT sale_id, sale_date, product, category, quantity, unit_price,
                       quantity::numeric * unit_price AS amount
                FROM selected ORDER BY """
                + SORTS[sort]
                + ", sale_id",
                selected.params(),
            )
            for code, day, product, category, quantity, price, _ in cursor:
                writer.writerow(
                    (safe_text(code), day, safe_text(product), safe_text(category), quantity, price)
                )
        text.detach()
        output.seek(0)
        response = send_file(
            output, mimetype="text/csv", as_attachment=True, download_name="dataflow-ventas.csv"
        )
        response.cache_control.no_store = True
        return response
    except Exception:
        output.close()
        raise
