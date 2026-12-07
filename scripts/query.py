"""Query the library. Reads source files directly, so it is always current.

    python scripts/query.py search "DML"                # concept aliases + keywords + full text
    python scripts/query.py search "DML" --json         # machine-readable
    python scripts/query.py concept "DML"               # resolve a term: definition, aliases, broader/narrower
    python scripts/query.py author "Chernozhukov"
    python scripts/query.py topic estimation/ml-based   # prefix match: "estimation" includes all subtopics
    python scripts/query.py get chernozhukov2018double  # full entry
    python scripts/query.py stats

Filters for search/author/topic: --type paper --level intro --role tutorial --since 2020
"""
from __future__ import annotations

import argparse
import json
import sys

from lib import (Entry, canonical_author, children_map, descendants, load_concepts, load_entries,
                 load_people, load_topics, norm, resolve_concepts, short_authors)

from build import ROLE_ORDER

# match strength, shown to the agent so it can explain why something was included
RANK = {"concept": 0, "narrower-concept": 1, "keyword": 2, "text": 3, "related-concept": 4}


def _filters(entries: list[Entry], a) -> list[Entry]:
    out = []
    for e in entries:
        fm = e.fm
        if a.type and fm.get("type") != a.type:
            continue
        if a.level and fm.get("level") != a.level:
            continue
        if a.role and fm.get("role") != a.role:
            continue
        if a.since and (fm.get("year") or 0) < a.since:
            continue
        out.append(e)
    return out


def _as_dict(e: Entry, why: str | None = None, full: bool = False) -> dict:
    fm = e.fm
    d = {"id": e.id, "title": fm.get("title"), "authors": fm.get("authors"), "year": fm.get("year"),
         "type": fm.get("type"), "level": fm.get("level"), "role": fm.get("role"),
         "concepts": fm.get("concepts"), "url": fm.get("url"), "path": e.rel,
         "summary": e.summary, "key_points": e.key_points}
    if e.my_take:
        d["my_take"] = e.my_take
    if fm.get("rating"):
        d["rating"] = fm["rating"]
    if why:
        d["match"] = why
    if full:
        d = {**{k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in fm.items()}, **d,
             "notes": e.notes}
    return d


def _print_md(rows: list[dict], header: str) -> None:
    print(f"{header}\n")
    if not rows:
        print("No matching resources.")
        return
    for r in rows:
        tags = ", ".join(x for x in [r.get("type"), r.get("level"), r.get("role")] if x)
        why = f" — match: {r['match']}" if r.get("match") else ""
        print(f"### {r['title']} ({short_authors(r['authors'] or [])}, {r['year']})")
        print(f"`{r['id']}` · {tags}{why} · {r.get('url') or ''} · {r['path']}")
        if r.get("rating"):
            print(f"Rating (owner): {r['rating']}/5")
        if r.get("summary"):
            print(f"\n{r['summary']}")
        if r.get("key_points"):
            print("\n" + "\n".join(f"- {k}" for k in r["key_points"]))
        if r.get("my_take"):
            print(f"\n**Owner's take:** {r['my_take']}")
        print()


def cmd_search(a) -> list[dict]:
    concepts = load_concepts()
    kids = children_map(concepts)
    terms = [a.query]
    direct = resolve_concepts(a.query, concepts)
    narrower = set().union(*(descendants(c, kids) for c in direct)) - direct if direct else set()
    related = {r for c in direct for r in concepts[c].fm.get("related") or []} - direct - narrower
    # search text with the term and every alias of the matched concepts
    for c in direct:
        terms += [concepts[c].label, *(concepts[c].fm.get("aliases") or [])]
    keys = {norm(t) for t in terms if len(norm(t)) >= 2}

    scored: dict[str, tuple[int, str, Entry]] = {}

    def hit(e: Entry, why: str):
        if e.id not in scored or RANK[why] < scored[e.id][0]:
            scored[e.id] = (RANK[why], why, e)

    for e in _filters(load_entries(), a):
        ec = set(e.fm.get("concepts") or [])
        if ec & direct:
            hit(e, "concept")
        elif ec & narrower:
            hit(e, "narrower-concept")
        if any(norm(k) in keys for k in e.fm.get("keywords") or []):
            hit(e, "keyword")
        hay = norm(" ".join([str(e.fm.get("title", "")), e.summary, " ".join(e.key_points), e.notes]))
        if any(len(k) >= 3 and k in hay for k in keys):
            hit(e, "text")
        if a.include_related and ec & related:
            hit(e, "related-concept")

    role_rank = {r: i for i, r in enumerate(ROLE_ORDER)}
    ordered = sorted(scored.values(),
                     key=lambda t: (t[0], role_rank.get(t[2].fm.get("role"), 99), -(t[2].fm.get("year") or 0)))
    rows = [_as_dict(e, why) for _, why, e in ordered]
    if a.json:
        print(json.dumps({"query": a.query, "concepts": sorted(direct), "narrower": sorted(narrower),
                          "related": sorted(related), "results": rows}, indent=2, ensure_ascii=False))
    else:
        label = ", ".join(concepts[c].label for c in sorted(direct)) or "no concept match (text search only)"
        extra = f"; narrower: {', '.join(sorted(narrower))}" if narrower else ""
        rel = f"; related (use --include-related): {', '.join(sorted(related))}" if related else ""
        _print_md(rows, f"# Search: {a.query}\nConcepts: {label}{extra}{rel}\n{len(rows)} result(s)")
    return rows


