# Tests

The pytest suite for the `npu` plugin. Python here is written test-first and covered by unit tests, Hypothesis property tests, subprocess integration tests and behavioural flows, at 100% line and branch coverage.

| Folder | What it tests |
| --- | --- |
| `unit/` | The library in `lib/npu_harness/`: table parsing, validators, IDs, budgets, trace matrix, state, gates and checks, integrity hashes, schema subset, hook I/O, doctor, launcher |
| `guard/` | The freeze guard and the Bash guard, including `test_guard_bypasses.py`, the regression table of every shell bypass found by the audits |
| `cli/` | The eight CLIs, `npu-state`, `npu-gate`, `npu-trace`, `npu-guard`, `npu-source`, `npu-perf`, `npu-lint` and `npu-eda`, run in process, with the MCP servers of `npu-source`, `npu-perf` and `npu-eda` |
| `integration/` | The `scripts/cli/` launchers as subprocesses with hook JSON on stdin, the fixture projects, and the full Phase 1 flow (init → G0 → S1–S3 → G2 → freeze → ECO) |
| `plugin/` | `scripts/plugin_health.py` and edge paths of the eval tooling |
| `skills/` | The helper scripts and SKILL.md files of each skill (`test_<skill>_*.py`) |
| `evals/` | `evals/score_phase1.py` and `evals/aggregate_phase1.py` |
| `fixtures/` | `phase1_good_v2` (layout 2, versioned documents, passes G0–G2) and `phase1_bad_v2` (full of defects); `phase1_good` and `phase1_bad` keep the same content in layout 1 for back-compatibility. The v2 fixtures are the reference examples for skill authors |

`conftest.py` holds the shared fixtures (plugin root, copies of the fixture projects, an in-process CLI runner). `hookrun.py` runs a launcher or hook as a subprocess.

## Running

```bash
python3 -m pytest -q                                   # everything
python3 -m pytest -q tests/guard                       # one area
python3 -m pytest -q --cov=lib/npu_harness --cov=skills --cov=evals --cov=scripts --cov-branch
```

pytest runs from the repository root with `--import-mode=importlib` (set in `pyproject.toml`), so tests load skill scripts by path and test file names need not be unique.
