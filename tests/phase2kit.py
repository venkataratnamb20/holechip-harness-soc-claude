"""Build a complete Phase 2 project (S4 and S5 done, G3 and G4 open) for tests.

The project starts from ``tests/fixtures/phase1_good_v2`` (G0-G2 passed) and
adds everything main stage 2 needs: the survey and selection, the S4 documents
with run records whose input digests match the files, a tiny golden model with
its vector manifest, the S5 documents, the UPF draft and a current
``allocation.md``. Run records hold SHA-256 digests, so the project is
generated rather than stored as a static fixture.

The S3 PPA budget gains a pilot area root (``Pilot tile | Area (pilot)``) so
the block budget can tie to it; G2's frozen-file record and digest are updated
to match, as an ECO would.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from npu_harness import allocation, integrity, layout, perfmodel, runs
from npu_harness.tables import render_table

FIXTURES = Path(__file__).resolve().parent / "fixtures"
ARCH = "docs/architecture-and-plan/architecture/"
UARCH = "docs/architecture-and-plan/micro-architecture/"
CREATED = "2026-12-16T10:00:00Z"
PPA = "docs/product-research/requirements/ppa-budget.md"
AREA_ROOT = "| Pilot tile | Area (pilot) | 1.5 | mm2 | 10% | — | REQ-PROC-001 |"


def versioned(title: str, doc: str, body: str) -> str:
    """Wrap a body in an H1, a document control table and a revision history."""
    return (
        f"# {title}\n\n"
        "| Document | Version | Status | Date | Owner |\n"
        "| --- | --- | --- | --- | --- |\n"
        f"| HOLEN1-AP-{doc} | 0.1 | Draft | 2026-12-16 | chief-architect |\n\n"
        f"{body}\n\n"
        "## Revision history\n\n"
        "| Version | Date | Author | Change |\n"
        "| --- | --- | --- | --- |\n"
        "| 0.1 | 2026-12-16 | chief-architect | First draft |\n"
    )


def table(kind: str, rows: list[tuple[str, ...]]) -> str:
    """Render a machine table."""
    return render_table(layout.HEADERS[kind], rows)


def _write(root: Path, rel: str, text: str) -> None:
    """Write a project file, creating its folder."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _digest(root: Path, rel: str) -> str:
    """Return a project file's SHA-256."""
    return hashlib.sha256((root / rel).read_bytes()).hexdigest()


def _record(root: Path, kind: str, inputs: list[str], results: dict, ok: bool = True) -> str:
    """Write a run record over the given input files and return its ID."""
    digests = {rel: _digest(root, rel) for rel in inputs}
    record = runs.new_record(
        kind, perfmodel.ENGINE, perfmodel.ENGINE_VERSION, digests, {}, ok, results, CREATED
    )
    runs.write_record(root, record)
    return record.id


# --------------------------------------------------------------------------
# S3 change: the pilot area root (re-hashed into G2's record, as an ECO would)
# --------------------------------------------------------------------------


def _add_area_root(root: Path) -> None:
    """Add the pilot area root to the S3 budget and re-hash G2's frozen files."""
    path = root / PPA
    text = path.read_text(encoding="utf-8")
    anchor = "| NPU chip | On-chip SRAM capacity (production) |"
    path.write_text(text.replace(anchor, AREA_ROOT + "\n" + anchor, 1), encoding="utf-8")
    record_path = root / ".npu" / "gates" / "G2.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["frozen_hashes"][PPA] = _digest(root, PPA)
    record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    state_path = root / ".npu" / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["gates"]["G2"]["frozen_digest"] = integrity.record_digest(record)
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# Inputs: perf TOML files and the golden model
# --------------------------------------------------------------------------

MODEL_TOML = """[[workload]]
id = "WL-01"
kind = "decoder"
source = "[S1]"
layers = 32
hidden = 3072
heads = 24
ffn = 8192
vocab = 200064
seq_in = 512
seq_out = 128
weight_bits = 4

[[workload]]
id = "WL-02"
kind = "encoder"
source = "[S2]"
layers = 12
hidden = 768
heads = 12
ffn = 3072
seq_in = 128
"""

ARCH_TOML = """[tech]
node = "ihp-sg13g2"
source = "[A1]"
utilization = 0.7

[objective]
metric = "decode_tokens_per_s"
workload = "WL-01"
goal = "max"

[[point]]
macs = 2048
[[point]]
macs = 4608
[[point]]
macs = 8192
"""

KPIS_TOML = """point = "DP-02"
[[kpi]]
id = "KPI-01"
"""

