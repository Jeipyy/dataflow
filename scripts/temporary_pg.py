"""Disposable local PostgreSQL for integration tests and demonstrations."""

import os
import secrets
import socket
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def isolated_server(binaries):
    """Initialize a fresh local server and remove its files on normal exit."""
    with tempfile.TemporaryDirectory(prefix="dataflow-pg-") as folder:
        yield from _temporary_server(binaries, Path(folder))


def _temporary_server(binaries, root):
    data = root / "data"
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    secret = secrets.token_urlsafe(32)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory(dir=root) as folder:
        key_file = Path(folder) / "init"
        key_file.write_text(secret, encoding="ascii")
        subprocess.run(
            [
                binaries / "initdb",
                "-D",
                data,
                "-U",
                "df_test",
                "--auth=scram-sha-256",
                "--pwfile",
                key_file,
                "--no-locale",
                "-E",
                "UTF8",
            ],
            env=env,
            check=True,
            creationflags=flags,
        )
    ctl = [binaries / "pg_ctl", "-D", data, "-w"]
    options = f"-h 127.0.0.1 -p {port}"
    if os.name != "nt":
        options += " -c unix_socket_directories=''"
    subprocess.run(
        ctl + ["-l", root / "server.log", "-o", options, "start"],
        env=env,
        check=True,
        creationflags=flags,
    )
    try:
        yield dict(
            HOST="127.0.0.1", PORT=str(port), USER="df_test", NAME="postgres", PASSWORD=secret
        )
    finally:
        subprocess.run(ctl + ["-m", "fast", "stop"], env=env, check=True, creationflags=flags)
