"""Behavioural test: the six S3 templates form a coherent set that passes G2.

A temporary chip project is created with ``npu-state init``; the PRD, SRS,
PPA budget, power-state, interface and target-spec-sheet templates are copied
to their contract paths next to a minimal MRD; then the real launchers run:
``npu-trace validate``, ``npu-trace matrix --write`` and ``npu-gate check G2``.
The budget checker runs against the same SRS. The test is skipped when the
``bin/`` launchers are not present.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
BIN = REPO / "bin"
HELPER = Path(__file__).with_name("_s3_skill_checks.py")
TEMPLATES = {
    "prd-writer/templates/prd.md": "docs/requirements/prd.md",
    "system-requirements-spec/templates/srs.md": "docs/requirements/srs.md",
    "ppa-budget/templates/ppa-budget.md": "docs/requirements/ppa-budget.md",
    "power-state-spec/templates/power-states.md": "docs/requirements/power-states.md",
    "interface-spec/templates/interfaces.md": "docs/requirements/interfaces.md",
    "target-spec-sheet/templates/target-spec-sheet.md": "docs/requirements/target-spec-sheet.md",
}
MRD = """# MRD (test fixture)

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Interactive local LLM chat | Client | Must | WL-01 |
| MR-002 | Module power and cost | Client | Must | [S1] |
| MR-003 | Quantized quality | Client | Must | WL-01 |
| MR-004 | M.2 host integration | Client | Must | [S1] |
| MR-005 | ONNX workflow | Client | Must | [S1] |
| MR-006 | Firmware security | Client | Should | [S1] |
| MR-007 | Pilot proves the flow | Edge | Must | IDEA-01 |
| MR-008 | Hardware nonlinear operators | Client | Must | COMP-hailo-10h |

## Differentiators

- Hardware softmax and normalisation
- Tokens per joule at a named workload
- Open-PDK pilot first

## Sources

- [S1] Test fixture source.
"""

pytestmark = pytest.mark.skipif(
    not (BIN / "npu-gate").is_file(), reason="bin/ launchers not built yet"
)


def _load():
    """Load the shared S3 check helper once (for ``fill``)."""
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()


def run(project: Path, tool: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run one launcher in the project directory."""
    return subprocess.run(
        [sys.executable, str(BIN / tool), *args, "--project-dir", str(project)],
        capture_output=True,
        text=True,
        check=False,
        cwd=project,
    )


def make_project(root: Path, filled: bool) -> Path:
    """Create a chip project holding the six S3 templates and a minimal MRD.

    Args:
        root: Empty directory for the project.
        filled: Drop the templates' example markers, as a finished document would.

    Returns:
        The project root.
    """
    init = run(root, "npu-state", "init", "--project", "s3-demo", "--pdk", "ihp-sg13g2")
    assert init.returncode == 0, init.stdout + init.stderr
    for source, target in TEMPLATES.items():
        text = (REPO / "skills" / source).read_text(encoding="utf-8")
        destination = root / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(chk.fill(text) if filled else text, encoding="utf-8")
    (root / "docs" / "business").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "business" / "mrd.md").write_text(MRD, encoding="utf-8")
    return root


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A project whose S3 documents are the filled-in templates."""
    return make_project(tmp_path, filled=True)


def test_templates_validate_trace_and_pass_g2(project: Path):
    validate = run(project, "npu-trace", "validate")
    assert validate.returncode == 0, validate.stdout + validate.stderr

    matrix = run(project, "npu-trace", "matrix", "--write")
    assert matrix.returncode == 0, matrix.stdout + matrix.stderr
    trace = (project / "docs" / "requirements" / "traceability.md").read_text(encoding="utf-8")
    assert "| Dangling references | 0 |" in trace
    assert "| Uncovered MR | 0 |" in trace
    assert "| Orphan SPEC rows | 0 |" in trace

    gate = run(project, "npu-gate", "check", "G2")
    assert gate.returncode == 0, gate.stdout + gate.stderr

    rollup = subprocess.run(
        [
            sys.executable,
            str(REPO / "skills" / "ppa-budget" / "scripts" / "budget_rollup.py"),
            "--project-dir",
            str(project),
            "--srs",
            "docs/requirements/srs.md",
            "--strict",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rollup.returncode == 0, rollup.stdout


def test_broken_trace_fails_g2(project: Path):
    spec = project / "docs" / "requirements" / "target-spec-sheet.md"
    spec.write_text(
        spec.read_text(encoding="utf-8").replace("REQ-PERF-001 | [A1]", "REQ-PERF-999 | [A1]"),
        encoding="utf-8",
    )
    gate = run(project, "npu-gate", "check", "G2")
    assert gate.returncode == 1
    assert "trace_complete" in gate.stdout


def test_unfilled_templates_are_caught(tmp_path: Path):
    project = make_project(tmp_path, filled=False)
    validate = run(project, "npu-trace", "validate")
    assert validate.returncode == 1
    assert "example" in validate.stdout + validate.stderr
