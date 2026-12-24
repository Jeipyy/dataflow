import psycopg
import pytest


def test_schema(db):
    assert db.execute("SELECT count(*) FROM sales").fetchone() == (0,)
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute("""
            INSERT INTO imports
                (filename, total_rows, valid_rows, invalid_rows, duplicate_rows, conflict_rows)
            VALUES ('bad.csv', 2, 1, 0, 0, 0)
        """)
