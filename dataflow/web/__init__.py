"""Shared request resources and informational pages."""

from decimal import Decimal
from pathlib import Path

from flask import Blueprint, current_app, g, redirect, render_template, send_file, url_for

from ..database.connection import connect

pages = Blueprint("pages", __name__)
SAMPLE = Path(__file__).resolve().parents[2] / "data/sample/sales_sample.csv"


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config)
    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def clp(value):
    amount = Decimal(value)
    digits = 0 if amount == int(amount) else 2
    return "$" + f"{amount:,.{digits}f}".translate(str.maketrans(".,", ",."))


@pages.get("/")
def index():
    return redirect(url_for("dashboard.overview"))


@pages.get("/health")
def health():
    return {"status": "ok"}


@pages.get("/about")
def about():
    return render_template("about.html", title="Acerca de DataFlow")


@pages.get("/sample")
def sample():
    return send_file(SAMPLE, as_attachment=True, mimetype="text/csv")
