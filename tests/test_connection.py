import pytest

from dataflow.database.connection import ConfigurationError, connect


def test_missing_settings(monkeypatch):
    monkeypatch.delenv("DB_HOST", raising=False)
    with pytest.raises(ConfigurationError, match="DB_HOST"):
        connect()


def test_bad_port(monkeypatch):
    for name in ("HOST", "PORT", "NAME", "USER", "PASSWORD"):
        monkeypatch.setenv("DB_" + name, "invalid")
    with pytest.raises(ConfigurationError, match="DB_PORT"):
        connect()
