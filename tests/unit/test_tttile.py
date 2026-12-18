"""Tests for npu_harness.tttile: Tiny Tapeout checks, scaffold and workflows."""

from __future__ import annotations

import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import tttile as tt
from npu_harness import ttyaml as ty
from npu_harness import validators
from tests.conftest import PLUGIN_ROOT
from tests.edakit import CONFIG, TOP_V, write

PINS = "\n".join(
    f'  {group}[{i}]: "{label}"'
    for group, label in (("ui", ""), ("uo", ""), ("uio", ""))
    for i in range(8)
)
INFO = f"""\
project:
  title: "Demo"
  author: "Ada"
  description: "Counts"
  language: "Verilog"
  clock_hz: 50000000
  tiles: "1x1"
  top_module: "tt_um_demo"
  source_files:
    - "project.v"
pinout:
{PINS.replace('ui[0]: ""', 'ui[0]: "STEP"').replace('uo[0]: ""', 'uo[0]: "count bit 0"')}
yaml_version: 6
"""
INFO_MD = "## How it works\n\nIt counts.\n\n## How to test\n\nStep it.\n"
PIN_DOC = """\
| Pin | Port | Block | Direction | Description |
| --- | --- | --- | --- | --- |
| ui_in[0] | step | BLK-ctrl | in | Step input |
| uo_out[0] | count0 | BLK-ctrl | out | count bit 0 |
| clk | clk | BLK-ctrl | in | Tile clock |
"""


def tile(root, info=INFO, md=INFO_MD, top=TOP_V, doc=PIN_DOC):
    write(root, "eda/config.toml", CONFIG)
    write(root, tt.INFO_YAML, info)
    write(root, tt.INFO_MD, md)
    write(root, "pilot/tt/src/project.v", top)
    if doc is not None:
        write(root, tt.TILE_INTEGRATION, doc)
    return root


def test_pdk_names_and_tile_areas():
    assert tt.normalise_pdk("sky130") == "sky130A"
    assert tt.normalise_pdk("ihp") == "ihp-sg13g2"
    assert tt.normalise_pdk("ihp-sg13cmos5l") == "ihp-sg13cmos5l"
    assert tt.normalise_pdk("gf180mcu") == "gf180mcuD"
    assert tt.normalise_pdk("tsmc16") is None
    assert tt.tile_area_um2("sky130", "1x1") == pytest.approx(161.0 * 111.52)
    assert tt.tile_area_um2("gf180", "4x8") == pytest.approx(1440.32 * 1560.16)
    assert tt.tile_area_um2("ihp", "micro") is None
    assert tt.tile_area_um2("ihp-sg13cmos5l", "micro") == pytest.approx(86.4 * 68.04)
    assert tt.tile_area_um2("x", "1x1") is None
    assert "8x4" in tt.all_tiles() and "4x8" in tt.all_tiles()


