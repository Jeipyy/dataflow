import pytest

from scripts.docker_env import generate


def test_private_settings(tmp_path, capsys):
    target = tmp_path / ".env"
    generate(target)
    original = target.read_text()
    values = dict(line.split("=", 1) for line in original.splitlines())
    assert len({values[key] for key in ("DB_PASSWORD", "POSTGRES_PASSWORD", "SECRET_KEY")}) == 3
    with pytest.raises(FileExistsError):
        generate(target)
    assert target.read_text() == original
    assert not capsys.readouterr().out
