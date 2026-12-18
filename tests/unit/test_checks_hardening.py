"""Unit tests for the 0.7.0 hardening of the G3 and G4 checks (Phase 2 contract §4, §6).

Five independent reviews failed G3 and G4 on gaps the automated checks could
not see. Each rule added for them has a passing case on the project built by
:mod:`tests.phase2kit` and one failing case per rule, as one edit of that
project's snapshot.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import MappingProxyType

import pytest

from npu_harness import checks, runs
from tests import phase2kit
from tests.conftest import PLUGIN_ROOT

PARAMS = {"kpi_margin_pct": 10.0, "min_references": 6, "min_candidates": 3}
STATE = ".npu/state.json"


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    return phase2kit.build(tmp_path_factory.mktemp("hardening") / "project")


@pytest.fixture(scope="module")
def snap(kit):
    base = checks.read_snapshot(kit, PLUGIN_ROOT)
    return replace(base, params=MappingProxyType(PARAMS))


# ---------------------------------------------------------------- helpers


def path(snap, key):
    return snap.layout.path(key)


def edit(snap, key, old, new, count=1):
    """Replace text in one artifact (the text must be there)."""
    rel = path(snap, key)
    text = snap.files[rel]
    assert old in text, (key, old)
    return checks.with_files(snap, {rel: text.replace(old, new, count)})


def append(snap, key, text):
    """Add text at the end of one artifact."""
    rel = path(snap, key)
    return checks.with_files(snap, {rel: snap.files[rel] + text})


def drop_lines(snap, key, *starts):
    """Remove the lines of an artifact that start with any of ``starts``."""
    rel = path(snap, key)
    lines = snap.files[rel].splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith(starts)]
    assert len(kept) < len(lines), (key, starts)
    return checks.with_files(snap, {rel: "".join(kept)})


def state(snap, **changes):
    """Change fields of the project state."""
    data = json.loads(snap.files[STATE])
    data.update(changes)
    return checks.with_files(snap, {STATE: json.dumps(data)})


def run_id(snap, kind):
    """Return the ID of the kit's run of a kind."""
    records = runs.parse_records(snap.files)[0]
    return next(rid for rid, record in records.items() if record.kind == kind)


def check(cid, snap, artifacts=()):
    return checks.REGISTRY[cid].func(snap, artifacts)


def passing(cid, snap, *parts):
    """Assert a check passes and its detail holds every part."""
    ok, detail = check(cid, snap)
    assert ok, detail
    for part in parts:
        assert part in detail, (part, detail)
    return detail


def failing(cid, snap, *parts):
    """Assert a check fails and its detail holds every part."""
    ok, detail = check(cid, snap)
    assert not ok, detail
    for part in parts:
        assert part in detail, (part, detail)
    return detail


# ---------------------------------------------------------------- accuracy_evidenced (G3)

ACCURACY_ROW = phase2kit.ACCURACY[0]


def accuracy_row(snap, **cells):
    """Replace cells of the kit's one Accuracy row (by header)."""
    header = checks.HEADERS["accuracy"]
    new = tuple(cells.get(column, old) for column, old in zip(header, ACCURACY_ROW, strict=True))
    assert set(cells) <= set(header), cells
    return edit(snap, "numerics", " | ".join(ACCURACY_ROW), " | ".join(new))


def test_accuracy_evidenced_passes_on_the_built_project(snap):
    passing("accuracy_evidenced", snap, "1 of 3 workloads", "2 with a stated reason")


def test_accuracy_needs_the_numerics_document_and_the_catalogue(snap):
    for key in ("numerics", "workloads"):
        gone = checks.with_files(snap, {path(snap, key): None})
        failing("accuracy_evidenced", gone, "is missing")


def test_accuracy_reports_table_errors(snap):
    failing("accuracy_evidenced", accuracy_row(snap, Kind="assumed"), "[enum]")


def test_a_workload_without_a_row_or_a_reason_fails(snap):
    silent = drop_lines(snap, "numerics", "- WL-03")
    failing("accuracy_evidenced", silent, "WL-03", "No accuracy target")
    untabled = drop_lines(snap, "numerics", "| WL-01 | Perplexity")
    failing("accuracy_evidenced", untabled, "WL-01")


def test_a_reason_needs_words(snap):
    bare = edit(snap, "numerics", phase2kit.NO_ACCURACY[1], "- WL-03: n/a.")
    failing("accuracy_evidenced", bare, "WL-03", "without a reason")


def test_a_reason_names_its_workload_first(snap):
    """A workload named later in another workload's reason is not exempted by it."""
    merged = drop_lines(snap, "numerics", "- WL-03")
    merged = edit(merged, "numerics", "- WL-02:", "- WL-02 (as WL-03):")
    failing("accuracy_evidenced", merged, "WL-03")


def test_a_proxy_result_is_not_evidence(snap):
    failing(
        "accuracy_evidenced",
        accuracy_row(snap, Kind="proxy"),
        "WL-01",
        "no measured or cited result",
    )


def test_a_result_that_misses_its_target_fails(snap):
    failing(
        "accuracy_evidenced", accuracy_row(snap, Result="11.2"), "WL-01", "11.2", "misses <= 10.8"
    )


def test_one_passing_row_per_workload_is_enough(snap):
    """A proxy row beside the cited one adds context, never a failure."""
    extra = list(ACCURACY_ROW)
    extra[6], extra[4] = "proxy", "12.5"
    both = edit(
        snap, "numerics", " | ".join(ACCURACY_ROW), " | ".join(ACCURACY_ROW) + " |\n| " + " | ".join(extra)
    )
    passing("accuracy_evidenced", both)