def test_a_filled_tile_passes_tt_check(tmp_path):
    outcome = tt.run_ttcheck(tile(tmp_path), "sky130A")
    assert outcome.ok, outcome.results["errors"]
    assert outcome.results == {
        "errors": [],
        "pdk": "sky130A",
        "tiles": "1x1",
        "top_module": "tt_um_demo",
    }
    assert outcome.inputs == (
        "eda/config.toml",
        tt.INFO_YAML,
        tt.INFO_MD,
        "pilot/tt/src/project.v",
        tt.TILE_INTEGRATION,
    )
    assert outcome.params == {
        "target": "pilot",
        "tool": "tt-precheck",
        "tool_version": tt.TT_TOOLS,
        "pdk": "sky130A",
    }


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (lambda d: d.pop("yaml_version"), "Missing 'yaml_version'"),
        (lambda d: d.update(yaml_version=5), "Unsupported YAML version: 5, expected 6"),
        (lambda d: d["project"].pop("title"), "Missing key 'title' in 'project' section"),
        (lambda d: d["project"].update(author=""), "Project author cannot be empty"),
        (lambda d: d["project"].pop("tiles"), "Missing key 'tiles' in 'project' section"),
        (lambda d: d["project"].update(tiles="9x9"), "Invalid value for 'tiles'"),
        (lambda d: d["project"].update(tiles=3), "Invalid value for 'tiles'"),
        (lambda d: d["project"].update(analog_pins="x"), "must be an integer"),
        (lambda d: d["project"].update(analog_pins=7), "must be between 0 and 6"),
        (lambda d: d["project"].update(tiles="micro", analog_pins=2), "Micro tile projects"),
        (lambda d: d["project"].update(uses_3v3=True), "VAPWR power need at least one"),
        (lambda d: d["project"].pop("language"), "Missing key 'language'"),
        (lambda d: d["project"].update(language=""), "Project language cannot be empty"),
        (lambda d: d["project"].pop("top_module"), "Missing key 'top_module'"),
        (lambda d: d["project"].update(top_module=3), "must be a string"),
        (lambda d: d["project"].update(top_module="demo"), "must start with 'tt_um_'"),
        (lambda d: d["project"].update(top_module="tt_um_microtile_group_1"), "reserved"),
        (lambda d: d["project"].pop("source_files"), "Missing key 'source_files'"),
        (lambda d: d["project"].update(source_files=[]), "must be a non-empty list"),
        (lambda d: d["project"].update(source_files=[1]), "Every entry in 'source_files'"),
        (lambda d: d["project"].pop("clock_hz"), "Missing key 'clock_hz'"),
        (lambda d: d["project"].update(clock_hz="50M"), "'clock_hz' in 'project' section"),
        (lambda d: d.pop("pinout"), "Missing 'pinout' section"),
        (lambda d: d.update(pinout=None), "Please fill in the 'pinout' section"),
        (lambda d: d.update(pinout=[1]), "must be a mapping of pin names"),
        (lambda d: d["pinout"].pop("uio[7]"), "Missing 'uio[7]' in 'pinout' section"),
        (lambda d: d["pinout"].update(extra="x"), "Invalid keys ['extra']"),
        (lambda d: d["pinout"].update({"ua[0]": "A", "ua[2]": "B"}), "Missing 'ua[1]'"),
        (lambda d: d.update(project=None), "Missing 'project' section"),
        (lambda d: d.update(project=[1]), "'project' section must be a mapping"),
    ],
)
def test_info_yaml_rules_match_the_precheck(edit, message):
    data = ty.load(INFO)
    edit(data)
    problems = tt.info_problems(data, tt.PDKS["sky130A"].tiles)
    assert any(message in problem for problem in problems), problems


def test_info_yaml_wokwi_rules_and_non_mappings():
    data = ty.load(INFO)
    data["project"]["language"] = "Wokwi"
    assert any("Missing key 'wokwi_id'" in p for p in tt.info_problems(data, None))
    data["project"]["wokwi_id"] = "0"
    assert any("valid Wokwi project ID" in p for p in tt.info_problems(data, None))
    data["project"]["wokwi_id"] = 123
    assert tt.info_problems(data, None) == []
    assert tt.info_problems([1], None) == ["info.yaml must contain a YAML mapping"]
    empty_pins = ty.load(INFO.replace('"STEP"', '""').replace('"count bit 0"', '""'))
    assert "Please fill in the 'pinout' section" in tt.info_problems(empty_pins, None)


def test_info_md_rules():
    template = (PLUGIN_ROOT / tt.TEMPLATES / "sky130" / "docs" / "info.md").read_text()
    assert tt.info_md_problems(template) == [
        "Missing 'How it works' section in docs/info.md",
        "Missing 'How to test' section in docs/info.md",
    ]
    assert tt.info_md_problems(None) == ["Missing docs/info.md file"]
    assert tt.info_md_problems("# How it works\n\nX\n") == [
        "docs/info.md has no 'How to test' heading"
    ]
    assert tt.info_md_problems(INFO_MD) == []


def test_hook_problems_need_no_other_file():
    assert tt.hook_problems(tt.INFO_MD, "nothing") == [
        "docs/info.md has no 'How it works' heading",
        "docs/info.md has no 'How to test' heading",
    ]
    assert tt.hook_problems(tt.INFO_YAML, INFO) == []
    assert tt.hook_problems(tt.INFO_YAML, INFO.replace('"1x1"', '"8x4"')) == []
    assert tt.hook_problems(tt.INFO_YAML, INFO.replace('"1x1"', '"9x9"')) == [
        "Invalid value for 'tiles' in 'project' section: 9x9"
    ]
    (problem,) = tt.hook_problems(tt.INFO_YAML, "project: |\n  x\n")
    assert problem.startswith("Error parsing info.yaml: line 1")


