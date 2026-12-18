"""The gate and the EDA engines read ``eda/config.toml`` the same way (contract §5.2, §6).

``npu_harness.edaconfig`` owns the rules (what a valid file is, what a path
is, what work output is, how source globs expand); ``npu_harness.rtlfiles``
gives the G5 checks the same answers. Each test here pins one place where the
two once disagreed.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import edasim, rtlfiles
from tests.edakit import write

HEAD = "[[target]]\nname = 'pilot'\ntop = 't'\n"
GOOD = HEAD + "sources = ['a.v']\n"


def tree(root: Path, *rels: str) -> tuple[str, ...]:
    """Write empty project files and return their paths."""
    for rel in rels:
        write(root, rel, "")
    return rels


def gate_form(problems: tuple[str, ...]) -> tuple[str, ...]:
    """Problems as the gate words them: the engine's text behind the file name."""
    return tuple(p if p.startswith(ec.CONFIG_PATH) else f"{ec.CONFIG_PATH}: {p}" for p in problems)


# ---------------------------------------------------------------- 1. work files


def test_work_files_are_not_sources_on_either_side(tmp_path):
    paths = tree(
        tmp_path,
        "pilot/tt/src/project.v",
        "pilot/tt/test/tb.v",
        "pilot/tt/test/sim_build/dump.v",
        "pilot/tt/test/sim_build/sub/deep.v",
        "formal/props.v",
        "formal/top_prove/src/top.v",
        "formal/top_prove/results.xml",
    )
    target = ec.Target("pilot", "t", ("pilot/tt/**/*.v", "formal/**/*.v"))
    wanted = ("pilot/tt/src/project.v", "pilot/tt/test/tb.v", "formal/props.v")
    assert ec.expand_sources(tmp_path, target) == wanted
    assert rtlfiles.target_files(target, paths) == wanted


def test_a_glob_that_matches_only_work_files_matches_nothing(tmp_path):
    paths = tree(tmp_path, "tb/sim_build/dump.v")
    target = ec.Target("pilot", "t", ("tb/**/*.v",))
    problem = "target pilot: sources pattern 'tb/**/*.v' matches no file"
    with pytest.raises(ec.ConfigError) as caught:
        ec.expand_sources(tmp_path, target)
    assert caught.value.problems == (problem,)
    assert rtlfiles.target_files(target, paths) == ()
    assert rtlfiles.source_problems(target, paths) == (f"eda/config.toml: {problem}",)


def test_tool_folders_are_not_sources_on_either_side(tmp_path):
    paths = tree(tmp_path, "rtl/a.v", ".git/x.v", "rtl/__pycache__/y.v", ".npu/z.v")
    target = ec.Target("pilot", "t", ("**/*.v", ".git/*.v"))
    with pytest.raises(ec.ConfigError, match=r"'\.git/\*\.v' matches no file"):
        ec.expand_sources(tmp_path, target)
    assert ec.source_files(tmp_path, target)[0] == ("rtl/a.v",)
    assert rtlfiles.target_files(target, paths) == ("rtl/a.v",)


def test_included_work_files_are_not_inputs(tmp_path):
    write(tmp_path, "rtl/top.v", '`include "sim_build/gen.vh"\n`include "defs.vh"\n')
    write(tmp_path, "rtl/sim_build/gen.vh", '`include "deeper.vh"\n')
    write(tmp_path, "rtl/sim_build/deeper.vh", "")
    write(tmp_path, "rtl/defs.vh", "")
    target = ec.Target("pilot", "t", ("rtl/*.v",))
    assert ec.included_files(tmp_path, target, ("rtl/top.v",)) == ("rtl/defs.vh",)


def test_sim_folder_inputs_skip_work_files(tmp_path):
    tree(
        tmp_path,
        "formal/top_prove/Makefile",
        "formal/top_prove/test_top.py",
        "formal/bench/Makefile",
        "formal/bench/test_top.py",
        "formal/bench/sim_build/dump.v",
    )
    assert edasim.sim_files(tmp_path, "formal/top_prove") == ()
    found = edasim.sim_files(tmp_path, "formal/bench")
    assert found == ("formal/bench/Makefile", "formal/bench/test_top.py")
    assert not any(ec.is_work_file(path) for path in found)


def test_both_modules_name_one_work_file_rule_and_one_target_type():
    assert rtlfiles.is_work_file is ec.is_work_file
    assert rtlfiles.Target is ec.Target
    assert rtlfiles.EDA_CONFIG == ec.CONFIG_PATH


