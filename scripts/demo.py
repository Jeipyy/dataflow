"""Start a loopback-only demo with disposable sales and upload storage."""

import argparse
import os
import tempfile
from pathlib import Path

from werkzeug.serving import make_server

from dataflow import create_app
from dataflow.database.connection import connect
from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv

from .temporary_pg import isolated_server

ROOT = Path(__file__).resolve().parents[1]


def load_demo(conn):
    """Initialize a fresh temporary database and import the demo file."""
    conn.execute((ROOT / "sql/schema.sql").read_text(encoding="utf8"))
    return save_import(conn, process_sales_csv(ROOT / "data/sample/sales_demo.csv"))


def main():
    parser = argparse.ArgumentParser(description="Demostración local temporal de DataFlow")
    parser.add_argument(
        "--pg-bin", required=True, type=Path, help="Directorio de binarios PostgreSQL"
    )
    parser.add_argument("--port", default=5001, type=int)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith("PG"):
            del os.environ[key]
    with (
        isolated_server(args.pg_bin.resolve()) as settings,
        tempfile.TemporaryDirectory() as folder,
    ):
        config = {"DB_" + k: v for k, v in settings.items()}
        app = create_app({**config, "UPLOAD_DIR": folder, "SESSION_COOKIE_NAME": "dataflow_demo"})
        with connect(config) as conn:
            saved = load_demo(conn)
        with make_server("127.0.0.1", args.port, app, threaded=True) as server:
            print(
                f"{saved.inserted_rows} ventas. http://127.0.0.1:{server.server_port} · Ctrl+C para salir",
                flush=True,
            )
            server.serve_forever()


if __name__ == "__main__":
    main()
