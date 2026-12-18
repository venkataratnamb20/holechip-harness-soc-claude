"""Tests for npu_harness.edaconfig: eda/config.toml (Phase 3 contract §5.2)."""

from __future__ import annotations

import tomllib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from tests.edakit import CONFIG, write

FULL = """\
[tools]
home = "/opt/oss-cad-suite"

[[target]]
name = "pilot"
top = "tt_um_acme_npu"
sources = ["pilot/tt/src/*.v"]
include_dirs = ["pilot/tt/src"]
defines = ["SIM", "WIDTH=8"]
language = "verilog"
sdc = "constraints/sdc/pilot.sdc"
sim_dirs = ["pilot/tt/test"]
liberty = ""
pdk = "sky130A"

[[target]]
name = "production"
macros = ["sram_1kb"]
top = "npu_top"
sources = ["rtl/**/*.sv"]
language = "systemverilog"
"""


def test_a_full_config_parses():
    config = ec.loads(FULL)
    assert config.home == "/opt/oss-cad-suite"
    pilot, production = config.targets
    assert pilot == ec.Target(
        name="pilot",
        top="tt_um_acme_npu",
        sources=("pilot/tt/src/*.v",),
        include_dirs=("pilot/tt/src",),
        defines=("SIM", "WIDTH=8"),
        language="verilog",
        sdc="constraints/sdc/pilot.sdc",
        sim_dirs=("pilot/tt/test",),
        liberty="",
        pdk="sky130A",
    )
    assert production.language == "systemverilog" and production.macros == ("sram_1kb",)
    assert (production.include_dirs, production.defines, production.sim_dirs) == ((), (), ())
    assert (production.sdc, production.liberty, production.pdk) == ("", "", "")


def test_a_config_without_tools_has_no_home():
    assert ec.loads(CONFIG).home is None


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("x = 1", "needs at least one [[target]] table"),
        ("tools = 1\n[[target]]\nname='a'\ntop='t'\nsources=['a.v']", "[tools] must be a table"),
        ("[tools]\nhome = 3\n[[target]]\nname='a'\ntop='t'\nsources=['a.v']", "[tools].home"),
        ("[[target]]\ntop='t'\nsources=['a.v']", "target 1: name is required"),
        ("[[target]]\nname='a b'\ntop='t'\nsources=['a.v']", "target 1: name 'a b'"),
        ("[[target]]\nname='a'\nsources=['a.v']", "target 1: top is required"),
        ("[[target]]\nname='a'\ntop='1x'\nsources=['a.v']", "target 1: top '1x'"),
        ("[[target]]\nname='a'\ntop='t'", "target 1: sources must be a non-empty list"),
        ("[[target]]\nname='a'\ntop='t'\nsources=[]", "target 1: sources must be a non-empty list"),
        ("[[target]]\nname='a'\ntop='t'\nsources=[1]", "target 1: sources must be a non-empty"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['/abs.v']", "target 1: sources '/abs.v'"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['../x.v']", "target 1: sources '../x.v'"),
        ('[[target]]\nname="a"\ntop="t"\nsources=["a\\\\b.v"]', "target 1: sources 'a\\b.v'"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['']", "target 1: sources '' is empty"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a b.v']", "'a b.v' must not hold white space"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\ndefines='X'", "defines must be a list"),
        ("target = [1]", "target 1 must be a table"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\nmacros=['1m']", "macros must be"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\ninclude_dirs='x'", "include_dirs must"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\ndefines=['1A']", "defines '1A'"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\nlanguage='vhdl'", "language 'vhdl'"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\nsdc=3", "target 1: sdc must be"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\nsdc='/x.sdc'", "target 1: sdc '/x.sdc'"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\nsim_dirs=['..']", "sim_dirs '..'"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\nweird=1", "unknown key 'weird'"),
        (
            "[[target]]\nname='a'\ntop='t'\nsources=['a.v']\n[[target]]\nname='a'\ntop='u'\n"
            "sources=['b.v']",
            "target 2: name 'a' is used twice",
        ),
        ("target = 1", "needs at least one [[target]] table"),
        ("[[target]]\nname='a'\ntop='t'\nsources=['a.v']\n[extra]\nx=1", "unknown table [extra]"),
        ("not toml =", "eda/config.toml is not valid TOML"),
    ],
)
def test_config_problems(text, message):
    with pytest.raises(ec.ConfigError) as caught:
        ec.loads(text)
    assert any(message in problem for problem in caught.value.problems), caught.value.problems


def test_pick_target_by_name_default_pilot_then_first():
    config = ec.loads(FULL)
    assert ec.pick_target(config, None).name == "pilot"
    assert ec.pick_target(config, "production").name == "production"
    only = ec.loads(FULL.replace('name = "pilot"', 'name = "fpga"'))
    assert ec.pick_target(only, None).name == "fpga"
    with pytest.raises(ec.ConfigError, match="no target 'x' in eda/config.toml"):
        ec.pick_target(config, "x")


def test_read_config_from_a_project(tmp_path):
    with pytest.raises(ec.ConfigError, match="eda/config.toml is missing"):
        ec.read_config(tmp_path)
    write(tmp_path, "eda/config.toml", CONFIG)
    assert ec.read_config(tmp_path).targets[0].top == "tt_um_demo"
    (tmp_path / "eda" / "config.toml").write_bytes(b"\xff\xfe")
    with pytest.raises(ec.ConfigError, match="cannot read"):
        ec.read_config(tmp_path)


