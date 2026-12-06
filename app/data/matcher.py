"""Employer matcher: a brand name as a student types it -> one company family (D-009, D-048).

Upgraded from docs/process/feasibility/matcher.py:
  - aliases first (Citi, BofA, JPM, ...), from the aliases table built from data/aliases.yaml
  - a d/b/a or dba brand is an extra key for the same family (D-060), used only when that key is
    not already an employer name or an alias
  - candidates are scored per legal entity, then reported as the entity's company family, with the
    family's H-1B filings as the popularity prior
  - the runner-up is the best candidate from a different family
  - below NOT_FOUND_BELOW the answer is "not found" (history becomes UNCLEAR), never a guess
The LLM tie-breaker is not wired (D-091). The 0.6 cutoff still decides not_found.
"""
import math

from rapidfuzz import fuzz, process

from app.data.namenorm import normalize

NOT_FOUND_BELOW = 0.6
MAX_ENTITIES_SHOWN = 8


class Matcher:
    def __init__(self, db):
        self.db = db
        con = db.conn
        self.families = {fid: {"family_name": name, "n_h1b": h1b, "n_entities": n_ent}
                         for fid, name, h1b, n_ent in con.execute(
                             "SELECT family_id, family_name, n_h1b, n_entities FROM families")}
        self.aliases = dict(con.execute("SELECT alias_norm, family_id FROM aliases").fetchall())
        self.entities = {}
        for norm, raw, fid, h1b in con.execute(
                "SELECT employer_name_norm, employer_name, family_id, n_h1b FROM employers"):
            if norm:
                self.entities[norm] = (fid, raw, h1b or 0)
        for norm, text, fid, h1b in con.execute(
                "SELECT dba_norm, dba_text, family_id, n_h1b FROM dba_keys"):
            if norm and norm not in self.entities and norm not in self.aliases:
                self.entities[norm] = (fid, text, h1b or 0)
        self.key_list = list(self.entities)
        self.nospace = [k.replace(" ", "") for k in self.key_list]

    @staticmethod
    def similarity(q, k):
        if q == k:
            return 100.0
        qt, kt = q.split(), k.split()
        if kt[:len(qt)] == qt:
            return 92.0 - min(len(kt) - len(qt), 4)
        qs, ks = q.replace(" ", ""), k.replace(" ", "")
        if qs == ks:
            return 98.0
        if ks.startswith(qs) and len(qs) >= 3:
            return 80.0
        return 0.9 * fuzz.token_sort_ratio(q, k)

    def candidates(self, q, limit=20):
        pool = set()
        for scorer in (fuzz.WRatio, fuzz.token_sort_ratio):
            pool.update(m[2] for m in process.extract(q, self.key_list, scorer=scorer, limit=40))
        qs = q.replace(" ", "")
        if len(qs) >= 3:
            pool.update(i for i, k in enumerate(self.nospace) if k.startswith(qs))
        scored = []
        for i in pool:
            k = self.key_list[i]
            fid, raw, _ = self.entities[k]
            sim = self.similarity(q, k)
            fam_h1b = self.families[fid]["n_h1b"] or 0
            scored.append({"key": k, "entity": raw, "family_id": fid, "sim": sim,
                           "score": sim + 4 * math.log10(1 + fam_h1b)})
        scored.sort(key=lambda c: (-c["score"], c["key"]))
        return scored[:limit]

    def family_entities(self, family_id):
        _, rows, _ = self.db.query(
            "SELECT employer_name, n_h1b FROM employers WHERE family_id = ? ORDER BY n_h1b DESC, employer_name",
            (family_id,), max_rows=MAX_ENTITIES_SHOWN)
        return [{"name": n, "h1b_filings": h or 0} for n, h in rows]

    def _found(self, query, q, fid, method, confidence, entity=None, runner_up=None):
        fam = self.families[fid]
        return {"query": query, "normalized": q, "status": "found", "method": method,
                "family_id": fid, "family_name": fam["family_name"], "family_h1b_filings": fam["n_h1b"],
                "n_entities": fam["n_entities"], "entities": self.family_entities(fid),
                "matched_entity": entity, "confidence": round(confidence, 2), "runner_up": runner_up}

    def match(self, query):
        q = normalize(query or "")
        not_found = {"query": query, "normalized": q, "status": "not_found", "method": "none",
                     "family_id": None, "family_name": None, "confidence": 0.0}
        if not q:
            return not_found
        if q in self.aliases:
            return self._found(query, q, self.aliases[q], "alias", 1.0)
        cands = self.candidates(q)
        if not cands:
            return not_found
        top = cands[0]
        rival = next((c for c in cands[1:] if c["family_id"] != top["family_id"]), None)
        margin = top["score"] - rival["score"] if rival else 20.0
        conf = (top["sim"] / 100) * (0.5 + 0.5 * min(1.0, max(margin, 0) / 10))
        runner_up = self.families[rival["family_id"]]["family_name"] if rival else None
        if conf < NOT_FOUND_BELOW:
            not_found.update({"confidence": round(conf, 2), "method": "fuzzy",
                              "closest": self.families[top["family_id"]]["family_name"], "runner_up": runner_up})
            return not_found
        return self._found(query, q, top["family_id"], "exact" if top["sim"] == 100 else "fuzzy", conf,
                           entity=top["entity"], runner_up=runner_up)
