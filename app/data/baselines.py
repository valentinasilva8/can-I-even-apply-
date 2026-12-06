"""Company baselines for the takeaway. Counts only. No model call.

Built once at startup from certified H-1B rows. The page reads them from GET /baselines.
They are not card fields.

Percentile: among employers with any certified H-1B in the last two fiscal years in the
database, the share with a strictly smaller filing count in those two years. The card's
own yearly average still uses every year on the card.

Level I share: entry-level filings divided by filings, across every sponsor, for every
fiscal year in the database.

Rank: among employers with at least one certified H-1B in the same role-family SOC codes
and the same state, over those same years. Rank 1 filed the most. Returned only when the
card knows both the role family and the state.
"""
import bisect
import re

from app.data.history import RECENT_YEARS

_SOC = re.compile(r"^\d{2}-\d{4}$")
_STATE = re.compile(r"^[A-Z]{2}$")


class Baselines:
    def __init__(self, recent_years, two_year, sorted_counts, level_i, filings, id_by_name, role_index, all_years=None):
        self.recent_years = list(recent_years)
        self.all_years = list(all_years if all_years is not None else recent_years)
        self.two_year = two_year
        self.sorted_counts = sorted_counts
        self.sponsors = len(sorted_counts)
        self.level_i = level_i
        self.filings = filings
        self.id_by_name = id_by_name
        self.role_index = role_index

    def lookup(self, family, state="", soc_codes=None):
        name = (family or "").strip()[:200]
        known = name in self.id_by_name
        count = self.two_year.get(name)
        below = None
        if count is not None and self.sponsors:
            below = bisect.bisect_left(self.sorted_counts, count)
        rank, ranked_of = self._rank(name, state, soc_codes or [])
        return {
            "known": known,
            "recent_years": self.recent_years,
            "sponsors": self.sponsors,
            "two_year_filings": count or 0,
            "below": below,
            "level_i": self.level_i,
            "filings": self.filings,
            "rank": rank,
            "ranked_of": ranked_of,
        }

    def _rank(self, name, state, soc_codes):
        family_id = self.id_by_name.get(name)
        if family_id is None or not _STATE.fullmatch(state or ""):
            return None, None
        codes = [code for code in soc_codes if _SOC.fullmatch(code or "")]
        if not codes:
            return None, None
        totals = {}
        for row in self.role_totals(state, codes):
            totals[row["family_id"]] = row["filings"]
        mine = totals.get(family_id, 0)
        if mine <= 0:
            return None, None
        better = sum(1 for filings in totals.values() if filings > mine)
        return better + 1, len(totals)

    def role_totals(self, state, soc_codes):
        """Filings and Level I counts by employer for these SOC codes in one state.

        The index is the startup GROUP BY. This adds those rows up. It does not
        read individual filings.
        """
        if not _STATE.fullmatch(state or ""):
            return []
        codes = [code for code in soc_codes if _SOC.fullmatch(code or "")]
        if not codes:
            return []
        names = {family_id: name for name, family_id in self.id_by_name.items()}
        totals = {}
        for code in codes:
            for row in self.role_index.get((state, code), ()):
                family_id, filings = row[0], row[1]
                level_i = row[2] if len(row) > 2 else 0
                slot = totals.setdefault(family_id, [0, 0])
                slot[0] += int(filings)
                slot[1] += int(level_i)
        out = [
            {
                "family_id": family_id,
                "name": names.get(family_id) or "",
                "filings": filings,
                "level_i": level_i,
            }
            for family_id, (filings, level_i) in totals.items()
            if filings > 0
        ]
        out.sort(key=lambda row: (-row["filings"], row["name"].lower()))
        return out


def _years(db):
    rows = db.conn.execute(
        "SELECT DISTINCT fiscal_year FROM lca WHERE fiscal_year IS NOT NULL ORDER BY fiscal_year"
    ).fetchall()
    return [row[0] for row in rows]


def _marks(n):
    return ",".join("?" * n)


def build_baselines(db):
    """One pass over the database. Uses the connection directly so the row cap cannot drop employers."""
    years = _years(db)
    if not years:
        return Baselines([], {}, [], 0, 0, {}, {})
    recent = years[-RECENT_YEARS:]
    level_i, filings = db.conn.execute(
        f"""
        SELECT COALESCE(SUM(pw_wage_level = 'I'), 0), COUNT(*)
        FROM lca
        WHERE visa_class = 'H-1B' AND fiscal_year IN ({_marks(len(years))})
        """,
        years,
    ).fetchone()
    named = db.conn.execute(
        f"""
        SELECT f.family_name, COUNT(*)
        FROM lca AS l
        JOIN families AS f ON f.family_id = l.family_id
        WHERE l.visa_class = 'H-1B' AND l.fiscal_year IN ({_marks(len(recent))})
        GROUP BY f.family_id, f.family_name
        """,
        recent,
    ).fetchall()
    two_year = {name: count for name, count in named}
    id_rows = db.conn.execute("SELECT family_id, family_name FROM families").fetchall()
    id_by_name = {name: family_id for family_id, name in id_rows}
    grouped = db.conn.execute(
        f"""
        SELECT family_id, worksite_state, soc6, COUNT(*),
               COALESCE(SUM(pw_wage_level = 'I'), 0)
        FROM lca
        WHERE visa_class = 'H-1B'
          AND fiscal_year IN ({_marks(len(years))})
          AND worksite_state IS NOT NULL AND worksite_state != ''
          AND soc6 IS NOT NULL AND soc6 != ''
        GROUP BY family_id, worksite_state, soc6
        """,
        years,
    ).fetchall()
    role_index = {}
    for family_id, state, soc, count, level_i_count in grouped:
        role_index.setdefault((state, soc), []).append((family_id, int(count), int(level_i_count)))
    return Baselines(
        recent, two_year, sorted(two_year.values()), int(level_i), int(filings),
        id_by_name, role_index, years,
    )
