"""Resolve a link to metadata, check for duplicates, and (with --write) create a skeleton entry.

    python scripts/add.py <link-or-id>                 # dry run: print metadata JSON + duplicates
    python scripts/add.py <link-or-id> --write         # also create resources/<dir>/<id>.md
    python scripts/add.py <link> --write --type talk   # override detected type

Accepts: DOI (bare or doi.org link), arXiv id or link, ISBN, GitHub repo link, or any web page
(publisher pages are probed for citation_* meta tags). Metadata comes from Crossref, OpenAlex,
arXiv, OpenLibrary and the GitHub API.

The skeleton contains TODO markers for the fields an agent must fill in (topics, concepts,
level, role, summary, key points); validate.py fails until they are replaced.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import xml.etree.ElementTree as ET

import requests
import yaml

from lib import REPO, TYPE_DIRS, ascii_slug, load_entries, norm

UA = {"User-Agent": "causal-resources/0.1 (+https://github.com/AlxndrMlk/causal-resources)"}
TIMEOUT = 20

DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s\"'<>?#]+)", re.I)
ARXIV_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html)/([0-9]{4}\.[0-9]{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/[0-9]{7})", re.I)
ARXIV_BARE = re.compile(r"^(?:arxiv:)?([0-9]{4}\.[0-9]{4,5})(?:v\d+)?$", re.I)
ISBN_RE = re.compile(r"^(?:isbn:?\s*)?([0-9Xx\- ]{10,17})$")
GITHUB_RE = re.compile(r"github\.com/([^/\s]+)/([^/\s#?]+)", re.I)
# Social-media posts (type "post"). Short links (lnkd.in, t.co) are matched on the final URL after redirects.
POST_HOSTS = {"linkedin.com": "LinkedIn", "x.com": "X", "twitter.com": "X", "bsky.app": "Bluesky",
              "threads.net": "Threads", "mastodon.social": "Mastodon", "fosstodon.org": "Mastodon"}

STOP = {"a", "an", "the", "on", "of", "in", "for", "to", "and", "with", "from", "towards", "toward", "via", "is", "are"}


def _get(url, **kw):
    r = requests.get(url, headers=UA, timeout=TIMEOUT, **kw)
    r.raise_for_status()
    return r


def _clean_doi(doi: str) -> str:
    return doi.rstrip(".,;)").lower()


# ---------------------------------------------------------------- sources

def from_crossref(doi: str) -> dict:
    m = _get(f"https://api.crossref.org/works/{doi}").json()["message"]
    year = None
    for k in ("published-print", "published-online", "issued", "created"):
        parts = (m.get(k) or {}).get("date-parts") or [[None]]
        if parts[0][0]:
            year = parts[0][0]
            break
    ctype = m.get("type", "")
    rtype = {"book": "book", "monograph": "book", "edited-book": "book", "book-chapter": "chapter",
             "dissertation": "thesis", "report": "report", "posted-content": "paper"}.get(ctype, "paper")
    authors = [f"{a.get('family', '').strip()}, {a.get('given', '').strip()}".strip(", ")
               for a in m.get("author", []) if a.get("family")]
    abstract = re.sub(r"<[^>]+>", " ", m.get("abstract", "") or "")
    out = {
        "type": rtype,
        "title": html.unescape(" ".join((m.get("title") or [""])[0].split())),
        "authors": authors,
        "year": year,
        "venue": (m.get("container-title") or [None])[0] or m.get("publisher"),
        "volume": m.get("volume"),
        "issue": m.get("issue"),
        "pages": m.get("page"),
        "doi": _clean_doi(m["DOI"]),
        "url": f"https://doi.org/{_clean_doi(m['DOI'])}",
        "abstract": " ".join(html.unescape(abstract).split()) or None,
    }
    if rtype == "book":
        out["isbn"] = (m.get("ISBN") or [None])[0]
        out["venue"] = m.get("publisher")
    return out


def from_openalex(doi: str) -> dict:
    """Abstract + open-access info (Crossref often lacks abstracts)."""
    try:
        w = _get(f"https://api.openalex.org/works/doi:{doi}").json()
    except requests.RequestException:
        return {}
    out = {}
    inv = w.get("abstract_inverted_index")
    if inv:
        pos = sorted((p, word) for word, ps in inv.items() for p in ps)
        out["abstract"] = " ".join(word for _, word in pos)
    oa = w.get("open_access") or {}
    out["open_access"] = bool(oa.get("is_oa"))
    if oa.get("oa_url"):
        out["pdf_url"] = oa["oa_url"]
    for loc in w.get("locations") or []:
        src = (loc.get("source") or {}).get("display_name") or ""
        landing = loc.get("landing_page_url") or ""
        m = ARXIV_RE.search(landing)
        if "arxiv" in src.lower() and m:
            out["arxiv"] = re.sub(r"v\d+$", "", m.group(1))
    return out


def from_arxiv(aid: str) -> dict:
    xml = _get("https://export.arxiv.org/api/query", params={"id_list": aid}).text
    ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
    entry = ET.fromstring(xml).find("a:entry", ns)
    if entry is None or entry.find("a:title", ns) is None:
        raise LookupError(f"arXiv id {aid} not found")
    authors = []
    for a in entry.findall("a:author", ns):
        name = " ".join(a.find("a:name", ns).text.split())
        parts = name.rsplit(" ", 1)
        authors.append(f"{parts[1]}, {parts[0]}" if len(parts) == 2 else name)
    out = {
        "type": "paper",
        "title": " ".join(entry.find("a:title", ns).text.split()),
        "authors": authors,
        "year": int(entry.find("a:published", ns).text[:4]),
        "arxiv": aid,
        "url": f"https://arxiv.org/abs/{aid}",
        "pdf_url": f"https://arxiv.org/pdf/{aid}",
        "open_access": True,
        "abstract": " ".join(entry.find("a:summary", ns).text.split()),
    }
    doi = entry.find("x:doi", ns)
    if doi is not None and doi.text:
        out["doi"] = _clean_doi(doi.text)
    return out


def from_isbn(isbn: str) -> dict:
    data = _get("https://openlibrary.org/api/books",
                params={"bibkeys": f"ISBN:{isbn}", "format": "json", "jscmd": "data"}).json()
    b = data.get(f"ISBN:{isbn}")
    if not b:
        raise LookupError(f"ISBN {isbn} not found on OpenLibrary")
    authors = []
    for a in b.get("authors", []):
        parts = a["name"].rsplit(" ", 1)
        authors.append(f"{parts[1]}, {parts[0]}" if len(parts) == 2 else a["name"])
    year = re.search(r"\d{4}", b.get("publish_date", "") or "")
    return {
        "type": "book", "title": b.get("title"), "authors": authors,
        "year": int(year.group()) if year else None,
        "venue": ((b.get("publishers") or [{}])[0]).get("name"),
        "isbn": isbn, "url": b.get("url"),
    }


def from_github(owner: str, repo: str) -> dict:
    repo = re.sub(r"\.git$", "", repo)
    r = _get(f"https://api.github.com/repos/{owner}/{repo}").json()
    return {
        "type": "software", "title": r.get("name"), "authors": [r["owner"]["login"]],
        "year": int(r["created_at"][:4]), "venue": "GitHub",
        "url": r.get("homepage") or r["html_url"], "code_url": r["html_url"],
        "open_access": True, "abstract": r.get("description"),
        "slug": re.sub(r"[^a-z0-9]+", "-", (r.get("name") or "").lower()).strip("-"),
    }


def _post_platform(url: str) -> str | None:
    host = re.sub(r"^www\.", "", re.sub(r"^https?://", "", url).split("/")[0].lower())
    return next((name for h, name in POST_HOSTS.items() if host == h or host.endswith("." + h)), None)


def from_webpage(url: str) -> dict:
    resp = _get(url)
    page = resp.text
    metas: dict[str, list[str]] = {}
    for m in re.finditer(r"<meta\s+[^>]*?(?:name|property)=[\"']([^\"']+)[\"'][^>]*?content=[\"']([^\"']*)[\"']", page, re.I):
        metas.setdefault(m.group(1).lower(), []).append(html.unescape(m.group(2)))
    for m in re.finditer(r"<meta\s+[^>]*?content=[\"']([^\"']*)[\"'][^>]*?(?:name|property)=[\"']([^\"']+)[\"']", page, re.I):
        metas.setdefault(m.group(2).lower(), []).append(html.unescape(m.group(1)))
    first = lambda k: (metas.get(k) or [None])[0]
    if first("citation_doi") or first("dc.identifier"):
        doi = DOI_RE.search(first("citation_doi") or first("dc.identifier") or "")
        if doi:
            return resolve(doi.group(1))
    if first("citation_arxiv_id"):
        return resolve(first("citation_arxiv_id"))
    title = first("citation_title") or first("og:title")
    if not title:
        t = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
        title = " ".join(html.unescape(t.group(1)).split()) if t else url
    authors = metas.get("citation_author") or metas.get("author") or []
    authors = [a if "," in a else (lambda p: f"{p[1]}, {p[0]}" if len(p) == 2 else a)(a.rsplit(" ", 1)) for a in authors]
    date = first("citation_publication_date") or first("citation_date") or first("article:published_time") or ""
    year = re.search(r"(19|20)\d{2}", date)
    if platform := _post_platform(resp.url):
        return from_post(resp.url, page, platform, title, authors, year, first)
    return {
        "type": "blog", "title": title, "authors": authors,
        "year": int(year.group()) if year else None,
        "venue": first("citation_journal_title") or first("og:site_name"),
        "url": url, "abstract": first("description") or first("og:description"),
    }


def from_post(url, page, platform, title, authors, year, first) -> dict:
    """A social-media post. The page title is usually '<post text...> | <Author>', so the author is split
    off and the title shortened; the agent should rewrite the title to something descriptive.
    Images attached to the post (og:image) are listed so the agent can read them: they often carry the content."""
    if platform == "LinkedIn":
        url = url.split("?")[0]
        if not authors and " | " in title:
            title, name = title.rsplit(" | ", 1)
            authors = [(lambda p: f"{p[1]}, {p[0]}" if len(p) == 2 else name)(name.strip().rsplit(" ", 1))]
        if not year and (d := re.search(r'"datePublished"\s*:\s*"((?:19|20)\d{2})', page)):
            year = d
    title = re.sub(r"\s*\u2026$|\.\.\.$", "", title).strip()
    if len(title) > 120:
        title = title[:117].rsplit(" ", 1)[0] + "..."
    images = [html.unescape(m) for m in dict.fromkeys(re.findall(
        r'<meta\s+[^>]*?(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]*?content=["\']([^"\']+)', page, re.I))]
    return {
        "type": "post", "title": title, "authors": authors,
        "year": int(year.group(1) if year.re.groups else year.group()) if year else None,
        "venue": platform, "url": url,
        "abstract": first("description") or first("og:description"),
        "images": images,
    }


def resolve(link: str) -> dict:
    s = link.strip()
    if m := ARXIV_RE.search(s) or ARXIV_BARE.match(s):
        aid = re.sub(r"v\d+$", "", m.group(1))
        meta = from_arxiv(aid)
        if meta.get("doi"):  # published version: prefer journal metadata, keep arXiv ids
            try:
                pub = from_crossref(meta["doi"])
                pub = {k: v for k, v in pub.items() if v}
                meta = {**meta, **pub, "arxiv": aid, "pdf_url": meta["pdf_url"], "open_access": True,
                        "abstract": pub.get("abstract") or meta["abstract"]}
            except requests.RequestException:
                pass
        return meta
    if m := DOI_RE.search(s):
        doi = _clean_doi(m.group(1))
        meta = from_crossref(doi)
        extra = from_openalex(doi)
        if extra.get("abstract") and not meta.get("abstract"):
            meta["abstract"] = extra["abstract"]
        for k in ("open_access", "pdf_url", "arxiv"):
            if k in extra:
                meta[k] = extra[k]
        return meta
    if (m := ISBN_RE.match(s)) and len(re.sub(r"[^0-9Xx]", "", m.group(1))) in (10, 13):
        return from_isbn(re.sub(r"[^0-9Xx]", "", m.group(1)))
    if m := GITHUB_RE.search(s):
        return from_github(m.group(1), m.group(2))
    if s.startswith("http"):
        return from_webpage(s)
    raise ValueError(f"Don't know how to resolve: {link}")


# ---------------------------------------------------------------- ids, duplicates, skeleton

def make_id(meta: dict, existing: set[str]) -> str:
    if meta.get("slug"):
        base = meta["slug"]
    else:
        last = ascii_slug((meta.get("authors") or ["anon"])[0].split(",")[0]) or "anon"
        words = [w for w in re.findall(r"[A-Za-z0-9]+", meta.get("title") or "") if w.lower() not in STOP]
        word = ascii_slug(words[0]) if words else "untitled"
        base = f"{last}{meta.get('year') or 'nd'}{word}"
    cid, n = base, 0
    while cid in existing:
        n += 1
        cid = base + "abcdefghijklmnopqrstuvwxyz"[n - 1]
    return cid


def find_duplicates(meta: dict) -> list[str]:
    hits = []
    t = norm(meta.get("title") or "")
    for e in load_entries():
        fm = e.fm
        if meta.get("doi") and fm.get("doi", "").lower() == meta["doi"].lower():
            hits.append(f"{e.rel} (same DOI)")
        elif meta.get("arxiv") and fm.get("arxiv") == meta["arxiv"]:
            hits.append(f"{e.rel} (same arXiv id)")
        elif meta.get("url") and fm.get("url", "").rstrip("/") == meta["url"].rstrip("/"):
            hits.append(f"{e.rel} (same URL)")
        elif t and len(t) > 15 and norm(fm.get("title", "")) == t:
            hits.append(f"{e.rel} (same title)")
    return hits


FIELD_ORDER = ["id", "type", "title", "authors", "year", "venue", "volume", "issue", "pages", "edition",
               "doi", "arxiv", "isbn", "url", "pdf_url", "code_url", "open_access"]


def skeleton(meta: dict, eid: str) -> str:
    fm = {k: meta[k] for k in FIELD_ORDER if meta.get(k) not in (None, "", [])}
    fm["id"] = eid
    fm = {k: fm[k] for k in FIELD_ORDER if k in fm}
    ytext = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True, width=1000)
    ytext += ("topics: [TODO]          # ids from vocab/topics.yaml\n"
              "concepts: [TODO]        # ids from concepts/ (create a concept page if one is missing)\n"
              "keywords: []\n"
              "level: TODO             # intro | intermediate | advanced\n"
              "role: TODO              # foundational | survey | tutorial | textbook | method | extension | application | software | critique | dataset | other\n"
              "prerequisites: []       # concept ids\n"
              f"summary_source: {'abstract' if meta.get('abstract') else 'metadata-only'}   # full-text | abstract | metadata-only\n"
              f"added: {dt.date.today().isoformat()}\n")
    return (f"---\n{ytext}---\n\n# {meta.get('title')}\n\n"
            "## Summary\n\nTODO: 3-5 sentences — what it is, the main contribution, when to use it.\n\n"
            "## Key points\n\n- TODO\n\n"
            "## Notes\n\n"
            "## My take\n\n<!-- Owner only. Agents never write here. -->\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("link")
    ap.add_argument("--write", action="store_true", help="create the skeleton entry file")
    ap.add_argument("--type", choices=sorted(TYPE_DIRS), help="override the detected type")
    ap.add_argument("--force", action="store_true", help="write even if duplicates were found")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    try:
        meta = resolve(args.link)
    except (requests.RequestException, LookupError, ValueError, ET.ParseError) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}", "link": args.link}, indent=2))
        return 2
    if args.type:
        meta["type"] = args.type
    existing = {e.id for e in load_entries()}
    eid = make_id(meta, existing)
    dups = find_duplicates(meta)
    path = REPO / "resources" / TYPE_DIRS[meta["type"]] / f"{eid}.md"
    report = {"id": eid, "path": path.relative_to(REPO).as_posix(), "duplicates": dups,
              "metadata": {k: v for k, v in meta.items() if k != "slug"}}
    if args.write:
        if dups and not args.force:
            report["written"] = False
            report["note"] = "Duplicates found; update the existing entry instead (or pass --force)."
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(skeleton(meta, eid), encoding="utf-8", newline="\n")
            report["written"] = True
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
