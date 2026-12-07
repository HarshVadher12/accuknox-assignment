from pathlib import Path

import pytest

import csv_to_sqlite as c

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "users.csv"


def test_import_validates_and_dedupes(tmp_path):
    with c.connect(tmp_path / "u.db") as conn:
        r = c.import_csv(SAMPLE, conn)
        emails = [e for (e,) in conn.execute("SELECT email FROM users ORDER BY id")]
    assert r.read == 8 and r.inserted == 5 and r.duplicates == 1 and len(r.invalid) == 2
    assert "rohan.mehta@example.com" in emails  # trimmed + lower-cased


def test_rerun_skips_existing_and_upsert_updates(tmp_path):
    db = tmp_path / "u.db"
    with c.connect(db) as conn:
        c.import_csv(SAMPLE, conn)
        again = c.import_csv(SAMPLE, conn)
        assert again.inserted == 0 and again.duplicates == 6
        up = c.import_csv(SAMPLE, conn, upsert=True)
        assert up.updated == 5 and up.inserted == 0
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 5


def test_missing_column_raises(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("full_name,mail\nA,a@b.com\n")
    with c.connect(tmp_path / "u.db") as conn, pytest.raises(ValueError, match="missing required"):
        c.import_csv(bad, conn)
