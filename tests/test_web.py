from dataflow import create_app
from dataflow.web import clp


def test_factory_and_routes(sample):
    app = create_app({"TESTING": True})
    assert "pages" in app.blueprints
    client = app.test_client()
    assert client.get("/health").json == {"status": "ok"}
    assert client.get("/sample").data == sample.read_bytes()
    assert client.get("/about").status_code == 200
    assert client.get("/missing").status_code == 404
    assert clp(2000000) == "$2.000.000"


def test_internal_error_is_private():
    app = create_app({"TESTING": True})

    @app.get("/failure")
    def failure():
        raise RuntimeError("private diagnostic")

    response = app.test_client().get("/failure")
    assert response.status_code == 500 and b"private diagnostic" not in response.data


def test_unavailable_and_invalid_filters():
    client = create_app({"DB_HOST": None}).test_client()
    assert client.get("/dashboard").status_code == 503
    assert client.get("/dashboard?start=2026-02-30").status_code == 400
    assert client.get("/dashboard?start=2026-05-01&end=2026-01-01").status_code == 400
    assert client.get("/about").status_code == 200


def test_connection_lifecycle_on_failure(monkeypatch):
    from unittest.mock import Mock

    import psycopg

    from dataflow.web import get_db

    connection = Mock()
    monkeypatch.setattr("dataflow.web.connect", lambda config: connection)
    app = create_app({"TESTING": True})

    @app.get("/failure")
    def failure():
        assert get_db() is get_db()
        raise psycopg.OperationalError("private diagnostic")

    response = app.test_client().get("/failure")
    assert response.status_code == 503 and b"private diagnostic" not in response.data
    connection.close.assert_called_once()
