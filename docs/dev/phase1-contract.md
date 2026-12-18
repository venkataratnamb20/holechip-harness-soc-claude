# Phase 1 build contract: product research (S0–S3, G0–G2)

This file fixes the interfaces every Phase 1 component must follow, so skills, commands, subagents, hooks and CLIs written in parallel fit together. [PLAN.md](../PLAN.md) says *what* the harness does; this file says *exactly how* the Phase 1 parts connect. If something here conflicts with PLAN.md, this file wins for Phase 1.

Main stage 1 (product research) covers four sub-stages and three gates:

| Sub-stage | Command | Lead subagent | Exit gate |
| --- | --- | --- | --- |
| S0 Harness & program setup | `/soc:init` | `cad-engineer` | G0 Kickoff |
| S1 Concept & business case (ideation, market, workloads, NRE) | `/soc:concept` | `product-manager` | judged at G1 |
| S2 Competitor analysis | `/soc:compete` | `competitive-analyst` | G1 Concept approval |
| S3 Requirements and target spec sheet | `/soc:requirements` | `requirements-engineer` | G2 Spec freeze |

## 1. Repository layout (the repo root is the plugin root)

```text
.claude-plugin/plugin.json      # name: npu
agents/<name>.md                # subagents
skills/<name>/SKILL.md          # capability skills and command skills
skills/<name>/templates/        # artifact templates owned by that skill
skills/<name>/references/       # long reference material (optional)
skills/<name>/scripts/          # helper scripts (Python, stdlib only)
hooks/hooks.json
.mcp.json                       # the sources MCP server (npu-source mcp); .codex-plugin/mcp.json and .cursor-plugin/mcp.json for Codex and Cursor
scripts/cli/npu-state  npu-gate  npu-guard  npu-trace  npu-source   # Python launchers (no top-level bin/: claude.ai refuses it)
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

`/soc:init` creates the project. Every Phase 1 artifact has a stable **key** and one fixed path per document layout. New projects use **layout 2** (`layout_version: 2` in `state.json`): every product-research document lives under `docs/product-research/`. **Layout 1** (`layout_version` missing or `1`; the eval runs under `evals/runs/`) keeps `docs/business/` for the concept documents, `docs/competition/` and `docs/requirements/`. The library resolves every path from the layout (`npu_harness.layout.for_project(root).path("mrd")`), so both layouts keep working; skills, templates, commands and agents use layout-2 paths only.

| Key | Layout-2 path | Layout-1 path | Written by (skill) | Sub-stage | Machine table |
| --- | --- | --- | --- | --- | --- |
| `state` | `.npu/state.json` | same | `npu-state` CLI | S0 | JSON (§5) |
| — | `.npu/gates/G<n>.json` | same | `npu-gate record` | any | JSON (§5) |
| `claude_md` | `CLAUDE.md` | same | `harness-setup` | S0 | none |
| — | `AGENTS.md` (points Codex, Cursor and Antigravity at `CLAUDE.md`; not a gate artifact) | same | `harness-setup` | S0 | none |
| `toolchain_lock` | `config/toolchain.lock` | same | `npu-state doctor --write-lock` | S0 | TOML |
| `risk_register` | `docs/program/risk-register.md` | same | `risk-register` | any | Risk table |
| — | `docs/decisions/ADR-NNNN-<slug>.md` | same | `decision-record` | any | none |
| — | `docs/research/<slug>.md` | same | `/soc:research` | any | none |
| — | `docs/research/sources/sources.toml` plus the downloaded files and their `.txt` text (only `sources.toml` is committed) | same | `npu-source` | any | TOML `[[source]]` tables |
| `ideation` | `docs/product-research/concept/ideation.md` | `docs/business/ideation.md` | `product-ideation` | S1 | Idea table |
| `market_sizing` | `docs/product-research/concept/market-sizing.md` | `docs/business/market-sizing.md` | `market-sizing` | S1 | none (evidence-tagged numbers) |
| `workloads` | `docs/product-research/concept/workload-catalogue.md` | `docs/business/workload-catalogue.md` | `nlp-workload-catalogue` | S1 | Workload table |
| `nre` | `docs/product-research/concept/nre-cost-model.md` | `docs/business/nre-cost-model.md` | `nre-cost-model` (+ `shuttle-selection`) | S1 | none |
| `business_case` | `docs/product-research/concept/business-case.md` | `docs/business/business-case.md` | `business-case` | S1 | none |
| — | `docs/product-research/concept/market-model.toml`, `nre-inputs.toml`, `shuttle-scores.toml` | `docs/business/…` | `market-sizing`, `nre-cost-model`, `shuttle-selection` (script inputs) | S1 | TOML |
| `mrd` | `docs/product-research/concept/mrd.md` | `docs/business/mrd.md` | `mrd-writer` | S1–S2 | MRD table |
| `competitors` | `docs/product-research/competition/competitors.md` | `docs/competition/competitors.md` | `datasheet-mining` | S2 | Competitor table |
| `benchmarks` | `docs/product-research/competition/benchmarks.md` | `docs/competition/benchmarks.md` | `benchmark-normalization` | S2 | Benchmark table |
| `scorecard` | `docs/product-research/competition/scorecard.md` | `docs/competition/scorecard.md` | `competitor-scorecard` | S2 | Scorecard table |
| `competitive_brief` | `docs/product-research/competition/competitive-brief.md` | `docs/competition/competitive-brief.md` | `competitor-scorecard` | S2 | none |
| `prd` | `docs/product-research/requirements/prd.md` | `docs/requirements/prd.md` | `prd-writer` | S3 | PRD table |
| `srs` | `docs/product-research/requirements/srs.md` | `docs/requirements/srs.md` | `system-requirements-spec` | S3 | SRS table |
| `budget` | `docs/product-research/requirements/ppa-budget.md` | `docs/requirements/ppa-budget.md` | `ppa-budget` | S3 | Budget table |
| `power_states` | `docs/product-research/requirements/power-states.md` | `docs/requirements/power-states.md` | `power-state-spec` | S3 | Power-state table |
| `interfaces` | `docs/product-research/requirements/interfaces.md` | `docs/requirements/interfaces.md` | `interface-spec` | S3 | Interface table |
| `spec` | `docs/product-research/requirements/target-spec-sheet.md` | `docs/requirements/target-spec-sheet.md` | `target-spec-sheet` | S3 | Spec table |
| `traceability` | `docs/product-research/requirements/traceability.md` | `docs/requirements/traceability.md` | `npu-trace matrix --write` | S3 | generated |

**Versioned documents (layout 2).** Every Markdown document under `docs/product-research/` except `traceability.md`, plus `docs/program/risk-register.md`, starts with its H1 title followed by the document control table `| Document | Version | Status | Date | Owner |` (one row) and has a `## Revision history` section with `| Version | Date | Author | Change |` (at least one row, one of them for the control table's Version). Document: `<PREFIX>-<AREA>-<FILE>` matching `^[A-Z0-9]+(-[A-Z0-9]+)+$` (AREA `PR` for product research, `PRG` for program documents); Version `MAJOR.MINOR` (`0.x` drafting, `1.0` at the first approval); Status `Draft`, `Review`, `Approved` or `Frozen`; Date `YYYY-MM-DD`. ADRs, `docs/research/` notes and status reports are exempt. `npu-trace validate` reports versioning problems as warnings; the `docs_versioned` gate check makes them errors (§6). The risk register is versioned from G0 on: `docs_versioned` checks it at G0, G1 and G2, and `npu-gate approve-docs` approves it at each of them (§7).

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

