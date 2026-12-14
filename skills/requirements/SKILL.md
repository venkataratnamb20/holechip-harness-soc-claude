---
name: requirements
description: Use when the user runs /npu:requirements to start or resume S3, requirements and target spec sheet - MRD to PRD to system requirements spec with REQ IDs, the PPA budget, power states and interfaces, the target spec sheet and the traceability matrix. Needs G1 passed. Ends with the G2 check. User-invoked only.
argument-hint: "[--from mrd] [focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-trace validate *) Bash(npu-trace matrix) Bash(npu-trace matrix --json) Bash(npu-trace matrix --write) Bash(npu-gate check *)
---

# /npu:requirements — S3 requirements and target spec sheet

## Purpose

Turn the approved concept into a specification that later stages can design and verify against: product requirements, system requirements with `REQ-<AREA>-NNN` IDs in ISO/IEC/IEEE 29148 style, a PPA budget that adds up, power-state and interface specs that take their numbers from that budget, a target spec sheet whose every row traces to a requirement, and a complete trace matrix. S3 ends at gate G2 Spec freeze. Lead subagent: `npu:requirements-engineer`; accountable and owner of the PPA budget and spec-sheet numbers: `npu:chief-architect`.

**Other SoCs:** same files, IDs and areas. The `NUM` area and the Numerics category apply only when the SoC computes in reduced, mixed or custom number formats (ML accelerators, DSPs, fixed-point datapaths); otherwise drop them and put operand or datapath widths under `PERF` and Compute.

## Inputs

- Arguments: `$ARGUMENTS` (`--from mrd` is the default source; free text adds focus, for example "pilot tile only").
- `.npu/state.json` via `npu-state show --json`: profile, PDK, pilot, business model, `as_of`, frozen paths, open ECOs.
- Frozen and read-only: `docs/product-research/concept/mrd.md`. Also read: `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/concept/nre-cost-model.md`, `docs/product-research/concept/business-case.md`, `docs/product-research/competition/scorecard.md`, `docs/product-research/competition/competitive-brief.md`.

## Outputs

| Order | Path | Skill | Owner | Machine table |
| --- | --- | --- | --- | --- |
| 1 | `docs/product-research/requirements/prd.md` | prd-writer | requirements-engineer | PRD table |
| 2 | `docs/product-research/requirements/srs.md` | system-requirements-spec | requirements-engineer | SRS table |
| 3 | `docs/product-research/requirements/ppa-budget.md` | ppa-budget | chief-architect | Budget table |
| 4 | `docs/product-research/requirements/power-states.md` | power-state-spec | requirements-engineer | Power-state table |
| 4 | `docs/product-research/requirements/interfaces.md` | interface-spec | requirements-engineer | Interface table |
| 5 | `docs/product-research/requirements/target-spec-sheet.md` | target-spec-sheet | chief-architect | Spec table with a `Target` header block |
| 6 | `docs/product-research/requirements/traceability.md` | `npu-trace matrix --write` | requirements-engineer | generated |
| any | `docs/decisions/ADR-NNNN-<slug>.md` | decision-record | chief-architect | none |
| if needed | `docs/product-research/concept/workload-catalogue.md` (back-propagated target changes) | nlp-workload-catalogue | product-manager | Workload table |

