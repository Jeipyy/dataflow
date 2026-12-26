"""Parse and validate sales filters before opening a database connection."""

from datetime import date

from flask import request

from ..database.queries import Filters


def filters(search=False):
    def day(key):
        text = request.args.get(key, "")
        if not text:
            return None
        try:
            value = date.fromisoformat(text)
            if value.isoformat() == text:
                return value
        except ValueError:
            pass
        raise ValueError("Usa una fecha válida en formato AAAA-MM-DD.")

    start, end = day("start"), day("end")
    if start and end and start > end:
        raise ValueError("La fecha inicial debe ser anterior o igual a la final.")
    category = request.args.get("category", "")
    term = request.args.get("q", "").strip() if search else ""
    if "\x00" in category + term or len(term) > 200:
        raise ValueError("Revisa los filtros. La búsqueda admite hasta 200 caracteres.")
    return Filters(start, end, category or None, term)
