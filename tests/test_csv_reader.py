import csv

import pytest

from dataflow.csv_reader import read_sales_csv


def test_sample(raw):
    assert [r["sale_id"] for r in raw] == [f"S{i:03}" for i in range(1, 21)]
    assert all(len(r) == 6 and all(type(v) is str for v in r.values()) for r in raw)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_quotes_and_width(tmp_path, encoding):
    path = tmp_path / "input.csv"
    path.write_text('id,name\n01,"Café, té"\n02\n03,A,B\n', encoding=encoding)
    assert read_sales_csv(str(path)) == [
        {"id": "01", "name": "Café, té"},
        {"id": "02", "name": None},
        {"id": "03", "name": "A", None: ["B"]},
    ]


@pytest.mark.parametrize("body", ["", "id,name\n"])
def test_no_rows(tmp_path, body):
    path = tmp_path / "empty.csv"
    path.write_text(body)
    assert read_sales_csv(path) == []


def test_errors(tmp_path):
    path = tmp_path / "bad.csv"
    with pytest.raises(FileNotFoundError):
        read_sales_csv(path)
    path.write_text('id\n"unfinished')
    with pytest.raises(csv.Error):
        read_sales_csv(path)
