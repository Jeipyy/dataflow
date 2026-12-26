import json
import re

from dataflow.database.repository import save_import
from dataflow.etl.pipeline import process_sales_csv
from dataflow.web.dashboard import _charts


def series(response):
    return json.loads(re.search(r'id="series">(.*?)</script>', response.text)[1])


def test_filtered_chart(web_client, db, sample):
    assert 'id="series"' not in web_client.get("/dashboard").text
    save_import(db, process_sales_csv(sample))
    page = web_client.get("/dashboard?start=2026-02-01&end=2026-02-28&category=Monitores")
    assert "default-src 'self'" in page.headers["Content-Security-Policy"]
    chart = series(page)
    assert chart["groups"] == [{"label": "Monitores", "amount": "$220.000",
                                "value": "220000", "share": "100,0 %"}]
    assert [item["label"] for item in chart["months"]] == ["Feb"]
    assert chart["months"][0]["amount"] == "$220.000"
    assert 'id="series"' not in web_client.get("/dashboard?category=Nothing").text


def test_years_and_escape(web_client, db, sample):
    save_import(db, process_sales_csv(sample))
    label = "</script><script>alert(1)</script>"
    db.execute("UPDATE sales SET sale_date='2025-12-01', category=%s WHERE sale_id='S001'", (label,))
    page = web_client.get("/dashboard")
    assert label not in page.text
    chart = series(page)
    assert label in [item["label"] for item in chart["groups"]]
    assert [m["month"] for m in chart["months"]] == ["2025-12", "2026-01", "2026-02", "2026-03"]
    assert sum(int(m["value"]) for m in chart["months"]) == 2000000


def test_large_amount():
    n = 2**53 + 1
    data = _charts([("2026-01", n, 1, 1, n)], [("A", n)], n)
    assert data["months"][0]["value"] == str(n)
    assert data["groups"][0]["amount"] == "$9.007.199.254.740.993"
