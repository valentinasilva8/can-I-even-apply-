"""Read-only access to the LCA database (D-023, D-019).

Layers, each tested in tests/test_permissions.py:
  1. URI open with mode=ro&immutable=1 (no writes, no journal, no locks).
  2. PRAGMA query_only=ON.
  3. A sqlite3 authorizer that allows only SELECT, reads of whitelisted tables and columns, and
     ordinary functions. Everything else (INSERT, UPDATE, DELETE, DROP, CREATE, PRAGMA, ATTACH, ...) is
     denied when the statement is prepared. Any column named employer_fein is always denied, even if a
     future build forgets to drop it.
  4. A row cap on every query helper.
"""
import sqlite3
import threading
from pathlib import Path

BLOCKED_COLUMNS = {"employer_fein"}
ALLOWED = {
    "lca": {
        "case_number", "decision_date", "fiscal_year", "source_quarter", "visa_class", "job_title", "soc_code",
        "soc6", "soc_title", "full_time_position", "total_worker_positions", "new_employment", "change_employer",
        "employer_name", "employer_name_norm", "family_id", "employer_state", "worksite_city", "worksite_state",
        "annual_wage", "wage_unit_of_pay", "pw_wage_level", "naics_code",
    },
    "employers": {"employer_name_norm", "employer_name", "family_id", "n_filings", "n_h1b"},
    "families": {"family_id", "family_name", "n_entities", "n_filings", "n_h1b", "how"},
    "aliases": {"alias_norm", "alias_text", "family_id"},
    "dba_keys": {"dba_norm", "dba_text", "family_id", "n_h1b"},
    "meta": {"key", "value"},
    # Text2SQL names its family filter CTE employer_lca (D-087). It is not a stored table.
    # Current SQLite authorizes the underlying lca read. This entry covers a build that
    # authorizes the CTE name instead. Alias columns such as n are not table reads.
    "employer_lca": {
        "case_number", "decision_date", "fiscal_year", "source_quarter", "visa_class", "job_title", "soc_code",
        "soc6", "soc_title", "full_time_position", "total_worker_positions", "new_employment", "change_employer",
        "employer_name", "employer_name_norm", "family_id", "employer_state", "worksite_city", "worksite_state",
        "annual_wage", "wage_unit_of_pay", "pw_wage_level", "naics_code",
    },
}
DENIED_FUNCTIONS = {"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer", "sqlite_offset"}
DEFAULT_MAX_ROWS = 1000

_RECURSIVE = getattr(sqlite3, "SQLITE_RECURSIVE", 33)


def _authorizer(action, arg1, arg2, db_name, trigger):
    if action == sqlite3.SQLITE_SELECT or action == _RECURSIVE:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ:
        table, column = arg1, arg2
        if column in BLOCKED_COLUMNS:
            return sqlite3.SQLITE_DENY
        cols = ALLOWED.get(table)
        if cols is None:
            return sqlite3.SQLITE_DENY
        if column == "" or column in cols:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION:
        return sqlite3.SQLITE_DENY if (arg2 or "").lower() in DENIED_FUNCTIONS else sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def connect(db_path):
    path = Path(db_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"database not found: {path}")
    con = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True, check_same_thread=False)
    con.execute("PRAGMA query_only=ON")
    con.set_authorizer(_authorizer)
    return con


class ReadOnlyDB:
    """One read-only connection per thread (FastAPI runs sync handlers in a thread pool)."""

    def __init__(self, db_path, max_rows=DEFAULT_MAX_ROWS):
        self.db_path = str(db_path)
        self.max_rows = max_rows
        self._local = threading.local()
        connect(self.db_path).close()

    @property
    def conn(self):
        con = getattr(self._local, "con", None)
        if con is None:
            con = self._local.con = connect(self.db_path)
        return con

    def query(self, sql, params=(), max_rows=None):
        """Returns (column names, rows, truncated). Never returns more than max_rows rows."""
        limit = min(max_rows or self.max_rows, self.max_rows)
        cur = self.conn.execute(sql, params)
        rows = cur.fetchmany(limit + 1)
        cols = [d[0] for d in cur.description or []]
        return cols, rows[:limit], len(rows) > limit

    def one(self, sql, params=()):
        row = self.conn.execute(sql, params).fetchone()
        return row

    def meta(self):
        return dict(self.conn.execute("SELECT key, value FROM meta").fetchall())
