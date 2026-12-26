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
