"""Explicit database connection using process environment variables."""

import os

import psycopg


class ConfigurationError(ValueError):
    """Missing or invalid database settings."""


def connect(config=None) -> psycopg.Connection:
    """Open a connection only when explicitly requested."""
    settings = {}
    for field in ("host", "port", "name", "user", "password"):
        key = "DB_" + field.upper()
        value = os.getenv(key) if config is None else config.get(key)
        if field == "port" and isinstance(value, int):
            value = str(value)
        if not value or not value.strip():
            raise ConfigurationError(f"Falta configurar {key}.")
        settings["dbname" if field == "name" else field] = value

    port = settings["port"]
    if not port.isascii() or not port.isdigit() or len(port) > 5 or not 1 <= int(port) <= 65535:
        raise ConfigurationError("DB_PORT debe ser un puerto válido.")
    return psycopg.connect(**settings, connect_timeout=5)
