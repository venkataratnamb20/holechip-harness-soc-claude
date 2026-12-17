"""Tests for npu_harness.ttyaml: the restricted YAML of Tiny Tapeout's info.yaml."""

from __future__ import annotations

import math

import pytest
import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import ttyaml as ty
from tests.conftest import PLUGIN_ROOT

TEMPLATE = """\
# Tiny Tapeout project information
project:
  title:        ""      # Project title
  author:       ""      # Your name
  language:     "Verilog" # other examples include SystemVerilog
  clock_hz:     0       # Clock frequency in Hz (or 0 if not applicable)

  # How many tiles your design occupies? A single tile is about 167x108 uM.
  tiles: "1x1"          # Valid values: 1x1, 1x2

  top_module:  "tt_um_example"

  source_files:
    - "project.v"

pinout:
  # Inputs
  ui[0]: ""
  ui[1]: "RX"

# Do not change!
yaml_version: 6
"""


def test_load_the_template_shape():
    data = ty.load(TEMPLATE)
    assert data == {
        "project": {
            "title": "",
            "author": "",
            "language": "Verilog",
            "clock_hz": 0,
            "tiles": "1x1",
            "top_module": "tt_um_example",
            "source_files": ["project.v"],
        },
        "pinout": {"ui[0]": "", "ui[1]": "RX"},
        "yaml_version": 6,
    }
    assert data == yaml.safe_load(TEMPLATE)


@pytest.mark.parametrize("pdk", ["sky130", "ihp", "gf180"])
def test_vendored_templates_read_like_pyyaml(pdk):
    path = PLUGIN_ROOT / "skills" / "tiny-tapeout-tile" / "templates" / pdk / "info.yaml"
    text = path.read_text(encoding="utf-8")
    assert ty.load(text) == yaml.safe_load(text)


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("", None),
        ("---\na: 1\n", {"a": 1}),
        ("a:\n", {"a": None}),
        ("a: ~\nb: null\nc: Null\n", {"a": None, "b": None, "c": None}),
        ("a: true\nb: False\nc: yes\nd: off\n", {"a": True, "b": False, "c": True, "d": False}),
        ("a: -12\nb: +3\nc: 0x1F\nd: 1_000\n", {"a": -12, "b": 3, "c": 31, "d": 1000}),
        ("a: 1.5\nb: -.5\nc: 1.0e+3\nd: .inf\ne: -.Inf\nf: 1.0e3\n", None),
        ("a: plain text here\nb: x#y\n", {"a": "plain text here", "b": "x#y"}),
        ("a: 'it''s'\n", {"a": "it's"}),
        ('a: "q\\"\\\\\\n\\t\\u00e9\\x41\\U0001F600\\/\\0"\n', None),
        ("a: []\nb: {}\nc: [x, 'y', \"z\", 2]\n", {"a": [], "b": {}, "c": ["x", "y", "z", 2]}),
        ("- a\n- b: 1\n  c: 2\n-\n  - x\n- \n", ["a", {"b": 1, "c": 2}, ["x"], None]),
        ("k:\n- a\n- b\nn: 1\n", {"k": ["a", "b"], "n": 1}),
        ("\"quoted key\": 1\n'single': 2\n", {"quoted key": 1, "single": 2}),
        ("1x1: a\n123: b\n", {"1x1": "a", 123: "b"}),
        ("a:\n  b:\n    c: 1\n  d: 2\n", {"a": {"b": {"c": 1}, "d": 2}}),
        ("a:\n  b:\nc: 1\n", {"a": {"b": None}, "c": 1}),
        ("just a scalar\n", "just a scalar"),
    ],
)
def test_scalars_and_structures_match_pyyaml(text, value):
    loaded = ty.load(text)
    expected = yaml.safe_load(text)
    assert loaded == expected
    if value is not None:
        assert loaded == value


def test_floats_and_infinities():
    data = ty.load("a: 1.5\nb: -0.5\nc: 1.0e+3\nd: .inf\ne: -.Inf\nf: .nan\ng: -.5\n")
    assert data["a"] == 1.5 and data["b"] == -0.5 and data["c"] == 1000.0
    assert data["g"] == "-.5"
    assert data["d"] == math.inf and data["e"] == -math.inf and math.isnan(data["f"])


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("a: 1\na: 2\n", "line 2: duplicate key 'a'"),
        ("a:\n\tb: 1\n", "line 2: tabs"),
        ("a: |\n  x\n", "line 1: block scalars"),
        ("a: >-\n  x\n", "line 1: block scalars"),
        ("a: &x 1\n", "line 1: anchors"),
        ("a: *x\n", "line 1: anchors"),
        ("a: !!str 1\n", "line 1: tags"),
        ("? a\n: b\n", "line 1: complex keys"),
        ("a: 1\n  b: 2\n", "line 2: unexpected indentation"),
        ("a: 'open\n", "line 1: unterminated quoted string"),
        ('a: "open\n', "line 1: unterminated quoted string"),
        ('a: "x" y\n', "line 1: text after a quoted string"),
        ('a: "\\q"\n', "line 1: unknown escape"),
        ('a: "\\u12"\n', "line 1: unknown escape"),
        ("a: [x, [y]]\n", "line 1: nested flow"),
        ("a: [x\n", "line 1: unterminated flow"),
        ("a: {b: 1}\n", "line 1: flow mappings"),
        ("a: 010\n", "line 1: ambiguous number"),
        ("a: 1:30\n", "line 1: ambiguous number"),
        ("a: b: c\n", "line 1: ': ' in a plain scalar"),
        ("- a\nb: 1\n", "line 2: expected a list item"),
        ("a: 1\n- b\n", "line 2: expected a key"),
        ("a\nb\n", "line 1: expected a key"),
        ("a: 2026-12-17\n", "line 1: ambiguous"),
        ("a: 0b101\n", "line 1: ambiguous number"),
        ("a: ,x\n", "line 1: reserved character"),
        ("...\n", "line 1: document markers"),
        ("a: 1\n---\nb: 2\n", "line 2: document markers"),
        ("%YAML 1.2\n", "line 1: directives"),
        ("a: `x`\n", "line 1: reserved character"),
        ('"k" x: 1\n', "line 1: expected ':' after a quoted key"),
        ("- 'open\n", "line 1: unterminated quoted string"),
        ("- a\n  b\n", "line 2: unexpected indentation"),
    ],
)
def test_unsupported_or_invalid_yaml_raises_with_the_line(text, message):
    with pytest.raises(ty.YamlError) as caught:
        ty.load(text)
    assert message in str(caught.value)


