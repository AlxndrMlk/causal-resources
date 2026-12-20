import shutil
from pathlib import Path

import pytest

import build
import validate
from add import make_id, skeleton
from lib import REPO, load_concepts, parse_md, resolve_concepts


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A throwaway copy of the source files."""
    for d in ("resources", "concepts", "vocab", "schema"):
        shutil.copytree(REPO / d, tmp_path / d)
    return tmp_path


def test_real_repo_is_valid():
    errors, _ = validate.check(REPO)
    assert errors == []


def test_generated_files_are_current():
    for rel, content in build.render(REPO).items():
        assert (REPO / rel).read_text(encoding="utf-8") == content, f"{rel} is stale: run scripts/build.py"


@pytest.mark.parametrize("term,expected", [
    ("DML", "double-machine-learning"),
    ("debiased ML", "double-machine-learning"),
    ("double machine learning", "double-machine-learning"),
    ("AIPW", "doubly-robust-estimation"),
    ("diff-in-diff", "difference-in-differences"),
    ("Hernán-style exchangeability", None),  # nonsense: no false hit expected to be required
])
def test_concept_resolution(term, expected):
    hits = resolve_concepts(term, load_concepts(REPO))
    if expected:
        assert expected in hits


def test_duplicate_yaml_keys_rejected(tmp_path):
    p = tmp_path / "x.md"
    p.write_text("---\nid: a\nid: b\n---\nbody\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        parse_md(p)


def test_unknown_concept_is_an_error(repo):
    p = next((repo / "resources").glob("*/*.md"))
    text = p.read_text(encoding="utf-8").replace("concepts: [", "concepts: [no-such-concept, ", 1)
    p.write_text(text, encoding="utf-8")
    errors, _ = validate.check(repo)
    assert any("no-such-concept" in e for e in errors)


def test_skeleton_fails_until_filled(repo):
    meta = {"type": "paper", "title": "A Test Paper", "authors": ["Doe, Jane"], "year": 2024,
            "url": "https://example.org/paper"}
    eid = make_id(meta, set())
    assert eid == "doe2024test"
    (repo / "resources" / "papers" / f"{eid}.md").write_text(skeleton(meta, eid), encoding="utf-8")
    errors, _ = validate.check(repo)
    assert any("TODO" in e for e in errors)


def test_id_collision_gets_suffix():
    meta = {"title": "Causality", "authors": ["Pearl, Judea"], "year": 2009}
    assert make_id(meta, {"pearl2009causality"}) == "pearl2009causalitya"


def test_post_platform_detection():
    import add
    assert add._post_platform("https://www.linkedin.com/posts/x-123") == "LinkedIn"
    assert add._post_platform("https://x.com/someone/status/1") == "X"
    assert add._post_platform("https://bsky.app/profile/a/post/b") == "Bluesky"
    assert add._post_platform("https://example.com/blog/post") is None
