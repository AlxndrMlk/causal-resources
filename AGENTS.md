# AGENTS.md — working with the causal-resources library

A curated, public library of **references** on causal inference and causal ML (papers, books, software,
courses, talks, posts), used for writing a book, research and teaching. It stores metadata, summaries and
notes, **not** the documents themselves.

There are two jobs: **add** a resource from a link, and **answer questions** about what the library holds.

## Layout

| Path | What | Edited by |
|---|---|---|
| `resources/<type-dir>/<id>.md` | One entry per resource: YAML frontmatter + `## Summary`, `## Key points`, `## Notes`, `## My take` | agents + owner |
| `concepts/<id>.md` | Concept pages: `aliases`, `parents`, `related`, `topics`, short definition | agents (carefully) + owner |
| `vocab/topics.yaml` | Controlled topic tree (`estimation/ml-based`, ...) | owner; agents only when clearly needed |
| `vocab/people.yaml` | Canonical author names + spelling variants | agents + owner |
| `schema/*.json` | JSON Schemas for entries and concepts | owner |
| `catalog/resources.jsonl`, `catalog/concepts.jsonl` | **Generated.** Full machine-readable catalog | `build.py` only |
| `indexes/*.md`, `references.bib`, the GENERATED block in concept pages | **Generated** | `build.py` only |
| `scripts/` | `add.py`, `validate.py`, `build.py`, `query.py` | — |

Type → directory: paper→`papers`, book→`books`, chapter→`chapters`, thesis→`theses`, report→`reports`,
software→`software`, course→`courses`, talk→`talks`, tutorial→`tutorials`, blog→`blogs`, post→`posts` (social-media posts: LinkedIn, X, Bluesky, ...),
dataset→`datasets`.

## Running the scripts

Run from the repo root. On the owner's machine the env is already built:

```
PY=C:/Users/aleks/.venvs/causal-lib/Scripts/python.exe
$PY scripts/query.py search "DML"
```

Elsewhere: `uv sync` then `uv run python scripts/...` (deps: pyyaml, jsonschema, requests).

## Hard rules

1. **Never write in `## My take` or set `rating`.** Those are the owner's. Preserve them on any edit.
2. **Controlled vocabulary.** `topics` must exist in `vocab/topics.yaml`; `concepts` and `prerequisites`
   must exist in `concepts/`. Before creating a new concept, run `query.py concept "<term>"` to check that it
   isn't already there under an alias. A new concept needs a page with **all** common aliases and abbreviations,
   a 1–2 sentence definition, `parents`/`related` links, and topics.
3. **Never edit generated files by hand.** Change the sources, then run `build.py`.
4. **No full texts** in the repo, unless the license clearly allows redistribution. In that case put them
   under `files/` and set `local_file`. Otherwise link to them with `url` / `pdf_url`.
5. **Be honest about summaries.** Set `summary_source` to what you actually read: `full-text`, `abstract`, or
   `metadata-only`. Don't make up results that aren't in the source.
6. **One resource = one entry.** For a preprint that was later published, keep a single entry built from
   the published version (DOI) and record the `arxiv` id on it.

## Job 1 — "add this to our lib" + a link

1. **Resolve and check for duplicates:** `$PY scripts/add.py "<link>"` (dry run). It prints metadata JSON, the proposed `id`
   and any `duplicates`.
   - If there are duplicates, **don't create a new entry.** Update the existing one if the link adds something (e.g. a
     `code_url`), then tell the user it was already in the library.
   - If the link is an arXiv preprint and no `doi` came back, look for a published version: search the title on
     Crossref or the web. If one exists, rerun `add.py` with that DOI, and keep the arxiv id in the entry.
   - If the link is a talk, course, blog or tutorial page, pass `--type` when the guess is wrong.
   - **Social-media posts** (LinkedIn, X, Bluesky, ...; short links like `lnkd.in` are followed) come back as `type: post`
     with an `images` list. The content often sits in an attached image (a table, figure or slide): download it and
     read it, then summarize it and transcribe its key content into `## Notes`. Don't commit the image itself.
     Replace the auto-generated title (the truncated post text) with a short descriptive one, and rename the
     file/`id` to match. If the post just links to a paper, add the paper instead.
2. **Create the skeleton:** `$PY scripts/add.py "<link>" --write [--type ...]`.
3. **Read the resource.** Use the full text if it's open access (`pdf_url`), otherwise the abstract or landing page.
4. **Fill in every TODO** in the new file:
   - `topics` (1–3), `concepts` (2–6 most specific applicable), `keywords` (free-form, optional),
     `level` (intro | intermediate | advanced), `role` (foundational | survey | tutorial | textbook | method |
     extension | application | software | critique | dataset | other), `prerequisites` (concept ids).
   - `## Summary`: 3–5 sentences covering what it is, its main contribution, and when or why someone would use it.
     Write it for a researcher deciding whether to read the resource.
   - `## Key points`: 3–6 bullets with specific claims, assumptions, results, or limitations.
   - Fix the metadata where it's poor, e.g. software titles, "Last, First" author order, or a missing `venue`.
   - Add `related: [<ids>]` for entries already in the library that it directly builds on or implements.
5. **Validate and build:** `$PY scripts/validate.py && $PY scripts/build.py`. Fix every ERROR. Then decide on
   the WARNs: if two names are the same author, add the variants as aliases in `vocab/people.yaml`.
6. **Commit and push:**
   ```
   git add -A && git commit -m "add: <id> — <short title>" && git pull --rebase && git push
   ```
   If the rebase conflicts only in generated files, run `build.py`, `git add` the result and continue the rebase.
7. **Report back in 2–3 lines:** the title, id, tagged concepts, any new concepts created, and whether the
   summary came from the abstract or the full text.

Several links at once: process each one, then validate, build and commit once (`add: <n> resources`).

## Job 2 — "what do we have on X?"

1. `$PY scripts/query.py search "X"`. It resolves X through concept aliases (DML → double-machine-learning),
   includes narrower concepts, keywords and full text, and ranks results by match strength, then role
   (foundational first), then recency. Each result is tagged with *why* it matched.
   - Narrow with `--type`, `--level`, `--role`, `--since YEAR`. Broaden with `--include-related`.
   - Other entry points: `query.py concept "X"` (definition, aliases, broader/narrower terms), `query.py author "Name"`,
     `query.py topic estimation` (prefix match), `query.py get <id>` (full entry), `query.py stats`.
   - If there's no concept match, try synonyms, check `query.py concept`, and fall back to `grep -ri` over `resources/`.
2. **Answer from the library, not from memory.** Group the answer by role: foundational / textbook / survey /
   tutorial / software / extensions / applications. Give one line per item with id, year, and why it matters
   (from the summary). Mention the level where it helps.
3. **Recommendations only when asked.** If the user asks where to start, base it on `level`, `prerequisites` and
   `role`, and above all on the owner's `my_take` / `rating` when present. Say which recommendations rely on the
   owner's take and which on summaries.
4. **Point out gaps:** if a well-known resource on X isn't in the library, you may name it as a suggestion to add.
   Label it clearly as not in the library.

## Reading without a local clone

The repo is public. Read the full catalog with no tools:

- `https://raw.githubusercontent.com/AlxndrMlk/causal-resources/main/catalog/resources.jsonl`
- `https://raw.githubusercontent.com/AlxndrMlk/causal-resources/main/catalog/concepts.jsonl`

Each line is one JSON object. Resource rows contain the metadata plus `summary`, `key_points` and, when the owner
wrote one, `my_take`. Concept rows contain `aliases`, `parents`, `children`, `related` and `entries`.