def test_module_ports_ansi_parameters_and_non_ansi():
    assert tt.module_ports(TOP_V, "tt_um_demo") == {
        "ui_in": ("input", 8),
        "uo_out": ("output", 8),
        "uio_in": ("input", 8),
        "uio_out": ("output", 8),
        "uio_oe": ("output", 8),
        "ena": ("input", 1),
        "clk": ("input", 1),
        "rst_n": ("input", 1),
    }
    text = (
        "/* module fake (x); */ module m #(parameter W = 8) (input wire [W-1:0] a, b,\n"
        "  output reg [3:0] c);\nendmodule\n"
        "module n (a, b, c); input [7:0] a; output b, c; wire z; endmodule\n"
        "module p; endmodule\nmodule q (a); endmodule\n"
    )
    assert tt.module_ports(text, "m") == {
        "a": ("input", None),
        "b": ("input", None),
        "c": ("output", 4),
    }
    assert tt.module_ports(text, "n") == {"a": ("input", 8), "b": ("output", 1), "c": ("output", 1)}
    assert tt.module_ports(text, "p") == {}
    assert tt.module_ports(text, "q") == {"a": (None, None)}
    assert tt.module_ports(text, "fake") is None
    assert tt.module_ports("module s (); endmodule", "s") == {}
    assert tt.module_ports("module r (input a", "r") == {"a": ("input", 1)}
    assert tt.find_modules(text) == ("m", "n", "p", "q")


def test_port_problems_follow_check_ports():
    good = tt.module_ports(TOP_V, "tt_um_demo")
    assert tt.port_problems(good, "t", micro=False, analog=False) == []
    bad = {**good, "clk": ("output", 1), "ui_in": ("input", 4), "uio_oe": ("output", None)}
    del bad["ena"]
    bad |= {"extra": ("input", 1), "VPWR": ("input", 1)}
    assert tt.port_problems(bad, "t", micro=False, analog=True) == [
        "incorrect width for port 'ui_in' in module 't': 8 bits required, 4 found",
        "incorrect width for port 'uio_oe' in module 't': 8 bits required, an unknown number "
        "of found",
        "port 'ena' missing from top module ('t')",
        "incorrect direction for port 'clk' in module 't': input required, output found",
        "port 'ua' missing from top module ('t')",
        "module 't' has unsupported extra ports: extra",
    ]
    micro = {name: good[name] for name in ("clk", "rst_n", "ui_in", "uo_out")}
    assert tt.port_problems(micro, "t", micro=True, analog=False) == []


def test_pin_table_agreement():
    pinout = ty.load(INFO)["pinout"]
    assert tt.pin_problems(pinout, PIN_DOC) == []
    assert tt.pin_problems(pinout, None) == [f"{tt.TILE_INTEGRATION} is missing (the Pin table)"]
    no_table = tt.pin_problems(pinout, "# nothing\n")[0]
    assert no_table.endswith("has no Pin table (Pin | Port | Block | Direction | Description)")
    doc = PIN_DOC + (
        "| ui_in[0] | again | BLK-ctrl | in | x |\n| ui_in[9] | z | BLK-ctrl | in | z |\n"
        "| uo_out[1] | spare | BLK-ctrl | in | spare |\n| uio[2] | io | BLK-ctrl | inout | io |\n"
    )
    pinout = {**pinout, "ui[0]": "RX", "uo[2]": "TX"}
    assert tt.pin_problems(pinout, doc) == [
        "Pin table: ui_in[0] has more than one row",
        "Pin table: 'ui_in[9]' is not a Tiny Tapeout pin",
        "Pin table: uo_out[1] must have Direction out, not 'in'",
        "pinout ui[0] 'RX' does not match the Pin table row ui_in[0] (port step: Step input)",
        "Pin table row uo_out[1] (port spare) has a blank pinout entry",
        "pinout uo[2] 'TX' has no Pin table row uo_out[2]",
        "Pin table row uio[2] (port io) has a blank pinout entry",
    ]


@given(st.from_regex(r"[a-z][a-z0-9_]{0,10}", fullmatch=True), st.sampled_from(["", "the "]))
def test_a_pinout_naming_the_port_agrees(port, prefix):
    doc = PIN_DOC.replace("| step |", f"| {port} |")
    pinout = {**ty.load(INFO)["pinout"], "ui[0]": f"{prefix}{port.upper()} input"}
    assert not any("ui[0]" in p for p in tt.pin_problems(pinout, doc))