# ---------------------------------------------------------------- 2. white space


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        (
            "sources = ['rtl/my file.v']",
            "target 1: sources 'rtl/my file.v' must not hold white space",
        ),
        ("sources = ['rtl/a\\tb.v']", "target 1: sources 'rtl/a\tb.v' must not hold white space"),
        (
            "sources = ['a.v']\ninclude_dirs = ['my inc']",
            "target 1: include_dirs 'my inc' must not hold white space",
        ),
        (
            "sources = ['a.v']\nsim_dirs = ['my tb']",
            "target 1: sim_dirs 'my tb' must not hold white space",
        ),
        ("sources = ['a.v']\nsdc = 'my.sdc '", "target 1: sdc 'my.sdc ' must not hold white space"),
        (
            "sources = ['a.v']\nliberty = 'a b.lib'",
            "target 1: liberty 'a b.lib' must not hold white space",
        ),
    ],
)
def test_a_path_with_white_space_is_refused_on_both_sides(line, problem):
    text = HEAD + line.replace("\\t", "\t") + "\n"
    with pytest.raises(ec.ConfigError) as caught:
        ec.loads(text)
    assert caught.value.problems == (problem,)
    assert rtlfiles.targets(text) == ({}, (f"eda/config.toml: {problem}",))


# ---------------------------------------------------------------- 3. a glob that matches nothing


def test_a_glob_that_matches_nothing_is_a_problem_on_both_sides(tmp_path):
    paths = tree(tmp_path, "rtl/a.v")
    target = ec.Target("pilot", "t", ("rtl/*.v", "rtl/none/*.v", "gone.v"))
    problems = (
        "target pilot: sources pattern 'rtl/none/*.v' matches no file",
        "target pilot: sources pattern 'gone.v' matches no file",
    )
    with pytest.raises(ec.ConfigError) as caught:
        ec.expand_sources(tmp_path, target)
    assert caught.value.problems == problems
    assert ec.source_files(tmp_path, target) == (("rtl/a.v",), problems)
    assert ec.match_sources(target, paths) == (("rtl/a.v",), problems)
    assert rtlfiles.target_files(target, paths) == ("rtl/a.v",)
    assert rtlfiles.source_problems(target, paths) == gate_form(problems)
    assert rtlfiles.source_problems(ec.Target("pilot", "t", ("rtl/*.v",)), paths) == ()


# ---------------------------------------------------------------- 4. malformed files


MALFORMED = [
    (HEAD + "sources = []\n", "target 1: sources must be a non-empty list of strings"),
    (HEAD, "target 1: sources must be a non-empty list of strings"),
    (HEAD + "sources = 'a.v'\n", "target 1: sources must be a non-empty list of strings"),
    (GOOD + "weird = 1\n", "target 1: unknown key 'weird'"),
    ("[[target]]\ntop = 't'\nsources = ['a.v']\n", "target 1: name is required"),
    (
        "[[target]]\nname = 'a b'\ntop = 't'\nsources = ['a.v']\n",
        "target 1: name 'a b' must be a letter, then letters, digits, '_' or '-'",
    ),
    ("[[target]]\nname = 'p'\nsources = ['a.v']\n", "target 1: top is required"),
    (
        "[[target]]\nname = 'p'\ntop = 3\nsources = ['a.v']\n",
        "target 1: top '3' must be a Verilog module name",
    ),
    (
        GOOD + "language = 'vhdl'\n",
        "target 1: language 'vhdl' must be one of: verilog, systemverilog",
    ),
    (GOOD + GOOD.replace("'t'", "'u'"), "target 2: name 'pilot' is used twice"),
    ("target = [1]\n", "target 1 must be a table"),
    (GOOD + "[extra]\nx = 1\n", "unknown table [extra]"),
    ("tools = 1\n" + GOOD, "[tools] must be a table"),
    (
        "[tools]\nhome = 3\n" + GOOD,
        "[tools].home must be a string (a folder holding bin/)",
    ),
    (GOOD + "macros = 'sram'\n", "target 1: macros must be a list of Verilog module names"),
    (GOOD + "pdk = 7\n", "target 1: pdk must be a string"),
    (GOOD + "sim_dirs = [1]\n", "target 1: sim_dirs must be a list of strings"),
    (
        GOOD + "sdc = '../x.sdc'\n",
        "target 1: sdc '../x.sdc' must stay inside the project (no '..')",
    ),
    ("x = 1\n", "needs at least one [[target]] table"),
    ("target = 1\n", "needs at least one [[target]] table"),
]


@pytest.mark.parametrize(("text", "problem"), MALFORMED)
def test_a_file_the_engine_rejects_gives_the_gate_no_target(text, problem):
    with pytest.raises(ec.ConfigError) as caught:
        ec.loads(text)
    assert problem in caught.value.problems
    found, problems = rtlfiles.targets(text)
    assert found == {}
    assert problems == gate_form(caught.value.problems)
    assert f"eda/config.toml: {problem}" in problems