def test_a_measured_result_cites_a_fresh_evaluation_run(snap):
    golden = run_id(snap, "golden")
    measured = accuracy_row(snap, Kind="measured", Evidence=golden)
    passing("accuracy_evidenced", measured)
    workload = accuracy_row(snap, Kind="measured", Evidence=run_id(snap, "workload"))
    failing("accuracy_evidenced", workload, "is a workload run", "import or golden")
    absent = accuracy_row(snap, Kind="measured", Evidence="RUN-0123456789")
    failing("accuracy_evidenced", absent, "RUN-0123456789", "is missing")
    stale = replace(
        measured, inputs=MappingProxyType({**snap.inputs, "model/npu_golden/__init__.py": "0" * 64})
    )
    failing("accuracy_evidenced", stale, golden, "stale")


def test_a_cited_result_lists_its_source(snap):
    failing(
        "accuracy_evidenced", accuracy_row(snap, Evidence="[S9]"), "[S9]", "not listed under"
    )


def test_an_unpinned_cited_source_is_a_warning(snap):
    unpinned = edit(snap, "numerics", "https://example.org/1", "https://example.net/paper")
    passing("accuracy_evidenced", unpinned, "warning", "WL-01", "unpinned")


def test_a_fallback_names_a_real_path(snap):
    for name in ("softmax", "GEMM", "DMA"):
        passing("accuracy_evidenced", accuracy_row(snap, Fallback=name))
    failing(
        "accuracy_evidenced",
        accuracy_row(snap, Fallback="INT16 mode"),
        "INT16 mode",
        "neither a Numerics Op nor an ISA Mnemonic",
    )


def test_accuracy_rows_name_catalogue_workloads_and_srs_requirements(snap):
    failing(
        "accuracy_evidenced",
        accuracy_row(snap, Workload="WL-09"),
        "WL-09",
        "not in the workload catalogue",
    )
    failing("accuracy_evidenced", accuracy_row(snap, Req="REQ-NUM-099"), "REQ-NUM-099")


def test_accuracy_is_a_g3_check():
    gate = next(g for g in checks_gates() if g.id == "G3")
    assert "accuracy_evidenced" in gate.checks


def checks_gates():
    """Return the plugin's gate definitions."""
    from npu_harness import gates

    return gates.read_gates(PLUGIN_ROOT / "nowhere", PLUGIN_ROOT)


# ---------------------------------------------------------------- isa_operands_complete (G3)

GEMM_SOURCE = "model/npu_golden/gemm.py"


def test_isa_operands_complete_passes_on_the_built_project(snap):
    passing("isa_operands_complete", snap, "2 data-transforming instructions", "1 parameter")


def test_the_snapshot_reads_the_golden_sources_the_numerics_table_names(snap):
    assert "def gemm_w4a8(" in snap.files[GEMM_SOURCE]
    assert "model/npu_golden/softmax.py" in snap.files


def test_an_operand_the_golden_function_reads_must_be_carried(snap):
    short = edit(snap, "isa", "a (src), packed_b (weights), dst, n", "a (src), dst, n")
    failing(
        "isa_operands_complete",
        short,
        "GEMM",
        "packed_b",
        "npu_golden.gemm.gemm_w4a8",
        "Operands not carried",
    )


def test_a_parameter_matches_as_whole_words(snap):
    """``frac_bits`` is carried by ``frac bits`` or ``FRAC_BITS``, not by ``fractional``."""
    for spelling in ("frac bits", "FRAC_BITS", "`frac_bits`[3:0]"):
        passing("isa_operands_complete", edit(snap, "isa", "frac_bits", spelling))
    failing("isa_operands_complete", edit(snap, "isa", "frac_bits", "fractional"), "frac_bits")


def test_a_parameter_not_carried_needs_a_reason(snap):
    for listing in ("- GEMM: acc_bits.", "- GEMM: acc_bits, frac_bits, packed_b."):
        bare = edit(snap, "isa", phase2kit.NOT_CARRIED[0], listing)
        failing("isa_operands_complete", bare, "GEMM", "acc_bits")
    silent = drop_lines(snap, "isa", "- GEMM:")
    failing("isa_operands_complete", silent, "GEMM", "acc_bits")
    other = edit(snap, "isa", "- GEMM: acc_bits", "- SOFTMAX: acc_bits")
    failing("isa_operands_complete", other, "GEMM", "acc_bits")


def test_a_control_command_and_an_unknown_op_are_not_judged(snap):
    """``—`` rows compute nothing; an op without a Numerics row is isa_numerics_mapped's."""
    unknown = edit(snap, "isa", "| Row softmax | softmax |", "| Row softmax | tanh |")
    passing("isa_operands_complete", unknown, "1 data-transforming")


def test_the_golden_function_must_be_readable(snap):
    gone = checks.with_files(snap, {GEMM_SOURCE: None})
    failing("isa_operands_complete", gone, GEMM_SOURCE, "is missing")
    renamed = checks.with_files(snap, {GEMM_SOURCE: "def other(a):\n    return a\n"})
    failing("isa_operands_complete", renamed, "gemm_w4a8", "not a function defined in")
    broken = checks.with_files(snap, {GEMM_SOURCE: "def gemm_w4a8(a,:\n"})
    failing("isa_operands_complete", broken, "gemm_w4a8", "not a function defined in")


def test_isa_operands_needs_its_documents(snap):
    for key in ("isa", "numerics"):
        gone = checks.with_files(snap, {path(snap, key): None})
        failing("isa_operands_complete", gone, "is missing")
    failing("isa_operands_complete", edit(snap, "isa", "| 0x02 |", "| 2 |"), "[hex]")
