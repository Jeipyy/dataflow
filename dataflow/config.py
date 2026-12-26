"""Environment settings for local web execution."""

import os
import secrets
import tempfile
from pathlib import Path


def _positive_int(name: str, default: int) -> int:
    value = os.getenv(name, str(default))
    if not value.isascii() or not value.isdigit() or len(value) > 10 or int(value) < 1:
        raise ValueError(f"{name} debe ser un entero positivo de hasta 10 cifras.")
    return int(value)


def settings():
    key = os.getenv("SECRET_KEY")
    if key and not key.strip():
        raise ValueError("SECRET_KEY no puede contener solo espacios.")
    return {
        **{k: os.getenv(k) for k in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")},
        "SECRET_KEY": key or secrets.token_hex(32),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "MAX_CONTENT_LENGTH": _positive_int("MAX_CONTENT_LENGTH", 6 * 1024**2),
        "MAX_FORM_PARTS": 8,
        "UPLOAD_DIR": Path(
            os.getenv("DATAFLOW_UPLOAD_DIR") or Path(tempfile.gettempdir()) / "dataflow-previews"
        ),
        "UPLOAD_TTL": _positive_int("UPLOAD_TTL", 1800),
        "TESTING": False,
        "TRUSTED_HOSTS": ["localhost", "127.0.0.1"],
    }
