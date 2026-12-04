"""Read-only access layer (D-023) and FEIN block (D-019)."""
import sqlite3

import pytest

from app.data.db import ReadOnlyDB, connect
from tests.conftest import REAL_DB


@pytest.mark.parametrize("sql", [
    "INSERT INTO lca (case_number) VALUES ('x')",
    "UPDATE lca SET employer_name = 'x'",
    "DELETE FROM lca",
    "DROP TABLE lca",
    "CREATE TABLE t (x)",
    "CREATE INDEX i ON lca(case_number)",
    "ALTER TABLE lca ADD COLUMN y TEXT",
    "PRAGMA table_info(lca)",
    "PRAGMA query_only=OFF",
    "ATTACH DATABASE ':memory:' AS m",
    "SELECT employer_fein FROM lca",
    "SELECT * FROM lca",  # * expands to employer_fein in this test DB, so it must fail too
    "SELECT COUNT(employer_fein) FROM lca",
    "SELECT case_number FROM lca WHERE employer_fein = '12-3456789'",
    "SELECT name FROM sqlite_master",
    "SELECT x FROM secret_stuff",
    "SELECT load_extension('x')",
    "VACUUM",
    "BEGIN IMMEDIATE",
])
def test_denied(tiny_db, sql):
    con = connect(tiny_db)
    with pytest.raises(sqlite3.DatabaseError):
        con.execute(sql).fetchall()


def test_allowed_select(tiny_db):
    con = connect(tiny_db)
    assert con.execute("SELECT COUNT(*) FROM lca").fetchone()[0] == 18
    rows = con.execute("SELECT f.family_name, COUNT(*) FROM lca l JOIN families f USING (family_id) "
                       "GROUP BY 1 ORDER BY 1").fetchall()
    assert rows == [("Acme", 16), ("Beta Inc", 2)]
    con.execute("WITH t AS (SELECT soc6 FROM lca) SELECT COUNT(DISTINCT soc6) FROM t").fetchone()


def test_file_is_not_modified(tiny_db):
    before = tiny_db.read_bytes()
    con = connect(tiny_db)
    for sql in ("DELETE FROM lca", "DROP TABLE lca"):
        with pytest.raises(sqlite3.DatabaseError):
            con.execute(sql)
    con.close()
    assert tiny_db.read_bytes() == before


def test_row_cap(tiny_db):
    db = ReadOnlyDB(tiny_db, max_rows=5)
    cols, rows, truncated = db.query("SELECT case_number FROM lca")
    assert cols == ["case_number"] and len(rows) == 5 and truncated
    _, rows, truncated = db.query("SELECT case_number FROM lca", max_rows=100)
    assert len(rows) == 5, "a caller cannot raise the cap above the configured maximum"
    _, rows, truncated = db.query("SELECT case_number FROM lca WHERE family_id = 2")
    assert len(rows) == 2 and not truncated


@pytest.mark.skipif(not REAL_DB.exists(), reason="data/lca.db not built")
def test_real_db_has_no_fein_column():
    raw = sqlite3.connect(f"file:{REAL_DB}?mode=ro", uri=True)
    for (table,) in raw.execute("SELECT name FROM sqlite_master WHERE type = 'table'"):
        cols = [r[1].lower() for r in raw.execute(f"PRAGMA table_info({table})")]
        assert not any("fein" in c for c in cols), f"{table} has a FEIN column"
    raw.close()
    with pytest.raises(sqlite3.DatabaseError):
        connect(REAL_DB).execute("DELETE FROM lca")