def test_pinout_words_match_ports_with_underscores():
    doc = PIN_DOC.replace("| step |", "| spi_sclk |")
    pinout = {**ty.load(INFO)["pinout"], "ui[0]": "SPI SCLK"}
    assert not any("ui[0]" in p for p in tt.pin_problems(pinout, doc))


PORTS = [
    {"Block": "BLK-ctrl", "Port": "step", "Direction": "in", "Peer": "external"},
    {"Block": "BLK-ctrl", "Port": "count_bit_0", "Direction": "out", "Peer": "BLK-x.count_in"},
    {"Block": "BLK-io", "Port": "sda", "Direction": "inout", "Peer": "external"},
    {"Block": "BLK-io", "Port": "scl", "Direction": "out", "Peer": " external "},
    {"Block": "BLK-io", "Port": "irq", "Direction": "out", "Peer": "external"},
    {"Block": "BLK-io", "Port": "busy", "Direction": "out", "Peer": "external"},
]
for _port in PORTS:
    _port.setdefault("Description", "Wake pin" if _port["Port"] == "irq" else "—")


def test_pinout_table_takes_the_port_from_the_port_table():
    """Finding P-09: a Port the helper prints must be one tile_valid accepts."""
    pinout = {
        **ty.load(INFO)["pinout"],
        "uio[3]": "SDA (I2C)",
        "uio[4]": "scl",
        "uio[5]": "Wake pin",
        "ui[5]": "BUSY",
    }
    lines = tt.pinout_table(pinout, PORTS).splitlines()
    assert lines[0] == "| Pin | Port | Block | Direction | Description |"
    assert "| ui_in[0] | step | BLK-ctrl | in | STEP |" in lines
    assert "| uo_out[0] | ? | BLK-? | out | count bit 0 |" in lines, "not an external port"
    assert "| uio[3] | sda | BLK-io | inout | SDA (I2C) |" in lines
    assert "| uio[4] | scl | BLK-io | out | scl |" in lines, "a uio pin takes the port's direction"
    assert "| uio[5] | irq | BLK-io | out | Wake pin |" in lines, "matched by the description"
    assert "| ui_in[5] | ? | BLK-? | in | BUSY |" in lines, "an input pin cannot be an out port"
    assert lines[-2:] == [
        "| clk | clk | BLK-? | in | Tile clock (fixed Tiny Tapeout pin: no Port-table row) |",
        "| rst_n | rst_n | BLK-? | in | Reset, active low (fixed Tiny Tapeout pin: no "
        "Port-table row) |",
    ]


def test_pinout_table_falls_back_to_a_port_named_after_the_pin_bus():
    """A Port table may give the tile's pins as buses named `ui_in`, `uo_out` and `uio`."""
    buses = [
        {"Block": "BLK-hostif", "Port": "ui_in", "Direction": "in", "Peer": "external"},
        {"Block": "BLK-hostif", "Port": "uo_out", "Direction": "in", "Peer": "external"},
        {"Block": "BLK-hostif", "Port": "uio", "Direction": "inout", "Peer": "external"},
        {"Block": "BLK-hostif", "Port": "ready", "Direction": "out", "Peer": "external"},
    ]
    pinout = {"ui[3]": "Host byte in, bit 3", "uo[1]": "Byte out, bit 1", "uio[2]": "READY"}
    lines = tt.pinout_table(pinout, buses).splitlines()
    assert "| ui_in[3] | ui_in | BLK-hostif | in | Host byte in, bit 3 |" in lines
    assert "| uo_out[1] | ? | BLK-? | out | Byte out, bit 1 |" in lines, "uo_out is not an out port"
    assert "| uio[2] | ready | BLK-hostif | out | READY |" in lines, "the meaning comes first"
    assert "| uio[2] | uio | BLK-hostif | inout | STATUS |" in tt.pinout_table(
        {"uio[2]": "STATUS"}, buses
    )
    reset = {"Block": "BLK-hostif", "Port": "rst_n", "Direction": "in", "Peer": "external"}
    lines = tt.pinout_table({"uio[7]": "test_mode: the rst_n pin resets"}, [reset, *buses])
    assert "| uio[7] | uio | BLK-hostif | inout | test_mode: the rst_n pin resets |" in lines, (
        "a fixed pin's port is not the port of another pin"
    )
    assert lines.splitlines()[-1].startswith("| rst_n | rst_n | BLK-hostif | in | Reset")
    assert lines.splitlines()[-2].startswith("| clk | clk | BLK-? | in | Tile clock")