def test_expand_sources_keeps_pattern_order_and_dedupes(tmp_path):
    for rel in ("rtl/b.sv", "rtl/a.sv", "rtl/sub/c.sv", "top.sv"):
        write(tmp_path, rel, "")
    (tmp_path / "rtl" / "dir.sv").mkdir()
    target = ec.Target("t", "top", ("top.sv", "rtl/**/*.sv", "rtl/a.sv"))
    assert ec.expand_sources(tmp_path, target) == (
        "top.sv",
        "rtl/a.sv",
        "rtl/b.sv",
        "rtl/sub/c.sv",
    )


def test_expand_sources_reports_patterns_that_match_nothing(tmp_path):
    target = ec.Target("t", "top", ("rtl/*.sv", "x.v"))
    with pytest.raises(ec.ConfigError) as caught:
        ec.expand_sources(tmp_path, target)
    assert caught.value.problems == (
        "target t: sources pattern 'rtl/*.sv' matches no file",
        "target t: sources pattern 'x.v' matches no file",
    )


def test_path_problem_names_each_rule():
    assert ec.path_problem("rtl/a.v") is None and ec.path_problem("rtl/**/*.sv") is None
    assert ec.path_problem("") == "is empty"
    assert ec.path_problem("a\\b.v") == "must use forward slashes"
    assert ec.path_problem("/a.v") == "must be project-relative, not absolute"
    assert ec.path_problem("a/../b.v") == "must stay inside the project (no '..')"
    for spaced in ("my file.v", "a\tb.v", "a.v ", "a\nb.v", "a\u00a0b.v"):
        assert ec.path_problem(spaced) == "must not hold white space", spaced


def test_match_sources_is_the_pure_expansion():
    target = ec.Target("t", "top", ("top.sv", "rtl/**/*.sv", "rtl/a.sv", "rtl/[!a].v", "x/*"))
    paths = ["rtl/b.sv", "rtl/a.sv", "rtl/a.sv", "rtl/sub/c.sv", "top.sv", "rtl/a.v", "rtl/b.v"]
    paths += ["rtl/sim_build/d.sv", "rtl/.git/e.sv", "x/results.xml", "docs/x.md"]
    assert ec.match_sources(target, paths) == (
        ("top.sv", "rtl/a.sv", "rtl/b.sv", "rtl/sub/c.sv", "rtl/b.v"),
        ("target t: sources pattern 'x/*' matches no file",),
    )
    assert ec.match_sources(target, iter(())) == (
        (),
        tuple(f"target t: sources pattern '{glob}' matches no file" for glob in target.sources),
    )


def test_source_files_are_files_that_exist(tmp_path):
    write(tmp_path, "rtl/a.sv", "")
    (tmp_path / "rtl" / "dir.sv").mkdir()
    (tmp_path / "rtl" / "dangling.sv").symlink_to(tmp_path / "rtl" / "gone.sv")
    (tmp_path / "rtl" / "linked.sv").symlink_to(tmp_path / "rtl" / "a.sv")
    target = ec.Target("t", "top", ("rtl/*.sv",))
    assert ec.source_files(tmp_path, target) == (("rtl/a.sv", "rtl/linked.sv"), ())
    assert ec.expand_sources(tmp_path, target) == ("rtl/a.sv", "rtl/linked.sv")


def test_target_toml_round_trips():
    target = ec.loads(FULL).targets[0]
    assert ec.loads(ec.target_toml(target)).targets == (target,)


def test_toml_value_escapes_quotes_backslashes_and_controls():
    text = 'a"b\\c\x01\x7f\td'
    rendered = ec.toml_value(text)
    assert rendered == '"a\\"b\\\\c\\u0001\\u007f\td"'
    assert tomllib.loads(f"x = {rendered}")["x"] == text


def test_add_target_appends_or_creates():
    target = ec.loads(FULL).targets[0]
    assert ec.add_target(None, target) == ec.target_toml(target)
    combined = ec.add_target("[tools]\nhome = '/x'", target)
    assert combined.startswith("[tools]\nhome = '/x'\n\n[[target]]")
    assert ec.loads(combined).targets == (target,)
    assert ec.add_target("", target) == ec.target_toml(target)


@given(
    st.lists(
        st.from_regex(r"[A-Za-z0-9_./*-]{0,12}", fullmatch=True).filter(
            lambda text: ".." not in text and not text.startswith("/")
        ),
        min_size=1,
        max_size=4,
    ),
    st.text(max_size=20),
)
def test_toml_strings_round_trip(globs, text):
    rendered = ec.toml_value([*globs, text])
    assert tomllib.loads(f"x = {rendered}")["x"] == [*globs, text]


def test_includes_are_found_recursively_in_source_and_include_folders(tmp_path):
    top = '`include "defs.svh"\n`include "missing.svh"\nmodule top; endmodule\n'
    write(tmp_path, "rtl/top.sv", top)
    write(tmp_path, "rtl/defs.svh", '`include "inc/deep.svh" // nested\n')
    write(tmp_path, "inc/inc/deep.svh", '`include "defs.svh"\n')
    write(tmp_path, "inc/other.svh", "")
    target = ec.Target("t", "top", ("rtl/*.sv",), include_dirs=("inc",))
    sources = ec.expand_sources(tmp_path, target)
    assert ec.included_files(tmp_path, target, sources) == ("rtl/defs.svh", "inc/inc/deep.svh")


def test_includes_of_unreadable_files_are_skipped(tmp_path):
    write(tmp_path, "rtl/top.v", '`include "bad.vh"\n')
    (tmp_path / "rtl" / "bad.vh").write_bytes(b"\xff`include")
    target = ec.Target("t", "top", ("rtl/top.v",))
    assert ec.included_files(tmp_path, target, ("rtl/top.v",)) == ("rtl/bad.vh",)
    assert ec.included_files(tmp_path, target, ("rtl/gone.v",)) == ()
