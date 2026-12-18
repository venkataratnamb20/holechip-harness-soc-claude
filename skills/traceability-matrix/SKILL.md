---
name: traceability-matrix
description: Use when checking or repairing the requirement trace chain MR to PR to REQ to SPEC; when npu-trace matrix reports dangling references, uncovered MRs or orphan SPEC rows; when /soc:trace asks about one ID; before G2; or when editing files under docs/requirements.
paths:
  - docs/product-research/requirements/**
---

# Traceability matrix

## Purpose

Prove that every market need ends up in a verifiable requirement and a spec-sheet number, and that every spec number exists for a reason. In Phase 1 the chain is MR → PR → REQ → SPEC; later phases extend it downward to architecture, RTL, tests, coverage and silicon results with the same IDs.

**Other SoCs:** the chain and the tool are identical; only the requirement areas used change.

## Inputs

- `docs/product-research/concept/mrd.md` (MRD table, `MR-NNN`)
- `docs/product-research/requirements/prd.md` (PRD table, `PR-NNN`, `Source` → MR)
- `docs/product-research/requirements/srs.md` (SRS table, `REQ-<AREA>-NNN`, `Source` → PR or MR)
- `docs/product-research/requirements/target-spec-sheet.md` (Spec table, `SPEC-NNN`, `Req` → REQ)
- Also read for links: `docs/product-research/requirements/ppa-budget.md`, `power-states.md`, `interfaces.md` (their `Req` column → REQ)

## Outputs

- `docs/product-research/requirements/traceability.md`, generated only by `npu-trace matrix --write`. Never edit it by hand.
- Fixes in the source files above (by their owners) when the matrix reports problems.

## Procedure

1. **Validate the tables first**: `npu-trace validate`. A table that does not parse hides its IDs from the matrix, which then reports false dangling references.
2. **Build the matrix**: `npu-trace matrix` (human) or `npu-trace matrix --json` (machine). It exits 1 on dangling references or uncovered `Must` MRs.
3. **Read the report.** It has these parts:

   | Finding | Meaning | Fix (owner) |
   | --- | --- | --- |
   | Dangling reference | A `Source` or `Req` cell names an ID that no table defines (typo, deleted row, wrong prefix) | Correct the ID or restore the row; never invent a target row just to satisfy the link (requirements-engineer) |
   | Uncovered MR | An `MR-` row has no PR or REQ that cites it | Add a PR or REQ that answers it, or, for a `Should`/`Could` MR the product manager drops, say so in the MRD prose (requirements-engineer, product-manager) |
   | Orphan SPEC row | A `SPEC-` row whose `Req` names no valid REQ | Link it to the REQ it serves, or delete the row if no requirement needs it (chief-architect) |
   | A `Must` REQ with Verification `Test` that no SPEC row cites (warning) | A testable must-have has no number on the spec sheet | Add a SPEC row, or explain why the verification is Analysis, Inspection, Demonstration or Simulation (chief-architect) |

4. **One ID** (`/soc:trace REQ-PERF-003`): search upward and downward:

   ```bash
   grep -n 'REQ-PERF-003' docs/product-research/requirements/*.md docs/product-research/concept/mrd.md
   ```

   Report the chain as `MR-… → PR-… → REQ-PERF-003 → SPEC-…`, with `path:line` for each hop, and say which hop is missing.
5. **Fix in order**: MRD (only before G1 freezes it; afterwards only under an ECO the user approves) → PRD → SRS → budget → power states and interfaces → spec sheet. Re-run `npu-trace validate` on each edited file. If a fix changes a workload target, update `docs/product-research/concept/workload-catalogue.md` too and record an ADR.
6. **Regenerate**: `npu-trace matrix --write`, then `npu-trace matrix` again; it must exit 0 before G2.

## Quality checks

```bash
npu-trace validate
npu-trace matrix
npu-trace matrix --write
npu-gate check G2          # trace_complete must pass
```

## Pitfalls

- A `Source` cell may hold several IDs separated by commas; spaces after commas are fine, other separators (semicolons, "and") are not.
- Changing an ID breaks every link to it. Retire an ID in prose instead of renumbering, with the word `retired` or `withdrawn` on the line that names it ("KPI-02 is retired: …"); `npu-trace validate` then does not report it as dangling, while the same ID cited on any other line still is.
- After G1, `docs/product-research/concept/mrd.md` is frozen; after G2, all of `docs/product-research/**` is. `npu-trace matrix --write` changes a frozen file, so after G2 run it only under an open ECO (`npu-state eco open --paths docs/product-research/requirements/traceability.md ... --reason ...`, opened with the user's approval); otherwise `frozen_intact` fails at the next gate.
- A PRD row that cites only another PR, or a SPEC row that cites a PR instead of a REQ, breaks the chain direction.
- Coverage is not quality: a REQ that cites an MR but does not answer it still passes the tool. The gate reviewer samples for that.

## References

- Phase 1 interface contract, §3 (IDs and trace chain) and §7 (`npu-trace`): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- ISO/IEC/IEEE 29148:2018, Systems and software engineering — Life cycle processes — Requirements engineering (traceability as a requirement attribute): https://www.iso.org/standard/72089.html