Every Markdown file above except the generated `traceability.md` also carries the document control table and a revision history (`docs_versioned`, checked at G2).

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/npu:init`.

2. **Check the entry gate.** Run `npu-state begin S3 --command /npu:requirements`. A rerun of an interrupted `/npu:requirements` resumes. If it refuses, show the reason and stop: S3 needs G1 passed (`/npu:compete`, then `/npu:gate G1`); a different active command must finish or be ended (`npu-state end`) first; after G2, S3 is closed and `docs/product-research/requirements/**` changes only through an ECO the user approves.

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result; if one runs in the background, continue only when its report arrives, and do not write its files yourself meanwhile. Common rules for every brief: exact contract §4 headers; every Markdown document starts with its H1 and the control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-PR-<FILE>` as described in `CLAUDE.md`, version `0.x`, status `Draft`) and ends with `## Revision history` (`| Version | Date | Author | Change |`, a row matching the version); raise the minor version and add a row on every substantive change; IDs per contract §3; every number tagged `[S#]` (in `## Sources`) or `[A#]` (in `## Assumptions`); no `TBD`, `TBC`, `TODO`, `XXX` or lone `?`; run `npu-trace validate <file>` after each file; never run `npu-gate record`, `npu-state begin`/`end` or `npu-state eco`; never write under `.npu/`; the MRD is read only; in as-of mode, only sources dated on or before `as_of`.
   1. **`npu:requirements-engineer`** (`subagent_type: "npu:requirements-engineer"`). Brief: user arguments "$ARGUMENTS"; when state `automotive` is true, add `REQ-SAF-NNN` rows (safety goals, ASIL per goal, SPFM and LFM targets, FTTI) and a mission-profile requirement for the AEC-Q100 grade; write `prd.md` (every `Must` MR covered), then `srs.md` (every row with "shall", owner, priority, measurable acceptance criterion, verification, status `Draft` or `Proposed`; the `REQ-PWR`, `REQ-AREA`, `REQ-PERF` and `REQ-MEM` caps that the budget will split). Report requirement counts by area and priority, uncovered MRs, and questions for the chief architect.
   2. **`npu:chief-architect`** (`subagent_type: "npu:chief-architect"`). Brief: from `srs.md`, the workload catalogue, the NRE model and the scorecard, write `ppa-budget.md` (with a pilot area tree for a shuttle pilot: estimate mode → die-area estimate at the planned utilisation and the smallest tile configuration and slot count that fit; fixed mode → root equal to the fixed area, a ranked fit plan with estimated savings and an ADR for the choice): root budgets from the SRS caps, block budgets that sum to their parents within margin (arithmetic shown), including the active, idle and retention power and the memory sizes and bandwidths that power states and interfaces will need. Record ADRs for pilot form and PDK, numerics (when `NUM` applies) and host interface if they do not exist. Report the budget roots and leaf numbers the next step must use.
   3. **`npu:requirements-engineer`** again. Brief: write `power-states.md` and `interfaces.md`, taking power, latency, memory size and bandwidth numbers from `ppa-budget.md` (cite the budget row and re-list its source in this file), each row linked to a `REQ-`. If a needed number is not in the budget, ask the chief architect rather than inventing it.
   4. **`npu:chief-architect`** again. Brief: write `target-spec-sheet.md` (when automotive: a `Safety` row naming the ASIL and a row naming the AEC-Q100 grade; for a shuttle pilot: the tile configuration and slots) (header block: product, revision, date, status `Target`; every row with `REQ-` IDs, basis and confidence; pilot and production scope kept apart; no number that is not already in the SRS, budget, power-state or interface files). Record its own sign-off as a dated line in the spec-sheet header. Report `Must` REQs without a spec row and numbers that rest only on assumptions.
   5. **Back-propagate.** If S3 changed a workload target (for example a sequence length, batch, throughput or accuracy goal in `WL-` rows): delegate to `npu:product-manager` to update `docs/product-research/concept/workload-catalogue.md` (not frozen until G2) and to `npu:chief-architect` to record an ADR naming the old and new value and why. If an `MR-` row in the frozen MRD must change, do not edit it: tell the user an ECO is needed and, only with their approval, run `npu-state eco open --paths docs/product-research/concept/mrd.md --reason "<why>"` (the harness asks them to confirm); after the edit, `npu-state eco close ECO-NNN`.
   6. **`npu:requirements-engineer`** again: run `npu-trace matrix`, fix dangling references, uncovered MRs and orphan SPEC rows with the owners' files (ask the chief architect for spec rows), then `npu-trace matrix --write`. Set SRS rows that the chief architect has accepted to `Approved`.

4. **Validate.**

   ```bash
   npu-trace validate docs/product-research/requirements/prd.md docs/product-research/requirements/srs.md docs/product-research/requirements/ppa-budget.md docs/product-research/requirements/power-states.md docs/product-research/requirements/interfaces.md docs/product-research/requirements/target-spec-sheet.md
   npu-trace matrix --write
   npu-gate check G2
   ```

   If anything is red, send each failing line to its owner (PRD, SRS, interfaces, power states, trace: requirements engineer; budget, spec sheet: chief architect; workload catalogue: product manager) and re-run, at most three rounds; then report what is still red. `budget_valid` checks the budget sums; `frozen_intact` fails if a frozen file (the MRD) changed without an open ECO.

5. **Close.** Run `npu-state end`. Tell the user: files written; requirement counts by area and priority; spec rows by confidence; ADRs created; any back-propagated workload change or ECO; the `npu-trace matrix` and `npu-gate check G2` results; the assumptions they should confirm. Then suggest `/npu:gate G2` (default `auto`: they answer the human-judgement items, including change control, because G2 freezes `docs/product-research/**`; the documents are then approved, committed and tagged) or `/npu:gate G2 --mode review` for an independent review first.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate
npu-trace matrix
npu-trace matrix --write
npu-gate check G2
grep -n 'Status' docs/product-research/requirements/target-spec-sheet.md | head -n 5     # header says Target, not Datasheet
```

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- Writing power states or interfaces before the budget forces invented power and memory numbers; keep the order PRD → SRS → budget → power states and interfaces → spec sheet → matrix.
- Pilot numbers (open PDK, FPGA board) and production targets differ a lot; mixing them in one row makes both wrong. Put the scope in Conditions.
- Acceptance criteria like "fast enough" fail the SRS check; each needs a number, a comparison or "pass".
- A target changed in S3 but not in the workload catalogue leaves S1 and S3 disagreeing; back-propagate before G2, while `docs/product-research/concept/**` is still open (except the MRD).
- `traceability.md` is generated; hand edits are lost and hide real gaps.
- After G2 even small fixes need an ECO, so finish the review before recording the gate.

## References

- Phase 1 interface contract (§2, §3, §4, §6, §10; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- ISO/IEC/IEEE 29148:2018 requirements engineering: https://www.iso.org/standard/72089.html
