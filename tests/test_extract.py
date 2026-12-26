import pytest

from dataflow.etl import extract as module
from dataflow.etl.extract import FileError, extract
from dataflow.etl.table import FIELDS

HEADER = ",".join(FIELDS)


@pytest.mark.parametrize(
    "body",
    [
        "",
        HEADER,
        "\n",
        HEADER + ",x\n1",
        "date,product\n1",
        HEADER + ",\n1",
        HEADER + ",date\n1",
        HEADER + ", date \n1",
        HEADER + '\n"broken',
        "1,2026-01-01,x,y,1,2\n",
    ],
)
def test_bad_file(tmp_path, body):
    path = tmp_path / "bad.csv"
    path.write_text(body, encoding="utf8")
    with pytest.raises(FileError):
        extract(path)


def test_path_and_encoding(tmp_path):
    path = tmp_path / "bad.csv"
    for target in [path, tmp_path]:
        with pytest.raises(FileError):
            extract(target)
    path.write_bytes(bytes([255]))
    with pytest.raises(FileError, match="UTF-8"):
        extract(path)


def test_multiline_and_width(tmp_path):
    path = tmp_path / "test.csv"
    path.write_text(
        " date ,sale_id,product,category,quantity,unit_price\n"
        '2026-03-02,001,"Café,\nnegro",NA,1,2\na,b\na,b,c,d,e,f,g',
        encoding="utf-8-sig",
        newline="",
    )
    rows = extract(path)
    assert rows[0].values["product"] == "Café,\nnegro"
    assert rows[0].values["sale_id"] == "001"
    assert [(r.number, r.line, r.width) for r in rows] == [(1, 2, 6), (2, 4, 2), (3, 5, 7)]


def test_bounds(monkeypatch, sample):
    monkeypatch.setattr(module, "MAX_ROWS", 19)
    with pytest.raises(FileError, match="19"):
        extract(sample)
    monkeypatch.setattr(module, "MAX_BYTES", 10)
    with pytest.raises(FileError, match="MiB"):
        extract(sample)
