"""Safe responses for web failures."""

import psycopg
from flask import current_app, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from ..database.connection import ConfigurationError


def error_page(code, message):
    return render_template("error.html", title=f"Error {code}", message=message), code


def register_errors(app):
    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return error_page(400, "Formulario inválido o vencido. Recarga la página.")

    @app.errorhandler(HTTPException)
    def http_error(error):
        messages = {
            404: "No encontramos esta página.",
            413: "El archivo supera los 5 MiB o la solicitud es demasiado grande.",
            405: "Método no permitido.",
            410: "Vista previa vencida, utilizada o inexistente.",
        }
        return error_page(error.code, messages.get(error.code, "Solicitud incorrecta."))

    @app.errorhandler(ConfigurationError)
    def missing_config(error):
        return error_page(503, "Falta configurar PostgreSQL. Revisa las variables de conexión.")

    @app.errorhandler(psycopg.Error)
    def database_error(error):
        current_app.logger.error("PostgreSQL %s en %s", type(error).__name__, request.endpoint)
        return error_page(503, "PostgreSQL no está disponible. Revisa la conexión y el esquema.")

    @app.errorhandler(Exception)
    def unexpected(error):
        current_app.logger.error("Error interno %s en %s", type(error).__name__, request.endpoint)
        return error_page(500, "No pudimos completar la operación. Inténtalo de nuevo.")
