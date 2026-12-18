"""Unit and property tests for frozen-file hashing (npu_harness.integrity)."""

from __future__ import annotations

import hashlib
import json

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import guard, integrity


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def test_file_digest(tmp_path):
    (tmp_path / "a.md").write_text("hello")
    assert integrity.file_digest(tmp_path / "a.md") == digest("hello")
    assert integrity.file_digest(tmp_path / "missing.md") is None
    assert integrity.file_digest(tmp_path) is None


def test_static_prefix():
    assert guard.static_prefix("docs/requirements/**") == "docs/requirements"
    assert guard.static_prefix("docs/business/mrd.md") == "docs/business/mrd.md"
    assert guard.static_prefix("**/*.md") == ""
    assert guard.static_prefix("docs/*/x.md") == "docs"


def test_matching_files(tmp_path):
    for rel in (
        "docs/requirements/srs.md",
        "docs/requirements/sub/a.md",
        "docs/business/mrd.md",
        ".git/x.md",
        ".npu/state.json",
        "notes.md",
    ):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rel)
    found = integrity.matching_files(tmp_path, ("docs/requirements/**", "docs/business/mrd.md"))
    assert found == (
        "docs/business/mrd.md",
        "docs/requirements/srs.md",
        "docs/requirements/sub/a.md",
    )
    assert integrity.matching_files(tmp_path, ("**/*.md",)) == (
        "docs/business/mrd.md",
        "docs/requirements/srs.md",
        "docs/requirements/sub/a.md",
        "notes.md",
    )
    assert integrity.matching_files(tmp_path, ("nothing/**",)) == ()
    assert integrity.matching_files(tmp_path, ()) == ()


def test_in_skipped_dir_names_the_folders_matching_files_never_enters():
    for path in (".git/x.md", ".npu/state.json", "rtl/__pycache__/a.v", "a/.hypothesis/b/c"):
        assert integrity.in_skipped_dir(path), path
    for path in ("rtl/a.v", "notes.md", "docs/.npu", "__pycache__", "rtl/.gitignore"):
        assert not integrity.in_skipped_dir(path), path


def test_digests_skip_missing(tmp_path):
    (tmp_path / "a.md").write_text("x")
    assert integrity.digests(tmp_path, ("a.md", "b.md")) == {"a.md": digest("x")}


def test_parse_records():
    files = {
        ".npu/gates/G1.json": json.dumps({"gate": "G1", "frozen_hashes": {"a.md": "0" * 64}}),
        ".npu/gates/G2.json": "{broken",
        ".npu/gates/G3.json": "[1]",
        "docs/x.md": "{}",
    }
    assert integrity.parse_records(files) == {
        "G1": {"gate": "G1", "frozen_hashes": {"a.md": "0" * 64}}
    }


def test_tampered():
    records = {
        "G1": {"frozen_hashes": {"a.md": digest("a"), "b.md": digest("b"), "c.md": digest("c")}},
        "G0": {"decision": "pass"},
    }
    current = {"a.md": digest("a"), "b.md": digest("changed")}
    assert integrity.tampered(records, current, ()) == (
        "b.md changed since G1 was decided",
        "c.md vanished since G1 was decided",
    )
    ecos = ({"id": "ECO-001", "paths": ["b.md"], "status": "open", "reason": "r"},)
    assert integrity.tampered(records, current, ecos) == ("c.md vanished since G1 was decided",)


def test_rehash():
    hashes = {"docs/a.md": "1" * 64, "docs/b.md": "2" * 64, "docs/gone.md": "3" * 64}
    current = {"docs/a.md": "9" * 64, "docs/new.md": "8" * 64, "other/x.md": "7" * 64}
    result = integrity.rehash(
        hashes, ("docs/a.md", "docs/gone.md", "docs/new.md", "other/x.md"), ("docs/**",), current
    )
    assert result == {"docs/a.md": "9" * 64, "docs/b.md": "2" * 64, "docs/new.md": "8" * 64}


_name = st.from_regex(r"[a-z]{1,6}\.md", fullmatch=True)


@given(st.dictionaries(_name, st.text(max_size=20), max_size=6))
def test_untouched_files_are_never_tampered(contents):
    hashes = {name: digest(text) for name, text in contents.items()}
    assert integrity.tampered({"G2": {"frozen_hashes": hashes}}, dict(hashes), ()) == ()


