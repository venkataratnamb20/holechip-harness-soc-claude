"""Unit and property tests for frozen-path guarding (npu_harness.guard)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import guard


@pytest.mark.parametrize(
    ("pattern", "path", "expected"),
    [
        ("docs/business/mrd.md", "docs/business/mrd.md", True),
        ("docs/business/mrd.md", "docs/business/mrd.mdx", False),
        ("docs/requirements/**", "docs/requirements/srs.md", True),
        ("docs/requirements/**", "docs/requirements/a/b/c.md", True),
        ("docs/requirements/**", "docs/requirements", False),
        ("docs/requirements/**", "docs/requirementsX/srs.md", False),
        ("docs/*.md", "docs/a.md", True),
        ("docs/*.md", "docs/sub/a.md", False),
        ("**/*.sv", "rtl/core/mac.sv", True),
        ("**/*.sv", "mac.sv", True),
        ("rtl/**/top.sv", "rtl/top.sv", True),
        ("rtl/**/top.sv", "rtl/a/b/top.sv", True),
        ("rtl/?.sv", "rtl/a.sv", True),
        ("rtl/?.sv", "rtl/ab.sv", False),
        ("rtl/[ab].sv", "rtl/b.sv", True),
        ("rtl/[!ab].sv", "rtl/c.sv", True),
        ("rtl/[!ab].sv", "rtl/a.sv", False),
        ("rtl/[x", "rtl/[x", True),
        ("**", "anything/at/all.txt", True),
        ("a**b/c", "axxb/c", True),
        ("a+b(c).md", "a+b(c).md", True),
    ],
)
def test_glob_match(pattern, path, expected):
    assert guard.glob_match(pattern, path) is expected


@pytest.mark.parametrize(
    ("file_path", "root", "expected"),
    [
        ("/p/docs/srs.md", "/p", "docs/srs.md"),
        ("/p/docs/../docs/srs.md", "/p/", "docs/srs.md"),
        ("docs/srs.md", "/p", "docs/srs.md"),
        ("./docs//srs.md", "/p", "docs/srs.md"),
        ("/other/docs/srs.md", "/p", None),
        ("/p", "/p", None),
        ("../outside.md", "/p", None),
        ("/pp/docs/srs.md", "/p", None),
        ("", "/p", None),
    ],
)
def test_relative_to_root(file_path, root, expected):
    assert guard.relative_to_root(file_path, root) == expected


def test_relative_to_root_windows_separators():
    assert guard.relative_to_root("docs\\srs.md", "/p") == "docs/srs.md"


STATE = {
    "frozen": ["docs/business/mrd.md", "docs/requirements/**"],
    "eco": [
        {"id": "ECO-001", "paths": ["docs/requirements/srs.md"], "status": "open", "reason": "r"},
        {"id": "ECO-002", "paths": ["docs/requirements/prd.md"], "status": "closed", "reason": "r"},
        {"id": "ECO-003", "paths": ["docs/requirements/sub/**"], "status": "open", "reason": "r"},
    ],
}


def test_decide_allows_unfrozen_and_eco_covered_paths():
    assert guard.decide("docs/business/ideation.md", STATE) is None
    assert guard.decide("docs/requirements/srs.md", STATE) is None
    assert guard.decide("docs/requirements/sub/x.md", STATE) is None
    assert guard.decide(None, STATE) is None


def test_decide_denies_frozen_paths_with_reason():
    reason = guard.decide("docs/requirements/prd.md", STATE)
    assert reason is not None
    assert "docs/requirements/**" in reason
    assert "ECO" in reason
    assert guard.decide("docs/business/mrd.md", STATE) is not None


def test_frozen_match_and_eco_cover():
    assert guard.frozen_match("docs/business/mrd.md", STATE["frozen"]) == "docs/business/mrd.md"
    assert guard.frozen_match("x.md", STATE["frozen"]) is None
    assert guard.eco_cover("docs/requirements/srs.md", STATE["eco"]) == "ECO-001"
    assert guard.eco_cover("docs/requirements/prd.md", STATE["eco"]) is None


def test_decide_tolerates_missing_keys():
    assert guard.decide("docs/x.md", {}) is None


# ---------------------------------------------------------------- properties

_segment = st.from_regex(r"[a-z0-9_.-]{1,8}", fullmatch=True).filter(lambda s: s not in {".", ".."})
_path = st.lists(_segment, min_size=1, max_size=5).map("/".join)


@given(_path)
def test_literal_pattern_matches_itself(path):
    assert guard.glob_match(path, path)


@given(_path, _path)
def test_double_star_matches_everything_below(prefix, rest):
    assert guard.glob_match(prefix + "/**", prefix + "/" + rest)
    assert guard.glob_match("**", rest)


@given(_path, _segment, _segment)
def test_single_star_never_crosses_a_slash(prefix, a, b):
    assert guard.glob_match(prefix + "/*", prefix + "/" + a)
    assert not guard.glob_match(prefix + "/*", prefix + "/" + a + "/" + b)


@given(_path)
def test_relative_round_trip(rel):
    root = "/project/root"
    assert guard.relative_to_root(root + "/" + rel, root) == rel
    assert guard.relative_to_root("/elsewhere/" + rel, root) is None


# ---------------------------------------------------------------- fix round: gate integrity


@pytest.mark.parametrize(
    "rel",
    [".npu/state.json", ".npu/gates/G1.json", ".npu/eco/ECO-001.md", ".npu", "config/gates.toml"],
)
def test_protected_paths_are_always_denied(rel):
    reason = guard.decide(rel, {})
    assert reason is not None
    assert "npu-state" in reason and "npu-gate" in reason and "ask the user" in reason


def test_config_other_files_are_not_protected():
    assert guard.decide("config/toolchain.lock", {}) is None
    assert not guard.is_protected("config/gates.toml.bak")


def test_frozen_reason_asks_for_an_approved_eco():
    reason = guard.decide("docs/requirements/prd.md", STATE)
    assert "ask the user to approve an engineering change order" in reason
    assert "npu-state eco open" not in reason


def test_static_prefix():
    assert guard.static_prefix("docs/requirements/**") == "docs/requirements"
    assert guard.static_prefix("**/*.md") == ""


@pytest.mark.parametrize(
    ("rel", "denied"),
    [
        ("docs/requirements", True),
        ("docs", True),
        (".npu", True),
        ("config", True),
        ("docs/requirements/srs.md", False),
        ("docs/requirements/prd.md", True),
        ("rtl", False),
        (None, False),
    ],
)
def test_decide_shell_target_also_protects_parent_directories(rel, denied):
    assert (guard.decide_shell_target(rel, STATE) is not None) is denied


@given(_path)
def test_parents_of_a_frozen_file_are_shell_protected(rel):
    state = {"frozen": [rel + "/frozen.md"], "eco": []}
    parts = rel.split("/")
    for depth in range(1, len(parts) + 1):
        assert guard.decide_shell_target("/".join(parts[:depth]), state) is not None


# ---------------------------------------------------------------- round 2: hardening


@pytest.mark.parametrize(
    "rel",
    ["DOCS/requirements/prd.md", "Docs/Business/MRD.md", ".NPU/state.json", "Config/Gates.TOML"],
)
def test_frozen_and_protected_paths_compare_case_insensitively(rel):
    assert guard.decide(rel, STATE) is not None
    assert guard.decide_shell_target(rel, STATE) is not None


def test_case_insensitive_eco_cover_and_parent_directories():
    assert guard.eco_cover("DOCS/Requirements/SRS.md", STATE["eco"]) == "ECO-001"
    assert guard.decide_shell_target("DOCS", STATE) is not None


@pytest.mark.parametrize(
    ("target", "root", "expected"),
    [
        ("/p/docs/a.md", "/p", "docs/a.md"),
        ("/p", "/p", "."),
        ("/p/", "/p", "."),
        ("/p/docs/..", "/p", "."),
        ("/", "/p", ".."),
        ("/a", "/a/b/p", ".."),
        ("/a/b", "/a/b/p", ".."),
        ("/a/bb", "/a/b/p", None),
        ("/q/x", "/p", None),
        ("/pp", "/p", None),
    ],
)
def test_locate(target, root, expected):
    assert guard.locate(target, root) == expected


@pytest.mark.parametrize("rel", [".", ".."])
def test_the_project_root_and_its_ancestors_are_shell_protected(rel):
    reason = guard.decide_shell_target(rel, {})
    assert reason is not None and ".npu" in reason and "ask the user" in reason


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("open('docs/a.md','w')", ("open", "docs/a.md", "w")),
        ('Path("x/y").write_text(1)', ("Path", "x/y", ".write_text", "1")),
        (
            "json.dump({},open('.npu/state.json','w'))",
            ("json.dump", "open", ".npu/state.json", "w"),
        ),
        ('open(F,">docs/a.md")', ("open", "F", "docs/a.md")),
        ("a=b:c\\d", ("a", "b", "c", "d")),
        ("", ()),
    ],
)
def test_path_words(text, expected):
    assert guard.path_words(text) == expected


def test_mention_keys_include_static_prefixes_and_cwd_forms():
    keys = guard.mention_keys(STATE, "")
    assert {".npu", "config/gates.toml", "docs/business/mrd.md", "docs/requirements"} <= set(keys)
    from_reqs = guard.mention_keys(STATE, "docs/requirements")
    assert "../business/mrd.md" in from_reqs
    assert "requirements" in guard.mention_keys(STATE, "docs")
    assert guard.mention_keys({"frozen": ["**/*.md"]}, "") == (".npu", "config/gates.toml")


def test_inside_guarded_tree():
    assert guard.inside_guarded(".npu/gates", STATE)
    assert guard.inside_guarded("docs/requirements", STATE)
    assert guard.inside_guarded("DOCS/requirements/sub", STATE)
    assert not guard.inside_guarded("docs", STATE)
    assert not guard.inside_guarded(".", STATE)
    assert not guard.inside_guarded("", STATE)


@given(_path)
def test_casefold_never_changes_a_lowercase_decision(rel):
    state = {"frozen": [rel], "eco": []}
    assert guard.decide(rel, state) is not None
    assert guard.decide(rel.upper(), state) is not None
