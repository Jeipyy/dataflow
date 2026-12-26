import pytest

from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv


def test_sales(db, web_client, sample):
    assert "Todavía no hay ventas" in web_client.get("/sales").text
    save_import(db, process_sales_csv(sample))
    page = web_client.get("/sales?size=10&sort=date_asc").text
    assert page.index("S001") < page.index("S010") and "S011" not in page
    assert "size=10&amp;sort=date_asc&amp;page=2" in page
    assert "S020" in web_client.get("/sales?size=10&sort=date_asc&page=2").text
    assert "S001" in web_client.get("/sales?q=s001").text
    assert "S001" not in web_client.get("/sales?q=cable").text
    assert "S003" in web_client.get("/sales?q=cable").text
    page = web_client.get("/sales?sort=amount_desc&category=Monitores&start=2026-02-01").text
    assert page.index("S016") < page.index("S008") and "S002" not in page
    assert "No hay coincidencias" in web_client.get("/sales?q=%25").text
    assert "No hay coincidencias" in web_client.get("/sales?q=absent").text


@pytest.mark.parametrize("query", ["size=200", "page=-1", "sort=other", "end=oops"])
def test_invalid_filters(web_client, query):
    assert web_client.get("/sales?" + query).status_code == 400


def test_history(db, web_client, sample):
    assert "No hay importaciones" in web_client.get("/imports").text
    result = process_sales_csv(sample.with_name("sales_invalid.csv"))
    for _ in range(11):
        save_import(db, result)
    page = web_client.get("/imports?size=10").text
    assert "Con incidencias" in page and "Página 1 de 2" in page
    assert web_client.get("/imports?size=10&page=2").text.count(result.filename) == 1
    for page in ("/", "/upload", "/about", "/sales", "/imports"):
        response = web_client.get(page, follow_redirects=True)
        assert response.status_code == 200 and 'href="/dashboard"' in response.text


def test_sort_and_download_links(web_client, db, sample):
    import re
    from html import unescape
    from urllib.parse import parse_qs, urlsplit

    save_import(db, process_sales_csv(sample))
    page = web_client.get("/sales?q=monitor&category=Monitores&sort=amount_desc&size=10")
    assert 'aria-sort="descending"' in page.text
    links = [urlsplit(unescape(url)) for url in re.findall(r'href="(/sales[^"]+)"', page.text)]
    queries = [parse_qs(link.query) for link in links if link.query]
    assert any(q["sort"] == ["amount_asc"] for q in queries)
    assert all(q["q"] == ["monitor"] and q["category"] == ["Monitores"] for q in queries)
    export = next(link for link in links if link.path == "/sales/export.csv")
    assert web_client.get(export.geturl()).status_code == 200


def test_invalid_history_pagination(web_client):
    for query in ("size=11", "page=0", "page=999999999"):
        assert web_client.get("/imports?" + query).status_code == 400
