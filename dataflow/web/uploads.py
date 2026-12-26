"""Session-bound previews and single-use confirmation."""

import hashlib
import os
import secrets
import time
from contextlib import contextmanager
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from psycopg.rows import dict_row

from ..database.repository import save_import
from ..etl.extract import MAX_BYTES, FileError
from ..etl.pipeline import process_sales_csv
from . import get_db

uploads = Blueprint("uploads", __name__, url_prefix="/upload")


def _folder():
    root = Path(current_app.config["UPLOAD_DIR"]).resolve()
    if root.is_relative_to(Path(current_app.static_folder).resolve()):
        raise RuntimeError("Public upload directory")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def _expired(path):
    return time.time() - path.stat().st_mtime >= current_app.config["UPLOAD_TTL"]


@contextmanager
def _claim(path):
    """Reserve a preview across threads and processes before touching its CSV."""
    marker = path.with_suffix(".lock")
    try:
        marker.touch(mode=0o600, exist_ok=False)
    except FileExistsError:
        yield False
        return
    try:
        yield True
    finally:
        marker.unlink(missing_ok=True)


@uploads.before_request
def cleanup():
    root = _folder()
    pattern = "df-" + "[0-9a-f]" * 64
    # Recover markers left by an interrupted process after a full day.
    for marker in root.glob(pattern + ".lock"):
        try:
            if time.time() - marker.stat().st_mtime > 86400:
                marker.unlink(missing_ok=True)
        except FileNotFoundError:
            continue
    for path in root.glob(pattern + ".csv"):
        try:
            if _expired(path):
                with _claim(path) as reserved:
                    if reserved:
                        path.unlink(missing_ok=True)
        except FileNotFoundError:
            continue


def _path(token):
    return _folder() / f"df-{token}.csv"


@contextmanager
def _take():
    pending = session.get("pending")
    if not pending or pending["id"] != request.form.get("preview"):
        abort(410)
    path = _path(pending["id"])
    session.pop("pending")
    with _claim(path) as reserved:
        if not reserved or not path.is_file():
            abort(410)
        try:
            if _expired(path):
                abort(410)
            yield path, pending
        finally:
            path.unlink(missing_ok=True)


def _form(message=None):
    return render_template(
        "upload.html", title="Importar CSV", error=message
    ), 400 if message else 200


@uploads.route("", methods=["GET", "POST"])
def upload():
    if request.method == "GET":
        return _form()
    if sum(1 for _ in request.files.items(multi=True)) > 1:
        return _form("Selecciona un solo archivo CSV.")
    file = request.files.get("file")
    if not file or not file.filename:
        return _form("Selecciona un archivo CSV.")
    name = Path(file.filename.replace("\\", "/")).name
    if not name.lower().endswith(".csv") or len(name) > 180 or not name.isprintable():
        return _form("Usa un nombre válido con extensión .csv y hasta 180 caracteres.")
    content = file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        abort(413)
    token = secrets.token_hex(32)
    path = _path(token)
    # Reserve the name exclusively before accepting responsibility for cleanup.
    output = open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600))
    try:
        with output:
            output.write(content)
        result = process_sales_csv(path)
        result.filename = name
        if not result.valid_rows:
            return render_template("preview.html", title="Sin ventas válidas", result=result), 422
        if "pending" in session:
            previous = _path(session["pending"]["id"])
            with _claim(previous) as reserved:
                if reserved:
                    previous.unlink(missing_ok=True)
        session["pending"] = {
            "id": token,
            "name": name,
            "digest": hashlib.sha256(content).hexdigest(),
        }
        return render_template("preview.html", title="Vista previa", result=result, token=token)
    except FileError as exc:
        return _form(str(exc))
    finally:
        if session.get("pending", {}).get("id") != token:
            path.unlink(missing_ok=True)


@uploads.post("/cancel")
def cancel():
    with _take():
        flash("Importación cancelada. No se guardaron ventas.")
    return redirect(url_for("uploads.upload"), 303)


@uploads.post("/confirm")
def confirm():
    with _take() as (path, pending):
        if hashlib.sha256(path.read_bytes()).hexdigest() != pending["digest"]:
            abort(410)
        result = process_sales_csv(path)
        result.filename = pending["name"]
        if not result.valid_rows:
            abort(410)
        saved = save_import(get_db(), result)
    session["last_import"] = saved.import_id
    return redirect(url_for("uploads.receipt"), 303)


@uploads.get("/result")
def receipt():
    if "last_import" not in session:
        abort(404)
    with get_db().cursor(row_factory=dict_row) as cursor:
        row = cursor.execute(
            "SELECT * FROM imports WHERE id = %s", (session["last_import"],)
        ).fetchone()
    if not row:
        abort(404)
    return render_template("import_result.html", title="Importación finalizada", row=row)
