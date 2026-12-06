"""Employer name matcher: brand name as a student types it -> LCA employer.

Layers: (1) suffix normalization, (2) exact / token-prefix / fuzzy scoring with a small popularity
prior (students mostly search large employers), (3) optional Gemini tie-breaker when the top two
candidates belong to different companies and are close.
"""
import math
import os
import re
import sqlite3

from rapidfuzz import fuzz, process

from namenorm import normalize

HERE = os.path.dirname(os.path.abspath(__file__))


class Matcher:
    def __init__(self, db_path=os.path.join(HERE, "lca.db")):
        con = sqlite3.connect(db_path)
        self.keys = {}  # norm key -> (filings, best raw name)
        for norm, raw, n in con.execute(
                "SELECT employer_name_norm, employer_name, n_filings FROM employers ORDER BY n_filings DESC"):
            if not norm:
                continue
            if norm in self.keys:
                self.keys[norm] = (self.keys[norm][0] + n, self.keys[norm][1])
            else:
                self.keys[norm] = (n, raw)
        con.close()
        self.key_list = list(self.keys)
        self.nospace = [k.replace(" ", "") for k in self.key_list]

    @staticmethod
    def family(key):
        return key.replace(" ", "")[:6]

    def similarity(self, q, k):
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

    def candidates(self, query, limit=5):
        q = normalize(query)
        if not q:
            return q, []
        pool = set()
        for scorer in (fuzz.WRatio, fuzz.token_sort_ratio):
            pool.update(m[2] for m in process.extract(q, self.key_list, scorer=scorer, limit=40))
        qs = q.replace(" ", "")
        pool.update(i for i, k in enumerate(self.nospace) if k.startswith(qs))
        scored = []
        for i in pool:
            k = self.key_list[i]
            n, raw = self.keys[k]
            sim = self.similarity(q, k)
            scored.append({"key": k, "employer_name": raw, "filings": n, "sim": sim,
                           "score": sim + 4 * math.log10(1 + n)})
        scored.sort(key=lambda c: -c["score"])
        return q, scored[:limit * 4]

    def match(self, query, use_llm=False):
        q, cands = self.candidates(query)
        if not cands:
            return {"query": query, "match": None, "confidence": 0.0, "method": "none"}
        top = cands[0]
        rival = next((c for c in cands[1:] if self.family(c["key"]) != self.family(top["key"])), None)
        margin = top["score"] - rival["score"] if rival else 20.0
        conf = (top["sim"] / 100) * (0.5 + 0.5 * min(1.0, max(margin, 0) / 10))
        result = {"query": query, "normalized": q, "match": top["employer_name"], "filings": top["filings"],
                  "confidence": round(conf, 2), "method": "fuzzy",
                  "runner_up": rival["employer_name"] if rival else None}
        if use_llm and conf < 0.6:
            result.update(self._llm_tiebreak(query, cands[:6]) or {})
        return result

    def _llm_tiebreak(self, query, cands):
        from llm import complete, llm_available
        if not llm_available():
            return {"method": "fuzzy (LLM tie-breaker skipped: no credentials)"}
        opts = "\n".join(f"{i + 1}. {c['employer_name']} ({c['filings']} H-1B LCAs)" for i, c in enumerate(cands))
        ans = complete(
            f'A student typed the company name "{query}". Which US employer below is the same company '
            f"(a subsidiary of the same parent counts)? Reply with only the number, or 0 if none.\n{opts}")
        m = re.search(r"\d+", ans)
        pick = int(m.group()) if m else 0
        if 1 <= pick <= len(cands):
            c = cands[pick - 1]
            return {"match": c["employer_name"], "filings": c["filings"], "confidence": 0.8, "method": "llm"}
        return {"match": None, "confidence": 0.0, "method": "llm: none"}
