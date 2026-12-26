"""Opt-in tests run exclusively in a newly initialized local cluster."""

import os
import secrets
from pathlib import Path

import pytest
from psycopg import sql

from scripts.temporary_pg import isolated_server


@pytest.fixture(scope="session")
def cluster():
    binary_dir = os.getenv("DATAFLOW_TEST_PG_BIN")
    if not binary_dir:
        pytest.skip("Define DATAFLOW_TEST_PG_BIN para crear un clúster temporal.")
    binaries = Path(binary_dir).resolve()
    with isolated_server(binaries) as settings:
        yield settings


@pytest.fixture
def db(cluster, monkeypatch):
    from dataflow.database.connection import connect

    for key in list(os.environ):
        if key.startswith("PG"):
            monkeypatch.delenv(key)
    for key, value in cluster.items():
        monkeypatch.setenv("DB_" + key, value)
    schema = Path(__file__).resolve().parents[2] / "sql/schema.sql"
    with connect() as conn:
        conn.autocommit = True
        namespace = "test_" + secrets.token_hex(8)
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(namespace)))
        conn.execute("SELECT set_config('search_path', %s, false)", (namespace,))
        with conn.transaction():
            conn.execute(schema.read_text(encoding="utf8"))
        yield conn


@pytest.fixture
def web_client(db, monkeypatch, tmp_path):
    from dataflow import create_app

    schema = db.execute("SELECT current_schema()").fetchone()[0]
    monkeypatch.setenv("PGOPTIONS", "-c search_path=" + schema)
    return create_app({"TESTING": True, "UPLOAD_DIR": tmp_path}).test_client()