def test_invalid_toml_is_one_problem_on_both_sides():
    with pytest.raises(ec.ConfigError) as caught:
        ec.loads("[[target\n")
    (problem,) = caught.value.problems
    assert problem.startswith("eda/config.toml is not valid TOML: ")
    assert rtlfiles.targets("[[target\n") == ({}, (problem,))


def test_every_problem_of_a_file_is_reported_with_one_based_targets():
    text = GOOD + "[[target]]\nname = 'pilot'\ntop = '1x'\nsources = ['/abs.v']\nweird = 1\n"
    assert rtlfiles.targets(text)[1] == (
        "eda/config.toml: target 2: unknown key 'weird'",
        "eda/config.toml: target 2: top '1x' must be a Verilog module name",
        "eda/config.toml: target 2: sources '/abs.v' must be project-relative, not absolute",
        "eda/config.toml: target 2: name 'pilot' is used twice",
    )


def test_a_file_the_engine_accepts_gives_the_gate_the_same_targets():
    text = GOOD + "[[target]]\nname = 'production'\ntop = 'u'\nsources = ['rtl/**/*.sv']\n"
    found, problems = rtlfiles.targets(text)
    assert problems == ()
    assert tuple(found.values()) == ec.loads(text).targets
    assert list(found) == ["pilot", "production"]


KEYS = st.sampled_from(
    ("target", "tools", "home", "name", "top", "sources", "include_dirs", "defines", "language")
    + ("sdc", "sim_dirs", "liberty", "pdk", "macros", "x")
)
SCALARS = st.booleans() | st.integers() | st.floats() | st.sampled_from(("", "a", "a b", "1x", "/"))
VALUES = st.recursive(
    SCALARS,
    lambda inner: st.lists(inner, max_size=3) | st.dictionaries(KEYS, inner, max_size=4),
    max_leaves=10,
)
TABLES = st.dictionaries(KEYS, VALUES, max_size=6)
FILES = st.dictionaries(KEYS, VALUES | st.lists(TABLES | VALUES, max_size=3), max_size=4)


@given(FILES)
def test_no_parsed_file_crashes_the_reader(data):
    """Whatever TOML holds, the one parser answers with targets or with problems."""
    try:
        config = ec.parse_config(data)
    except ec.ConfigError as error:
        assert error.problems and all(isinstance(p, str) and p for p in error.problems)
    else:
        globs = [glob for target in config.targets for glob in target.sources]
        assert globs and not any(ec.path_problem(glob) for glob in globs)


# ---------------------------------------------------------------- the property

DIRS = st.sampled_from(
    ("rtl", "src", "pilot", "test", "formal", "sim_build", "top_prove", "a_b", ".git", ".npu")
    + ("__pycache__",)
)
NAMES = st.sampled_from(("a.v", "b.v", "c_d.v", "top.sv", "defs.vh", "results.xml", "Makefile"))
PATHS = st.builds(lambda dirs, name: "/".join((*dirs, name)), st.lists(DIRS, max_size=3), NAMES)
SEGMENTS = st.sampled_from(
    ("*", "**", "*.v", "?.v", "*.sv", "[ab].v", "*_*", "a.v", "top.sv", "results.xml")
    + ("rtl", "src", "pilot", "test", "formal", "sim_build", "top_prove", "a_b", ".git", ".npu")
)
GLOBS = st.lists(SEGMENTS, min_size=1, max_size=4).map("/".join)


@settings(max_examples=150, deadline=None)
@given(st.sets(PATHS, max_size=10), st.lists(GLOBS, min_size=1, max_size=3))
def test_the_gate_and_the_engines_expand_the_same_sources(paths, globs):
    text = ec.target_toml(ec.Target("t", "top", tuple(globs)))
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        known = (*tree(root, *sorted(paths)), ec.CONFIG_PATH)
        write(root, ec.CONFIG_PATH, text)
        found, problems = rtlfiles.targets(text)
        assert problems == () and ec.loads(text).targets == (found["t"],)
        target = found["t"]
        engine, missing = ec.source_files(root, target)
        try:
            assert ec.expand_sources(root, target) == engine and missing == ()
        except ec.ConfigError as error:
            assert error.problems == missing != ()
        gate = rtlfiles.target_files(target, known)
        assert set(gate) == set(engine) and gate == engine
        assert rtlfiles.source_problems(target, known) == gate_form(missing)
        assert not any(ec.is_work_file(path) for path in (*gate, *engine))
        assert all((root / path).is_file() for path in engine)
        # The gate snapshot reads the files design_paths lists that exist.
        listed = rtlfiles.design_paths(root, {ec.CONFIG_PATH: text})
        snapshot = [path for path in listed if (root / path).is_file()]
        assert rtlfiles.target_files(target, snapshot) == engine
