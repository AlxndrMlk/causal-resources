"""Validate the library. Exit code 1 on any error; warnings don't fail.

    python scripts/validate.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from lib import (REPO, TYPE_DIRS, Concept, Entry, alias_index, load_concepts, load_entries,
                 load_people, load_topics, norm)


def _schema(name: str, repo: Path) -> Draft202012Validator:
    schema = json.loads((repo / "schema" / name).read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _yaml_safe(fm: dict) -> dict:
    """PyYAML parses bare dates into date objects; JSON Schema expects strings."""
    return {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in fm.items()}


def _norm_url(u: str) -> str:
    u = re.sub(r"^https?://(www\.)?", "", u.strip().lower())
    return u.rstrip("/")


def check(repo: Path = REPO) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    topics = load_topics(repo)
    try:
        concepts = load_concepts(repo)
        entries = load_entries(repo)
    except ValueError as exc:  # unparsable frontmatter
        return [str(exc)], []
    people = load_people(repo)

    # ---------------- concepts
    cschema = _schema("concept.schema.json", repo)
    for cid, c in concepts.items():
        where = c.rel
        for err in cschema.iter_errors(_yaml_safe(c.fm)):
            errors.append(f"{where}: {err.json_path}: {err.message}")
        if c.path.stem != cid:
            errors.append(f"{where}: id '{cid}' must equal file name '{c.path.stem}'")
        for key in ("parents", "related"):
            for ref in c.fm.get(key) or []:
                if ref not in concepts:
                    errors.append(f"{where}: {key} -> unknown concept '{ref}'")
        for t in c.fm.get("topics") or []:
            if t not in topics:
                errors.append(f"{where}: unknown topic '{t}' (see vocab/topics.yaml)")
        if not c.definition:
            warnings.append(f"{where}: no definition text")
    for name, cids in alias_index(concepts).items():
        if len(cids) > 1:
            errors.append(f"concepts: alias '{name}' is shared by {sorted(cids)} — make it unambiguous")

    # ---------------- entries
    rschema = _schema("resource.schema.json", repo)
    by_doi, by_arxiv, by_url, by_title = (defaultdict(list) for _ in range(4))
    ids = {e.id for e in entries}
    seen_ids: dict[str, str] = {}
    for e in entries:
        where = e.rel
        fm = e.fm
        for err in rschema.iter_errors(_yaml_safe(fm)):
            errors.append(f"{where}: {err.json_path}: {err.message}")
        if e.id in seen_ids:
            errors.append(f"{where}: duplicate id '{e.id}' (also {seen_ids[e.id]})")
        seen_ids[e.id] = where
        if e.path.stem != e.id:
            errors.append(f"{where}: id '{e.id}' must equal file name '{e.path.stem}'")
        expected_dir = TYPE_DIRS.get(fm.get("type"))
        if expected_dir and e.path.parent.name != expected_dir:
            errors.append(f"{where}: type '{fm.get('type')}' belongs in resources/{expected_dir}/")
        for t in fm.get("topics") or []:
            if t not in topics:
                errors.append(f"{where}: unknown topic '{t}' (see vocab/topics.yaml)")
        for key in ("concepts", "prerequisites"):
            for c in fm.get(key) or []:
                if c not in concepts:
                    errors.append(f"{where}: {key} -> unknown concept '{c}' (add concepts/{c}.md or fix the id)")
        for r in fm.get("related") or []:
            if r not in ids:
                errors.append(f"{where}: related -> unknown entry '{r}'")
        if fm.get("local_file") and not (repo / fm["local_file"]).exists():
            errors.append(f"{where}: local_file '{fm['local_file']}' does not exist")
        if not any(fm.get(k) for k in ("doi", "arxiv", "isbn", "url")):
            errors.append(f"{where}: needs at least one of doi / arxiv / isbn / url")
        if "TODO" in e.path.read_text(encoding="utf-8"):
            errors.append(f"{where}: still contains TODO placeholders")
        if not e.summary:
            errors.append(f"{where}: '## Summary' section is missing or empty")
        if not fm.get("concepts"):
            warnings.append(f"{where}: no concepts tagged — it will only be found by text search")
        for a in fm.get("authors") or []:
            if "," not in a and len(a.split()) > 1 and fm.get("type") not in ("software", "dataset"):
                warnings.append(f"{where}: author '{a}' is not in 'Last, First' form")

        if fm.get("doi"):
            by_doi[fm["doi"].lower()].append(where)
        if fm.get("arxiv"):
            by_arxiv[fm["arxiv"]].append(where)
        if fm.get("url"):
            by_url[_norm_url(fm["url"])].append(where)
        by_title[(norm(str(fm.get("title", ""))), fm.get("year"))].append(where)

    for label, table in (("DOI", by_doi), ("arXiv id", by_arxiv), ("URL", by_url), ("title+year", by_title)):
        for key, paths in table.items():
            if len(paths) > 1:
                errors.append(f"possible duplicate ({label} {key}): {', '.join(paths)}")

    # ---------------- authors: likely spelling variants not yet in vocab/people.yaml
    variants: dict[tuple[str, str], set[str]] = defaultdict(set)
    for e in entries:
        for a in e.fm.get("authors") or []:
            if norm(a) in people or "," not in a:
                continue
            last, first = (x.strip() for x in a.split(",", 1))
            variants[(norm(last), norm(first)[:1])].add(a)
    for (last, _), names in variants.items():
        if len(names) > 1:
            warnings.append(f"authors: {sorted(names)} may be the same person — add aliases to vocab/people.yaml")

    return errors, warnings


def main() -> int:
    errors, warnings = check()
    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    n_e, n_c = len(list((REPO / "resources").glob("*/*.md"))), len(list((REPO / "concepts").glob("*.md")))
    status = "FAILED" if errors else "OK"
    print(f"{status}: {n_e} entries, {n_c} concepts, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
