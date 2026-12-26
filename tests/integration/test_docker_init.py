"""Exercise the Compose bootstrap with psql against the disposable server."""

import os
import secrets
import subprocess
from pathlib import Path

import psycopg
import pytest
from psycopg import sql

from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv


def test_compose_permissions(cluster, db, sample):
    database = "db_" + secrets.token_hex(6)
    role = "app_" + secrets.token_hex(6)
    password = secrets.token_hex(24)
    db.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    env.update(PGPASSWORD=cluster["PASSWORD"], DB_USER=role, DB_PASSWORD=password)
    binary = Path(env["DATAFLOW_TEST_PG_BIN"]) / "psql"
    subprocess.run(
        [
            binary,
            "-X",
            "-h",
            cluster["HOST"],
            "-p",
            cluster["PORT"],
            "-U",
            cluster["USER"],
            "-d",
            database,
            "-f",
            Path(__file__).resolve().parents[2] / "docker/init.sql",
        ],
        env=env,
        check=True,
    )
    with psycopg.connect(
        host=cluster["HOST"],
        port=cluster["PORT"],
        dbname=database,
        user=role,
        password=password,
        autocommit=True,
    ) as conn:
        result = process_sales_csv(sample)
        assert save_import(conn, result).inserted_rows == 20
        assert len(save_import(conn, result).existing_ids) == 20
        assert conn.execute("SELECT count(*) FROM sales").fetchone()[0] == 20
        for statement in (
            "DELETE FROM sales",
            "UPDATE sales SET quantity=1",
            "CREATE TABLE x(i int)",
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(statement)
