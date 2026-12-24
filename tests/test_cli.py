from dataflow.__main__ import main


def test_default_without_database(monkeypatch, capsys, sample):
    monkeypatch.delenv("DB_HOST", raising=False)
    assert main([str(sample)]) == 0
    assert "2000000 CLP" in capsys.readouterr().out
    assert main([str(sample), "--save"]) == 4
    assert "DB_HOST" in capsys.readouterr().err


def test_invalid_and_missing(capsys, sample, tmp_path):
    assert main([str(sample.with_name("sales_invalid.csv"))]) == 3
    assert "Conflictos: 1" in capsys.readouterr().out
    assert main([str(tmp_path / "missing.csv")]) == 2
    assert "Error de archivo" in capsys.readouterr().err
