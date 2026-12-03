"""Company families: group the legal entities of one brand so filings can be summed (D-009, D-047).

Automatic links (both conservative on purpose):
  1. Same FEIN: name variants of one legal entity (FY2024 onward; FY2023 has no FEIN).
  2. Big filer prefix: a name whose tokens start with the full normalized name of a big filer joins it,
     for example "deloitte consulting" joins "deloitte", and only when both names have the same
     2-digit NAICS code. Single-word heads must be distinctive.
Manual links in data/family_overrides.yaml: named brands with prefixes and exact members, plus names
that must stay alone. An explicit members list can still group names that stay out of automatic links.
Aliases (data/aliases.yaml) point a typed abbreviation at a family.

The family name a student sees is the override name, or else the member with the most filings in the
latest fiscal year of the build.

Build-time only. FEIN never leaves this module.
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field

import yaml

from app.data.namenorm import normalize

HEAD_MIN_H1B = 100          # a "big filer" has at least this many certified H-1B filings in the build years
SINGLE_TOKEN_MIN_LEN = 4
SINGLE_TOKEN_MAX_GROUP = 20  # single-word head only if few distinct names start with that word
MAX_NAMES_PER_FEIN = 10      # a FEIN that is the main FEIN of more names than this is treated as bad data
# First words too common to define a brand on their own.
GENERIC = {
    "american", "global", "national", "united", "first", "general", "international", "advanced", "data",
    "smart", "digital", "info", "information", "systems", "software", "solutions", "consulting", "health",
    "medical", "university", "college", "state", "city", "county", "community", "new", "north", "south",
    "east", "west", "pacific", "atlantic", "central", "capital", "bank", "trust", "star", "sun", "blue",
    "green", "red", "apex", "prime", "premier", "elite", "infinity", "alpha", "omega", "delta", "sigma",
    "meta", "next", "future", "quantum", "cloud", "cyber", "net", "web", "tech", "it", "ai", "us", "usa",
    "children", "regents", "board", "trustees", "school", "institute", "center", "foundation", "texas",
    "california", "florida", "york", "boston", "chicago", "atlanta", "dallas", "houston", "seattle",
    "virginia", "carolina", "ohio", "michigan", "georgia", "penn", "pennsylvania", "illinois", "indiana",
    "the", "and", "of", "for", "one", "pro", "core", "true", "bright", "royal", "golden", "silver",
}


@dataclass
class Entity:
    norm: str
    display: str
    filings: int
    h1b: int
    feins: dict = field(default_factory=dict)  # raw FEIN -> filings
    naics2: str | None = None                  # modal 2-digit NAICS; None if unknown
    filings_latest: int = 0                    # certified filings in the latest fiscal year of the build


class UnionFind:
    def __init__(self, items):
        self.parent = {i: i for i in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def clean_fein(fein):
    digits = re.sub(r"\D", "", str(fein or ""))
    if len(digits) != 9 or len(set(digits)) == 1:
        return None
    return digits


def modal_fein(fein_counts):
    """fein_counts: {raw FEIN: number of filings}. Returns the cleaned FEIN with the most filings."""
    totals = defaultdict(int)
    for f, n in (fein_counts or {}).items():
        cf = clean_fein(f)
        if cf:
            totals[cf] += n
    if not totals:
        return None
    return max(sorted(totals), key=lambda k: totals[k])


def load_yaml(path):
    with open(path) as f:
        return yaml.safe_load(f) or {}


@dataclass
class FamilyResult:
    family_of: dict          # norm -> family_id
    families: list           # dicts: family_id, family_name, members (norms), n_filings, n_h1b, how
    stats: dict
    by_norm: dict

    def family_rows(self):
        return [(f["family_id"], f["family_name"], len(f["members"]), f["n_filings"], f["n_h1b"], f["how"])
                for f in self.families]

    def top_families(self, n):
        out = []
        for f in sorted(self.families, key=lambda f: -f["n_h1b"])[:n]:
            members = sorted(f["members"], key=lambda m: -self.by_norm[m].h1b)
            out.append({"family_id": f["family_id"], "family_name": f["family_name"], "how": f["how"],
                        "n_h1b": f["n_h1b"], "n_entities": len(members),
                        "members": [f"{self.by_norm[m].display} ({self.by_norm[m].h1b})" for m in members[:12]]})
        return out


def _starts_with(tokens, head_tokens):
    return len(tokens) > len(head_tokens) and tokens[:len(head_tokens)] == head_tokens


def build_families(entities, overrides):
    by_norm = {e.norm: e for e in entities}
    norms = sorted(by_norm)
    uf = UnionFind(norms)
    keep_alone = {normalize(n) for n in overrides.get("keep_separate", []) or []}
    stats = defaultdict(int)
    how = defaultdict(set)

    # Each name is linked through its most used FEIN only, so one mistyped row cannot merge two companies.
    fein_names = defaultdict(set)
    for e in entities:
        cf = modal_fein(e.feins)
        if cf:
            fein_names[cf].add(e.norm)
    for cf, names in fein_names.items():
        names = sorted(n for n in names if n not in keep_alone)
        if len(names) > MAX_NAMES_PER_FEIN:
            stats["feins_ignored_too_many_names"] += 1
            continue
        for n in names[1:]:
            if uf.find(n) != uf.find(names[0]):
                stats["fein_links"] += 1
                how[n].add("fein")
                how[names[0]].add("fein")
            uf.union(names[0], n)

    tokens = {n: n.split() for n in norms}
    first_word_groups = defaultdict(list)
    for n in norms:
        first_word_groups[tokens[n][0]].append(n)
    for head in norms:
        e = by_norm[head]
        if e.h1b < HEAD_MIN_H1B or head in keep_alone:
            continue
        ht = tokens[head]
        if len(ht) == 1:
            w = ht[0]
            if len(w) < SINGLE_TOKEN_MIN_LEN or w in GENERIC or len(first_word_groups[w]) > SINGLE_TOKEN_MAX_GROUP:
                stats["single_word_heads_skipped"] += 1
                continue
        elif ht[0] in GENERIC and len(ht) == 2 and ht[1] in GENERIC:
            stats["generic_heads_skipped"] += 1
            continue
        for n in first_word_groups[ht[0]]:
            if n in keep_alone or not _starts_with(tokens[n], ht):
                continue
            # Prefix merges stay inside one 2-digit NAICS sector. A missing code does not match.
            if not (e.naics2 and by_norm[n].naics2 == e.naics2):
                stats["prefix_skipped_naics"] += 1
                continue
            if uf.find(n) != uf.find(head):
                stats["prefix_links"] += 1
                how[n].add("prefix")
                how[head].add("prefix")
            uf.union(head, n)

    override_name = {}
    for brand in overrides.get("families", []) or []:
        members = set()
        for m in brand.get("members", []) or []:
            k = normalize(m)
            if k in by_norm:
                members.add(k)
            else:
                stats["override_members_not_in_data"] += 1
        for p in brand.get("prefixes", []) or []:
            pt = normalize(p).split()
            if not pt:
                continue
            for n in first_word_groups.get(pt[0], []):
                # keep_separate blocks a brand prefix too. Explicit members below are the exception.
                if n not in keep_alone and tokens[n][:len(pt)] == pt:
                    members.add(n)
        excluded = {normalize(x) for x in brand.get("exclude", []) or []}
        # Explicit members still join when keep_separate blocked an automatic link, so a split-off
        # brand can keep its own name variants together.
        members = sorted(m for m in members if m not in excluded)
        if not members:
            stats["override_families_empty"] += 1
            continue
        for m in members[1:]:
            uf.union(members[0], m)
        for m in members:
            how[m].add("override")
        override_name[uf.find(members[0])] = brand["name"]

    groups = defaultdict(list)
    for n in norms:
        groups[uf.find(n)].append(n)
    final_names = {}
    for root, name in override_name.items():
        final_names[uf.find(root)] = name

    fams = []
    for root, members in groups.items():
        n_filings = sum(by_norm[m].filings for m in members)
        n_h1b = sum(by_norm[m].h1b for m in members)
        # No override name: the member with the most filings in the latest year. Ties break on
        # total filings, then H-1B filings, then the normalized name.
        named = max(members, key=lambda m: (by_norm[m].filings_latest, by_norm[m].filings, by_norm[m].h1b, m))
        hows = set().union(*(how[m] for m in members))
        label = "override" if "override" in hows else "+".join(sorted(hows)) if hows else "single"
        fams.append({"family_name": final_names.get(root, by_norm[named].display), "members": members,
                     "n_filings": n_filings, "n_h1b": n_h1b, "how": label, "root": root})
    fams.sort(key=lambda f: (-f["n_filings"], f["root"]))
    family_of = {}
    for i, f in enumerate(fams, start=1):
        f["family_id"] = i
        for m in f["members"]:
            family_of[m] = i
    stats["entities"] = len(norms)
    stats["families"] = len(fams)
    stats["multi_entity_families"] = sum(len(f["members"]) > 1 for f in fams)
    stats["override_families"] = len(override_name)
    return FamilyResult(family_of, fams, dict(stats), by_norm)


def resolve_aliases(aliases_cfg, result):
    """aliases.yaml maps a typed alias to a family name from overrides or to an employer name.
    Returns rows (alias_norm, alias_text, family_id). Fails loudly if a target is unknown."""
    by_name = {f["family_name"].lower(): f["family_id"] for f in result.families}
    rows, missing = [], []
    for alias, target in sorted((aliases_cfg.get("aliases") or {}).items()):
        fid = by_name.get(str(target).lower())
        if fid is None:
            fid = result.family_of.get(normalize(str(target)))
        if fid is None:
            missing.append(f"{alias} -> {target}")
            continue
        rows.append((normalize(str(alias)), str(alias), fid))
    if missing:
        raise ValueError("aliases.yaml targets not found in the data: " + "; ".join(missing))
    seen = set()
    for a, _, _ in rows:
        if a in seen:
            raise ValueError(f"duplicate alias after normalization: {a}")
        seen.add(a)
    return rows
