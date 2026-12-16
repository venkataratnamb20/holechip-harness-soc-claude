"""Unit and property tests for skills/register-map/scripts/regmap.py.

They pin the Register-table parser, the field parser, every rule of
phase2-contract §4.2 (alignment, overlaps, width, access, reset fits the
width, field ranges and overlaps, unique names), the SystemRDL renderer and
the CLI (exit codes, ``--check``, ``--json``, ``--out``).
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "register-map" / "scripts" / "regmap.py"

HEADER = "| Block | Register | Offset | Width | Access | Reset | Fields | Description |"
DELIM = "| --- | --- | --- | --- | --- | --- | --- | --- |"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_regmap", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


rm = _load()


def doc(*rows: str, header: str = HEADER) -> str:
    """Build a Markdown document holding one Register table."""
    return "\n".join(["# Register map", "", header, DELIM, *rows, ""])


GOOD = doc(
    "| BLK-ctrl | CTRL | 0x00 | 32 | RW | 0x0 | START[0]; MODE[2:1] | Control |",
    "| BLK-ctrl | STATUS | 0x04 | 32 | RO | 0x1 [A1] | IDLE[0]; BUSY[1] | Status |",
    "| BLK-ctrl | IRQ | 0x08 | 32 | RW1C | 0 | DONE[0] | Interrupts |",
    "| BLK-mac-array | MAC_CFG | 0x0 | 16 | RW | 0x00FF | ROWS[7:0]; COLS[15:8] | Array |",
    '| BLK-mac-array | PERF | 0x4 | 32 | RC | 0 | — | Cycle "counter" |',
)


def rules(report) -> list[str]:
    """Sorted error rule IDs of a report."""
    return sorted(f.rule for f in report.findings if f.severity == "error")


# ------------------------------------------------------------------ parsing


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("| a | b |", ("a", "b")),
        ("a | b", ("a", "b")),
        ("| a \\| b | c |", ("a | b", "c")),
        ("| a | |", ("a", "")),
    ],
)
def test_split_row(line, expected):
    assert rm.split_row(line) == expected


def test_find_rows_reads_tables_and_skips_code_comments_and_other_tables():
    text = "\n".join(
        [
            "```",
            HEADER,
            DELIM,
            "| BLK-x | HIDDEN | 0x0 | 32 | RW | 0 | — | in code |",
            "```",
            "<!--",
            HEADER,
            DELIM,
            "| BLK-x | ALSO_HIDDEN | 0x0 | 32 | RW | 0 | — | in a comment |",
            "-->",
            "| A | B |",
            "| --- | --- |",
            "| 1 | 2 |",
            "",
            HEADER,
            DELIM,
            "| BLK-x | SHOWN | 0x0 | 32 | RW | 0 | — | visible |",
            "| BLK-x | SHORT | 0x4 |",
            "not a row",
            HEADER,
            "| -- | not | an | alignment | row | at | all | here |",
        ]
    )
    found = rm.find_rows(text)
    assert [r.cells[1] for r in found] == ["SHOWN", "SHORT"]
    assert found[0].line == 17
    assert found[1].cells[3:] == ("", "", "", "", "")


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("0x1F", 31),
        ("0X10", 16),
        ("12", 12),
        ("0x10 [A2]", 16),
        ("1_000", None),
        ("-1", None),
        ("", None),
        ("0xZZ", None),
    ],
)
def test_parse_int(cell, expected):
    assert rm.parse_int(cell) == expected


@pytest.mark.parametrize(
    ("cell", "names", "problem"),
    [
        ("START[0]; MODE[2:1]", [("START", 0, 0), ("MODE", 2, 1)], None),
        ("A[7:0];B[15:8];", [("A", 7, 0), ("B", 15, 8)], None),
        ("—", [], None),
        ("", [], None),
        ("bad", [], "field 'bad' must look like NAME[msb:lsb] or NAME[bit]"),
        ("X[1:3]", [], "field 'X[1:3]' has msb below lsb"),
        ("9X[0]", [], "field '9X[0]' must look like NAME[msb:lsb] or NAME[bit]"),
    ],
)
def test_parse_fields(cell, names, problem):
    fields, found = rm.parse_fields(cell)
    assert [(f.name, f.msb, f.lsb) for f in fields] == names
    assert found == problem


# ------------------------------------------------------------------ rules


def test_good_table_has_no_findings():
    report = rm.analyse(GOOD)
    assert report.findings == ()
    assert [r.name for r in report.registers] == ["CTRL", "STATUS", "IRQ", "MAC_CFG", "PERF"]
    assert report.registers[1].reset == 1
    assert not report.errors


def test_missing_and_empty_tables():
    assert rules(rm.analyse("# nothing here\n")) == ["missing-table"]
    assert rules(rm.analyse(doc())) == ["empty-table"]


@pytest.mark.parametrize(
    ("row", "rule"),
    [
        ("| ctrl | CTRL | 0x0 | 32 | RW | 0 | — | d |", "block"),
        ("| BLK-ctrl | 1CTRL | 0x0 | 32 | RW | 0 | — | d |", "register-name"),
        ("| BLK-ctrl | CTRL | 16 | 32 | RW | 0 | — | d |", "offset"),
        ("| BLK-ctrl | CTRL | 0x0 | 24 | RW | 0 | — | d |", "width"),
        ("| BLK-ctrl | CTRL | 0x0 | 32 | RWX | 0 | — | d |", "access"),
        ("| BLK-ctrl | CTRL | 0x0 | 32 | RW | zero | — | d |", "reset"),
        ("| BLK-ctrl | CTRL | 0x0 | 32 | RW | 0 | A[x] | d |", "fields"),
        ("| BLK-ctrl | CTRL | 0x0 | 32 | RW | TBD | — | d |", "placeholder"),
        ("| BLK-ctrl | CTRL | 0x0 | 32 | RW | 0 | — |  |", "required"),
        ("| BLK-ctrl | CTRL | 0x0 | 32 | RW | 0 | — |", "row-width"),
    ],
)
def test_cell_rules(row, rule):
    assert rule in rules(rm.analyse(doc(row)))


def test_alignment_overlap_and_duplicate_names():
    report = rm.analyse(
        doc(
            "| BLK-a | R1 | 0x2 | 32 | RW | 0 | — | misaligned |",
            "| BLK-a | R2 | 0x10 | 64 | RW | 0 | — | eight bytes |",
            "| BLK-a | R3 | 0x14 | 32 | RW | 0 | — | inside R2 |",
            "| BLK-a | R2 | 0x20 | 8 | RW | 0 | — | duplicate name |",
            "| BLK-b | R1 | 0x2 | 16 | RW | 0 | — | other block, aligned |",
        )
    )
    assert rules(report) == ["alignment", "duplicate-register", "overlap"]
    overlap = next(f for f in report.findings if f.rule == "overlap")
    assert "R3" in overlap.message and "R2" in overlap.message


def test_reset_must_fit_the_width():
    report = rm.analyse(doc("| BLK-a | R | 0x0 | 8 | RW | 0x100 | — | too big |"))
    assert rules(report) == ["reset-width"]


@pytest.mark.parametrize(
    ("fields", "rule"),
    [
        ("A[8]", "field-range"),
        ("A[3:0]; B[2]", "field-overlap"),
        ("A[0]; A[1]", "field-name"),
    ],
)
def test_field_rules(fields, rule):
    report = rm.analyse(doc(f"| BLK-a | R | 0x0 | 8 | RW | 0 | {fields} | d |"))
    assert rules(report) == [rule]


def test_findings_render_with_line_numbers():
    report = rm.analyse(doc("| BLK-a | R | 0x1 | 32 | RW | 0 | — | d |"))
    text = rm.render_text(report, "register-map.md")
    assert "register-map.md:5: error: [alignment]" in text
    assert text.endswith("1 register, 1 error, 0 warnings.")


# ------------------------------------------------------------------ SystemRDL


def test_identifier_and_slug():
    assert rm.block_slug("BLK-mac-array") == "mac-array"
    assert rm.rdl_name("mac-array") == "mac_array"
    assert rm.rdl_name("2d-dma") == "blk_2d_dma"


@pytest.mark.parametrize(
    ("access", "expected"),
    [
        ("RO", ("sw = r;", "hw = w;")),
        ("RW", ("sw = rw;", "hw = r;")),
        ("WO", ("sw = w;", "hw = r;")),
        ("RW1C", ("sw = rw;", "onwrite = woclr;", "hw = w;")),
        ("RW1S", ("sw = rw;", "onwrite = woset;", "hw = r;")),
        ("RC", ("sw = r;", "onread = rclr;", "hw = w;")),
    ],
)
def test_access_properties(access, expected):
    assert rm.access_properties(access) == expected


def test_render_rdl_writes_one_addrmap_per_block():
    report = rm.analyse(GOOD)
    files = rm.render_all(report, "docs/x/register-map.md")
    assert sorted(files) == ["ctrl.rdl", "mac-array.rdl"]
    text = files["mac-array.rdl"]
    assert text.startswith("// Generated by skills/register-map/scripts/regmap.py from docs/x/")
    assert "addrmap mac_array {" in text
    assert 'name = "BLK-mac-array";' in text
    assert "regwidth = 16;" in text
    assert "} ROWS[7:0] = 0xff;" in text and "} COLS[15:8] = 0x0;" in text
    assert "} MAC_CFG @ 0x0;" in text and "} PERF @ 0x4;" in text
    # A register without fields gets one DATA field over the whole width.
    assert "} DATA[31:0] = 0x0;" in text
    assert 'desc = "Cycle \\"counter\\"";' in text
    assert text.count("{") == text.count("}")
    ctrl = files["ctrl.rdl"]
    assert "} BUSY[1:1] = 0x0;" in ctrl and "} IDLE[0:0] = 0x1;" in ctrl


def test_render_rdl_leaves_evidence_tags_in_the_document():
    """Tags belong to the register map; the generated SystemRDL description has none."""
    report = rm.analyse(
        "| Block | Register | Offset | Width | Access | Reset | Fields | Description |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| BLK-ctrl | VERSION | 0x00 | 32 | RO | 0x10 | — | Register-map version 1.0 [A1] |\n"
        "| BLK-ctrl | ID | 0x04 | 32 | RO | 0x1 | — | Part [S2] ID [A3], fixed |\n"
    )
    assert report.findings == ()
    text = rm.render_all(report, "r.md")["ctrl.rdl"]
    assert 'desc = "Register-map version 1.0";' in text
    assert 'desc = "Part ID, fixed";' in text
    assert "[A1]" not in text and "[S2]" not in text


# ------------------------------------------------------------------ properties

_PLACEHOLDER_WORDS = {"TBD", "TBC", "TODO", "XXX"}
_names = st.lists(
    st.from_regex(r"[A-Z][A-Z0-9_]{0,6}", fullmatch=True).filter(
        lambda name: name not in _PLACEHOLDER_WORDS
    ),
    min_size=1,
    max_size=6,
    unique=True,
)


def test_a_placeholder_register_name_is_flagged():
    report = rm.analyse(doc("| BLK-gen | TBC | 0x0 | 32 | RW | 0 | — | r |"))
    assert rules(report) == ["placeholder"]


@given(names=_names, width=st.sampled_from([8, 16, 32, 64]), gap=st.integers(0, 3))
def test_generated_non_overlapping_maps_pass_and_render(names, width, gap):
    stride = width // 8 * (gap + 1)
    lines = [
        f"| BLK-gen | {name} | {hex(index * stride)} | {width} | RW | 0 | — | r{index} |"
        for index, name in enumerate(names)
    ]
    report = rm.analyse(doc(*lines))
    assert report.findings == ()
    text = rm.render_all(report, "map.md")["gen.rdl"]
    assert text.count("\n    reg {") == len(names)
    assert text.count("{") == text.count("}")


@given(names=_names, width=st.sampled_from([16, 32, 64]))
def test_any_overlap_is_reported(names, width):
    lines = [
        f"| BLK-gen | {name} | {hex(index * width // 8)} | {width} | RW | 0 | — | r |"
        for index, name in enumerate(names)
    ]
    clash = f"| BLK-gen | CLASH | {hex((len(names) - 1) * width // 8)} | 8 | RW | 0 | — | r |"
    report = rm.analyse(doc(*lines, clash))
    assert "overlap" in rules(report)


@given(
    widths=st.lists(st.integers(1, 4), min_size=1, max_size=6),
)
def test_disjoint_fields_round_trip(widths):
    fields, start = [], 0
    for index, size in enumerate(widths):
        fields.append((f"F{index}", start + size - 1, start))
        start += size
    cell = "; ".join(f"{n}[{m}:{lsb}]" for n, m, lsb in fields)
    parsed, problem = rm.parse_fields(cell)
    assert problem is None
    assert [(f.name, f.msb, f.lsb) for f in parsed] == fields
    report = rm.analyse(doc(f"| BLK-f | R | 0x0 | 32 | RW | 0 | {cell} | d |"))
    assert report.findings == ()


# ------------------------------------------------------------------ CLI


def _project(tmp_path: Path, text: str) -> Path:
    path = tmp_path / rm.DEFAULT_PATH
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_cli_writes_rdl_files(tmp_path, capsys):
    _project(tmp_path, GOOD)
    assert rm.main(["--project-dir", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Wrote rtl/regs/ctrl.rdl" in out and "Wrote rtl/regs/mac-array.rdl" in out
    assert (tmp_path / "rtl" / "regs" / "ctrl.rdl").read_text(encoding="utf-8").count("reg {") == 3


def test_cli_check_only_writes_nothing(tmp_path, capsys):
    _project(tmp_path, GOOD)
    assert rm.main(["--project-dir", str(tmp_path), "--check"]) == 0
    assert not (tmp_path / "rtl").exists()
    assert "5 registers, 0 errors, 0 warnings." in capsys.readouterr().out


def test_cli_json_and_custom_out(tmp_path, capsys):
    _project(tmp_path, GOOD)
    code = rm.main(["--project-dir", str(tmp_path), "--out", "gen", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True and data["registers"] == 5
    assert data["written"] == ["gen/ctrl.rdl", "gen/mac-array.rdl"]
    assert data["findings"] == []


def test_cli_errors_exit_1_and_write_nothing(tmp_path, capsys):
    _project(tmp_path, doc("| BLK-a | R | 0x1 | 32 | RW | 0 | — | d |"))
    assert rm.main(["--project-dir", str(tmp_path)]) == 1
    assert not (tmp_path / "rtl").exists()
    assert "[alignment]" in capsys.readouterr().out


def test_cli_explicit_path_and_missing_file(tmp_path, capsys):
    other = tmp_path / "map.md"
    other.write_text(GOOD, encoding="utf-8")
    assert rm.main([str(other), "--check", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["written"] == []
    assert rm.main(["--project-dir", str(tmp_path)]) == 2
    assert re.search(r"cannot read .*register-map\.md", capsys.readouterr().err)


def test_cli_runs_as_a_script(tmp_path):
    import subprocess

    _project(tmp_path, GOOD)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--project-dir", str(tmp_path), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


# ------------------------------------------------------------------ RDL drift


def _rendered() -> dict[str, str]:
    return rm.render_all(rm.analyse(GOOD), rm.DEFAULT_PATH)


def test_drift_needs_existing_files():
    assert rm.drift_findings(_rendered(), {}, "rtl/regs") == ()


def test_drift_ignores_the_header_line_endings_and_trailing_space():
    expected = _rendered()
    existing = {
        name: text.replace(rm.DEFAULT_PATH, "/abs/map.md").replace("\n", "  \r\n") + "\n"
        for name, text in expected.items()
    }
    assert rm.drift_findings(expected, existing, "rtl/regs") == ()


def test_drift_reports_missing_changed_and_stale_files():
    expected = _rendered()
    changed = expected["ctrl.rdl"].replace("regwidth = 32;", "regwidth = 16;", 1)
    existing = {
        "ctrl.rdl": changed,
        "old.rdl": "// Generated by skills/register-map/scripts/regmap.py from x; edit x.\n",
        "hand.rdl": "addrmap hand {};\n",
    }
    found = rm.drift_findings(expected, existing, "rtl/regs")
    assert [f.rule for f in found] == ["rdl-drift"] * 3
    assert all(f.severity == "error" and f.line == 0 for f in found)
    line = changed.splitlines().index(next(x for x in changed.splitlines() if "= 16;" in x)) + 1
    assert f"rtl/regs/ctrl.rdl differs from the register map (first at line {line})" in (
        found[0].message
    )
    assert "rtl/regs/mac-array.rdl is missing" in found[1].message
    assert "rtl/regs/old.rdl is generated but no block" in found[2].message


def test_drift_reports_a_shorter_file():
    expected = _rendered()
    cut = "\n".join(expected["ctrl.rdl"].splitlines()[:6]) + "\n"
    (found,) = rm.drift_findings({"ctrl.rdl": expected["ctrl.rdl"]}, {"ctrl.rdl": cut}, "rtl/regs")
    assert "(first at line 7)" in found.message
    headless = "\n".join(expected["ctrl.rdl"].splitlines()[1:]) + "\nextra\n"
    (found,) = rm.drift_findings(
        {"ctrl.rdl": expected["ctrl.rdl"]}, {"ctrl.rdl": headless}, "rtl/regs"
    )
    assert f"(first at line {len(expected['ctrl.rdl'].splitlines())})" in found.message


def test_cli_check_compares_the_committed_rdl(tmp_path, capsys):
    _project(tmp_path, GOOD)
    assert rm.main(["--project-dir", str(tmp_path)]) == 0
    capsys.readouterr()
    assert rm.main(["--project-dir", str(tmp_path), "--check"]) == 0
    out = capsys.readouterr().out
    assert "Compared 2 files in rtl/regs with the register map." in out
    rdl = tmp_path / "rtl" / "regs" / "ctrl.rdl"
    rdl.write_text(rdl.read_text(encoding="utf-8").replace("0x8", "0xc"), encoding="utf-8")
    assert rm.main(["--project-dir", str(tmp_path), "--check", "--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is False and data["compared"] == [
        "rtl/regs/ctrl.rdl",
        "rtl/regs/mac-array.rdl",
    ]
    assert [f["rule"] for f in data["findings"]] == ["rdl-drift"]
    assert "ctrl.rdl differs" in data["findings"][0]["message"]
    rdl.write_bytes(b"\xff\xfe")
    assert rm.main(["--project-dir", str(tmp_path), "--check"]) == 1
    assert "[rdl-drift]" in capsys.readouterr().out


def test_cli_check_skips_drift_when_the_table_has_errors(tmp_path, capsys):
    _project(tmp_path, doc("| BLK-a | R | 0x1 | 32 | RW | 0 | — | d |"))
    (tmp_path / "rtl" / "regs").mkdir(parents=True)
    (tmp_path / "rtl" / "regs" / "a.rdl").write_text("addrmap a {};\n", encoding="utf-8")
    assert rm.main(["--project-dir", str(tmp_path), "--check", "--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert [f["rule"] for f in data["findings"]] == ["alignment"] and data["compared"] == []
