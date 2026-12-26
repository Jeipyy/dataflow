"""Create private Compose settings once, without printing any secrets."""

import os
import secrets
from pathlib import Path


def generate(path: Path) -> None:
    values = {
        "DB_NAME": "dataflow",
        "DB_USER": "dataflow_app",
        "DB_PASSWORD": secrets.token_hex(24),
        "POSTGRES_PASSWORD": secrets.token_hex(24),
        "SECRET_KEY": secrets.token_hex(32),
    }
    with open(
        path, "x", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, 0o600)
    ) as output:
        for name, value in values.items():
            print(f"{name}={value}", file=output)


if __name__ == "__main__":
    try:
        generate(Path(__file__).resolve().parents[1] / ".env")
    except FileExistsError:
        raise SystemExit("Ya existe .env. Se conserva el archivo original.") from None