def test_pinout_table_without_a_port_table_leaves_the_placeholder_the_validator_flags():
    table = tt.pinout_table({**ty.load(INFO)["pinout"], "uio[3]": "SDA (I2C)"})
    assert "| ui_in[0] | ? | BLK-? | in | STEP |" in table
    assert "| uio[3] | ? | BLK-? | inout | SDA (I2C) |" in table
    assert "| uio[4] | ? | BLK-? | inout | ... |" in tt.pinout_table({"uio[4]": "..."})
    issues = validators.errors(validators.validate_document(tt.TILE_INTEGRATION, table))
    assert {issue.rule for issue in issues} == {"placeholder", "bad-id"}
    rows = tt.pinout_rows({**ty.load(INFO)["pinout"], "uio[3]": "SDA (I2C)"}, ())
    assert [row[0] for row in rows if row[1] == tt.NO_PORT] == ["ui_in[0]", "uo_out[0]", "uio[3]"]
    assert tt.NO_PORT not in [row[1] for row in tt.pinout_rows({"ui[0]": "STEP"}, PORTS)]


def test_tt_check_source_and_top_module_problems(tmp_path):
    root = tile(tmp_path, info=INFO.replace('- "project.v"', '- "project.v"\n    - "gone.v"'))
    assert "Source file src/gone.v is missing" in tt.run_ttcheck(root, "sky130").results["errors"]
    write(root, "pilot/tt/src/twin.v", TOP_V)
    two = INFO.replace('- "project.v"', '- "project.v"\n    - "twin.v"')
    write(root, tt.INFO_YAML, two)
    errors = tt.run_ttcheck(root, "sky130").results["errors"]
    assert any("found in multiple source files" in e for e in errors)
    write(root, tt.INFO_YAML, INFO.replace("tt_um_demo", "tt_um_other"))
    errors = tt.run_ttcheck(root, "sky130").results["errors"]
    assert "Couldn't find verilog module 'tt_um_other' in any of the project's source files" in (
        errors
    )
    write(root, "pilot/tt/src/project.v", TOP_V.replace("input  wire       ena,\n", ""))
    write(root, tt.INFO_YAML, INFO)
    errors = tt.run_ttcheck(root, "sky130").results["errors"]
    assert "port 'ena' missing from top module ('tt_um_demo')" in errors


def test_tt_check_missing_or_broken_files_and_unknown_pdk(tmp_path):
    root = tmp_path / "empty"
    root.mkdir()
    outcome = tt.run_ttcheck(root, "tsmc16")
    assert outcome.results["errors"][:3] == [
        "PDK 'tsmc16' has no Tiny Tapeout shuttle (sky130A, ihp-sg13g2, ihp-sg13cmos5l, gf180mcuD)",
        "Missing info.yaml file",
        "Missing docs/info.md file",
    ]
    assert outcome.results["pdk"] == "tsmc16" and outcome.results["tiles"] is None
    assert outcome.inputs == ()
    broken = tile(tmp_path / "broken", info="project: &a 1\n")
    errors = tt.run_ttcheck(broken, "sky130").results["errors"]
    assert errors[0].startswith("Error parsing info.yaml")


def test_top_name():
    assert tt.top_name("acme_npu") == "tt_um_acme_npu"
    assert tt.top_name("tt_um_acme") == "tt_um_acme"
    with pytest.raises(tt.TileError, match="invalid name"):
        tt.top_name("Acme-NPU")
    with pytest.raises(tt.TileError, match="reserved"):
        tt.top_name("tt_um_microtile_group_1")


