# Phase 1 build contract: product research (S0–S3, G0–G2)

This file fixes the interfaces every Phase 1 component must follow, so skills, commands, subagents, hooks and CLIs written in parallel fit together. [PLAN.md](../PLAN.md) says *what* the harness does; this file says *exactly how* the Phase 1 parts connect. If something here conflicts with PLAN.md, this file wins for Phase 1.

Main stage 1 (product research) covers four sub-stages and three gates:

| Sub-stage | Command | Lead subagent | Exit gate |
| --- | --- | --- | --- |
| S0 Harness & program setup | `/npu:init` | `cad-engineer` | G0 Kickoff |
| S1 Concept & business case (ideation, market, workloads, NRE) | `/npu:concept` | `product-manager` | judged at G1 |
| S2 Competitor analysis | `/npu:compete` | `competitive-analyst` | G1 Concept approval |
| S3 Requirements and target spec sheet | `/npu:requirements` | `requirements-engineer` | G2 Spec freeze |

## 1. Repository layout (the repo root is the plugin root)

```text
.claude-plugin/plugin.json      # name: npu
agents/<name>.md                # subagents
skills/<name>/SKILL.md          # capability skills and command skills
skills/<name>/templates/        # artifact templates owned by that skill
skills/<name>/references/       # long reference material (optional)
skills/<name>/scripts/          # helper scripts (Python, stdlib only)
hooks/hooks.json
bin/npu-state  bin/npu-gate  bin/npu-guard  bin/npu-trace   # Python launchers
lib/npu_harness/*.py            # shared library, stdlib only, Python >= 3.11
config/gates.toml               # default gate definitions
schemas/*.schema.json           # JSON Schemas (documentation and validation)
evals/socs/<soc-id>/            # eval corpus: brief.md, ground_truth.toml
evals/runs/round<N>/<soc-id>/   # one mini project per SoC per evaluation round
evals/reports/phase1/           # report, audit and per-round summaries
evals/score_phase1.py           # scorer
evals/aggregate_phase1.py       # summary across the runs of one round
scripts/plugin_health.py        # plugin self-check
tests/                          # pytest suite: unit/, guard/, cli/, integration/, plugin/, skills/, evals/, fixtures/
pyproject.toml                  # ruff and pytest settings (dev only)
docs/                           # plan, research, this contract
```

Templates live with the skill that owns them (`${CLAUDE_SKILL_DIR}/templates/...`), not in a top-level `templates/` folder. This keeps each skill self-contained.

## 2. Project artifact layout (inside the user's chip project)

`/npu:init` creates the project. Every Phase 1 artifact has one fixed path:

| Path | Written by (skill) | Sub-stage | Machine table |
| --- | --- | --- | --- |
| `.npu/state.json` | `npu-state` CLI | S0 | JSON (§5) |
| `.npu/gates/G<n>.json` | `npu-gate record` | any | JSON (§5) |
| `CLAUDE.md` | `harness-setup` | S0 | none |
| `config/toolchain.lock` | `npu-state doctor --write-lock` | S0 | TOML |
| `docs/program/risk-register.md` | `risk-register` | any | Risk table |
| `docs/decisions/ADR-NNNN-<slug>.md` | `decision-record` | any | none |
| `docs/research/<slug>.md` | `/npu:research` | any | none |
| `docs/business/ideation.md` | `product-ideation` | S1 | Idea table |
| `docs/business/market-sizing.md` | `market-sizing` | S1 | none (evidence-tagged numbers) |
| `docs/business/workload-catalogue.md` | `nlp-workload-catalogue` | S1 | Workload table |
| `docs/business/nre-cost-model.md` | `nre-cost-model` (+ `shuttle-selection`) | S1 | none |
| `docs/business/business-case.md` | `business-case` | S1 | none |
| `docs/business/market-model.toml` | `market-sizing` (input to `scripts/market_model.py`) | S1 | TOML |
| `docs/business/nre-inputs.toml` | `nre-cost-model` (input to `scripts/nre_model.py`) | S1 | TOML |
| `docs/business/shuttle-scores.toml` | `shuttle-selection` (input to `scripts/score_options.py`) | S1 | TOML |
| `docs/business/mrd.md` | `mrd-writer` | S1–S2 | MRD table |
| `docs/competition/competitors.md` | `datasheet-mining` | S2 | Competitor table |
| `docs/competition/benchmarks.md` | `benchmark-normalization` | S2 | Benchmark table |
| `docs/competition/scorecard.md` | `competitor-scorecard` | S2 | Scorecard table |
| `docs/competition/competitive-brief.md` | `competitor-scorecard` | S2 | none |
| `docs/requirements/prd.md` | `prd-writer` | S3 | PRD table |
| `docs/requirements/srs.md` | `system-requirements-spec` | S3 | SRS table |
| `docs/requirements/ppa-budget.md` | `ppa-budget` | S3 | Budget table |
| `docs/requirements/power-states.md` | `power-state-spec` | S3 | Power-state table |
| `docs/requirements/interfaces.md` | `interface-spec` | S3 | Interface table |
| `docs/requirements/target-spec-sheet.md` | `target-spec-sheet` | S3 | Spec table |
| `docs/requirements/traceability.md` | `npu-trace matrix --write` | S3 | generated |