GOLDEN_INIT = '"""Golden model for the kit project."""\n'
#: The golden functions the Numerics table names: G3 reads their parameters
#: (``isa_operands_complete``), so the modules exist with real signatures.
GOLDEN_SOURCES = {
    "model/npu_golden/gemm.py": (
        '"""GEMM (kit stub)."""\n\n\n'
        "def gemm_w4a8(a, packed_b, n, acc_bits=32):\n"
        '    """Multiply a by packed INT4 weights."""\n'
        "    return [[acc_bits * n * len(packed_b)] for _ in a]\n"
    ),
    "model/npu_golden/softmax.py": (
        '"""Softmax (kit stub)."""\n\n\n'
        "def softmax_i8(logits, frac_bits=4):\n"
        '    """Return one probability per logit."""\n'
        "    return [frac_bits for _ in logits]\n"
    ),
}
GOLDEN_TEST = (
    "import unittest\n\n\nclass T(unittest.TestCase):\n    def test(self):\n        pass\n"
)
VECTORS = {
    "model/vectors/softmax_i8.jsonl": '{"in": [0, 1], "out": [96, 160]}\n',
    "model/vectors/gemm_w4a8.jsonl": '{"in": [[1]], "out": [[1]]}\n',
}


#: The softmax row-sum check (a probability output needs one, contract §5.5).
SUMS = "sum_error = 0.01\nsum_tolerance = 0.03\n"


def _manifest(root: Path) -> str:
    """Render the vector manifest with the vector files' digests."""
    entries = (
        (
            "softmax",
            "npu_golden.softmax.softmax_i8",
            "model/vectors/softmax_i8.jsonl",
            0.003,
            0.004,
            "abs",
        ),
        ("GEMM", "npu_golden.gemm.gemm_w4a8", "model/vectors/gemm_w4a8.jsonl", 0.0, 0.0, "lsb"),
    )
    blocks = [
        f'[[vector]]\nop = "{op}"\nfunction = "{fn}"\nfile = "{path}"\n'
        f'sha256 = "{_digest(root, path)}"\ncount = 1\nmax_error = {err}\nbound = {bound}\n'
        f'metric = "{metric}"\n' + (SUMS if op == "softmax" else "")
        for op, fn, path, err, bound, metric in entries
    ]
    return "\n".join(blocks)


def _inputs(root: Path) -> None:
    """Write the perf inputs, the golden model, its vectors and the manifest."""
    _write(root, "perf/model.toml", MODEL_TOML)
    _write(root, "perf/arch.toml", ARCH_TOML)
    _write(root, "perf/kpis.toml", KPIS_TOML)
    _write(root, "model/npu_golden/__init__.py", GOLDEN_INIT)
    for rel, text in GOLDEN_SOURCES.items():
        _write(root, rel, text)
    _write(root, "model/tests/test_softmax.py", GOLDEN_TEST)
    for rel, text in VECTORS.items():
        _write(root, rel, text)
    _write(root, "model/vectors/manifest.toml", _manifest(root))


# --------------------------------------------------------------------------
# Run records
# --------------------------------------------------------------------------

