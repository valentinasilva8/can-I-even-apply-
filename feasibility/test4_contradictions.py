"""Test 4: contradiction candidates from Greenhouse and Lever postings at heavy H-1B filers.

Usage: python3 test4_contradictions.py
Outputs: postings.csv, results/test4_boards.csv, results/test4_summary.json
"""
import csv
import html
import json
import os
import re
import sqlite3
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import requests

from namenorm import normalize

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "can-i-even-apply-feasibility/0.1 (student capstone research)"}

RELEVANT_WHERE = """(soc_code LIKE '15-2051%' OR soc_code LIKE '15-2041%' OR soc_code LIKE '15-2031%'
 OR soc_code LIKE '13-1161%' OR lower(job_title) LIKE '%data scien%' OR lower(job_title) LIKE '%analyst%'
 OR lower(job_title) LIKE '%statistic%' OR lower(job_title) LIKE '%machine learning%'
 OR lower(job_title) LIKE '%analytics%' OR job_title LIKE '%ML %' OR job_title LIKE '% ML%'
 OR lower(job_title) LIKE '%data engineer%')"""

# First tokens too generic to identify a company on their own.
GENERIC = {"american", "bank", "home", "federal", "tech", "insight", "applied", "infinite", "capital",
           "first", "united", "general", "national", "global", "wal", "the", "new", "data", "tiger",
           "boston", "cloud", "us", "state", "north", "south", "east", "west", "san", "los", "red", "blue"}
# Institutions whose first token says nothing about identity: keep the full normalized name.
FULL_NAME = {"university", "college", "board", "regents", "trustees", "president", "school", "county", "city"}

TITLE_RE = re.compile(r"\bdata\b|analytic|analyst|machine learning|\bml\b|statistic|scientist|"
                      r"\bai\b|\bintern(ship)?s?\b|co-?op\b", re.I)

US_STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ "
                "NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())
US_WORDS = re.compile(r"united states|\busa\b|\bu\.s\.|\bus\b|new york|san francisco|seattle|chicago|boston|"
                      r"austin|los angeles|atlanta|denver|remote", re.I)
NON_US = re.compile(r"canada|toronto|vancouver|london|united kingdom|\buk\b|ireland|dublin|india|bangalore|"
                    r"bengaluru|hyderabad|singapore|germany|berlin|france|paris|japan|tokyo|australia|sydney|"
                    r"brazil|mexico|poland|spain|netherlands|amsterdam|israel|china|korea|philippines|emea|apac",
                    re.I)

PHRASES = {
    # Sponsorship restrictions (the contradiction signal).
    "no sponsorship": (r"\bno (visa |immigration )?sponsorship", "sponsor"),
    "will not sponsor": (r"\bwill not (be able to )?sponsor|\bwon'?t sponsor", "sponsor"),
    "unable to sponsor": (r"\bunable to (provide |offer )?(visa |immigration )?sponsor", "sponsor"),
    "not able to sponsor": (r"\bnot able to (provide |offer )?(visa |immigration )?sponsor", "sponsor"),
    "does not sponsor": (r"\b(does not|do not|doesn'?t|don'?t|cannot|can not|can'?t|is not able to|are not able to)"
                         r" (currently )?(provide |offer )?(visa |immigration |employment )?sponsor", "sponsor"),
    "without sponsorship (now or in the future)": (
        r"without (the need for |requiring |needing )?(current or future |visa |immigration |employer )*sponsorship"
        r"|sponsorship[^.]{0,80}now or in the future|now or in the future[^.]{0,80}sponsorship", "sponsor"),
    # Citizenship / clearance / export (hard legal blocks).
    "US citizen": (r"\bu\.?\s?s\.? citizen|\bunited states citizen|\bus citizen", "closed"),
    "citizenship": (r"\bcitizenship\b", "closed"),
    "security clearance": (r"security clearance|\bts/sci\b|top secret clearance|clearance (is )?required"
                           r"|active (secret )?clearance", "closed"),
    "ITAR": (r"\bitar\b", "closed"),
    "export control": (r"export control", "closed"),
}
EEO_CONTEXT = re.compile(r"(regard(less)? (to|of)|discriminat|protected|equal opportunit|without regard|"
                         r"basis of|national origin|status as)", re.I)


