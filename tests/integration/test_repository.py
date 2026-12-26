from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest

from dataflow.database.connection import connect
from dataflow.database.repository import import_history, save_import
from dataflow.etl.pipeline import process_sales_csv


def test_reimport_and_conflict(db, sample):
    data = process_sales_csv(sample)
    data.filename = "ventas'2026.csv"
    first = save_import(db, data)
    assert first.inserted_rows == 20
    repeated = save_import(db, data)
    assert repeated.inserted_rows == 0 and len(repeated.existing_ids) == 20
    assert not repeated.conflict_ids
    data.records[0]["quantity"] = 4
    changed = save_import(db, data)
    assert changed.conflict_ids == ["S001"] and len(changed.existing_ids) == 19
    assert db.execute("SELECT quantity, import_id FROM sales WHERE sale_id='S001'").fetchone() == (
        3,
        first.import_id,
    )
    assert db.execute("SELECT count(*) FROM sales").fetchone() == (20,)
    history = import_history(db)
    assert len(history) == 3 and history[0]["db_conflict_rows"] == 1
    assert history[0]["status"] == "partial" and history[1]["existing_rows"] == 20


def test_rollback(db, sample):
    data = process_sales_csv(sample)
    data.records[-1]["quantity"] = 0
    with pytest.raises(psycopg.errors.CheckViolation):
        save_import(db, data)
    assert import_history(db) == []
    assert db.execute("SELECT count(*) FROM sales").fetchone() == (0,)


def test_separate_file_and_database_counts(db, sample):
    data = process_sales_csv(sample.with_name("sales_invalid.csv"))
    save_import(db, data)
    save_import(db, data)
    last = import_history(db, 1)[0]
    assert last["existing_rows"] == last["valid_rows"] == 3
    assert last["inserted_rows"] == last["db_conflict_rows"] == 0
    assert last["duplicate_rows"] == 2 and last["conflict_rows"] == 1


def test_parallel_reimport(db, sample):
    namespace = db.execute("SELECT current_schema()").fetchone()[0]
    batch = process_sales_csv(sample)
    ready = Barrier(2, timeout=10)

    def save():
        with connect() as worker:
            worker.execute("SELECT set_config('search_path', %s, false)", (namespace,))
            worker.execute("SET LOCAL lock_timeout = '10s'")
            ready.wait()
            return save_import(worker, batch)

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(save) for _ in range(2)]
        results = [job.result() for job in jobs]
    assert sorted(r.inserted_rows for r in results) == [0, 20]
    assert sum(len(r.existing_ids) for r in results) == 20
    assert db.execute("SELECT count(*) FROM sales").fetchone() == (20,)
    assert len(import_history(db)) == 2