WORKLOAD_ROWS = [
    {
        "workload": "WL-01",
        "phase": "prefill",
        "operator": "total",
        "gop": 3600.0,
        "mb": 4000.0,
        "intensity": 900.0,
    },
    {
        "workload": "WL-01",
        "phase": "decode",
        "operator": "FFN",
        "gop": 5.0,
        "mb": 2500.0,
        "intensity": 2.0,
    },
    {
        "workload": "WL-01",
        "phase": "decode",
        "operator": "total",
        "gop": 7.6,
        "mb": 3800.0,
        "intensity": 2.0,
    },
    {
        "workload": "WL-02",
        "phase": "single",
        "operator": "total",
        "gop": 22.0,
        "mb": 110.0,
        "intensity": 200.0,
    },
]
POINTS = [
    {
        "id": "DP-01",
        "dataflow": "weight-stationary",
        "macs": 2048,
        "clock_mhz": 1000.0,
        "sram_kb": 4096.0,
        "dram_gbps": 34.0,
        "precision": "INT8",
        "peak_tops": 4.096,
        "area_mm2": 12.0,
        "power_w": 2.0,
        "feasible": False,
        "objective": 17.9,
    },
    {
        "id": "DP-02",
        "dataflow": "weight-stationary",
        "macs": 4608,
        "clock_mhz": 1000.0,
        "sram_kb": 4096.0,
        "dram_gbps": 34.0,
        "precision": "W4A8",
        "peak_tops": 9.216,
        "area_mm2": 18.0,
        "power_w": 2.2,
        "feasible": True,
        "objective": 17.89,
    },
    {
        "id": "DP-03",
        "dataflow": "output-stationary",
        "macs": 8192,
        "clock_mhz": 1000.0,
        "sram_kb": 4096.0,
        "dram_gbps": 34.0,
        "precision": "INT8",
        "peak_tops": 16.384,
        "area_mm2": 30.0,
        "power_w": 3.5,
        "feasible": False,
        "objective": 17.9,
    },
]
ROOFLINE = [
    {
        "point": "DP-02",
        "workload": "WL-01",
        "phase": "decode",
        "peak_gops": 9216.0,
        "dram_gbps": 34.0,
        "intensity": 2.0,
        "attainable_gops": 68.0,
        "bound": "memory",
        "metrics": {},
    },
    {
        "point": "DP-02",
        "workload": "WL-01",
        "phase": "prefill",
        "peak_gops": 9216.0,
        "dram_gbps": 34.0,
        "intensity": 900.0,
        "attainable_gops": 6451.2,
        "bound": "compute",
        "metrics": {},
    },
]
KPI_ROWS = [
    {
        "id": "KPI-01",
        "kpi": "Decode throughput",
        "req": "REQ-PERF-001",
        "workload": "WL-01",
        "phase": "decode",
        "target": ">= 15",
        "model": 17.89,
        "unit": "tokens/s",
        "margin_pct": 19.27,
        "verdict": "Pass",
    },
    {
        "id": "KPI-02",
        "kpi": "Peak compute",
        "req": "REQ-PERF-002, REQ-CLK-001",
        "workload": "—",
        "phase": "—",
        "target": ">= 8",
        "model": 9.216,
        "unit": "TOPS",
        "margin_pct": 15.2,
        "verdict": "Pass",
    },
    {
        "id": "KPI-03",
        "kpi": "Time to first token",
        "req": "REQ-PERF-001",
        "workload": "WL-01",
        "phase": "prefill",
        "target": "<= 1000",
        "model": 627.8,
        "unit": "ms",
        "margin_pct": 37.22,
        "verdict": "Pass",
    },
    {
        "id": "KPI-04",
        "kpi": "Decode power",
        "req": "REQ-PWR-001",
        "workload": "WL-01",
        "phase": "decode",
        "target": "<= 2.5",
        "model": 2.2,
        "unit": "W",
        "margin_pct": 12.0,
        "verdict": "Pass",
    },
]
FUNCTIONS = [
    {
        "op": "softmax",
        "function": "npu_golden.softmax.softmax_i8",
        "vectors": 1,
        "max_error": 0.003,
        "bound": 0.004,
        "metric": "abs",
        "file": "model/vectors/softmax_i8.jsonl",
        "max_dim": 640,
        "sum_error": 0.01,
        "sum_tolerance": 0.03,
    },
    {
        "op": "GEMM",
        "function": "npu_golden.gemm.gemm_w4a8",
        "vectors": 1,
        "max_error": 0.0,
        "bound": 0.0,
        "metric": "lsb",
        "file": "model/vectors/gemm_w4a8.jsonl",
        "max_dim": 8192,
    },
]
GOLDEN_INPUTS = [
    "model/npu_golden/__init__.py",
    *GOLDEN_SOURCES,
    "model/tests/test_softmax.py",
    "model/vectors/manifest.toml",
    *VECTORS,
]


def _runs(root: Path) -> dict[str, str]:
    """Write the four run records and return their IDs by kind."""
    workload = _record(root, "workload", ["perf/model.toml"], {"rows": WORKLOAD_ROWS, "totals": []})
    sweep = _record(
        root,
        "sweep",
        ["perf/model.toml", "perf/arch.toml"],
        {
            "utilization": 0.7,
            "points": POINTS,
            "roofline": ROOFLINE,
            "best": "DP-02",
            "objective": {"metric": "decode_tokens_per_s", "workload": "WL-01", "goal": "max"},
        },
    )
    kpi = _record(
        root,
        "kpi",
        ["perf/model.toml", "perf/arch.toml", "perf/kpis.toml"],
        {"point": "DP-02", "rows": KPI_ROWS},
    )
    tests = {"runner": "unittest", "passed": 1, "failed": 0, "errors": 0, "skipped": 0}
    golden = _record(root, "golden", GOLDEN_INPUTS, {"tests": tests, "functions": FUNCTIONS})
    return {"workload": workload, "sweep": sweep, "kpi": kpi, "golden": golden}


# --------------------------------------------------------------------------
# S4 documents
# --------------------------------------------------------------------------