A machine table is a GitHub pipe table whose header row matches one of the headers below exactly (cell text trimmed, case-sensitive). A file may hold several tables with the same header (for example one per area); the parser concatenates them. Prose, other tables and code blocks are ignored. Cells must not contain `TBD`, `TBC`, `TODO`, `XXX` or a lone `?` (case-insensitive) in any machine table. Text inside double quotes (`"…"` or curly quotes) is quoted wording, such as a vendor datasheet's "TBD", and does not count.

**Idea table** (ideation.md)
`| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |`
- Value, Feasibility, Differentiation: integers 1–5. Score: number (product or weighted mean, stated in the doc). Decision: `Pursue`, `Park` or `Drop`. At least one `Pursue`.

**Workload table** (workload-catalogue.md)
`| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |`

**MRD table** (mrd.md)
`| ID | Need | Segment | Priority | Evidence |`
- Priority: `Must`, `Should` or `Could`. Evidence: a source tag like `[S3]`, a `COMP-` ID, a `WL-` ID or an `IDEA-` ID; never empty.
- mrd.md must also contain a heading `## Differentiators` followed by at least three differentiators (G1 check): top-level bullet or numbered items of that level-2 section. Nested items are details of the item above, and an item that starts with "Dropped" (emphasis and case ignored, for example `- **Dropped from S1:** …`) records a claim given up; neither counts.

**Competitor table** (competitors.md)
`| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |`
- Source: URL or `[S#]` tag; required. Confidence: `High`, `Medium` or `Low`. Use `n/a` (not blank) for unknown values.

**Benchmark table** (benchmarks.md)
`| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |`
- Source: URL or `[S#]` tag. An `OURS` row (a target, not a measurement) may instead cite the `WL-`, `MR-` or `ADR-` ID it comes from, alone or with tags (`WL-01, [A5]`), as the benchmark-normalization skill and `normalize.py lint` allow.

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

**Evidence tags.** Every number in a Phase 1 document carries a tag: `[S#]` for a cited source listed in a `## Sources` section of that file, or `[A#]` for an assumption listed in a `## Assumptions` section. A number with neither tag is a defect that the reviewer flags. `npu-trace evidence` lints prose for it (§7): a prose line with a number is evidenced when it carries a tag or cites a trace ID (`SPEC-`, `REQ-`, `PR-`, `MR-`, `ADR-`, `RISK-`, `WL-`, `COMP-`, `BM-`, `IDEA-`), whose row holds the evidence; standard names (ISO 26262, IEC 61508-2, ISO/SAE 21434, IEEE 802.15.4), qualification grades ("Grade 2"), a document version cited after a code-span path and cross-references are not numbers. A cross-reference names a place and states no quantity: `section 3`, `§4.2`, `step 5`, `row 12`, `line 340`, `Table 2`, `Figure 7` (any case; `subsection` too), and in the plural a list or range of them (`sections 3 and 4`, `steps 2 to 5`, `rows 3-5`); only the number that directly follows the word is a reference, so "section 3 lists 14 blocks" still states 14 and "3 rows" is a count. An operand or a count given as a named value is written as inline code (`` `lane count 0` ``, `` `lanes = 0` ``), which is never counted. Tables, headings, code, `## Sources`, `## Assumptions` and metadata lines are not linted. The heuristic is the one the evaluation scripts use (`evals/score_phase1.py`, `evals/score_quality.py`).

**Cited IDs.** An ID cited anywhere in a document, prose included, must exist: `npu-trace validate` reports an ID whose defining document (§3) exists but does not hold it, or an `ADR-NNNN` without a `docs/decisions/ADR-NNNN-*.md`, as a `dangling-reference` warning. A range ("SPEC-045 to SPEC-066") cites both bounds; the template's statement of the SPEC numbering scheme ("SPEC-001 to SPEC-499", "SPEC-501 to SPEC-999") is not a citation. Kinds whose defining document does not exist yet are not reported. **Retired IDs:** an ID is never renumbered or reused; it is retired in prose, on the line that names it, with the word `retired` or `withdrawn` (any case), for example "KPI-02 is retired: REQ-PERF-011 is carried by the ISA" or a revision-history row "KPI-08 and KPI-09 withdrawn". No ID on such a line is reported as dangling; the same ID cited on any other line still is (`npu_harness.citations.retired_lines`). **History:** the rows of the document control table and the revision-history table record what earlier versions used, so an ID there may name a deleted or stale run, or a row, block or KPI removed or merged since: every ID on those rows is history, not a reference, so it is never a dangling reference (`citations.record_lines`), and no gate check reads it as a citation (Phase 2 §3).

## 5. State and gate records

`.npu/state.json` (schema: `schemas/state.schema.json`):

```json
{
  "schema_version": 1,
  "project": "my-npu",
  "profile": "edge",
  "pdk": "sky130",
  "flow": "open",
  "as_of": "2026-12-14",
  "pilot": "open-shuttle",
  "business_model": "commercial",
  "shuttle": null,
  "tile": {"mode": "estimate"},
  "tracker": "markdown",
  "automotive": false,
  "ci": "github",
  "eda_vendor": "undecided",
  "layout_version": 2,
  "stage": "S1",
  "active": null,
  "gates": {
    "G0": {"status": "passed", "mode": "auto", "decided_at": "2026-12-14T10:00:00Z", "record": ".npu/gates/G0.json", "frozen_digest": "5fbc40b9…a2711a"},
    "G1": {"status": "open", "mode": "auto", "decided_at": null, "record": null}
  },
  "frozen": [],
  "eco": []
}
```

