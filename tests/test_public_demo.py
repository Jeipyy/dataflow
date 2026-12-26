"""Static build contract. No Flask application, network or database required."""

import json
import re
from dataclasses import asdict
from pathlib import Path

import pytest

from dataflow.etl.pipeline import process_sales_csv
from scripts.build_public_demo import ROOT, build


def snapshot(folder):
    return {
        file.relative_to(folder).as_posix(): file.read_bytes()
        for file in folder.rglob("*")
        if file.is_file()
    }


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return snapshot(build(tmp_path_factory.mktemp("site") / "dataflow"))


def test_public_files(site):
    allowed = {
        "index.html",
        "examples.json",
        "static/mark.svg",
        "data/sales_demo.csv",
        "data/sales_sample.csv",
        "data/sales_invalid.csv",
        "static/vendor/chart.js",
        "static/vendor/chart-LICENSE.md",
        "static/vendor/inter.woff2",
        "static/vendor/inter-LICENSE.txt",
        "static/js/theme.js",
        "static/js/navigation.js",
        "static/js/charts.js",
        "static/js/metrics.js",
        "static/css/styles.css",
        "static/css/dashboard.css",
        "static/demo.css",
        "static/app.js",
        "static/ui.js",
        "static/analytics.js",
        "static/dashboard.js",
        "static/sales.js",
        "static/export.js",
        "static/session.js",
        "static/imports.js",
    }
    assert set(site) == allowed
    assert all(site.values())
    for name, content in site.items():
        if name.endswith(".woff2"):
            continue
        text = content.decode()
        assert not re.search(
            r"(?i)(?:[a-z]:[\\/]Users[\\/]|/home/|DB_PASSWORD|SECRET_KEY|"
            r"BEGIN .*PRIVATE KEY|gh[pousr]_[a-z0-9]{20,}|github_pat_|postgresql://|"
            r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,})",
            text,
        ), name


def test_subdirectory_links_and_modules(site):
    html = site["index.html"].decode()
    assert 'lang="es"' in html
    assert '<input type="file"' not in html
    pages = set(re.findall(r'data-page="(\w+)"', html))
    assert pages == {"dashboard", "upload", "sales", "imports", "about"}
    for link in re.findall(r'(?:src|href)="([^"]+)"', html):
        if link.startswith("#"):
            assert link[1:] in pages | {"content"}
        elif link.startswith("https:"):
            assert link.split("#")[0] == "https://github.com/Jeipyy/dataflow"
        else:
            assert link in site
    for name, content in site.items():
        if name.endswith(".js") and "vendor/" not in name:
            script = content.decode()
            for target in re.findall(r"from '([^']+)'", script):
                assert (Path(name).parent / target).as_posix() in site
            assert not re.search(
                r"""['"]/(?:static|dashboard|upload|sales|imports|about)""", script
            )
    assert b"../vendor/inter.woff2" in site["static/css/styles.css"]


def test_independent_rebuild(site, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_PASSWORD", "test-value-must-stay-private")
    monkeypatch.setenv("UPLOAD_TTL", "invalid")
    output = build(tmp_path / "dataflow")
    assert snapshot(output) == site
    assert snapshot(build(output)) == site
    unexpected = output / ".env"
    unexpected.write_text("private", encoding="utf8")
    with pytest.raises(ValueError, match="inesperado"):
        build(output)
    assert unexpected.read_text(encoding="utf8") == "private"


@pytest.mark.parametrize("key", ["sample", "invalid", "demo"])
def test_examples_match_etl(site, key):
    item = json.loads(site["examples.json"])[key]
    filename = f"sales_{key}.csv"
    original = ROOT / "data/sample" / filename
    assert site["data/" + filename] == original.read_text(encoding="utf8").encode()
    source = asdict(process_sales_csv(original))
    assert item.pop("title")
    assert item == json.loads(json.dumps(source, default=str))
    assert all(type(row["amount"]) is int for row in item["records"])
    assert "Inalámbrico" in site["examples.json"].decode()
