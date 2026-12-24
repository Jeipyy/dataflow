from dataflow.__main__ import main


def test_explicit_save(db, sample, monkeypatch, capsys):
    namespace = db.execute("SELECT current_schema()").fetchone()[0]
    monkeypatch.setenv("PGOPTIONS", "-c search_path=" + namespace)
    assert main([str(sample)]) == 0
    assert db.execute("SELECT count(*) FROM imports").fetchone() == (0,)
    assert main([str(sample), "--save"]) == 0
    assert "Insertadas: 20" in capsys.readouterr().out
    assert main([str(sample), "--save"]) == 0
    assert "Existentes: 20" in capsys.readouterr().out
    assert db.execute("SELECT count(*) FROM sales").fetchone() == (20,)