SOURCES = "\n".join(f"- [S{n}] Source {n}, https://example.org/{n}" for n in range(1, 7))
#: The source pack pins every survey source (sources.toml entries by URL).
SOURCE_PACK = "docs/research/sources/sources.toml"
SOURCE_PACK_TEXT = "".join(
    f'[[source]]\nname = "source-{n}"\nurl = "https://example.org/{n}"\n'
    f'final_url = "https://example.org/{n}"\nfile = "source-{n}.pdf"\n\n'
    for n in range(1, 7)
)
#: Every S2 competitor of the fixture is covered: one in a REF row, three here.
COVERAGE = """## Competitor coverage

- COMP-nxp-ara240: gap; the S2 sources give module figures only, no architecture disclosure.
- COMP-deepx-dx-m1: gap; the datasheet read in S2 does not describe the compute organisation.
- COMP-coral-edge-tpu: the predecessor of REF-coral-npu; its array is not disclosed in S2.
"""
REFERENCES = [
    (
        "REF-gemmini",
        "Gemmini",
        "UC Berkeley",
        "2021",
        "open-source",
        "weight-stationary",
        "16x16 systolic",
        "INT8",
        "256 KB",
        "none documented",
        "n/a",
        "n/a",
        "n/a",
        "[S1]",
        "High",
    ),
    (
        "REF-nvdla-small",
        "NVDLA nv_small",
        "NVIDIA",
        "2018",
        "open-source",
        "weight-stationary",
        "64 MACs",
        "INT8",
        "128 KB",
        "SDP",
        "n/a",
        "n/a",
        "n/a",
        "[S2]",
        "High",
    ),
    (
        "REF-vta",
        "VTA",
        "Apache TVM",
        "2019",
        "open-source",
        "output-stationary",
        "16x16 GEMM",
        "INT8",
        "352 KB",
        "ALU",
        "n/a",
        "n/a",
        "n/a",
        "[S3]",
        "Medium",
    ),
    (
        "REF-coral-npu",
        "Coral NPU",
        "Google",
        "2025",
        "IP",
        "vector",
        "256 MACs/cycle",
        "INT8, FP16",
        "40 KB",
        "none documented",
        "0.5",
        "n/a",
        "n/a",
        "[S4]",
        "Medium",
    ),
    (
        "REF-hailo-10h",
        "Hailo-10H",
        "Hailo",
        "2025",
        "ASIC",
        "other",
        "dataflow fabric",
        "INT4, INT8",
        "n/a",
        "n/a",
        "40",
        "n/a",
        "n/a",
        "[S5], COMP-hailo-10h",
        "Medium",
    ),
    (
        "REF-intel-npu4",
        "Intel NPU 4",
        "Intel",
        "2024",
        "ASIC",
        "weight-stationary",
        "6 tiles",
        "INT8, FP16",
        "9 MB",
        "SHAVE DSPs",
        "48",
        "n/a",
        "Intel 4",
        "[S6]",
        "Medium",
    ),
]
TECHNIQUES = [
    (
        "TECH-01",
        "INT4 weights with INT8 activations",
        "numerics",
        "Halves decode traffic",
        "Accuracy loss",
        "[S4]",
        "REF-hailo-10h",
    ),
    (
        "TECH-02",
        "Weight-stationary systolic array",
        "dataflow",
        "Reuse of weights",
        "Fill latency",
        "[S1]",
        "REF-gemmini, REF-intel-npu4",
    ),
    (
        "TECH-03",
        "Softmax in hardware",
        "non-gemm",
        "No host round trip",
        "Area",
        "[S6]",
        "REF-intel-npu4",
    ),
]
SELECTION = render_table(
    (*layout.SELECTION_PREFIX, "CAND-01", "CAND-02", "CAND-03"),
    [
        ("Decode rate", "0.4", "REQ-PERF-001", "6", "9", "9"),
        ("Peak compute", "0.3", "REQ-PERF-002", "5", "8", "10"),
        ("Decode power", "0.3", "REQ-PWR-001", "9", "8", "3"),
    ],
)
CANDIDATES = [
    (
        "CAND-01",
        "Small systolic",
        "REF-gemmini",
        "TECH-02",
        "DP-01",
        "6.6",
        "Rejected",
        "Misses REQ-PERF-002 peak compute",
    ),
    (
        "CAND-02",
        "W4A8 systolic with softmax unit",
        "REF-intel-npu4, REF-gemmini",
        "TECH-01, TECH-02, TECH-03",
        "DP-02",
        "8.4",
        "Selected",
        "Meets every KPI with margin",
    ),
    (
        "CAND-03",
        "Large output-stationary",
        "REF-vta",
        "—",
        "DP-03",
        "7.5",
        "Fallback",
        "Misses REQ-PWR-001 decode power",
    ),
]
#: Accuracy evidence per workload (contract §4.1, added in 0.7.0): one cited
#: result of the chosen scheme, and a reason for each workload without a target.
ACCURACY = [
    (
        "WL-01",
        "Perplexity on the evaluation set",
        "9.8",
        "<= 10.8",
        "10.4",
        "INT4 per-channel weights, static INT8 activations",
        "cited",
        "[S1]",
        "none",
        "REQ-NUM-001",
    ),
]
#: What each accumulating op does besides multiply and add (contract §4.1, 0.7.0):
#: a golden parameter that carries it, or ``none:`` with the reason.
DATAPATH = [
    (
        "GEMM",
        "none: the reference decoder's projections carry no bias term",
        "none: weights and activations are symmetric, zero point fixed at zero",
        "acc_bits: the accumulator saturates at its width",
        "none: integer accumulation is exact",
    ),
    (
        "softmax",
        "none: a softmax adds no bias",
        "none: the logits are symmetric",
        "none: probabilities stay inside the output range",
        "half up at the output LSB; frac_bits sets the binary point",
    ),
]
#: Golden parameters no ISA operand carries, each with its reason (contract §4.1).
NOT_CARRIED = ["- GEMM: acc_bits is fixed by the width of the hardware accumulator."]
NO_ACCURACY = [
    "- WL-02: a latency workload; the intent model keeps INT8 and its accuracy is not a target.",
    "- WL-03: speech encoder, not modelled; it reuses the WL-02 datapath.",
]
BLOCKS = [
    (
        "BLK-mac-array",
        "MAC array",
        "W4A8 GEMM",
        "SRAM read ports",
        "REQ-PERF-001, REQ-PERF-002, REQ-NUM-001, REQ-CLK-001",
    ),
    ("BLK-softmax", "Softmax unit", "Integer softmax", "Stream", "REQ-NUM-001"),
    ("BLK-sram", "On-chip SRAM", "Weights and KV tiles", "Banked", "REQ-MEM-001"),
    (
        "BLK-host-if",
        "Host interface",
        "PCIe endpoint and DMA",
        "PCIe Gen3 x4",
        "REQ-IF-001, REQ-MEM-002",
    ),
]
MEMORY = [
    ("L1", "BLK-sram", "4096", "256", "Weight and KV tiles", "REQ-MEM-001"),
    ("DRAM", "—", "4194304", "34", "Model weights", "REQ-MEM-002"),
]
PARTITION = [
    ("GEMM", "HW", "BLK-mac-array", "Active", "Dominates prefill"),
    ("Softmax", "HW", "BLK-softmax", "Active", "Avoids a host round trip"),
    ("Doorbell and wake", "HW", "BLK-host-if", "Active, Idle, Retention", "Wakes the core"),
    ("Tokeniser", "Host", "—", "—", "Cheap on a CPU"),
]


