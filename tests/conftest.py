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
