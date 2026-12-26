from pathlib import Path

import pytest

from dataflow.csv_reader import read_sales_csv
from dataflow.sales_parser import parse_sales


@pytest.fixture
def sample():
    return Path(__file__).resolve().parents[1] / "data/sample/sales_sample.csv"


@pytest.fixture
def raw(sample):
    return read_sales_csv(sample)


@pytest.fixture
def sales(raw):
    return parse_sales(raw)


@pytest.fixture
def token():
    import re

    def read(client):
        page = client.get("/upload")
        return re.search(r'name="csrf_token" value="([^"]+)"', page.text)[1]

    return read


@pytest.fixture
def preview(token):
    import io
    import re

    def submit(client, body):
        csrf = token(client)
        page = client.post(
            "/upload",
            data={"csrf_token": csrf, "file": (io.BytesIO(body), "../ventas.csv", "text/plain")},
        )
        assert page.status_code == 200
        key = re.search(r'name="preview" value="([^"]+)"', page.text)[1]
        return page, {"csrf_token": csrf, "preview": key}

    return submit