def _fmt(value: float | None) -> str:
    """Format a number the way npu-perf does (4 significant digits)."""
    return "—" if value is None else f"{value:.4g}"


def _s4_docs(root: Path, ids: dict[str, str]) -> None:
    """Write the ten S4 documents."""
    survey = (
        table("reference", REFERENCES)
        + "\n"
        + table("technique", TECHNIQUES)
        + f"\n{COVERAGE}\n## Sources\n\n{SOURCES}\n"
    )
    _write(root, ARCH + "sota-survey.md", versioned("State-of-the-art survey", "SOTA", survey))
    _write(root, SOURCE_PACK, SOURCE_PACK_TEXT)
    selection = (
        SELECTION
        + "\n## Weighted totals\n\nCAND-01 6.6, CAND-02 8.4, CAND-03 7.5.\n\n"
        + table("candidate", CANDIDATES)
    )
    _write(root, ARCH + "architecture-selection.md", versioned("Selection", "SEL", selection))
    ops = [
        (
            r["workload"],
            r["phase"],
            r["operator"],
            _fmt(r["gop"]),
            _fmt(r["mb"]),
            _fmt(r["intensity"]),
            ids["workload"],
        )
        for r in WORKLOAD_ROWS
    ]
    analysis = (
        table("op", ops) + "\n## Not modelled\n\n- WL-03: speech encoder, reused from WL-02.\n"
    )
    _write(root, ARCH + "workload-analysis.md", versioned("Workload analysis", "WLA", analysis))
    roof = [
        (
            r["point"],
            r["workload"],
            r["phase"],
            _fmt(r["peak_gops"]),
            _fmt(r["dram_gbps"]),
            _fmt(r["intensity"]),
            _fmt(r["attainable_gops"]),
            r["bound"],
            ids["sweep"],
        )
        for r in ROOFLINE
    ]
    _write(root, ARCH + "roofline.md", versioned("Roofline", "ROOF", table("roofline", roof)))
    points = [
        (
            p["id"],
            p["dataflow"],
            str(p["macs"]),
            _fmt(p["clock_mhz"]),
            _fmt(p["sram_kb"]),
            _fmt(p["dram_gbps"]),
            p["precision"],
            _fmt(p["peak_tops"]),
            _fmt(p["area_mm2"]),
            _fmt(p["power_w"]),
            "Yes" if p["id"] == "DP-02" else "No",
            ids["sweep"],
        )
        for p in POINTS
    ]
    _write(
        root,
        ARCH + "design-space.md",
        versioned("Design space", "DSE", table("design_point", points)),
    )
    kpis = [
        (
            k["id"],
            k["kpi"],
            k["req"],
            k["workload"],
            k["phase"],
            k["target"],
            _fmt(k["model"]),
            k["unit"],
            f"{k['margin_pct']:.2f}",
            k["verdict"],
            ids["kpi"],
        )
        for k in KPI_ROWS
    ]
    _write(
        root,
        ARCH + "performance-model.md",
        versioned("Performance model", "PERF", table("kpi", kpis)),
    )
    numerics = [
        (
            "GEMM",
            "INT4",
            "INT8",
            "INT32",
            "INT8",
            "integer MAC",
            "0",
            "lsb",
            "npu_golden.gemm.gemm_w4a8",
            "REQ-NUM-001",
        ),
        (
            "softmax",
            "—",
            "INT8",
            "INT32",
            "UINT8",
            "256-entry exp LUT",
            "0.004",
            "abs",
            "npu_golden.softmax.softmax_i8",
            "REQ-NUM-001",
        ),
    ]
    body = (
        table("numerics", numerics)
        + "\n## Datapath semantics\n\n"
        + table("datapath", DATAPATH)
        + "\n## Model-level accuracy\n\n"
        + table("accuracy", ACCURACY)
        + "\n## No accuracy target\n\n"
        + "\n".join(NO_ACCURACY)
        + f"\n\n## Sources\n\n{SOURCES}\n"
    )
    _write(root, ARCH + "numerics.md", versioned("Numerics", "NUM", body))
    isa = [
        (
            "0x01",
            "GEMM",
            "descriptor",
            "a (src), packed_b (weights), dst, n",
            "Matrix multiply",
            "GEMM",
            "BLK-mac-array",
            "REQ-NUM-001",
        ),
        (
            "0x02",
            "SOFTMAX",
            "descriptor",
            "logits (src), dst, frac_bits",
            "Row softmax",
            "softmax",
            "BLK-softmax",
            "—",
        ),
        ("0x03", "DMA", "descriptor", "src, dst, len", "Copy", "—", "BLK-host-if", "REQ-IF-001"),
    ]
    carried = table("isa", isa) + "\n## Operands not carried\n\n" + "\n".join(NOT_CARRIED) + "\n"
    _write(root, ARCH + "isa.md", versioned("ISA", "ISA", carried))
    spec = (
        "The selected design point is DP-02.\n\n"
        + table("block", BLOCKS)
        + "\n"
        + table("memory", MEMORY)
        + "\n"
        + table("partition", PARTITION)
    )
    _write(root, ARCH + "architecture-spec.md", versioned("Architecture spec", "ARCH", spec))
    golden = f"The golden model passes its tests in {ids['golden']}.\n"
    _write(root, ARCH + "golden-model.md", versioned("Golden model", "GOLD", golden))