## 3. IDs and the trace chain

| Prefix | Meaning | Defined in | Example |
| --- | --- | --- | --- |
| `IDEA-NN` | Product idea candidate | ideation.md | `IDEA-03` |
| `WL-NN` | Reference workload | workload-catalogue.md | `WL-02` |
| `MR-NNN` | Market requirement | mrd.md | `MR-007` |
| `COMP-<slug>` | Competitor product | competitors.md | `COMP-hailo-10h` |
| `BM-NN` | Normalised benchmark row | benchmarks.md | `BM-04` |
| `PR-NNN` | Product requirement | prd.md | `PR-012` |
| `REQ-<AREA>-NNN` | System requirement | srs.md | `REQ-PERF-003` |
| `SPEC-NNN` | Target spec-sheet row | target-spec-sheet.md | `SPEC-021` |
| `RISK-NNN` | Risk | risk-register.md | `RISK-004` |
| `ADR-NNNN` | Decision record | docs/decisions/ | `ADR-0002` |

`<AREA>` is one of: `PERF`, `PWR`, `AREA`, `MEM`, `NUM`, `IF`, `SW`, `SEC`, `PKG`, `REL`, `DBG`, `CLK`, `PROC`.

The trace chain runs upward: `SPEC.Req → REQ`, `REQ.Source → PR or MR`, `PR.Source → MR`. A `Source` or `Req` cell may hold several IDs separated by commas. `npu-trace matrix` checks that every reference resolves, every `MR` is covered by at least one `PR` or `REQ`, and every `REQ` with priority `Must` appears in at least one `SPEC` row or has `Verification` other than `Test` (warning only).

## 4. Machine tables (exact headers, exact column order)

A machine table is a GitHub pipe table whose header row matches one of the headers below exactly (cell text trimmed, case-sensitive). A file may hold several tables with the same header (for example one per area); the parser concatenates them. Prose, other tables and code blocks are ignored. Cells must not contain `TBD`, `TBC`, `TODO`, `XXX` or a lone `?` (case-insensitive) in any machine table.

**Idea table** (ideation.md)
`| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |`
- Value, Feasibility, Differentiation: integers 1–5. Score: number (product or weighted mean, stated in the doc). Decision: `Pursue`, `Park` or `Drop`. At least one `Pursue`.

**Workload table** (workload-catalogue.md)
`| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |`

**MRD table** (mrd.md)
`| ID | Need | Segment | Priority | Evidence |`
- Priority: `Must`, `Should` or `Could`. Evidence: a source tag like `[S3]`, a `COMP-` ID, a `WL-` ID or an `IDEA-` ID; never empty.
- mrd.md must also contain a heading `## Differentiators` followed by at least three bullet points (G1 check).

**Competitor table** (competitors.md)
`| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |`
- Source: URL or `[S#]` tag; required. Confidence: `High`, `Medium` or `Low`. Use `n/a` (not blank) for unknown values.

**Benchmark table** (benchmarks.md)
`| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |`

**Scorecard table** (scorecard.md)
`| Criterion | Weight | <product columns...> |`
- First two headers are exactly `Criterion` and `Weight`; the remaining headers are `COMP-` IDs plus `OURS` for our target. Weights are decimals summing to 1.00 ± 0.01. Scores are 0–10. The scorecard file also holds a `## Weighted totals` section.

**PRD table** (prd.md)
`| ID | Requirement | Source | Priority | Acceptance criterion |`

**SRS table** (srs.md)
`| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |`
- ID matches `REQ-<AREA>-NNN`, unique across the file.
- Requirement contains the word `shall`.
- Owner is a subagent name from §8 (for example `chief-architect`).
- Priority: `Must`, `Should` or `Could`.
- Verification: `Test`, `Analysis`, `Inspection`, `Demonstration` or `Simulation` (ISO/IEC/IEEE 29148 methods plus simulation).
- Status: `Draft`, `Proposed`, `Approved` or `Frozen`.
- Acceptance criterion is measurable: it contains a number, a comparison (`>=`, `<=`, `<`, `>`, `=`, `±`) or the word `pass`.