def test_dump_simple_structures():
    data = {
        "project": {"title": "Demo", "tiles": "1x1", "source_files": ["a.v"], "n": 3},
        "pinout": {"ui[0]": ""},
        "empty": [],
        "none": {},
        "flags": [True, None, 1.5],
        "items": [{"a": 1, "b": [1, 2]}, [3, 4], {}],
        "yaml_version": 6,
    }
    text = ty.dump(data)
    assert '  title: "Demo"\n' in text and '  ui[0]: ""\n' in text
    assert "empty: []\n" in text and "none: {}\n" in text
    assert ty.load(text) == data == yaml.safe_load(text)
    assert ty.dump([]) == "[]\n" and ty.dump("x") == '"x"\n'


def test_dump_scalar_refuses_non_empty_collections_and_writes_other_keys():
    with pytest.raises(ty.YamlError, match="cannot be written inline"):
        ty.dump_scalar([1])
    assert ty.dump({1: "a", None: 2}) == '1: "a"\nnull: 2\n'


def test_dump_quotes_keys_that_would_change_type():
    data = {"true": 1, "123": 2, "a b": 3, "null": 4, "1.5": 5, "ok_key": 6}
    text = ty.dump(data)
    assert ty.load(text) == data == yaml.safe_load(text)
    assert "ok_key: 6" in text and '"true": 1' in text


def test_dump_floats_pyyaml_reads_as_floats():
    for value in (1e-05, 2.5e20, 0.1, -3.0, math.inf, -math.inf):
        text = ty.dump({"x": value})
        assert yaml.safe_load(text) == {"x": value} == ty.load(text)
    assert ty.dump({"x": math.nan}) == "x: .nan\n"


def test_dump_escapes_unprintable_characters():
    text = 'a"b\\\x00\x07\x7f\x85\u2028\ud7ff\ufffe\U0001f600'
    dumped = ty.dump({"x": text})
    assert ty.load(dumped) == {"x": text} == yaml.safe_load(dumped)


def test_set_value_keeps_comments_and_alignment():
    edited = ty.set_value(TEMPLATE, ("project", "top_module"), "tt_um_acme_npu")
    assert '  top_module:  "tt_um_acme_npu"\n' in edited
    assert edited.replace("tt_um_acme_npu", "tt_um_example") == TEMPLATE
    titled = ty.set_value(TEMPLATE, ("project", "title"), "Acme NPU")
    assert '  title:        "Acme NPU"      # Project title\n' in titled
    pinned = ty.set_value(TEMPLATE, ("pinout", "ui[1]"), "TX")
    assert ty.load(pinned)["pinout"] == {"ui[0]": "", "ui[1]": "TX"}
    numbered = ty.set_value(TEMPLATE, ("yaml_version",), 7)
    assert numbered.endswith("yaml_version: 7\n")


def test_set_value_needs_an_inline_scalar():
    with pytest.raises(ty.YamlError, match="no inline value at project.source_files"):
        ty.set_value(TEMPLATE, ("project", "source_files"), "x")
    with pytest.raises(ty.YamlError, match="no inline value at project.nothing"):
        ty.set_value(TEMPLATE, ("project", "nothing"), "x")
    with pytest.raises(ty.YamlError, match="a list or a mapping"):
        ty.set_value(TEMPLATE, ("project", "title"), ["x"])


_KEYS = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",)), min_size=1, max_size=8
).filter(lambda key: key.strip() == key)
_SCALARS = (
    st.none()
    | st.booleans()
    | st.integers(min_value=-(10**12), max_value=10**12)
    | st.floats(allow_nan=False, allow_infinity=True, width=64)
    | st.text(alphabet=st.characters(blacklist_categories=("Cs",)), max_size=12)
)
_VALUES = st.recursive(
    _SCALARS,
    lambda inner: st.lists(inner, max_size=4) | st.dictionaries(_KEYS, inner, max_size=4),
    max_leaves=12,
)


@settings(max_examples=150)
@given(st.dictionaries(_KEYS, _VALUES, max_size=5))
def test_dump_then_load_round_trips_and_pyyaml_agrees(data):
    text = ty.dump(data)
    assert ty.load(text) == data
    assert yaml.safe_load(text) == data


@settings(max_examples=100)
@given(st.dictionaries(_KEYS, _SCALARS, min_size=1, max_size=6), st.data())
def test_set_value_changes_one_entry_only(data, draw):
    text = ty.dump({"project": data})
    key = draw.draw(st.sampled_from(sorted(data)))
    value = draw.draw(_SCALARS)
    edited = ty.set_value(text, ("project", key), value)
    assert ty.load(edited) == {"project": {**data, key: value}}
    changed = [a for a, b in zip(text.splitlines(), edited.splitlines(), strict=True) if a != b]
    assert len(changed) <= 1
