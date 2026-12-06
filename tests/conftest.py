import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from offline.build_db import SHIP_COLS  # noqa: E402

REAL_DB = ROOT / "data" / "lca.db"
COLS = [c for c, _ in SHIP_COLS]


def lca_row(**kw):
    base = dict.fromkeys(COLS)
    base.update({"visa_class": "H-1B", "total_worker_positions": 1, "new_employment": 0})
    base.update(kw)
    return base


def make_db(path, rows, families, employers, aliases=(), meta=None, with_fein=False, dba_keys=()):
    """families: [(id, name, n_entities, n_filings, n_h1b, how)]; employers: [(norm, name, fid, n, h1b)]."""
    con = sqlite3.connect(path)
    extra = ", employer_fein TEXT" if with_fein else ""
    con.execute(f"CREATE TABLE lca ({', '.join(f'{c} {t}' for c, t in SHIP_COLS)}{extra})")
    for r in rows:
        cols = COLS + (["employer_fein"] if with_fein else [])
        vals = [r.get(c) for c in COLS] + (["12-3456789"] if with_fein else [])
        con.execute(f"INSERT INTO lca ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", vals)
    con.execute("CREATE TABLE families (family_id INTEGER PRIMARY KEY, family_name TEXT, n_entities INTEGER, "
                "n_filings INTEGER, n_h1b INTEGER, how TEXT)")
    con.executemany("INSERT INTO families VALUES (?,?,?,?,?,?)", families)
    con.execute("CREATE TABLE employers (employer_name_norm TEXT PRIMARY KEY, employer_name TEXT, family_id INTEGER, "
                "n_filings INTEGER, n_h1b INTEGER)")
    con.executemany("INSERT INTO employers VALUES (?,?,?,?,?)", employers)
    con.execute("CREATE TABLE aliases (alias_norm TEXT PRIMARY KEY, alias_text TEXT, family_id INTEGER)")
    con.executemany("INSERT INTO aliases VALUES (?,?,?)", aliases)
    con.execute("CREATE TABLE dba_keys (dba_norm TEXT PRIMARY KEY, dba_text TEXT, family_id INTEGER, n_h1b INTEGER)")
    con.executemany("INSERT INTO dba_keys VALUES (?,?,?,?)", dba_keys)
    con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    con.executemany("INSERT INTO meta VALUES (?,?)", (meta or {"tag": "test", "years": "[2025, 2026]"}).items())
    con.execute("CREATE TABLE secret_stuff (x TEXT)")
    con.commit()
    con.close()
    return path


@pytest.fixture(autouse=True)
def dev_corpus_uses_the_gemini_file(monkeypatch):
    """Unit tests read the committed Gemini vectors. Production startup checks the route."""
    import importlib

    import app.pipeline.check as check

    # app.rag.retrieve is also the name of a function on the package, so a normal
    # import returns that function. import_module returns the module.
    retrieve = importlib.import_module("app.rag.retrieve")
    real_load = retrieve.load_index

    def gemini_index(corpus_dir=None):
        return real_load(corpus_dir, route="gemini")

    monkeypatch.setattr(retrieve, "get_index", gemini_index)
    monkeypatch.setattr(check, "get_index", gemini_index)
    monkeypatch.setattr("app.main.assert_corpus_matches_route", lambda cfg, directory=None: None)


@pytest.fixture
def tiny_db(tmp_path):
    rows = []
    # Family 1 "Acme": 2026: 12 Level I new-employment filings in 15-2051 NY; 2025: 3 Level II continuing in 15-1252 CA.
    for i in range(12):
        rows.append(lca_row(case_number=f"A26-{i}", fiscal_year=2026, family_id=1, employer_name="Acme Corp",
                            employer_name_norm="acme", soc6="15-2051", worksite_state="NY", pw_wage_level="I",
                            new_employment=1, total_worker_positions=2))
    for i in range(3):
        rows.append(lca_row(case_number=f"A25-{i}", fiscal_year=2025, family_id=1, employer_name="Acme Labs LLC",
                            employer_name_norm="acme labs", soc6="15-1252", worksite_state="CA",
                            pw_wage_level="II", new_employment=0))
    # Non-H-1B rows never count (D-018).
    rows.append(lca_row(case_number="A26-E3", fiscal_year=2026, family_id=1, employer_name="Acme Corp",
                        employer_name_norm="acme", soc6="15-2051", worksite_state="NY", pw_wage_level="I",
                        new_employment=1, visa_class="E-3 Australian"))
    # Family 2 "Beta": 2 filings only.
    for i in range(2):
        rows.append(lca_row(case_number=f"B-{i}", fiscal_year=2026, family_id=2, employer_name="Beta Inc",
                            employer_name_norm="beta", soc6="15-2051", worksite_state="TX", pw_wage_level="I",
                            new_employment=1))
    families = [(1, "Acme", 2, 16, 15, "prefix"), (2, "Beta Inc", 1, 2, 2, "single")]
    employers = [("acme", "Acme Corp", 1, 13, 12), ("acme labs", "Acme Labs LLC", 1, 3, 3),
                 ("beta", "Beta Inc", 2, 2, 2)]
    aliases = [("acm", "ACM", 1)]
    return make_db(tmp_path / "tiny.db", rows, families, employers, aliases, with_fein=True)