**Budget table** (ppa-budget.md)
`| Block | Metric | Budget | Unit | Margin | Parent | Req |`
- Metric is written `<Quantity> (pilot|production)`, for example `Power (production)`. The root row's Parent is `—`. Margin is absolute (same unit) or a percentage. Only additive metrics are budgeted. G2 check `budget_valid`: children sum ≤ parent budget − margin, per metric.

**Pilot and production rows.** SRS Titles start with `[Pilot]`, `[Prod]` or `[Both]`. Production `SPEC` IDs use 001–499 and pilot IDs 501–999.

**Power-state table** (power-states.md)
`| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |`

**Interface table** (interfaces.md)
`| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |`

**Spec table** (target-spec-sheet.md)
`| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |`
- Category is one of: `Compute`, `Numerics`, `Memory`, `Interfaces`, `Power`, `Thermal`, `Process`, `Package`, `Area`, `Clock`, `Software`, `Security`, `Reliability`, `Debug`.
- At least one of Min, Typ, Max is non-empty; empty cells are written `—`. Qualitative values (for example `PCIe Gen4 x4`) go in Typ with Unit `—`.
- Req: one or more `REQ-` IDs. Basis: `[S#]` source, `[A#]` assumption, `WL-` or `COMP-` ID. Confidence: `High`, `Medium` or `Low`.
- The file starts with a header block naming the product, revision, date and status (`Target`, not `Datasheet`).

**Risk table** (risk-register.md)
`| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |`
- Likelihood and Impact: integers 1–5. Status: `Open`, `Mitigating`, `Closed`.

**Evidence tags.** Every number in a Phase 1 document carries a tag: `[S#]` for a cited source listed in a `## Sources` section of that file, or `[A#]` for an assumption listed in a `## Assumptions` section. A number with neither tag is a defect that the reviewer flags.

## 5. State and gate records

`.npu/state.json` (schema: `schemas/state.schema.json`):

```json
{
  "schema_version": 1,
  "project": "my-npu",
  "profile": "edge",
  "pdk": "ihp-sg13g2",
  "flow": "open",
  "as_of": "2026-12-14",
  "pilot": "open-shuttle",
  "business_model": "commercial",
  "stage": "S1",
  "active": null,
  "gates": {
    "G0": {"status": "passed", "mode": "review", "decided_at": "2026-12-14T10:00:00Z", "record": ".npu/gates/G0.json", "frozen_digest": "5fbc40b9…a2711a"},
    "G1": {"status": "open", "mode": "review", "decided_at": null, "record": null}
  },
  "frozen": [],
  "eco": []
}
```

- `profile`: `edge`, `client`, `datacenter` or `embedded`. `pdk`: `ihp-sg13g2`, `gf180mcu`, `sky130`, `other` or `none`. `flow`: `open`.
- `as_of` (optional): the concept date `YYYY-MM-DD` that research is pinned to; `npu-state init` defaults it to today. `pilot` (optional): `open-shuttle`, `fpga`, `commercial-shuttle` or `none`; default `open-shuttle`. `business_model` (optional): `commercial`, `open-source`, `academic` or `internal`; default `commercial`. State files written before these fields existed stay valid; the defaults apply on read (`as_of` reads as `null`).
- `stage`: current sub-stage `S0`…`S16`. `active`: `null` or `{"stage": "S1", "command": "/npu:concept", "started_at": "..."}` while a stage command runs.
- `gates.*.status`: `open`, `passed`, `failed` or `waived`. `mode`: `auto`, `review` or `approve`. A gate that is `passed` or `waived` must have `.npu/gates/G<n>.json` that matches the gate-record schema and records the matching decision (`pass` or `waive`); `state_valid` fails otherwise.
- `gates.*.frozen_digest` (optional, 64 hex): SHA-256 of the record's `freeze` list and `frozen_hashes` map (canonical JSON: sorted keys, no spaces). `npu-gate record` writes it on pass or waive, and `npu-state eco close` updates it when it re-hashes. `state_valid` fails when a record with a `freeze` field, or a gate with a stored digest, disagrees, so a hand-edited hash list shows up. Records and states written before round 2 (no `freeze`, no digest) stay valid. This is **tamper evidence, not a security boundary**: whoever can write both files can make them agree. The guard and these checks are guard rails against mistakes and shortcuts.
- `frozen`: glob patterns relative to the project root. `eco`: list of `{"id": "ECO-001", "paths": ["docs/requirements/srs.md"], "status": "open|closed", "reason": "..."}`; paths are stored project-relative (POSIX), never absolute.
- `.npu/**` and `config/gates.toml` are written only by the npu CLIs. The guard denies Write, Edit, NotebookEdit and Bash changes to them (case-insensitively).
- `.npu/logs/state-changes.jsonl`: one JSON line per `npu-state set` (`{"at", "command": "set", "changes": {"pdk": [old, new], …}}`). The harness-setup template git-ignores `.npu/logs/`, so this log is local; the change itself is in `state.json`.