def test_init_copies_the_template_never_overwrites_and_adds_the_target(tmp_path):
    root = tmp_path / "chip"
    write(root, "pilot/tt/docs/info.md", "# mine\n")
    result = tt.init_tile(root, PLUGIN_ROOT, "gf180", "acme_npu")
    assert result.top == "tt_um_acme_npu" and result.pdk == "gf180mcuD"
    assert result.skipped == ("pilot/tt/docs/info.md",)
    assert "pilot/tt/NOTICE" in result.written and "pilot/tt/.gitignore" in result.written
    assert "pilot/tt/.github/workflows/gds.yaml" in result.written
    assert result.config == "added" and result.written[-1] == "eda/config.toml"
    assert (root / "pilot/tt/docs/info.md").read_text() == "# mine\n"
    info = ty.load((root / tt.INFO_YAML).read_text())
    assert info["project"]["top_module"] == "tt_um_acme_npu"
    assert info["project"]["source_files"] == ["tt_um_acme_npu.v"]
    assert not (root / "pilot/tt/src/project.v").exists()
    assert "module tt_um_acme_npu (" in (root / "pilot/tt/src/tt_um_acme_npu.v").read_text()
    assert "tt_um_acme_npu user_project" in (root / "pilot/tt/test/tb.v").read_text()
    makefile = (root / "pilot/tt/test/Makefile").read_text()
    assert "PROJECT_SOURCES = tt_um_acme_npu.v" in makefile and "project.v" not in makefile
    assert "pilot/tt/src/tt_um_acme_npu.v" in result.written
    target = ec.read_config(root).targets[0]
    assert target == tt.pilot_target("tt_um_acme_npu", "gf180mcuD")
    again = tt.init_tile(root, PLUGIN_ROOT, "gf180", "acme_npu")
    assert again.written == () and again.config == "kept"


def test_init_appends_to_an_existing_config_and_rejects_bad_input(tmp_path):
    root = tmp_path / "chip"
    write(root, "eda/config.toml", CONFIG.replace('"pilot"', '"production"'))
    result = tt.init_tile(root, PLUGIN_ROOT, "sky130", "demo")
    assert result.config == "added"
    names = [t.name for t in ec.read_config(root).targets]
    assert names == ["production", "pilot"]
    with pytest.raises(tt.TileError, match="unknown PDK 'tsmc16'"):
        tt.init_tile(root, PLUGIN_ROOT, "tsmc16", "demo")
    with pytest.raises(tt.TileError, match="template is missing"):
        tt.init_tile(root, tmp_path / "noplugin", "sky130", "demo")
    write(root, "eda/config.toml", "broken =")
    with pytest.raises(ec.ConfigError):
        tt.init_tile(root, PLUGIN_ROOT, "sky130", "demo")


@pytest.mark.parametrize("pdk", ["sky130", "ihp", "ihp-sg13cmos5l", "gf180"])
def test_workflows_run_the_template_steps_on_the_copied_tile(pdk):
    texts = tt.workflow_texts(PLUGIN_ROOT, pdk)
    spec = tt.PDKS[tt.normalise_pdk(pdk)]
    template = PLUGIN_ROOT / tt.TEMPLATES / spec.family / ".github" / "workflows"
    test, gds = (yaml.safe_load(texts[path]) for path in tt.WORKFLOWS)
    assert test["name"] == "tt-test" and gds["name"] == "tt-gds"
    assert test[True]["push"]["paths"] == ["pilot/tt/**", ".github/workflows/tt-test.yaml"]
    steps = test["jobs"]["test"]["steps"]
    assert steps[1]["name"] == "Copy the tile to the workspace root"
    assert "cp -R pilot/tt/info.yaml" in steps[1]["run"]
    assert steps[0]["uses"] in (template / "test.yaml").read_text()
    assert test["jobs"]["test"]["runs-on"] == spec.runner
    build = gds["jobs"]["gds"]["steps"][2]
    assert build["uses"] == f"TinyTapeout/tt-gds-action@{spec.tag}"
    assert build["with"] == {"pdk": spec.name}
    assert f"tt-gds-action@{spec.tag}" in (template / "gds.yaml").read_text()
    assert gds["jobs"]["precheck"]["needs"] == "gds"
    assert gds["jobs"]["gl_test"]["steps"][-1]["uses"].endswith(f"gl_test@{spec.tag}")


def test_workflows_need_a_template_with_the_expected_steps(tmp_path):
    plugin = tmp_path / "plugin"
    folder = plugin / tt.TEMPLATES / "sky130"
    write(folder, "info.yaml", "x: 1\n")
    write(folder, ".github/workflows/test.yaml", "steps: []\n")
    with pytest.raises(tt.TileError, match="do not use actions/checkout"):
        tt.workflow_texts(plugin, "sky130")


def test_unreadable_files_count_as_missing(tmp_path):
    root = tile(tmp_path)
    (root / tt.INFO_MD).write_bytes(b"\xff\xfe")
    assert "Missing docs/info.md file" in tt.run_ttcheck(root, "sky130").results["errors"]