# --------------------------------------------------------------------------
# S5 documents
# --------------------------------------------------------------------------

SUBBLOCKS = [
    ("BLK-mac-array", "PE grid", "MACs", "core_clk", "PD_CORE", "REQ-PERF-001"),
    ("BLK-softmax", "exp LUT", "Exponent table", "core_clk", "PD_CORE", "—"),
    ("BLK-sram", "banks", "SRAM macros", "core_clk", "PD_MEM", "REQ-MEM-001"),
    ("BLK-host-if", "PCIe EP", "Endpoint", "pcie_clk", "PD_AON", "REQ-IF-001"),
]
PORTS = [
    (
        "BLK-mac-array",
        "act_in",
        "in",
        "128",
        "valid/ready",
        "core_clk",
        "BLK-sram.rd_data",
        "Activations",
    ),
    (
        "BLK-mac-array",
        "cmd_in",
        "in",
        "64",
        "AXI",
        "core_clk",
        "BLK-host-if.cmd_out",
        "GEMM commands",
    ),
    (
        "BLK-softmax",
        "x_in",
        "in",
        "128",
        "valid/ready",
        "core_clk",
        "BLK-sram.rd_data",
        "SOFTMAX rows",
    ),
    (
        "BLK-sram",
        "rd_data",
        "out",
        "256",
        "valid/ready",
        "core_clk",
        "BLK-mac-array.act_in, BLK-softmax.x_in",
        "Read data, half to each reader",
    ),
    ("BLK-host-if", "pcie_rx", "in", "4", "PCIe", "pcie_clk", "external", "Lanes"),
    (
        "BLK-host-if",
        "cmd_out",
        "out",
        "64",
        "AXI",
        "core_clk",
        "BLK-mac-array.cmd_in",
        "Commands to the core",
    ),
    ("BLK-host-if", "wake", "in", "1", "wire", "async", "external", "Wake pin"),
]
#: Dated sign-offs of the micro-architecture spec, its ports and the register map.
UARCH_SIGNOFFS = [
    ("rtl-designer", "micro-architecture, ports", "2026-12-16", "Ports frozen"),
    ("chief-architect", "micro-architecture, ports", "2026-12-16", "—"),
]
REGISTER_SIGNOFFS = [("compiler-engineer", "registers", "2026-12-16", "Driver view reviewed")]
REGISTERS = [
    ("BLK-host-if", "CTRL", "0x00", "32", "RW", "0x0", "EN[0]; START[1]", "starts a DMA copy"),
    ("BLK-host-if", "STATUS", "0x04", "32", "RO", "0", "BUSY[0]", "Status"),
    ("BLK-mac-array", "CFG", "0x00", "32", "RW", "0", "MODE[1:0]", "Mode"),
]
CLOCKS = [
    ("core_clk", "PLL", "1000", "BLK-mac-array, BLK-softmax, BLK-sram", "REQ-CLK-001"),
    ("pcie_clk", "PCIe refclk", "250", "BLK-host-if", "—"),
]
#: One reset per block and clock; the switchable core domain has its own (0.7.0).
RESETS = [
    ("rst_n", "async-assert-sync-deassert", "pad", "core_clk", "BLK-mac-array, BLK-softmax"),
    ("rst_mem_n", "async-assert-sync-deassert", "pad", "core_clk", "BLK-sram"),
    ("rst_host_n", "async-assert-sync-deassert", "por_n", "pcie_clk", "BLK-host-if"),
    ("por_n", "por", "POR cell", "—", "BLK-host-if"),
]
CDC = [
    ("pcie_clk", "core_clk", "cmd", "async-fifo", "BLK-host-if"),
    ("async", "pcie_clk", "wake", "2-flop", "BLK-host-if"),
]
DOMAINS = [
    (
        "PD_CORE",
        "VDD",
        "1.2",
        "Active, Idle",
        "Yes",
        "clamp 0",
        "none",
        "BLK-mac-array, BLK-softmax",
        "REQ-PWR-001",
    ),
    (
        "PD_MEM",
        "VDD_MEM",
        "1.2",
        "Active, Idle, Retention",
        "No",
        "—",
        "—",
        "BLK-sram",
        "REQ-PWR-002",
    ),
    ("PD_AON", "VDD_AON", "1.2", "Active, Idle, Retention", "No", "—", "—", "BLK-host-if", "—"),
]
UPF = """# Power intent draft
create_power_domain PD_CORE -elements {u_mac u_softmax}
create_power_domain PD_MEM \\
    -elements {u_sram}
create_power_domain PD_AON
set_isolation iso_core -domain PD_CORE -clamp_value 0
set_retention ret_core -domain PD_CORE
"""
#: How each S3 power state is entered and left (power-intent.md, 0.7.0).
SEQUENCES = """## 2. Sequences

- Active: entered from Idle when the host rings the doorbell; the clocks are ungated.
- Idle: the clocks are gated once the queue drains.
- Retention: isolation is asserted, then the core switch opens; wake reverses the order.
- Off: the host removes every rail; the exit is a cold boot.
"""
POWER_REQ = "REQ-PWR-001"
#: The pilot area root, and the S3 decode-power root split by block: it cites
#: REQ-PWR-001, the requirement of the Active and Idle power states (0.7.0).
BUDGET = [
    ("NPU chip", "Typical decode power (production)", "2.5", "W", "10%", "—", "REQ-PWR-001"),
    ("BLK-mac-array", "Typical decode power (production)", "1.3", "W", "—", "NPU chip", POWER_REQ),
    ("BLK-softmax", "Typical decode power (production)", "0.1", "W", "—", "NPU chip", POWER_REQ),
    ("BLK-sram", "Typical decode power (production)", "0.35", "W", "—", "NPU chip", POWER_REQ),
    ("BLK-host-if", "Typical decode power (production)", "0.25", "W", "—", "NPU chip", POWER_REQ),
    (
        "off-chip: LPDDR4X devices",
        "Typical decode power (production)",
        "0.2",
        "W",
        "—",
        "NPU chip",
        POWER_REQ,
    ),
    ("Pilot tile", "Area (pilot)", "1.5", "mm2", "10%", "—", "REQ-PROC-001"),
    ("BLK-mac-array", "Area (pilot)", "0.6", "mm2", "—", "Pilot tile", "REQ-PROC-001"),
    ("BLK-softmax", "Area (pilot)", "0.1", "mm2", "—", "Pilot tile", "REQ-PROC-001"),
    ("BLK-sram", "Area (pilot)", "0.4", "mm2", "—", "Pilot tile", "REQ-PROC-001"),
    ("BLK-host-if", "Area (pilot)", "0.2", "mm2", "—", "Pilot tile", "REQ-PROC-001"),
]
#: Bottom-up count of each pilot leaf (contract §4.2, 0.7.0): the flops and gates
#: at the PDK's cell areas are a floor under the leaf's budget.
CELL_COUNTS = [
    ("BLK-mac-array", "4000", "40000", "0", "[A1]"),
    ("BLK-softmax", "500", "8000", "0", "[A1]"),
    ("BLK-sram", "0", "2000", "350000", "[A1]"),
    ("BLK-host-if", "1000", "15000", "0", "[A1]"),
]
#: Every block is a pilot block (an ``Area (pilot)`` row), so each has a Stage
#: S6 row, and the two datapath blocks are compared bit-exactly with the golden
#: model in S6 (0.7.0).
BIT_EXACT = "bit-exact with the golden model on 100% of vectors"
VPS = [
    ("VP-001", "GEMM bit-exact", "BLK-mac-array", "REQ-NUM-001", "simulation", BIT_EXACT, "S6"),
    ("VP-002", "Softmax bit-exact", "BLK-softmax", "REQ-NUM-001", "simulation", BIT_EXACT, "S6"),
    (
        "VP-008",
        "Weight tiles read back unchanged",
        "BLK-sram",
        "REQ-NUM-001",
        "simulation",
        "every address reads back what was written (pass)",
        "S6",
    ),
    ("VP-003", "SRAM capacity", "BLK-sram", "REQ-MEM-001", "inspection", ">= 4 MB", "S11"),
    (
        "VP-004",
        "Decode rate and power",
        "BLK-mac-array",
        "REQ-PERF-001, REQ-PWR-001",
        "fpga",
        ">= 15 tokens/s",
        "S13",
    ),
    ("VP-005", "PCIe link", "BLK-host-if", "REQ-IF-001", "simulation", "link trains (pass)", "S6"),
    (
        "VP-007",
        "Peak compute, core clock and external bandwidth",
        "BLK-mac-array",
        "REQ-PERF-002, REQ-CLK-001, REQ-MEM-002",
        "analysis",
        "pass: STA closes at 1000 MHz",
        "S11",
    ),
    (
        "VP-006",
        "Pilot process",
        "BLK-mac-array",
        "REQ-PROC-001",
        "inspection",
        "pass: shuttle accepts the GDS",
        "S13",
    ),
]
DFT = [
    ("Scan", "Full scan, 2 chains", ">= 99% stuck-at", "all", "REQ-DBG-001"),
    ("JTAG", "IEEE 1149.1 TAP", "pass: IDCODE reads back", "BLK-host-if", "REQ-DBG-001"),
]
PD = [
    ("Die area", "2.5", "mm2", "[A1]"),
    ("Utilisation", "60", "%", "[A2]"),
    ("Clock", "1000", "MHz", "DP-02"),
]