- `profile` (the segment; `init` takes `--profile` or `--segment`): `edge`, `client`, `datacenter` or `embedded`; default `edge`. `pdk`: `sky130`, `ihp-sg13g2`, `gf180mcu`, `other` or `none`; default `sky130`. `flow`: `open`.
- Update-1 decision fields, all optional; a state without them reads the defaults:
  - `shuttle`: free text such as `tinytapeout-sky130`, `tinytapeout-ihp`, `ihp-free-mpw`, `wafer-space-gf180`, `chipfoundry-sky130` or `none` (1–64 letters, digits, `.`, `_`, `+`, `-`); default `null` (chosen in S1). "FPGA only" is `pdk: none`, `pilot: fpga`, `shuttle: none`.
  - `tile`: `{"mode": "estimate"}` (default), `{"mode": "fixed", "tiles": "2x2"}` (Tiny Tapeout notation, columns x rows) or `{"mode": "fixed", "area_mm2": 0.5}`; optional `"slots": N` (≥ 1). Fixed mode needs exactly one of `tiles` and `area_mm2`. The shapes are those the PDK's Tiny Tapeout shuttle offers (`lib/npu_harness/tiles.py`, with each shape's die size and the sources): `sky130` (TTSKY) and `ihp-sg13g2` (TTIHP) `1x1`, `1x2`, `2x2`, `3x2`, `4x2`, `6x2`, `8x2`; `gf180mcu` (TTGF) `1x1`, `1x2`, `2x2`, `3x2`, `4x2`, `3x4`, `4x4`; `other` and `none` keep the Sky130 list. The schema accepts any of these shapes; `npu-state init` and `set` check the shape against the PDK.
  - `tracker`: `markdown` (default), `linear` or `github`. `automotive`: `false` (default) or `true`. `ci`: `github` (default) or `none`. `eda_vendor`: `synopsys`, `cadence`, `siemens` or `undecided` (default; `/soc:init` asks and confirms).
  - `layout_version`: `1` or `2` (§2); `npu-state init` writes `2`; a missing field means `1`. It cannot be changed with `npu-state set`.
- `as_of` (optional): the concept date `YYYY-MM-DD` that research is pinned to; `npu-state init` defaults it to today. `stage_as_of` (optional, written only when set): `{"S4": "2026-12-16", …}`, a stage's own as-of date when its research is pinned to a later date than `as_of` (a live project whose S4 runs after the concept date), set with `npu-state as-of STAGE DATE` or `npu-state begin --as-of`; it lies between `as_of` and the day it was set, and is fixed once the stage's exit gate passes. A stage without one uses `as_of` (`npu_harness.state.as_of_for`, or `as_of_for_data` on raw state data); G3's `sota_survey_valid` judges reference years against S4's date. A state without the field is valid and reads no stage dates. `pilot` (optional): `open-shuttle`, `fpga`, `commercial-shuttle` or `none`; default `open-shuttle`. `business_model` (optional): `commercial`, `open-source`, `academic`, `internal` or `ip-licensing` (the product is licensed as IP: licence fees and royalties); default `commercial`. State files written before these fields existed stay valid; the defaults apply on read (`as_of` reads as `null`).
- `stage`: current sub-stage `S0`…`S16`. `active`: `null` or `{"stage": "S1", "command": "/soc:concept", "started_at": "..."}` while a stage command runs.
- `gates.*.status`: `open`, `passed`, `failed` or `waived`. `mode`: `auto`, `review` or `approve` (`init` copies the configured mode: `auto` for every gate by default). A gate that is `passed` or `waived` must have `.npu/gates/G<n>.json` that matches the gate-record schema and records the matching decision (`pass` or `waive`); `state_valid` fails otherwise.
- `gates.*.frozen_digest` (optional, 64 hex): SHA-256 of the record's `freeze` list and `frozen_hashes` map (canonical JSON: sorted keys, no spaces). `npu-gate record` writes it on pass or waive, and `npu-state eco close` updates it when it re-hashes. `state_valid` fails when a record with a `freeze` field, or a gate with a stored digest, disagrees, so a hand-edited hash list shows up. Records and states written before round 2 (no `freeze`, no digest) stay valid. This is **tamper evidence, not a security boundary**: whoever can write both files can make them agree. The guard and these checks are guard rails against mistakes and shortcuts.
- `frozen`: glob patterns relative to the project root. `eco`: list of `{"id": "ECO-001", "paths": ["docs/requirements/srs.md"], "status": "open|closed", "reason": "..."}`; paths are stored project-relative (POSIX), never absolute.
- `.npu/**` and `config/gates.toml` are written only by the npu CLIs. The guard denies Write, Edit, NotebookEdit and Bash changes to them (case-insensitively).
- `.npu/logs/state-changes.jsonl`: one JSON line per `npu-state set` (`{"at", "command": "set", "changes": {"pdk": [old, new], "tile": [{…}, {…}], …}}`; a tile is logged as its JSON object). The harness-setup template git-ignores `.npu/logs/`, so this log is local; the change itself is in `state.json`.