`.npu/gates/G<n>.json` (schema: `schemas/gate-record.schema.json`): `{"gate","decision","mode","reviewer","decided_at","checks":[{"id","passed","detail"}],"notes","freeze","frozen_hashes"}`, plus `"reopened_from"` when a closed gate was re-decided. `freeze` holds the gate's freeze globs on a pass or waive (empty for `fail`). `frozen_hashes` maps every existing file matched by those globs, at the moment of the decision, to its SHA-256. Its keys are the **manifest** of frozen files: a file added later under a frozen glob fails `frozen_intact` unless an open ECO lists it. Closing an ECO re-hashes the files it covered and adds new covered files to the manifest, so approved changes do not trip `frozen_intact`.

## 6. Gate definitions (`config/gates.toml`)

The plugin's `config/gates.toml` holds the defaults. A project may add its own `config/gates.toml`, but it may only **tighten** them: for each gate the effective `artifacts`, `checks` and `freeze` lists are the union of the plugin's and the project's (plugin order first), the stricter `mode` wins (`auto` < `review` < `approve`), `name` may change, and `closes` and `next_stage` may not (a change is a load error). A check ID that is not in the registry is a load error.

```toml
[G0]
name = "Kickoff"
closes = "S0"
next_stage = "S1"
mode = "review"
artifacts = [".npu/state.json", "CLAUDE.md", "config/toolchain.lock"]
checks = ["artifacts_exist", "state_valid", "toolchain_lock"]
freeze = []
```

| Gate | closes | next_stage | Required artifacts | Checks | Freeze after pass |
| --- | --- | --- | --- | --- | --- |
| G0 Kickoff | S0 | S1 | state.json, CLAUDE.md, config/toolchain.lock | `artifacts_exist`, `state_valid`, `toolchain_lock` | — |
| G1 Concept approval | S2 | S3 | ideation.md, market-sizing.md, workload-catalogue.md, nre-cost-model.md, business-case.md, mrd.md, competitors.md, benchmarks.md, scorecard.md, competitive-brief.md | `artifacts_exist`, `state_valid`, `ideas_valid`, `workloads_valid`, `mrd_valid`, `mrd_differentiators`, `competitors_valid`, `scorecard_valid`, `business_case_refreshed` (advisory), `frozen_intact`, `no_placeholders` | `docs/business/mrd.md` |
| G2 Spec freeze | S3 | S4 | prd.md, srs.md, ppa-budget.md, power-states.md, interfaces.md, target-spec-sheet.md, traceability.md | `artifacts_exist`, `state_valid`, `prd_valid`, `srs_valid`, `spec_valid`, `budget_valid`, `trace_complete`, `frozen_intact`, `no_placeholders` | `docs/requirements/**`, `docs/business/**` |

- `state_valid` runs at every built gate (G0, G1, G2). It checks the schema, a record for every passed or waived gate with the matching decision, the record schema, and the `frozen_digest` (section 5). `npu-gate record` and `npu-state begin` run the same record check first, so a hand-edited state cannot begin S3 or pass G2.
- `frozen_intact`: every file hashed in a gate record (`frozen_hashes`) is unchanged on disk, and no file has been added under a gate's freeze globs since the decision, unless an open ECO lists it. It catches frozen files changed by any route, including Bash commands the guard's heuristics miss. Records without `freeze` (written before round 2) use the state's `frozen` globs.
- **Advisory checks** never fail a gate: a miss is reported as a passing result whose detail starts with `warning:`. `business_case_refreshed` (advisory) looks for a `## S2 refresh` heading in `business-case.md`. It also reads the scorecard, so `--partial S1` skips it. It is advisory because none of the six evals/runs projects has that heading yet.
- `no_placeholders` flags `TBD`, `TBC`, `TODO`, `XXX` (any case), `<placeholder>`, `(placeholder)`, `{{` and a lone `?` table cell, and the template sample markers: the upper-case token `EXAMPLE`, `(example …)`, `(…, example)` and a table cell that is exactly `example`. Ordinary prose such as "the MLPerf example workload" is not a marker.
- **Stub gates.** G3–G12 exist with `name`, `closes`, `next_stage` and `mode`, but no artifacts or checks, so `npu-state init` lists every gate. A gate without checks is *not built*: `npu-gate check` and `record` refuse it, `npu-state begin` refuses the stages it would judge (S4 and later), and after G2 passes `npu-state context` says "Main stage 1 (product research) complete; stage 2 is not built yet".

