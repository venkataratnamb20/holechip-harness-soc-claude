---
name: gate-review
description: Use when a gate (G0 Kickoff, G1 Concept approval, G2 Spec freeze, G3 Architecture review, G4 Micro-architecture review, G5 RTL freeze) must be checked, reviewed, approved or recorded; when /npu:gate runs in auto, review or approve mode; when the program manager assembles a gate package; or when the gate reviewer scores a checklist item by item with file:line evidence.
---

# Gate review

## Purpose

Decide whether a sub-stage's evidence is good enough to move on, in a way that a stranger can audit. A gate has two halves: automated checks from `config/gates.toml`, run by `npu-gate check`, and human-judgement items that no script can score (for example "differentiators agreed" at G1, "change control configured" at G2, "candidates genuinely different" at G3, "registers reviewed for firmware" at G4 or "RTL quality" and "waiver justification" at G5). The checklists for G0 to G5 are in `${CLAUDE_SKILL_DIR}/references/checklists.md`; this skill holds the modes, the scoring rules and the exact record commands.

**Other SoCs:** the gates, modes and record format are the same; the checklist items say how to read them for a non-NPU product, an IP block, an FPGA or no-build pilot, a non-commercial business model and an automotive project.

## Inputs

- Gate ID: `G0` to `G5` (G6 and later are not built yet; the CLI refuses gates with no checks).
- Mode: `auto`, `review` or `approve`. Default: the gate's mode in `.npu/state.json` (from `config/gates.toml`), `auto` for every gate unless the project changed it.
- Project facts from `npu-state show --json`: product kind (in `CLAUDE.md`), `pilot`, `pdk`, `shuttle`, `tile`, `automotive`, `business_model`, `as_of`.
- Gate definitions: the project's `config/gates.toml` if present, else `${CLAUDE_PLUGIN_ROOT}/config/gates.toml`. Each gate lists `artifacts`, `checks`, `freeze`, `closes` and `next_stage`.
- Evidence: the artifact files the gate lists, plus `npu-gate check G<n> --json`, `npu-trace validate --json`, `npu-trace evidence --json` and `npu-trace matrix --json`; at G3 and G4 also `npu-trace allocation --json`, `npu-perf check --json` (every cited run fresh), `npu-perf runs` and `npu-source check` (the survey's pinned sources); at G5 also `npu-eda runs`, `npu-eda check` (every cited EDA run fresh), `npu-eda show RUN-ID`, `npu-trace allocation` (its VP -> TEST section) and `npu-lint` on the SDC files.
- Checklists: `${CLAUDE_SKILL_DIR}/references/checklists.md`.

## Outputs

| Output | Written by |
| --- | --- |
| The gate's versioned documents (stage documents and the risk register) at `Approved` and the next major version, with a revision row | `npu-gate approve-docs`, run by the main session after a pass decision and before the record |
| Commit `docs(<project>): approve for G<n>`, limited to the project path | the main session, in any git work tree |
| `.npu/gates/G<n>.json` (gate, decision, mode, reviewer, decided_at, checks, notes, `doc_versions`, `git` commit, tag) | `npu-gate record`, run by the main session only |
| Git tag `npu/<project>/G<n>` on the latest commit that touched the project path | `npu-gate record` (in a git work tree; `--no-tag` opts out) |
| Commit `chore(<project>): record G<n>` with the record's `to_commit` files | the main session, after the record |
| `.npu/state.json` gate status, stage move, freeze globs and frozen-file hashes | `npu-gate record` only |
| Verdict block | `npu:gate-reviewer`, returned to the main session |
| Gate package (evidence list, failing checks, owners) | `npu:program-manager`, returned to the main session |

## Procedure

1. **Pick the mode.** Modes rank `auto` < `review` < `approve`. Use the requested mode, else the gate's configured mode. A mode weaker than the configured one needs the user's explicit confirmation in chat; without it, use the configured mode.

   | Mode | Who judges the human items | Record command (main session) |
   | --- | --- | --- |
   | `auto` | G0: nobody (checks only). G1 to G5: the user answers the required items; unattended, nobody (see below) | `npu-gate record G<n> --decision pass --reviewer <auto for G0, else the user's name, or "<role> (unattended)"> --mode auto [--notes ...]`, only when every check passes; otherwise record nothing |
   | `review` | `npu:gate-reviewer` | `npu-gate record G<n> --decision pass\|fail --reviewer gate-reviewer --mode review --notes "<verdict notes>"` |
   | `approve` | `npu:gate-reviewer`, then the user approves | Show the verdict, get an explicit yes, then `npu-gate record G<n> --decision pass --reviewer "<approver>" --mode approve --notes "<verdict notes>; approved by <approver>"` |

   **Unattended runs** (a scheduled run, an example build, a CI job: no user can answer) use auto mode, which then passes on the automated checks only: record `--reviewer "<role> (unattended)"` (for example `"program-manager (unattended)"`) and list every human-judgement item of the gate in `--notes` as "pending human confirmation". Approve mode cannot run unattended. A later attended run confirms the pending items or reopens the gate.

   `npu-gate record` reruns the checks and refuses `pass` while any check fails; the harness asks the user's permission before every record. A pass is approved and committed first (step 5). `--decision waive` needs `--notes` with the reason, and only the user may ask for a waiver. Re-deciding a gate that is not open needs `--reopen --notes "<why>"`, on the user's request only.

2. **Run the automated checks.**

   ```bash
   npu-gate check G<n>
   npu-gate check G<n> --json
   ```

   Each line maps to a check ID in `lib/npu_harness/checks.py` and prints pass or fail with a detail. `frozen_intact` (G1 to G5) fails when a file frozen by an earlier pass changed without an open ECO, whichever tool changed it. `docs_versioned` (G1 to G5) checks every document's control table and revision history. At G3, `sota_survey_valid` and `selection_valid` check the survey and the scored candidate comparison, `kpis_met` the KPI margins against the `kpi_margin_pct` param at the specified operating point (the frozen clock and MAC count), `isa_numerics_mapped` that every data-transforming opcode has a measured golden function, `golden_coverage` that the golden vectors reach the production sizes and check row sums, and `perf_runs_intact` and `golden_model_verified` that every modelled number and the golden model rest on fresh runs of the current engine version; at G4 the micro-architecture checks cover port counterparts and sign-offs, registers, clocks and CDC, power intent and UPF (with the Partition functions powered in their states), block budgets and the verification, DFT and physical-design plans (with the production die fit); at G5 the RTL checks read the latest fresh `npu-eda` run of each kind for the judged target (the `pilot` tile of an open-shuttle pilot, else `production`): the module plan, IP licences, lint and DFT rules with their waivers, the CDC review, the SDC, the generated registers, the Tiny Tapeout tile, the quick-synthesis tile fit at `tile_area_headroom_pct`, the cocotb tests and the comparison with the golden vectors. `automotive_requirements` (G2) passes with "automotive profile off" when off; when on it needs `REQ-SAF-NNN` rows, a `Safety` spec row naming an ASIL and a spec row naming an AEC-Q100 grade.

3. **Score the checklist.** Open the gate's table in `${CLAUDE_SKILL_DIR}/references/checklists.md`. Score every item `pass` or `fail`, each with at least one `path:line` citation (use `grep -n` to find the line). Read each item against the product kind, pilot, business model and as-of date; the table says how. In as-of mode, evidence dated on or before `as_of` satisfies a source item, and a cited source dated after it is a finding.

4. **Decide.** Verdict `pass` only when every automated check and every required item pass. Items marked "automotive" apply only when `automotive` is true; "tile fit" only for a shuttle pilot. At G3 read the survey and selection items (G3-H1 to G3-H5) first: an architecture that was not chosen from a sourced survey and a scored comparison fails the gate however good its KPIs look. At G5 read the RTL itself (G5-H1) and the waivers (G5-H7): green lint and synthesis on stubbed or over-waived RTL fail the gate. Write the notes (under 600 characters) as: what passed, what failed with citations, what is advised.

5. **Approve and commit (main session, pass only).** Run `npu-gate approve-docs G<n> --reviewer "<approver>"` (first with `--dry-run`): it sets the gate's versioned documents to `Approved` at the next major version (`0.x` → `1.0`, `1.y` → `2.0`) with a revision row "Approved for G<n>", covers the risk register at every gate, re-approves at G2 any concept or competition document edited after G1 and at G4 any S4 document not approved at its current version, never edits a frozen file and never commits. Re-run `npu-trace validate` and `npu-gate check G<n>`. Then, whenever the project is inside a git work tree (its own repository or nested, such as `examples/<name>`), run from the project root `git add -- <project path>` and `git commit -m "docs(<project>): approve for G<n>" -- <project path>` with `.` as the project path. `/npu:gate` step 4 has the details.

6. **Record (main session only).** Run the record command for the mode after the user's yes where the mode needs one. After `pass` or `waive`, `npu-gate record` stores the document versions and the commit, appends the gate's freeze globs, hashes the frozen files, moves the stage to `next_stage`, tags the latest commit that touched the project path (warning when it is not HEAD) and prints `to_commit`. Commit those files: `git add -- <to_commit files>` and `git commit -m "chore(<project>): record G<n>" -- <to_commit files>`. Show the user `npu-state show` afterwards; pushing commits and tags is their decision.

## Quality checks

```bash
npu-gate check G0
npu-gate check G1
npu-gate check G2
npu-gate check G3
npu-gate check G4
npu-gate check G5
npu-gate approve-docs G1 --dry-run
npu-trace validate
npu-trace evidence docs/product-research    # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace evidence --strict    # default scope: what the stage can still change (stage-2 documents, risk register, ADRs); frozen files are skipped
npu-trace matrix
npu-trace allocation        # G3, G4: REQ to block, KPI and VP allocation
npu-perf check              # G3: every cited run fresh
npu-source check            # G3: the survey's pinned sources
npu-eda runs                # G5: the EDA runs (lint, sim, synth, dftcheck, ttcheck)
npu-eda check               # G5: every cited EDA run fresh
npu-state show
```

## Pitfalls

- Recording a gate from the gate reviewer or any other subagent bypasses the human loop; only the main session records, after the user's yes where the mode needs one.
- Auto mode on G1 to G4 still needs the required human items; green checks cannot see whether differentiators are agreed, change control is accepted, the survey is complete or the candidates are genuinely different.
- At G3 a KPI that passes only on a stale or hand-edited run is no evidence; `perf_runs_intact` catches stale runs, the reviewer catches optimistic `[tech]` assumptions.
- At G3 and G4 the hardened checks (0.7.0) read form, not truth: `accuracy_evidenced` sees a row and its run, `numerics_valid` a named parameter, `isa_delivered` a mnemonic at a port, `block_budget_valid` a count above a floor, `verification_planned` an S6 row. Whether the run evaluated that workload, the `none:` is true, the operands can reach the block, the count is honest and the test can run on the pilot are the reviewer's items (G3-H10, G3-H11, G4-H2, G4-H6, G4-H7): trace one command end to end, from pin to result, before scoring them.
- A reviewer never accepts a decision record. `adrs_decided` failing means the user has not decided; report the ADRs and return `fail`.
- A fork of the main conversation inherits the authors' reasoning and is not independent; the reviewer must be the named `npu:gate-reviewer` subagent.
- A green automated run is not a pass in review mode; the required human items still need evidence.
- Holding a non-NPU product, an FPGA pilot or a free IP to NPU, shuttle or revenue wording fails good projects; read the items against the project facts.
- Waivers hide debt. Record the reason, the owner and the follow-up risk (`RISK-NNN`) for every waiver.
- After a pass, frozen files are hashed; any change without an open ECO fails `frozen_intact` at the next gate and in `npu-gate ci`. Plan ECOs before the gate, not after.
- Approving documents before the decision, or committing the user's unrelated changes with the gate commit, corrupts the audit trail.
- A record that is not committed leaves a pushed repository with stale `.npu/state.json`; commit the `to_commit` files every time.
- `npu-gate record` moves the stage. Recording the wrong gate ID moves the project; double-check the ID against `npu-state show` first.

## References

- Checklists G0–G5: `${CLAUDE_SKILL_DIR}/references/checklists.md`
- Phase 2 interface contract (§4 tables, §6 G3 and G4 checks and params; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 3 interface contract (§4 tables, §5 EDA runs, §6 G5 checks and params; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
- Phase 1 interface contract §5 to §7 and update 1 §4 to §7 (plugin guidance, not project sources): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md`
- ISO 26262-1:2018 Road vehicles — Functional safety: https://www.iso.org/standard/68383.html
- Automotive Electronics Council, AEC-Q100 "Failure Mechanism Based Stress Test Qualification for Integrated Circuits" (temperature grades), published on the AEC documents page
- OpenTitan development stages (sign-off checklists as gate model): https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/303543449838578c1e95b3ef6ef7afdef411142d/doc/project_governance/development_stages.md