def _s5_docs(root: Path) -> None:
    """Write the eight S5 documents and the UPF draft."""
    micro = (
        table("subblock", SUBBLOCKS)
        + "\n"
        + table("port", PORTS)
        + "\n## Sign-off\n\n"
        + table("signoff", UARCH_SIGNOFFS)
    )
    _write(root, UARCH + "microarch-spec.md", versioned("Micro-architecture", "UARCH", micro))
    registers = table("register", REGISTERS) + "\n## Sign-off\n\n"
    registers += table("signoff", REGISTER_SIGNOFFS)
    _write(root, UARCH + "register-map.md", versioned("Register map", "REG", registers))
    clocks = table("clock", CLOCKS) + "\n" + table("reset", RESETS) + "\n" + table("cdc", CDC)
    _write(root, UARCH + "clock-reset.md", versioned("Clocks and resets", "CLK", clocks))
    _write(
        root,
        UARCH + "power-intent.md",
        versioned("Power intent", "PWR", table("power_domain", DOMAINS) + "\n" + SEQUENCES),
    )
    _write(root, "constraints/upf/top.upf", UPF)
    budgets = table("budget", BUDGET) + "\n## Pilot cell count\n\n"
    budgets += table("cell_count", CELL_COUNTS)
    _write(root, UARCH + "block-budget.md", versioned("Block budget", "BUD", budgets))
    _write(
        root, UARCH + "verification-plan.md", versioned("Verification plan", "VP", table("vp", VPS))
    )
    _write(root, UARCH + "dft-plan.md", versioned("DFT plan", "DFT", table("dft", DFT)))
    _write(root, UARCH + "pd-plan.md", versioned("PD plan", "PD", table("pd", PD)))


def write_allocation(root: Path) -> None:
    """Write a current ``allocation.md`` from the project's documents."""
    lay = layout.for_project(root)
    files = {
        rel: (root / rel).read_text(encoding="utf-8")
        for rel in lay.documents()
        if (root / rel).is_file()
    }
    _write(root, lay.allocation, allocation.render(allocation.build(files, lay)))


def build(target: Path, s5: bool = True) -> Path:
    """Build the project.

    Args:
        target: Folder to create (must not exist).
        s5: Also write the S5 documents (False: S4 only, before S5 starts).

    Returns:
        The project root.
    """
    shutil.copytree(FIXTURES / "phase1_good_v2", target)
    _add_area_root(target)
    _inputs(target)
    _s4_docs(target, _runs(target))
    if s5:
        _s5_docs(target)
    write_allocation(target)
    return target