S1 has no gate of its own; `/npu:concept` ends with `npu-gate check G1 --partial S1`, which runs only the checks whose artifacts belong to S1 (ideation, market, workloads, NRE, business case, MRD).

Check IDs are implemented in `lib/npu_harness/checks.py`; each returns `(passed: bool, detail: str)`. A file that exists but cannot be read is reported as `unreadable: <reason>`, not as missing.

## 7. CLI interfaces (`bin/`)

All CLIs: `--project-dir DIR` (default: `$CLAUDE_PROJECT_DIR`, else the nearest folder at or above the current directory, or the hook's `cwd`, that holds `.npu/state.json`); `--json` for machine output where listed; exit 0 on success, 1 on a failed check or refused action, 2 on usage error (including a malformed stage, date, project name or enum value). Every `--hook` mode reads the hook JSON from stdin, **exits 0 silently when `.npu/state.json` does not exist** (the plugin is installed globally, so its hooks fire in non-chip projects too), and never crashes on malformed input (it exits 0 and writes the problem to stderr). Under a `python3` older than 3.11 the launchers exit 0 in hook mode, and a SessionStart hook prints a `systemMessage` that the npu hooks are inactive. A closed stdout (for example `| head`) ends every CLI silently (nothing on stderr) with exit code 141. That is 128 + SIGPIPE, the code a shell reports for a process killed by SIGPIPE.

| Command | Behaviour |
| --- | --- |
| `npu-state init --project NAME [--profile edge\|client\|datacenter\|embedded] [--pdk ihp-sg13g2\|gf180mcu\|sky130\|other\|none] [--flow open] [--as-of YYYY-MM-DD] [--pilot open-shuttle\|fpga\|commercial-shuttle\|none] [--business-model commercial\|open-source\|academic\|internal] [--force]` | Create `.npu/` (state.json, gates/, eco/, logs/) with G0–G12 open and stage S0; `--as-of` defaults to today. NAME is 1–64 letters, digits, `.`, `_` or `-`, starting with a letter or digit. The new state is checked against its schema before it is written. Refuse to overwrite without `--force`. |
| `npu-state show [--json]` | Print project, profile, PDK, flow, as-of date, pilot, business model, stage, active command, gate statuses, frozen globs and open ECOs. |
| `npu-state context [--hook]` | Print a short context block (≤ 2,000 characters): project, stage, as-of date, pilot and business model, next gate, missing artifacts and failing checks for that gate, frozen files changed without an ECO, frozen paths. After G2 passes it says main stage 1 is complete and stage 2 is not built yet. In `--hook` mode for SessionStart (`startup`, `resume`, `clear`, `compact`) print `hookSpecificOutput.additionalContext` plus absolute `watchPaths` for `.npu/state.json` and `config/gates.toml`. FileChanged cannot inject context (Claude Code reads only `watchPaths` and `systemMessage` from it), so for FileChanged it prints a one-line `systemMessage` only. |
| `npu-state begin S1 --command /npu:concept` | Set `active`. Refuse (exit 1) in any of these cases: <br>• a passed or waived gate's record is missing or invalid, records another decision, or disagrees with its `frozen_digest` ("cannot begin S3: G0 is passed but .npu/gates/G0.json is missing"); <br>• the entry gate for that sub-stage is not passed (S1 needs G0, S2 needs G0, S3 needs G1); <br>• the stage's exit gate has already passed (the stage is closed); <br>• the stage is not built (S4 and later in this version); <br>• a different command is active. Re-running the active command resumes it. |
| `npu-state set [--pdk P] [--pilot P] [--business-model M] [--as-of YYYY-MM-DD] [--profile P]` | Amend the concept's fixed choices after `init`, for example when shuttle selection recommends another PDK. <br>• Give at least one flag (else exit 2); values are checked as in `init`. <br>• Allowed only while G1 is open or failed. Once G1 is passed or waived it is refused (exit 1), with advice to have the user reopen G1 (`npu-gate record G1 --reopen --cascade --notes …`). We chose refusal over an ECO because ECOs cover frozen files, not state fields. <br>• Prints `field: old -> new` and appends the change to `.npu/logs/state-changes.jsonl`. When the values are already set it prints "Nothing changed" and logs nothing. <br>• Needs the user's approval: the Bash guard answers `ask`. |
| `npu-state end` | Clear `active`. |
| `npu-state eco open --paths P [P ...] --reason TEXT` / `npu-state eco close ECO-NNN` | Open or close an ECO that unlocks frozen paths. `--path P` is a repeatable alias of `--paths`. Paths are normalised to project-relative POSIX paths (relative paths are read from the project root); a path outside the project is refused. Closing re-hashes the files the ECO covered into the gate records, adds new covered files to the manifest, and updates the gates' `frozen_digest`. Both need the user's approval: the Bash guard answers `ask`. |
| `npu-state doctor [--pilot P] [--write-lock] [--json]` | Check Python ≥ 3.11, git, and the optional tools of the pilot's tool profile. The first line names the profile: `Tool profile: <profile> (pilot <pilot>)`. <br>• `asic-shuttle` (pilot `open-shuttle`, `commercial-shuttle` or `none`): docker, verilator, yosys, klayout, openroad. <br>• `fpga` (pilot `fpga`): docker, verilator, yosys, nextpnr-ecp5, nextpnr-ice40, openFPGALoader, icepack. <br>Missing optional tools are warnings. The pilot comes from `--pilot`, else the state, else `open-shuttle`. `--json` adds `profile` and `pilot`. `--write-lock` writes `config/toolchain.lock` with the versions found and the `profile`. |
| `npu-gate check G1 [--partial S1] [--json]` | Run the gate's checks; print one line per check with ✓/✗ and detail; exit 1 if any fail. A gate without checks is refused: "G3 is not built in this plugin version" (exit 1). |
| `npu-gate record G1 --decision pass\|fail\|waive --reviewer NAME [--mode review] [--notes TEXT] [--reopen [--cascade]]` | Re-run checks, write `.npu/gates/G1.json`, update state. <br>• Refused (exit 1) first when another passed or waived gate's record is missing or invalid, records another decision, or disagrees with its `frozen_digest` ("cannot record G2: …"). The gate being re-decided does not count, nor do gates that `--cascade` reopens, so a lost record is restored by re-deciding that gate. <br>• `pass` is refused while any check fails or before the earlier gates pass. <br>• `waive` requires `--notes`. <br>• A `--mode` weaker than the configured one (`auto` < `review` < `approve`) requires `--notes`. <br>• A gate that is not open can be re-decided only with `--reopen --notes TEXT`; the record keeps `reopened_from`. If later gates are already decided, `--reopen` is also refused unless `--cascade` is given. `--cascade` sets those gates back to `open`, keeps their record files as history until they are re-decided, and prints `Reopened by --cascade: G2 (was passed).` <br>• On pass or waive: store `freeze` and `frozen_hashes`, store `frozen_digest` in the state, append the gate's freeze globs and move `stage` to `next_stage`. <br>• A gate without checks is refused. |
| `npu-gate exit-check --hook` | Stop hook. Exit 0 if `stop_hook_active` is true or `active` is null. Otherwise run the checks of the gate that the active sub-stage feeds (S1 → `G1 --partial S1`, S2 → G1, S3 → G2, S0 → G0); if any fail, print `{"decision": "block", "reason": "<failing checks and missing files>"}`. |
| `npu-guard --hook` | PreToolUse for `Write\|Edit\|NotebookEdit` and for `Bash`. Glob matching ignores case (both sides are casefolded).<br>**Write/Edit/NotebookEdit:** read `tool_input.file_path` (or `notebook_path`). Always deny `.npu/**` and `config/gates.toml` ("project state changes only through npu-state/npu-gate; ask the user"). Deny a path that matches a `frozen` glob unless an open ECO lists it, telling Claude to ask the user to approve an ECO.<br>**Bash, how it reads a command:** read `tool_input.command` and analyse it with `lib/npu_harness/shellguard.py`. • A Bash-like lexer: quotes, `$'…'`, escapes and comments; here-documents (read as data) and here-strings; `$(…)`, backticks and process substitutions, also inside double quotes and unquoted here-documents. • Variables (`NAME=value`, `export`, `$PWD`, `$HOME`) and `cd`/`pushd`/`popd`. • Wrappers: `sudo`, `doas`, `env -C/-S`, `timeout`, `nice`, `ionice`, `nohup`, `command`, `exec`, `time`, `stdbuf`, `xargs`, `chronic`, `setsid`, `unbuffer`, `flock`, `watch`, `su -c`, `runuser`, `script -c`, `busybox` and shell keywords. • Recursion into `bash\|sh\|zsh -c` (any option cluster holding `c`), shells reading stdin, and `eval`.<br>**Bash, ask:** for `npu-gate record`, `npu-state eco open\|close`, `npu-state set` and `npu-state init --force`, however they are started: through wrappers, `bash -c`, `eval`, `xargs` or variables; as `python3 -m npu_harness.cli_gate\|cli_state`; from `python3 -c` text that calls them; or by direct `bin/` paths.<br>**Bash, deny (direct writes):** a command that would write, move or delete one of these: a protected or frozen path; a folder holding one; the project root (`.`, `./`, its absolute path, `../<root>`); or a folder holding the root. The guard catches this through: • redirection, `tee`, `sed -i`/`--in-place[=SUF]`, `perl -i`, `ruby -i`, `awk -i inplace`; • `cp`/`install`/`rsync`/`scp` (destination only), `mv`, `rm`, `ln`, `touch`, `chmod`, `truncate`; • editors (`vim`, `ex`, `ed`, …), `sponge`, `dd of=`, `sort -o`; • `curl -o\|-O`, `wget`, `tar` extraction, `unzip`, `patch`, compressors; • `find -delete\|-exec\|-execdir\|-fprint` (checked against its start paths); • `git checkout\|restore\|reset --hard\|clean\|stash\|rm\|mv\|apply`. Targets are `~`- and wildcard-expanded as Bash would.<br>**Bash, deny (opaque text):** the following are denied when their text names a protected or frozen path: • interpreter programs (`python`, `perl`, `ruby`, `node`, `php`, `lua`, … via `-c`/`-e`, here-documents or here-strings); • script runs with arguments; • `xargs` feeding a writer; • paths built from unknown variables. The reason suggests the Read tool, cat or grep for reads.<br>**Bash, precedence and limits:** a deny wins over an ask. • A command over 65,536 characters is not analysed: ask when it names a guarded path or an npu CLI, else allow. • Wildcard expansion reads at most 20,000 directory entries per command, else ask. • It is a heuristic, not a sandbox; `frozen_intact` and `state_valid` back it up. It does not follow: paths assembled at run time inside programs; variables set by `read` or loops; `cd -`; a bare `.` inside program text; `git switch\|merge\|pull\|rebase` and branch checkouts; aliases and shell functions.<br>Paths are checked in both their lexical and symlink-resolved forms. Paths outside the project that do not hold it are never blocked. |
| `npu-trace validate [PATH ...] [--json] [--hook]` | Validate the machine tables of the given files (default: all Phase 1 files present). Errors fail; warnings are reported with level `warning` and never fail a gate (SRS title without a `[Pilot]`/`[Prod]`/`[Both]` prefix, SPEC number outside 001–499 and 501–999, budget Metric not `<Quantity> (pilot\|production)`, benchmark ID not `BM-NN`, scorecard `COMP-` column missing from `competitors.md`). `--hook` (PostToolUse `Write\|Edit`): validate only if the touched file is under `docs/business/`, `docs/competition/` or `docs/requirements/`; on errors print `{"decision": "block", "reason": "<errors>"}` so Claude fixes them. |
| `npu-trace matrix [--write] [--json]` | Build MR → PR → REQ → SPEC; list dangling references, uncovered MRs and orphan SPEC rows; `--write` writes `docs/requirements/traceability.md`. Exit 1 on dangling references or uncovered `Must` MRs, or when a trace document is unreadable. |

## 8. Phase 1 subagents

| Name | Model | Preloaded skills | Role |
| --- | --- | --- | --- |
| `cad-engineer` | sonnet | harness-setup, eda-env-doctor | S0 lead |
| `product-manager` | opus | product-ideation, market-sizing, nlp-workload-catalogue, nre-cost-model, business-case, mrd-writer | S1 lead |
| `competitive-analyst` | sonnet | datasheet-mining, benchmark-normalization, competitor-scorecard | S2 lead |
| `requirements-engineer` | sonnet | prd-writer, system-requirements-spec, traceability-matrix, interface-spec, power-state-spec | S3 lead |
| `chief-architect` | opus | ppa-budget, target-spec-sheet, decision-record | Accountable for S3; owns the PPA budget and spec sheet numbers |
| `program-manager` | sonnet | gate-review, risk-register, status-report | Gates, risks, status |
| `gate-reviewer` | opus | gate-review, traceability-matrix | Independent gate reviews; reads evidence only |
| `research-librarian` | sonnet | datasheet-mining | Cited research notes |

Agent files: frontmatter `name`, `description`, `model`, `skills` (list); optional `tools`, `memory: project` (chief-architect only). No `hooks`, `mcpServers` or `permissionMode` (plugin agents ignore them). Commands delegate to them as `npu:<name>`.

## 9. Skill conventions

- Frontmatter: `name` equal to the folder name; `description` that starts with `Use when` and names the trigger moments (≤ 1,024 characters); optional `when_to_use`, `argument-hint`, `paths` (globs that auto-activate), `context: fork` for long research skills. Command skills add `disable-model-invocation: true` and `argument-hint`.
- Body sections, in this order: `## Purpose`, `## Inputs`, `## Outputs` (exact paths from §2 and the machine table from §4), `## Procedure` (numbered steps), `## Quality checks` (including the exact `npu-trace` / `npu-gate` command to run), `## Pitfalls`, and `## References` when there are sources.
- Under 500 lines. Long material goes to `references/`; templates to `templates/`.
- Every skill is written for an NLP inference NPU first but must still work for another SoC (for example a secure microcontroller): say in one line how to adapt it (for example "for a non-ML SoC, the workload catalogue becomes a use-case catalogue with the same table").
- Every number the skill tells Claude to write must carry an `[S#]` or `[A#]` tag (§4).
- No made-up statistics inside the skill itself. Example figures are marked as examples.

## 10. Command skill conventions

Each stage command (`init`, `concept`, `compete`, `requirements`) follows the same five steps:

1. Show state: `` !`npu-state show` `` (the `!` injection runs when the command loads).
2. Check the entry gate: run `npu-state begin <S#> --command /npu:<name>`; if it exits 1, stop and tell the user which gate is open.
3. Delegate to the lead subagent (`npu:<lead>`) with the artifact list and the arguments (`$ARGUMENTS`).
4. Validate: `npu-trace validate` and `npu-gate check <G#>` (or `--partial`); fix and repeat until green or report what is still red.
5. Close: `npu-state end`; tell the user to run `/npu:gate G<n>` (review or approve mode) or run it directly in `auto` mode.

Utility commands in Phase 1: `stage`, `status`, `next`, `gate`, `trace`, `risk`, `research`, `review`, `doctor`.

## 11. Python conventions (lib, bin, scripts, evals)

- Python ≥ 3.11, **standard library only at runtime** (`tomllib`, `json`, `re`, `pathlib`, `argparse`, `fnmatch`). Dev-only: pytest, hypothesis, pytest-cov, ruff.
- Functional style: pure functions, immutable data (`dataclass(frozen=True)`, tuples), I/O at the edges (`main()` and small `read_*`/`write_*` functions).
- Google-style docstrings on every module, function and dataclass; type hints everywhere.
- Tests first (TDD): unit tests, property-based tests with Hypothesis (parsers, validators, glob matching, weight sums), integration tests that run the `bin/` launchers as subprocesses with sample hook JSON, and behavioural tests for full flows (init → check → record). Target: 100% line and branch coverage of `lib/npu_harness`.
- `ruff check` and `ruff format --check` clean with the settings in `pyproject.toml`.

## 12. Evals

- `evals/socs/<soc-id>/brief.md`: the *blind* concept brief: the problem the project set out to solve, target users, constraints known at concept time. It must not state the final spec numbers.
- `evals/socs/<soc-id>/ground_truth.toml`: published facts with sources:
  ```toml
  [meta]
  name = "NVDLA (nv_small)"
  kind = "npu"          # npu | soc
  repo = "https://github.com/..."
  license = "..."
  [[spec]]
  category = "Compute"  # a Category from §4
  parameter = "MAC units"
  value = "64"
  unit = "MACs (INT8)"
  source = "https://..."
  post_concept = true   # optional: a fact a concept-date team could not have known
  post_concept_note = "..."
  ```
- `evals/runs/round<N>/<soc-id>/`: a mini project produced by following `/npu:init`, `/npu:concept`, `/npu:compete` and `/npu:requirements` for that brief, plus `comparison.md` (spec sheet vs ground truth, one table with a `GT parameter` and a `Verdict` column) and `findings.md` (skill defects found, with file and line).
- `evals/score_phase1.py <run-dir> <soc-dir> [--json] [--out REPORT.md]` prints a 0–100 score, the weighted sum of five ratios:

  | Component | Weight | Ratio |
  | --- | --- | --- |
  | `gates` | 25 | G0, G1 and G2 checks passed / run; a check whose input files are missing counts as failed (no vacuous passes) |
  | `category_coverage` | 10 | ground-truth categories present in the spec sheet's Category column |
  | `accuracy` | 40 | (match + 0.5 × within 2x) / (rows − n/a − post-concept rows), from the `Verdict` column of `comparison.md`; 0 with a note when the file is missing |
  | `evidence` | 10 | `max(0, 1 − untagged numbers / 20)`; 0 when the run has no Phase 1 document |
  | `trace` | 15 | mean of: no dangling references, share of MRs covered, share of SPEC rows tracing to a REQ, share of Must REQs carried by a SPEC row or verified other than by Test |

  Verdicts are normalised as in `evals/aggregate_phase1.py` (`match`, `within 2x` or `within-2x`, `off`, `missing`, `n/a`, `post-concept`; anything else scores 0). Post-concept rows are rows with the `post-concept` verdict plus rows whose `GT parameter` equals (trimmed, case ignored) the `parameter` of a `[[spec]]` row with `post_concept = true`.