def norm_family(key):
    t = key.split()
    if not t:
        return key
    if t[0] in FULL_NAME:
        return key
    return " ".join(t[:2]) if t[0] in GENERIC and len(t) > 1 else t[0]


def top_employers(n=60):
    con = sqlite3.connect(os.path.join(HERE, "lca.db"))
    rows = con.execute(f"SELECT employer_name_norm, employer_name, COUNT(*) FROM lca WHERE {RELEVANT_WHERE} "
                       "GROUP BY 1, 2").fetchall()
    fam = defaultdict(lambda: {"count": 0, "names": Counter()})
    for norm, raw, c in rows:
        f = norm_family(norm)
        fam[f]["count"] += c
        fam[f]["names"][raw] += c
    ranked = sorted(fam.items(), key=lambda kv: -kv[1]["count"])[:n]
    return [{"family": f, "display": v["names"].most_common(1)[0][0], "relevant_filings": v["count"]}
            for f, v in ranked]


def slug_candidates(family, display):
    toks = family.split()
    words = re.sub(r"[^a-z0-9 ]", "", display.lower()).split()
    c = ["".join(toks), squash(normalize(display)), toks[0], "-".join(toks), "".join(words[:2]), toks[0] + "careers", toks[0] + "jobs",
          toks[0] + "usa", toks[0] + "inc"]
    seen, out = set(), []
    for s in c:
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def get_json(url):
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (404, 400):
                return None
        except (requests.RequestException, ValueError):
            pass
        time.sleep(1 + attempt)
    return None


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def probe(emp, max_slugs=None):
    """Find a board AND confirm it belongs to this employer (short slugs often belong to someone else)."""
    found = {"greenhouse": None, "lever": None, "rejected": []}
    fam = squash(normalize(emp["display"]))
    for s in slug_candidates(emp["family"], emp["display"])[:max_slugs]:
        if not found["greenhouse"]:
            meta = get_json(f"https://boards-api.greenhouse.io/v1/boards/{s}")
            if meta is not None and meta.get("name") is not None:
                if squash(normalize(meta["name"])).startswith(fam) or s == fam:
                    d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs") or {}
                    found["greenhouse"] = (s, len(d.get("jobs", [])))
                else:
                    found["rejected"].append(f"greenhouse:{s} is '{meta['name']}'")
        if not found["lever"]:
            d = get_json(f"https://api.lever.co/v0/postings/{s}?mode=json&limit=20")
            if isinstance(d, list) and d:
                texts = [squash(j.get("descriptionPlain", "") + j.get("additionalPlain", "")) for j in d]
                if sum(fam in t for t in texts) >= max(1, len(texts) // 2):
                    found["lever"] = (s, None)
                else:
                    found["rejected"].append(f"lever:{s} postings do not mention the employer")
    return emp, found


def html_to_text(s):
    s = html.unescape(s or "")
    s = re.sub(r"<(br|/p|/li|/div|/h\d)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"[ \t]+", " ", html.unescape(s)).strip()


def is_us(loc):
    if not loc:
        return True
    if NON_US.search(loc) and not re.search(r"united states|\busa\b|\bus\b", loc, re.I):
        return False
    if US_WORDS.search(loc):
        return True
    return any(f", {st}" in loc or loc.strip().endswith(st) for st in US_STATES)


def fetch_greenhouse(slug):
    d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true") or {}
    for j in d.get("jobs", []):
        yield {"title": j.get("title", ""), "url": j.get("absolute_url", ""),
               "location": (j.get("location") or {}).get("name", ""),
               "text": html_to_text(j.get("content", ""))}


def fetch_lever(slug):
    d = get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json") or []
    for j in d:
        parts = [j.get("descriptionPlain", ""), j.get("additionalPlain", "")]
        for lst in j.get("lists", []):
            parts.append(lst.get("text", "") + "\n" + html_to_text(lst.get("content", "")))
        cats = j.get("categories") or {}
        yield {"title": j.get("text", ""), "url": j.get("hostedUrl", ""),
               "location": cats.get("location", "") or ", ".join(cats.get("allLocations", []) or []),
               "text": "\n".join(parts)}


def scan(text):
    hits, kinds = [], set()
    for name, (pat, kind) in PHRASES.items():
        for m in re.finditer(pat, text, re.I):
            if name == "citizenship" and EEO_CONTEXT.search(text[max(0, m.start() - 120):m.end() + 40]):
                continue
            hits.append(name)
            kinds.add(kind)
            break
    return hits, kinds


def label(kinds, lca_count):
    if "closed" in kinds:
        return "CLOSED"
    if "sponsor" in kinds and lca_count >= 20:
        return "CONTRADICTION"
    if not kinds and lca_count > 0:
        return "OPEN_LIKELY"
    return "UNCLEAR"


def snippet(text, names):
    for name in names:
        m = re.search(PHRASES[name][0], text, re.I)
        if m:
            return re.sub(r"\s+", " ", text[max(0, m.start() - 150):m.end() + 150])
    return ""


def run(start, end, postings_path, tag, max_slugs=None):
    t0 = time.time()
    emps = top_employers(end)[start:]
    with ThreadPoolExecutor(8) as ex:
        probed = list(ex.map(lambda e: probe(e, max_slugs), emps))
    boards_rows, postings = [], []
    for emp, found in probed:
        gh, lv = found["greenhouse"], found["lever"]
        boards_rows.append({"rank": emps.index(emp) + start + 1, "family": emp["family"],
                            "lca_name": emp["display"], "relevant_filings": emp["relevant_filings"],
                            "greenhouse_slug": gh[0] if gh else "", "greenhouse_jobs": gh[1] if gh else "",
                            "lever_slug": lv[0] if lv else "", "rejected_lookalikes": "; ".join(found["rejected"])})
        sources = ([("greenhouse", gh[0], fetch_greenhouse)] if gh else []) + \
                  ([("lever", lv[0], fetch_lever)] if lv else [])
        for src, slug, fn in sources:
            for p in fn(slug):
                if not TITLE_RE.search(p["title"]) or not is_us(p["location"]):
                    continue
                hits, kinds = scan(p["text"])
                postings.append({
                    "company": emp["display"], "title": p["title"], "url": p["url"],
                    "matched_phrases": "; ".join(hits), "employer_lca_count": emp["relevant_filings"],
                    "candidate_label": label(kinds, emp["relevant_filings"]),
                    "source": f"{src}:{slug}", "location": p["location"],
                    "evidence_snippet": snippet(p["text"], hits), "description_chars": len(p["text"]),
                    "description": p["text"],
                })
    with open(os.path.join(HERE, "results", f"test4_boards{tag}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(boards_rows[0]))
        w.writeheader()
        w.writerows(boards_rows)
    cols = ["company", "title", "url", "matched_phrases", "employer_lca_count", "candidate_label",
            "source", "location", "evidence_snippet", "description_chars"]
    with open(postings_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(postings)
    with open(os.path.join(HERE, "results", f"test4_postings_full{tag}.jsonl"), "w") as f:
        for p in postings:
            f.write(json.dumps(p) + "\n")
    summary = {
        "employer_ranks": f"{start + 1}-{start + len(emps)}",
        "employers_checked": len(emps),
        "greenhouse_boards": sum(1 for b in boards_rows if b["greenhouse_slug"]),
        "lever_boards": sum(1 for b in boards_rows if b["lever_slug"]),
        "boards": [(b["lca_name"], b["greenhouse_slug"], b["lever_slug"]) for b in boards_rows
                   if b["greenhouse_slug"] or b["lever_slug"]],
        "employers_with_neither": [b["lca_name"] for b in boards_rows
                                   if not b["greenhouse_slug"] and not b["lever_slug"]],
        "postings_pulled": len(postings),
        "label_counts": dict(Counter(p["candidate_label"] for p in postings)),
        "phrase_counts": dict(Counter(h for p in postings for h in p["matched_phrases"].split("; ") if h)),
        "seconds": round(time.time() - t0, 1),
    }
    json.dump(summary, open(os.path.join(HERE, "results", f"test4_summary{tag}.json"), "w"), indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k != "employers_with_neither"}, indent=2))


def main():
    import sys
    if "--extended" in sys.argv:
        # Mid-size filers (ranks 61-400): checks whether real contradictions exist beyond the giants.
        run(60, 400, os.path.join(HERE, "results", "test4_extended_postings.csv"), "_extended", max_slugs=3)
    else:
        run(0, 60, os.path.join(HERE, "postings.csv"), "")


if __name__ == "__main__":
    main()