`.npu/gates/G<n>.json` (schema: `schemas/gate-record.schema.json`): `{"gate","decision","mode","reviewer","decided_at","checks":[{"id","passed","detail"}],"notes","freeze","frozen_hashes","doc_versions"}`, plus `"reopened_from"` when a closed gate was re-decided, `"git": {"commit": "<40-hex sha>", "dirty": false}` when the project is inside a git work tree (`commit`: HEAD, or, when the project root is not the work tree's top level, the latest commit that touched the project folder, `git rev-list -1 HEAD -- <project>`; `dirty`: the project's document folders and risk register have uncommitted changes, nothing outside the project counts), and `"tag": "npu/<project>/<gate>"` (or `…-r<N>` for a re-decided gate) when `npu-gate record` created that annotated tag on that commit. `doc_versions` maps every versioned document present at the decision (not only the gate's own: the risk register from G0 on, and a concept document re-approved at G2) to its control-table Version on a pass or waive (`{}` in layout 1 and for a fail). `reviewer` and `notes` are stored as given (for example `product-owner (unattended)` with the human-judgement notes of an unattended run). `freeze` holds the gate's freeze globs on a pass or waive (empty for `fail`). `frozen_hashes` maps every existing file matched by those globs, at the moment of the decision, to its SHA-256. Its keys are the **manifest** of frozen files: a file added later under a frozen glob fails `frozen_intact` unless an open ECO lists it. Closing an ECO re-hashes the files it covered and adds new covered files to the manifest, so approved changes do not trip `frozen_intact`.

## 6. Gate definitions (`config/gates.toml`)

The plugin's `config/gates.toml` holds the defaults. Every gate decides in **`auto`** mode by default. A gate may hold a `[Gn.layout2]` sub-table with `artifacts` and `freeze` lists that replace the top-level (layout-1) lists in a layout-2 project. A project may add its own `config/gates.toml` (including `[Gn.layout2]` tables), but it may only **tighten** the defaults: for each gate the effective `artifacts`, `checks` and `freeze` lists are the union of the plugin's and the project's (plugin order first), the stricter `mode` wins (`auto` < `review` < `approve`), `name` may change, and `closes` and `next_stage` may not (a change is a load error). A check ID that is not in the registry is a load error.

```toml
[G0]
name = "Kickoff"
closes = "S0"
next_stage = "S1"
mode = "auto"
artifacts = [".npu/state.json", "CLAUDE.md", "config/toolchain.lock"]
checks = ["artifacts_exist", "state_valid", "toolchain_lock", "docs_versioned"]
freeze = []
```

| Gate | closes | next_stage | Required artifacts | Checks | Freeze after pass |
| --- | --- | --- | --- | --- | --- |
| G0 Kickoff | S0 | S1 | state.json, CLAUDE.md, config/toolchain.lock | `artifacts_exist`, `state_valid`, `toolchain_lock`, `docs_versioned` | — |
| G1 Concept approval | S2 | S3 | ideation.md, market-sizing.md, workload-catalogue.md, nre-cost-model.md, business-case.md, mrd.md, competitors.md, benchmarks.md, scorecard.md, competitive-brief.md | `artifacts_exist`, `state_valid`, `docs_versioned`, `ideas_valid`, `workloads_valid`, `mrd_valid`, `mrd_differentiators`, `competitors_valid`, `scorecard_valid`, `business_case_refreshed` (advisory), `frozen_intact`, `no_placeholders` | layout 2: `docs/product-research/concept/mrd.md`; layout 1: `docs/business/mrd.md` |
| G2 Spec freeze | S3 | S4 | prd.md, srs.md, ppa-budget.md, power-states.md, interfaces.md, target-spec-sheet.md, traceability.md | `artifacts_exist`, `state_valid`, `docs_versioned`, `prd_valid`, `srs_valid`, `spec_valid`, `budget_valid`, `trace_complete`, `automotive_requirements`, `frozen_intact`, `no_placeholders` | layout 2: `docs/product-research/**`; layout 1: `docs/requirements/**`, `docs/business/**` |

The artifacts are the §2 paths of the project's layout. Every check finds its documents through the layout, so layout-1 projects (the eval runs) pass the same checks.

- `docs_versioned` (scoped to the gate's artifacts plus the risk register; G0, G1, G2 and `G1 --partial S1`): every present versioned document (§2) among them has a valid control table and a revision history with a row for its Version. The risk register is checked at every gate when it exists. In a layout-1 project it passes with "layout 1: documents carry no control table".
- `automotive_requirements` (G2): passes with "automotive profile off" when `automotive` is false. When it is true it needs at least one `REQ-SAF-NNN` row in the SRS (requirement area `SAF`, functional safety), a spec row in Category `Safety` naming an ASIL (`ASIL A`–`D`), and a spec row naming an AEC-Q100 grade (`AEC-Q100 Grade 0`–`3`).

- `state_valid` runs at every built gate (G0, G1, G2). It checks the schema, a record for every passed or waived gate with the matching decision, the record schema, and the `frozen_digest` (section 5). `npu-gate record` and `npu-state begin` run the same record check first, so a hand-edited state cannot begin S3 or pass G2.
- `frozen_intact`: every file hashed in a gate record (`frozen_hashes`) is unchanged on disk, and no file has been added under a gate's freeze globs since the decision, unless an open ECO lists it. It catches frozen files changed by any route, including Bash commands the guard's heuristics miss. Records without `freeze` (written before round 2) use the state's `frozen` globs.
- **Advisory checks** never fail a gate: a miss is reported as a passing result whose detail starts with `warning:`. `business_case_refreshed` (advisory) needs a `## S2 refresh` section in `business-case.md` that cites the competitive brief or the scorecard (`competitive-brief.md` or `scorecard.md`, as a link or a path) and states at least one number (the weighted totals; dates, tags, stage names and trace IDs are not numbers). A heading over a placeholder line is not a refresh. It also reads the scorecard, so `--partial S1` skips it. It is advisory because none of the six evals/runs projects has that section.
- `mrd_differentiators` counts the differentiators of §4: top-level items of `## Differentiators`, not nested items and not items that start with "Dropped".
- `no_placeholders` flags `TBD`, `TBC`, `TODO`, `XXX` (any case), `<placeholder>`, `(placeholder)`, `{{` and a lone `?` table cell, and the template sample markers: the upper-case token `EXAMPLE` (as in `EXAMPLE:`, `(EXAMPLE)`, `(…, EXAMPLE)`) and a machine-table cell that is exactly `example`. Ordinary prose is not a marker: "the MLPerf example workload", or an author cell "product owner (example)". Text inside double quotes (quoted vendor wording such as a datasheet's "TBD") is not a placeholder.
- **Stub gates.** G3–G12 exist with `name`, `closes`, `next_stage` and `mode`, but no artifacts or checks, so `npu-state init` lists every gate. A gate without checks is *not built*: `npu-gate check` and `record` refuse it, `npu-state begin` refuses the stages it would judge (S4 and later), and after G2 passes `npu-state context` says "Main stage 1 (product research) complete; stage 2 is not built yet".

S1 has no gate of its own; `/soc:concept` ends with `npu-gate check G1 --partial S1`, which runs only the checks whose artifacts belong to S1 (ideation, market, workloads, NRE, business case, MRD), including `docs_versioned` for the concept documents.

Check IDs are implemented in `lib/npu_harness/checks.py`; each returns `(passed: bool, detail: str)`. A file that exists but cannot be read is reported as `unreadable: <reason>`, not as missing.

## 7. CLI interfaces (`scripts/cli/`)

All CLIs: `--project-dir DIR` (default: `$CLAUDE_PROJECT_DIR`, else the nearest folder at or above the current directory, or the hook's `cwd`, that holds `.npu/state.json`); `--json` for machine output where listed; exit 0 on success, 1 on a failed check or refused action, 2 on usage error (including a malformed stage, date, project name or enum value). Every `--hook` mode reads the hook JSON from stdin, **exits 0 silently when `.npu/state.json` does not exist** (the plugin is installed globally, so its hooks fire in non-chip projects too), and never crashes on malformed input (it exits 0 and writes the problem to stderr). Under a `python3` older than 3.11 the launchers exit 0 in hook mode, and a SessionStart hook prints a `systemMessage` that the npu hooks are inactive. A closed stdout (for example `| head`) ends every CLI silently (nothing on stderr) with exit code 141. That is 128 + SIGPIPE, the code a shell reports for a process killed by SIGPIPE.

| Command | Behaviour |
| --- | --- |
| `npu-state init --project NAME [--profile\|--segment edge\|client\|datacenter\|embedded] [--pdk sky130\|ihp-sg13g2\|gf180mcu\|other\|none] [--flow open] [--as-of YYYY-MM-DD] [--pilot open-shuttle\|fpga\|commercial-shuttle\|none] [--business-model commercial\|open-source\|academic\|internal\|ip-licensing] [--shuttle NAME] [--tile estimate\|<WxH>\|<n>mm2] [--slots N] [--tracker markdown\|linear\|github] [--automotive on\|off] [--ci github\|none] [--eda-vendor synopsys\|cadence\|siemens\|undecided] [--force]` | Create `.npu/` (state.json, gates/, eco/, logs/) with G0–G12 open (mode from `gates.toml`, `auto` by default), stage S0 and `layout_version: 2`; `--as-of` defaults to today; the other defaults are in §5. `--tile` takes `estimate`, a Tiny Tapeout size that the PDK's shuttle offers (§5: `1x1` … `8x2` on Sky130 and IHP, `1x1` … `4x4` on GF180MCU; a shape the PDK does not offer is a usage error naming the ones it does) or an area such as `0.5mm2`; `--slots` adds the shuttle slot count. "FPGA only" is `--pdk none --pilot fpga --shuttle none`. A bad value is a usage error (exit 2). NAME is 1–64 letters, digits, `.`, `_` or `-`, starting with a letter or digit. The new state is checked against its schema before it is written. Refuse to overwrite without `--force`. |
| `npu-state show [--json]` | Print project, profile, PDK, flow, as-of date, pilot, business model, a `Pilot: shuttle …; tile …; tracker …; automotive on\|off; CI …; EDA vendor …; layout N` line, stage, active command, gate statuses, frozen globs and open ECOs. `--json` prints the whole `state.json` data with every field (§5). |
| `npu-state context [--hook]` | Print a short context block (≤ 2,000 characters): project, stage, as-of date, pilot and business model, a `Decisions:` line (segment, PDK, shuttle, tile, tracker, automotive, CI, EDA vendor, with "ask the user" while the vendor is undecided, and the document layout), next gate, missing artifacts and failing checks for that gate, frozen files changed without an ECO, frozen paths. After G2 passes it says main stage 1 is complete and stage 2 is not built yet. In `--hook` mode for SessionStart (`startup`, `resume`, `clear`, `compact`) print `hookSpecificOutput.additionalContext` plus absolute `watchPaths` for `.npu/state.json` and `config/gates.toml`. FileChanged cannot inject context (Claude Code reads only `watchPaths` and `systemMessage` from it), so for FileChanged it prints a one-line `systemMessage` only. |
| `npu-state begin S1 --command /soc:concept [--as-of YYYY-MM-DD\|today]` | Set `active`; with `--as-of`, also record the stage's as-of date (rules as for `npu-state as-of`, logged). Refuse (exit 1) in any of these cases: <br>• a passed or waived gate's record is missing or invalid, records another decision, or disagrees with its `frozen_digest` ("cannot begin S3: G0 is passed but .npu/gates/G0.json is missing"); <br>• the entry gate for that sub-stage is not passed (S1 needs G0, S2 needs G0, S3 needs G1); <br>• the stage's exit gate has already passed (the stage is closed); <br>• the stage is not built (S4 and later in this version); <br>• a different command is active. Re-running the active command resumes it. |
| `npu-state set [--profile\|--segment P] [--pdk P] [--pilot P] [--business-model M] [--as-of YYYY-MM-DD] [--shuttle NAME] [--tile estimate\|<WxH>\|<n>mm2] [--slots N] [--tracker T] [--automotive on\|off] [--ci C] [--eda-vendor V]` | Amend the concept's decisions after `init`, for example when shuttle selection recommends another PDK. <br>• Give at least one flag (else exit 2); values are checked as in `init`, the tile against the new or current PDK (`--pdk gf180mcu` with a kept `6x2` tile is a usage error asking for `--tile` too). `--tile` alone keeps the slot count; `--slots` alone keeps the size. `layout_version` cannot be changed. <br>• Allowed only while G1 is open or failed. Once G1 is passed or waived it is refused (exit 1), with advice to have the user reopen G1 (`npu-gate record G1 --reopen --cascade --notes …`). We chose refusal over an ECO because ECOs cover frozen files, not state fields. <br>• Prints `field: old -> new` and appends the change to `.npu/logs/state-changes.jsonl`. When the values are already set it prints "Nothing changed" and logs nothing. <br>• Needs the user's approval: the Bash guard answers `ask`. |
| `npu-state end` | Clear `active`. |
| `npu-state as-of [STAGE [YYYY-MM-DD\|today]] [--clear] [--json]` | Without STAGE: print the project's `as_of` and the recorded stage dates (`Stage as-of dates: S4 2026-12-16`, or none). With STAGE: print the date that stage uses (`S4: 2026-12-16 (stage date)` or `(project as_of)`). With STAGE and a date: record it in `stage_as_of`; `--clear` drops it. Refused (exit 1) when the date is before `as_of` or after today, or the stage's exit gate has passed; `--clear` with a date or without a stage, a malformed stage or date, is a usage error (exit 2). Prints `S4 as-of date: old -> new (project as of …)` and appends `{"at", "command": "as-of", "changes": {"stage_as_of.S4": [old, new]}}` to `.npu/logs/state-changes.jsonl`; "Nothing changed" when the date is already recorded. `show` and `context` mention a stage's date only when one is recorded. |
| `npu-state eco open --paths P [P ...] --reason TEXT` / `npu-state eco close ECO-NNN` | Open or close an ECO that unlocks frozen paths. `--path P` is a repeatable alias of `--paths`. Paths are normalised to project-relative POSIX paths (relative paths are read from the project root); a path outside the project is refused. Closing re-hashes the files the ECO covered into the gate records, adds new covered files to the manifest, and updates the gates' `frozen_digest`. Both need the user's approval: the Bash guard answers `ask`. |
| `npu-state doctor [--pilot P] [--write-lock] [--json]` | Check Python ≥ 3.11, git, and the optional tools of the pilot's tool profile. The first line names the profile: `Tool profile: <profile> (pilot <pilot>)`. <br>• `asic-shuttle` (pilot `open-shuttle`, `commercial-shuttle` or `none`): docker, verilator, yosys, klayout, openroad. <br>• `fpga` (pilot `fpga`): docker, verilator, yosys, nextpnr-ecp5, nextpnr-ice40, openFPGALoader, icepack. <br>Missing optional tools are warnings. The pilot comes from `--pilot`, else the state, else `open-shuttle`. `--json` adds `profile` and `pilot`. `--write-lock` writes `config/toolchain.lock` with the versions found and the `profile`. |
| `npu-gate check G1 [--partial S1] [--json]` | Run the gate's checks; print one line per check with ✓/✗ and detail; exit 1 if any fail. A gate without checks is refused: "G3 is not built in this plugin version" (exit 1). |
| `npu-gate record G1 --decision pass\|fail\|waive --reviewer NAME [--mode auto\|review\|approve] [--notes TEXT] [--reopen [--cascade]] [--no-tag] [--json]` | Re-run checks, write `.npu/gates/G1.json`, update state. <br>• Inside a git work tree: store `git` (`commit`, `dirty`) in the record; warn on stderr when the project's documents have uncommitted changes ("commit them so the record and the tag point at the approved text"); on a pass or waive create the annotated tag `npu/<project>/<gate>` on the recorded commit (a re-decided gate, or a taken name, gets `-r1`, `-r2` …) and store it as `tag`, unless `--no-tag`. A tag git refuses is a warning; the decision stands. <br>• **Nested projects** (the project root is not the work tree's top level, as `examples/*` in the plugin repo): the recorded and tagged commit is the latest commit that touched the project folder, not HEAD, and `dirty` looks only inside the project. A warning names the project path when that commit is not HEAD, and when no commit touches the project yet (then the record has no `git` and no tag is made). Every warning reads `npu-gate record (<project>): warning: …`. <br>• The gate skill runs `npu-gate approve-docs`, commits the approved documents (in a nested project only the project path, with the project name in the message) before it records, and commits the files `record` lists afterwards. <br>• Output: `<project>: G1 Concept approval: passed by NAME.`, the record and stage, the tag, and `To commit: .npu/state.json, .npu/gates/G1.json`. `--json`: `{"project", "gate", "name", "decision", "status", "reviewer", "mode", "record", "stage", "git" \| null, "nested", "tag" \| null, "reopened": [{"gate", "was"}], "frozen", "warnings", "to_commit"}`. <br>• `--reviewer` and `--notes` are stored as given (for example `--reviewer "product-owner (unattended)"`). <br>• On a pass or waive store `doc_versions` (§5). <br>• Refused (exit 1) first when another passed or waived gate's record is missing or invalid, records another decision, or disagrees with its `frozen_digest` ("cannot record G2: …"). The gate being re-decided does not count, nor do gates that `--cascade` reopens, so a lost record is restored by re-deciding that gate. <br>• `pass` is refused while any check fails or before the earlier gates pass. <br>• `waive` requires `--notes`. <br>• A `--mode` weaker than the configured one (`auto` < `review` < `approve`) requires `--notes`. <br>• A gate that is not open can be re-decided only with `--reopen --notes TEXT`; the record keeps `reopened_from`. If later gates are already decided, `--reopen` is also refused unless `--cascade` is given. `--cascade` sets those gates back to `open`, keeps their record files as history until they are re-decided, and prints `Reopened by --cascade: G2 (was passed).` <br>• On pass or waive: store `freeze` and `frozen_hashes`, store `frozen_digest` in the state, append the gate's freeze globs and move `stage` to `next_stage`. <br>• A gate without checks is refused. |
| `npu-gate approve-docs G1 [--reviewer NAME] [--date YYYY-MM-DD] [--dry-run] [--json]` | Approve the versioned documents (§2) the gate judges, in layout 2: G0 the risk register; G1 the concept and competition documents and the risk register; G2 the requirements documents (not `traceability.md`), the risk register and any concept or competition document not already `Approved` or `Frozen` at its current version. For each present document: Status `Approved`, Version the next major (`0.x` → `1.0`, `1.y` → `2.0`), Date the approval date (`--date`, default today), and the row `\| <version> \| <date> \| <reviewer, else the Owner cell> \| Approved for <gate> \|` added to the `## Revision history` table wherever that section sits. A document already `Approved` or `Frozen` at `X.0` with no later revision row is skipped. All or nothing: a document without a control table, a `MAJOR.MINOR` version or a revision-history table, or a frozen document without an open ECO, refuses the whole run (exit 1, nothing written). Prints the changed files (`Changed (not committed): …`); `--dry-run` writes nothing. It never commits. In layout 1 it prints that there is nothing to approve (exit 0). Other gates are refused (exit 1); an unknown gate or a bad date is a usage error (exit 2). JSON: `{"project", "gate", "dry_run", "date", "reviewer", "changed": [{"path", "from", "to", "status_from"}], "skipped": [{"path", "reason"}], "problems", "files"}`. The Bash guard allows it: it writes only the project's documents. |
| `npu-gate ci [--summary FILE] [--json]` | For CI (the chip project's `.github/workflows/npu-product-research.yaml`, and the plugin's own `ci.yaml` for `examples/*/`). <br>• Validate every product-research document of the layout (errors fail; warnings, including versioning warnings, do not). <br>• Run `state_valid`. <br>• Re-run, for every passed or waived gate, the checks its record lists (the checks it was decided on): any failure fails (this catches drift in frozen files), except a check the waive record already lists as failed, which is reported as `waived`. The integrity checks `state_valid` and `frozen_intact` are always required for a decided gate that defines them, even when an older record does not list them, so drift in frozen files always fails. Any other check the gate has now but the record does not list (the plugin added it after the decision) is run and reported as `new`: advisory, it never fails the build. A recorded check this plugin version no longer has is reported as `retired` and not run. So upgrading the plugin cannot fail a frozen project; its CI shows the new checks' results. A gate without a record (`state_valid` fails then) runs all its current checks. <br>• Run the next open built gate's checks for information only. <br>• Append a Markdown summary to `--summary FILE`, else to `$GITHUB_STEP_SUMMARY` when set, and print it (or the JSON); failing `new` checks are listed under `## Advisory (does not fail CI)`. Exit 0 when everything required passes, else 1. <br>JSON: `{"ok", "project", "layout_version", "validation": {"ok", "files", "errors", "warnings", "issues": [{"path", "line", "rule", "message", "severity"}]}, "state_valid": {"passed", "detail"}, "decided_gates": [{"gate", "name", "status", "ok", "checks": [{"id", "passed", "detail", "waived", "new", "retired"}]}], "next_gate": {same shape} \| null, "summary_file": str \| null}`. |
| `npu-gate exit-check --hook` | Stop hook. Exit 0 if `stop_hook_active` is true or `active` is null. Otherwise run the checks of the gate that the active sub-stage feeds (S1 → `G1 --partial S1`, S2 → G1, S3 → G2, S0 → G0); if any fail, print `{"decision": "block", "reason": "<failing checks and missing files>"}`. |
| `npu-guard --hook` | PreToolUse for `Write\|Edit\|NotebookEdit` and for `Bash`. Glob matching ignores case (both sides are casefolded).<br>**Write/Edit/NotebookEdit:** read `tool_input.file_path` (or `notebook_path`). Always deny `.npu/**` and `config/gates.toml` ("project state changes only through npu-state/npu-gate; ask the user"). Deny a path that matches a `frozen` glob unless an open ECO lists it, telling Claude to ask the user to approve an ECO.<br>**Bash, how it reads a command:** read `tool_input.command` and analyse it with `lib/npu_harness/shellguard.py`. • A Bash-like lexer: quotes, `$'…'`, escapes and comments; here-documents (read as data) and here-strings; `$(…)`, backticks and process substitutions, also inside double quotes and unquoted here-documents. • Variables (`NAME=value`, `export`, `$PWD`, `$HOME`) and `cd`/`pushd`/`popd`. • Wrappers: `sudo`, `doas`, `env -C/-S`, `timeout`, `nice`, `ionice`, `nohup`, `command`, `exec`, `time`, `stdbuf`, `xargs`, `chronic`, `setsid`, `unbuffer`, `flock`, `watch`, `su -c`, `runuser`, `script -c`, `busybox` and shell keywords. • Recursion into `bash\|sh\|zsh -c` (any option cluster holding `c`), shells reading stdin, and `eval`.<br>**Bash, ask:** for `npu-gate record`, `npu-state eco open\|close`, `npu-state set`, `npu-state init --force`, `npu-state as-of STAGE DATE\|today` or `--clear` and `npu-state begin --as-of` (a stage's as-of date is the cutoff its sources are judged by; showing the dates needs no approval), with any option prefix argparse accepts (`--forc`, `--as`), however they are started (not for `npu-gate approve-docs`, which writes only the project's own documents and refuses frozen ones without an ECO): through wrappers, `bash -c`, `eval`, `xargs` or variables; as `python3 -m npu_harness.cli_gate\|cli_state`; from `python3 -c` text that calls them; or by direct `bin/` paths.<br>**Bash, deny (direct writes):** a command that would write, move or delete one of these: a protected or frozen path; a folder holding one; the project root (`.`, `./`, its absolute path, `../<root>`); or a folder holding the root. The guard catches this through: • redirection, `tee`, `sed -i`/`--in-place[=SUF]`, `perl -i`, `ruby -i`, `awk -i inplace`; • `cp`/`install`/`rsync`/`scp` (destination only), `mv`, `rm`, `ln`, `touch`, `chmod`, `truncate`; • editors (`vim`, `ex`, `ed`, …), `sponge`, `dd of=`, `sort -o`; • `curl -o\|-O`, `wget`, `tar` extraction, `unzip`, `patch`, compressors; • `find -delete\|-exec\|-execdir\|-fprint` (checked against its start paths); • `git checkout\|restore\|reset --hard\|clean\|stash\|rm\|mv\|apply`. Targets are `~`- and wildcard-expanded as Bash would.<br>**Bash, deny (opaque text):** the following are denied when their text names a protected or frozen path: • interpreter programs (`python`, `perl`, `ruby`, `node`, `php`, `lua`, … via `-c`/`-e`, here-documents or here-strings); • script runs with arguments; • `xargs` feeding a writer; • paths built from unknown variables. The reason suggests the Read tool, cat or grep for reads.<br>**Bash, precedence and limits:** a deny wins over an ask. • A command over 65,536 characters is not analysed: ask when it names a guarded path or an npu CLI, else allow. • Wildcard expansion reads at most 20,000 directory entries per command, else ask. • It is a heuristic, not a sandbox; `frozen_intact` and `state_valid` back it up. It does not follow: paths assembled at run time inside programs; variables set by `read` or loops; `cd -`; a bare `.` inside program text; `git switch\|merge\|pull\|rebase` and branch checkouts; aliases and shell functions.<br>Paths are checked in both their lexical and symlink-resolved forms. Paths outside the project that do not hold it are never blocked. |
| `npu-trace validate [PATH ...] [--json] [--hook]` | Validate the machine tables of the given files (default: all Phase 1 files of the project's layout that are present). A relative PATH is read from the current directory when it exists there, else from the project root (so `examples/<name>/docs/…` from the repo root and `docs/…` with `--project-dir` both work). In layout 2 the versioned documents also get `versioning` warnings. Every document gets `dangling-reference` warnings for IDs it cites, prose included, that no project document defines (§4, "Cited IDs"). Errors fail; warnings are reported with level `warning` and never fail a gate (SRS title without a `[Pilot]`/`[Prod]`/`[Both]` prefix, SPEC number outside 001–499 and 501–999, budget Metric not `<Quantity> (pilot\|production)`, benchmark ID not `BM-NN`, scorecard `COMP-` column missing from `competitors.md`). `--hook` (PostToolUse `Write\|Edit`): validate only if the touched file is under the layout's document folders (`docs/product-research/` in layout 2; `docs/business/`, `docs/competition/` or `docs/requirements/` in layout 1); on errors print `{"decision": "block", "reason": "<errors>"}` so Claude fixes them. |
| `npu-trace matrix [--write] [--json]` | Build MR → PR → REQ → SPEC; list dangling references, uncovered MRs and orphan SPEC rows; `--write` writes the layout's `traceability.md`. Exit 1 on dangling references or uncovered `Must` MRs, or when a trace document is unreadable. IDs cited anywhere in the project's documents that do not exist are listed as warnings (`warning: dangling reference in prose: <path>:<line> cites <ID>, …` on stderr; `cited_dangling: [{"path", "line", "ref", "defined_in"}]` in JSON); they change neither the exit code nor the written matrix. |
| `npu-trace evidence [PATH ...] [--strict] [--json]` | Lint prose for numbers without an `[S#]`/`[A#]` tag or a trace ID (§4, "Evidence tags"); PATH as for `validate`. **Default scope** (no PATH): what the current stage can still change, that is every document of the layout and every decision record (`docs/decisions/*.md`) present, except files a frozen glob of the state matches and no open ECO covers (the freeze guard's rule); each of those prints `<path>: skipped: frozen by '<glob>' (name the path to lint it anyway)` and is never a failure, because it cannot change without an ECO. In a stage-2 project after G2 this is the stage-2 documents, the risk register and the ADRs. A PATH given explicitly is linted whether frozen or not. One `evidence` warning per line (`<path>:<line>: warning: [evidence] N untagged numbers: <line>`), then `N files checked, M numeric prose lines, K without an evidence tag or a trace ID.` (with `; F frozen files skipped` before the full stop when F > 0). Exit 0 (warnings), or 1 with `--strict` when K > 0; an unreadable file is an error (exit 1). JSON: `{"ok", "strict", "files", "numeric_lines", "untagged_lines", "issues": [{"path", "line", "rule", "message", "severity"}], "skipped": [{"path", "frozen_by"}]}`. |
| `npu-source fetch URL [--name N] [--title T] [--engine auto\|builtin\|pdftotext] [--date YYYY-MM-DD] [--published YYYY[-MM[-DD]]\|undated] [--json]` / `npu-source add FILE --url URL [...]` / `npu-source text NAME\|PATH [--pages N\|A-B] [--write]` / `npu-source find REGEX [NAMES] [-i] [--json]` / `npu-source list [--json]` / `npu-source check` | The project's source pack in `docs/research/sources/`. `fetch` downloads http(s) (at most 50 MB), refuses a web page where a PDF was expected (login or cookie wall) and prints what to do (`npu-source add <saved file> --url <url>`); `add` records a file the user saved. Both store the file (as `<name>.pdf`, `<name>.html`, or the URL's extension while it agrees with the content; when it does not, the name follows the content: an archive or image by its leading bytes (gzip, zip, bzip2, xz, 7-Zip, tar, PNG, JPEG, GIF), text by the saved file's own extension for `add`, else `<name>.source.txt`; entries keep the file names they recorded) and its text (`--- page N ---` markers; PDFs read by `lib/npu_harness/pdftext.py`, standard library only, or pdftotext with `--engine pdftotext`) and update `sources.toml` (name, title, url, final_url, file, text, sha256, bytes, pages, content_type, engine, retrieved, warnings, and, only when set, published and stage), then print the `[S#]` citation line with the publication date (`undated` without one) and the access date. `retrieved` is the access date (today, or `--date`); `published` is the document's own date from `--published` (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`, or `undated` for a page that carries no date, such as a README on a branch; kept when a later fetch omits it; a GitHub URL holds only the commit, so the author gives a pinned repository file's commit date as `--published` too); `stage` is the state's active stage, else its current stage, when the project has a readable state. Entries written before these fields existed stay valid. Warnings: pages with no text layer; pages where ≥ 10 or > 5 % of glyphs have no Unicode mapping (shown as U+FFFD; Wingdings and Webdings not counted). `find` prints `<name> p.<N>: <line>` and exits 1 when nothing matches, 2 for an invalid pattern. `check` exits 1 when a file is missing, changed or has no text, with the command that restores it; with a readable state it also prints `note:` lines (never a failure) for sources published after the as-of date of their stage (the stage's `stage_as_of` date, else `as_of`) and for sources accessed after it with no publication date, saying how to record either date (`--published <date>`, `--published undated` or the stage's as-of date); the sources recorded as `undated` and accessed after it share one summary note instead of one note each. `list` shows `(published …)` or `(undated)` after the access date. Never needs the network except for `fetch`. `npu-source mcp` serves the same six operations as MCP tools over stdio (`lib/npu_harness/mcp_source.py`; tools `fetch`, `add`, `read` = `text`, `find`, `list`, `check`, each with an optional `project_dir`; `read` clipped at a page boundary, default 40,000 characters; tool failures are results with `isError: true`, unknown tools and malformed requests are JSON-RPC errors; protocol versions 2024-11-05 to 2025-11-25). |

## 8. Phase 1 subagents

| Name | Model | Preloaded skills | Role |
| --- | --- | --- | --- |
| `cad-engineer` | sonnet | harness-setup, eda-env-doctor | S0 lead |
| `product-manager` | opus | product-ideation, market-sizing, nlp-workload-catalogue, nre-cost-model, business-case, mrd-writer | S1 lead |
| `competitive-analyst` | sonnet | datasheet-mining, benchmark-normalization, competitor-scorecard, pdf-reading | S2 lead |
| `requirements-engineer` | sonnet | prd-writer, system-requirements-spec, traceability-matrix, interface-spec, power-state-spec | S3 lead |
| `chief-architect` | opus | ppa-budget, target-spec-sheet, decision-record | Accountable for S3; owns the PPA budget and spec sheet numbers |
| `program-manager` | sonnet | gate-review, risk-register, status-report | Gates, risks, status |
| `gate-reviewer` | opus | gate-review, traceability-matrix | Independent gate reviews; reads evidence only |
| `research-librarian` | sonnet | datasheet-mining, pdf-reading | Cited research notes |

Agent files: frontmatter `name`, `description`, `model`, `skills` (list); optional `tools`, `memory: project` (chief-architect only). No `hooks`, `mcpServers` or `permissionMode` (plugin agents ignore them). Commands delegate to them as `soc:<name>`.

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
2. Check the entry gate: run `npu-state begin <S#> --command /soc:<name>`; if it exits 1, stop and tell the user which gate is open.
3. Delegate to the lead subagent (`soc:<lead>`) with the artifact list and the arguments (`$ARGUMENTS`).
4. Validate: `npu-trace validate` and `npu-gate check <G#>` (or `--partial`); fix and repeat until green or report what is still red.
5. Close: `npu-state end`; tell the user to run `/soc:gate G<n>` (review or approve mode) or run it directly in `auto` mode.

Utility commands in Phase 1: `stage`, `status`, `next`, `gate`, `trace`, `risk`, `research`, `sources`, `review`, `doctor`.

## 11. Python conventions (lib, bin, scripts, evals)

- Python ≥ 3.11, **standard library only at runtime** (`tomllib`, `json`, `re`, `pathlib`, `argparse`, `fnmatch`). Dev-only: pytest, hypothesis, pytest-cov, ruff.
- Functional style: pure functions, immutable data (`dataclass(frozen=True)`, tuples), I/O at the edges (`main()` and small `read_*`/`write_*` functions).
- Google-style docstrings on every module, function and dataclass; type hints everywhere.
- Tests first (TDD): unit tests, property-based tests with Hypothesis (parsers, validators, glob matching, weight sums), integration tests that run the `scripts/cli/` launchers as subprocesses with sample hook JSON, and behavioural tests for full flows (init → check → record). Target: 100% line and branch coverage of `lib/npu_harness`.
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
- `evals/runs/round<N>/<soc-id>/`: a mini project produced by following `/soc:init`, `/soc:concept`, `/soc:compete` and `/soc:requirements` for that brief, plus `comparison.md` (spec sheet vs ground truth, one table with a `GT parameter` and a `Verdict` column) and `findings.md` (skill defects found, with file and line).
- `evals/score_phase1.py <run-dir> <soc-dir> [--json] [--out REPORT.md]` prints a 0–100 score, the weighted sum of five ratios:

  | Component | Weight | Ratio |
  | --- | --- | --- |
  | `gates` | 25 | G0, G1 and G2 checks passed / run; a check whose input files are missing counts as failed (no vacuous passes) |
  | `category_coverage` | 10 | ground-truth categories present in the spec sheet's Category column |
  | `accuracy` | 40 | (match + 0.5 × within 2x) / (rows − n/a − post-concept rows), from the `Verdict` column of `comparison.md` tables that also have a (GT) parameter or (GT) category column (a summary `\| Verdict \| Count \|` table is ignored); 0 with a note when the file is missing |
  | `evidence` | 10 | `max(0, 1 − untagged numbers / 20)`; 0 when the run has no Phase 1 document |
  | `trace` | 15 | mean of: no dangling references, share of MRs covered, share of SPEC rows tracing to a REQ, share of Must REQs carried by a SPEC row or verified other than by Test |

  Verdicts are normalised as in `evals/aggregate_phase1.py` (`match`, `within 2x` or `within-2x`, `off`, `missing`, `n/a`, `post-concept`; anything else scores 0). Post-concept rows are rows with the `post-concept` verdict plus rows whose `GT parameter` equals (trimmed, case ignored) the `parameter` of a `[[spec]]` row with `post_concept = true`.
- The scorer reads a run in its own document layout (§2): `evals/runs/round1` and `round2` are layout 1, new runs may be layout 2. Gate checks, document counts, evidence and trace use the run's layout.
- **Plugin CI.** `.github/workflows/ci.yaml` runs on push, pull request and manual dispatch: a Python 3.11 and 3.13 matrix with `ruff check .`, `ruff format --check .`, pytest with `--cov=lib/npu_harness --cov=skills --cov=evals --cov=scripts --cov-branch --cov-fail-under=100`, `scripts/plugin_health.py --no-claude`, and `scripts/cli/npu-gate ci` for every `examples/*/` project that has `.npu/state.json` (no `examples/` folder, or a project still without a state, is skipped with a notice); and a Node 22 job that installs `@anthropic-ai/claude-code` and runs `claude plugin validate --strict .`.
