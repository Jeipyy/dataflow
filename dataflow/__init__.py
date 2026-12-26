"""DataFlow application package."""


def create_app(test_config=None):
    """Build the web app without starting a server or opening a database."""
    from flask import Flask
    from flask_wtf import CSRFProtect

    from .config import settings
    from .web import close_db, pages, clp
    from .web.browse import browse
    from .web.dashboard import dashboard
    from .web.uploads import uploads
    from .web.errors import register_errors

    app = Flask(__name__)
    app.config.from_mapping(settings())
    if test_config:
        app.config.update(test_config)
    CSRFProtect(app)

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    app.teardown_appcontext(close_db)
    app.add_template_filter(clp)
    app.register_blueprint(pages)
    app.register_blueprint(dashboard)
    app.register_blueprint(uploads)
    app.register_blueprint(browse)
    register_errors(app)
    return app