def cmd_concept(a):
    concepts = load_concepts()
    kids = children_map(concepts)
    ids = resolve_concepts(a.query, concepts)
    entries = load_entries()
    out = []
    for cid in sorted(ids):
        c = concepts[cid]
        out.append({"id": cid, "label": c.label, "aliases": c.fm.get("aliases") or [],
                    "definition": c.definition, "parents": c.fm.get("parents") or [],
                    "children": sorted(kids.get(cid, ())), "related": c.fm.get("related") or [],
                    "topics": c.fm.get("topics") or [], "path": c.rel,
                    "entries": [e.id for e in entries if cid in (e.fm.get("concepts") or [])]})
    print(json.dumps(out or {"error": f"no concept matches '{a.query}'"}, indent=2, ensure_ascii=False))


def cmd_author(a):
    people = load_people()
    q = norm(a.query)
    rows = []
    for e in _filters(load_entries(), a):
        names = [canonical_author(x, people) for x in e.fm.get("authors") or []]
        if any(q in norm(n) for n in names):
            rows.append(_as_dict(e))
    rows.sort(key=lambda r: -(r["year"] or 0))
    print(json.dumps(rows, indent=2, ensure_ascii=False)) if a.json else _print_md(rows, f"# Author: {a.query}")


def cmd_topic(a):
    topics = load_topics()
    if a.query not in topics:
        print(f"Unknown topic '{a.query}'. Known: {', '.join(topics)}")
        return
    rows = [_as_dict(e) for e in _filters(load_entries(), a)
            if any(t == a.query or t.startswith(a.query + "/") for t in e.fm.get("topics") or [])]
    print(json.dumps(rows, indent=2, ensure_ascii=False)) if a.json else _print_md(rows, f"# Topic: {a.query}")


def cmd_get(a):
    for e in load_entries():
        if e.id == a.query:
            print(json.dumps(_as_dict(e, full=True), indent=2, ensure_ascii=False))
            return
    print(json.dumps({"error": f"no entry '{a.query}'"}))


def cmd_stats(a):
    from collections import Counter
    entries = load_entries()
    concepts = load_concepts()
    used = Counter(c for e in entries for c in e.fm.get("concepts") or [])
    print(json.dumps({
        "entries": len(entries), "concepts": len(concepts),
        "by_type": Counter(e.fm.get("type") for e in entries),
        "by_level": Counter(e.fm.get("level") for e in entries),
        "top_concepts": used.most_common(15),
        "concepts_without_entries": sorted(set(concepts) - set(used)),
    }, indent=2, ensure_ascii=False))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["search", "concept", "author", "topic", "get", "stats"])
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--include-related", action="store_true", help="search: also entries on related concepts")
    ap.add_argument("--type")
    ap.add_argument("--level", choices=["intro", "intermediate", "advanced"])
    ap.add_argument("--role")
    ap.add_argument("--since", type=int)
    a = ap.parse_args()
    if a.command != "stats" and not a.query:
        ap.error(f"'{a.command}' needs a query")
    sys.stdout.reconfigure(encoding="utf-8")
    {"search": cmd_search, "concept": cmd_concept, "author": cmd_author, "topic": cmd_topic,
     "get": cmd_get, "stats": cmd_stats}[a.command](a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
