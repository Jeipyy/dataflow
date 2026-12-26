"""Opt-in tests run exclusively in a newly initialized local cluster."""

import os
import secrets
import socket
import subprocess
import tempfile
from pathlib import Path

import pytest
from psycopg import sql


@pytest.fixture(scope="session")
def cluster():
    binary_dir = os.getenv("DATAFLOW_TEST_PG_BIN")
    if not binary_dir:
        pytest.skip("Define DATAFLOW_TEST_PG_BIN para crear un clúster temporal.")
    binaries = Path(binary_dir).resolve()
    with tempfile.TemporaryDirectory(prefix="dataflow-pg-") as folder:
        yield from _temporary_server(binaries, Path(folder))


def _temporary_server(binaries, root):
    data = root / "data"
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    secret = secrets.token_urlsafe(32)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory(dir=root) as folder:
        key_file = Path(folder) / "init"
        key_file.write_text(secret, encoding="ascii")
        subprocess.run(
            [binaries / "initdb", "-D", data, "-U", "df_test", "--auth=scram-sha-256",
             "--pwfile", key_file, "--no-locale", "-E", "UTF8"],
            env=env, check=True, creationflags=flags,
        )
    ctl = [binaries / "pg_ctl", "-D", data, "-w"]
    options = f"-h 127.0.0.1 -p {port}"
    if os.name != "nt":
        options += " -c unix_socket_directories=''"
    subprocess.run(ctl + ["-l", root / "server.log", "-o", options, "start"],
                   env=env, check=True, creationflags=flags)
    try:
        yield dict(HOST="127.0.0.1", PORT=str(port), USER="df_test", NAME="postgres",
                   PASSWORD=secret)
    finally:
        subprocess.run(ctl + ["-m", "fast", "stop"], env=env, check=True, creationflags=flags)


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