@given(st.dictionaries(_name, st.text(max_size=20), min_size=1, max_size=6), st.data())
def test_any_single_change_is_reported_unless_an_eco_covers_it(contents, data):
    hashes = {name: digest(text) for name, text in contents.items()}
    victim = data.draw(st.sampled_from(sorted(hashes)))
    current = dict(hashes) | {victim: digest(contents[victim] + "!")}
    records = {"G2": {"frozen_hashes": hashes}}
    assert integrity.tampered(records, current, ()) == (f"{victim} changed since G2 was decided",)
    eco = ({"id": "ECO-001", "paths": [victim], "status": "open", "reason": "r"},)
    assert integrity.tampered(records, current, eco) == ()


# ---------------------------------------------------------------- round 2: manifest and digest

H1, H2 = "1" * 64, "2" * 64


def test_record_digest_is_canonical_and_covers_freeze_and_hashes():
    first = {"freeze": ["x/**"], "frozen_hashes": {"b": H1, "a": H2}, "notes": "n"}
    second = {"frozen_hashes": {"a": H2, "b": H1}, "freeze": ["x/**"], "notes": "other"}
    assert integrity.record_digest(first) == integrity.record_digest(second)
    assert integrity.record_digest({}) == integrity.record_digest(
        {"freeze": [], "frozen_hashes": {}}
    )
    assert integrity.record_digest(first) != integrity.record_digest(first | {"frozen_hashes": {}})
    assert integrity.record_digest(first) != integrity.record_digest(first | {"freeze": ["y"]})
    assert len(integrity.record_digest(first)) == 64


def test_freezes_and_freeze_globs():
    records = {
        "G0": {"freeze": [], "frozen_hashes": {}},
        "G1": {"freeze": ["docs/business/mrd.md"], "frozen_hashes": {"docs/business/mrd.md": H1}},
        "G2": {"frozen_hashes": {"docs/requirements/srs.md": H1}},
        "G3": {"decision": "fail"},
    }
    assert [g for g in records if integrity.freezes(records[g])] == ["G1", "G2"]
    fallback = ("docs/requirements/**", "docs/business/mrd.md")
    assert integrity.freeze_globs(records, fallback) == ("docs/business/mrd.md", *fallback[:1])
    assert integrity.freeze_globs({"G1": records["G1"]}, fallback) == ("docs/business/mrd.md",)
    assert integrity.freeze_globs({}, fallback) == ()


def test_added_reports_new_files_under_frozen_globs():
    records = {
        "G1": {"freeze": ["docs/business/mrd.md"], "frozen_hashes": {"docs/business/mrd.md": H1}},
        "G2": {
            "freeze": ["docs/requirements/**"],
            "frozen_hashes": {"docs/requirements/srs.md": H1},
        },
    }
    present = ("docs/business/mrd.md", "docs/requirements/srs.md", "docs/requirements/new.md")
    assert integrity.added(records, present, [], ()) == (
        "docs/requirements/new.md was added under a frozen path since G2 was decided",
    )
    eco = [{"id": "ECO-001", "paths": ["docs/requirements/new.md"], "status": "open"}]
    assert integrity.added(records, present, eco, ()) == ()
    assert integrity.added(records, ("elsewhere/x.md",), [], ()) == ()


def test_added_falls_back_to_the_state_globs_for_older_records():
    records = {"G2": {"frozen_hashes": {"docs/requirements/srs.md": H1}}}
    present = ("docs/requirements/srs.md", "docs/requirements/new.md")
    assert integrity.added(records, present, [], ("docs/requirements/**",)) == (
        "docs/requirements/new.md was added under a frozen path since G2 was decided",
    )
    assert integrity.added({}, present, [], ("docs/requirements/**",)) == ()


@given(
    st.lists(st.from_regex(r"[a-z]{1,6}\.md", fullmatch=True), min_size=1, max_size=6, unique=True)
)
def test_files_present_at_the_decision_are_never_added(names):
    paths = tuple(f"docs/requirements/{name}" for name in names)
    records = {
        "G2": {"freeze": ["docs/requirements/**"], "frozen_hashes": dict.fromkeys(paths, H1)}
    }
    assert integrity.added(records, paths, [], ()) == ()
    assert len(integrity.added(records, (*paths, "docs/requirements/zz_new.md"), [], ())) == 1


def test_matching_files_skips_tool_caches(tmp_path):
    for folder in (
        "model",
        "model/__pycache__",
        "model/.pytest_cache",
        "model/.hypothesis",
        "model/.ruff_cache",
        "model/tests/__pycache__",
    ):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
        (tmp_path / folder / "f.py").write_text("x")
    assert integrity.matching_files(tmp_path, ["model/**"]) == ("model/f.py",)
