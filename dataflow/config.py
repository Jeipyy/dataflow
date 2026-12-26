"""Environment settings for local web execution."""

import os
import secrets
import tempfile
from pathlib import Path


def settings():
    return {
        **{k: os.getenv(k) for k in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")},
        "SECRET_KEY": os.getenv("SECRET_KEY") or secrets.token_hex(32),
        "SESSION_COOKIE_SAMESITE": "Lax",
        "MAX_CONTENT_LENGTH": int(os.getenv("MAX_CONTENT_LENGTH", 6 * 1024**2)),
        "UPLOAD_DIR": Path(os.getenv("DATAFLOW_UPLOAD_DIR") or
                           Path(tempfile.gettempdir()) / "dataflow-previews"),
        "UPLOAD_TTL": int(os.getenv("UPLOAD_TTL", 1800)),
        "TESTING": False,
        "TRUSTED_HOSTS": ["localhost", "127.0.0.1"],
    }
