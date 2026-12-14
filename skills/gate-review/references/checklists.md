# Gate checklists: G0, G1, G2

Used by the `gate-review` skill, `/npu:gate` and `npu:gate-reviewer`. Kinds:

- **automated**: copy the result of `npu-gate check G<n>`; cite the check line.
- **required**: human judgement; a fail makes the verdict `fail`.
- **advisory**: human judgement; a fail goes into the notes only.

Read every item against the project facts in `npu-state show --json` and `CLAUDE.md`: product kind (NPU, SoC, IP block), `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle`, `none`), `pdk`, `shuttle`, `tile`, `automotive`, `business_model` and `as_of`. Items marked **automotive** apply only when `automotive` is true (otherwise `n/a`, which counts as pass); items marked **tile fit** apply only to a shuttle pilot.

**Versioning.** Every product-research document and the risk register carry a control table and a revision history; `docs_versioned` checks them. At a pass, `/npu:gate` runs `npu-gate approve-docs`, which sets the gate's versioned documents to `Approved` at the next major version with a revision row: the risk register at every gate (from G0), the stage's documents, and at G2 any concept or competition document edited after G1, which it re-approves (for example `1.0` → `2.0`). The gate then commits the project path, records the gate (which tags the commit) and commits the record. The reviewer checks the documents as they stand (normally `Draft` or `Review`); approval comes after the verdict.

**Unattended runs.** A gate recorded with a reviewer ending in `(unattended)` passed on the automated checks only; its notes list the human-judgement items as "pending human confirmation". Treat those items as not yet judged: an attended run confirms them or reopens the gate.

**Evidence.** `npu-trace evidence` lists numbers in prose and tables that carry neither an evidence tag (`[S#]`, `[A#]`) nor a trace ID. One tag in a table row covers every number repeated in that row. Documents cite each other by document ID (`EDGELLMM2-PR-SRS`) or row ID (`REQ-PERF-001`), never by version, because versions change at every approval.

**As-of mode.** When `as_of` is in the past, evidence dated on or before `as_of` satisfies a source item; a source dated after it does not, and using one is a finding. "Not available at the time" (for example no benchmark suite or open shuttle existed yet) is an acceptable, sourced or assumed, answer.

## G0 Kickoff (closes S0, next S1, freeze: none)

| Item | Kind | Pass when |
| --- | --- | --- |
| G0-A1 `artifacts_exist` | automated | `.npu/state.json`, `CLAUDE.md`, `config/toolchain.lock` exist |
| G0-A2 `state_valid` | automated | State matches `schemas/state.schema.json` and every decided gate has its record |
| G0-A3 `toolchain_lock` | automated | Lock exists and parses |
| G0-H1 Project guide | required | `CLAUDE.md` records the project settings (product kind, segment, pilot, PDK, shuttle, tile, business model, automotive, EDA vendor preference, as-of date, tracker, CI), lists the stage commands and layout-v2 artifact paths, and states the versioning, evidence and ECO rules |
| G0-H2 Required tools | required | `npu-state doctor` shows Python 3.11 or newer and git; optional-tool warnings have a plan for this pilot kind (container, FPGA flow, or later stage) |
| G0-H3 Risk register seeded | required | `docs/program/risk-register.md` validates and carries a control table and revision history (`approve-docs` approves it at this gate and every later one); every open risk has an owner; seed risks that do not apply are closed with a reason, not deleted |
| G0-H4 Version control | advisory | The project is inside a git work tree (`git rev-parse --is-inside-work-tree`), as its own repository or nested in another one (for example `examples/<name>`; gate commits are limited to the project path), and `.gitignore` keeps logs and NDA data out |
| G0-H5 Tracker decision | advisory | `CLAUDE.md` has a tracker line (Linear, GitHub Issues or markdown) matching state `tracker` |
| G0-H6 Claude Code only | advisory | No configuration for other agent tools was created |
| G0-H7 CI workflow | advisory | When state `ci` is `github`: `.github/workflows/npu-product-research.yaml` exists and runs `npu-gate ci` |
| G0-H8 EDA vendor preference | advisory | State `eda_vendor` is set (a vendor or `undecided`) and recorded in `CLAUDE.md` as a deferred-track preference only |

## G1 Concept approval (closes S2, next S3, freeze: `docs/product-research/concept/mrd.md`)

| Item | Kind | Pass when |
| --- | --- | --- |
| G1-A1 `artifacts_exist` | automated | All ten S1 and S2 files exist |
| G1-A2 `ideas_valid` | automated | Idea table valid, at least one `Pursue` |
| G1-A3 `workloads_valid` | automated | Workload table valid |
| G1-A4 `mrd_valid` | automated | MRD table valid; every Evidence cell set |
| G1-A5 `mrd_differentiators` | automated | `## Differentiators` with at least three bullets |
| G1-A6 `competitors_valid` | automated | Competitor table valid; Source and Confidence set |
| G1-A7 `scorecard_valid` | automated | Weights sum to 1.00 within the tolerance; scores 0–10; `## Weighted totals` present |
| G1-A8 `no_placeholders` | automated | No placeholder tokens in machine tables |
| G1-A9 `frozen_intact` | automated | No file frozen by an earlier pass changed without an open ECO (on a first pass: nothing frozen yet, passes) |
| G1-A10 `docs_versioned` | automated | Every concept and competition document has a valid control table and a revision row matching its version |
| G1-A10 `state_valid` | automated | State matches its schema; every passed or waived gate has a matching record and frozen-file digest |
| G1-A11 `business_case_refreshed` | automated, advisory | `business-case.md` has a `## S2 refresh` heading (a warning only; G1-H9 is the binding item) |
| G1-H1 Idea choice | required | The `Pursue` idea's scores match its rationale, and the dropped ideas say why |
| G1-H2 Market or value numbers | required | For a commercial or `ip-licensing` model: TAM, SAM and SOM each carry `[S#]` or `[A#]`, SOM ≤ SAM ≤ TAM, units and years stated (`ip-licensing`: per revenue stream, licence fees and royalties, with unit counts never added across different units). For open-source, academic or internal models: the adoption or cost-avoidance measure that replaces revenue is stated, tagged and sized the same way |
| G1-H3 Workload coverage | required | Workloads cover the segment's reference workloads, each with a metric and a target: LLM prefill and decode when the segment runs decoder models; otherwise the segment's own reference workloads (encoder NLP, speech, vision, sensing) or, for a non-ML SoC, its use cases |
| G1-H4 Cost and pilot | required | The NRE model matches the pilot kind: `open-shuttle` or `commercial-shuttle` names the shuttle (state `shuttle` set, or chosen in the NRE model) with a dated source and prices the tile count (the fixed size, or the current estimate with its basis); `fpga` names the board or device and its cost; `none` states why no build is planned. The business case either closes on the business model's own measure or states the gap and what would close it |
| G1-H5 Competitor evidence | required | Spot-checked numbers resolve to sources; `Low` confidence rows do not drive a differentiator on their own |
| G1-H6 Benchmark normalization | required | Normalized rows state model (or use case), precision and scenario; the normalized unit is the same within a comparison. If competitors publish no comparable metric, the benchmarks file says so with sources and the scorecard does not pretend otherwise |
| G1-H7 Scorecard honesty | required | Weights are justified in prose; `OURS` scores cite `MR-` or `WL-` targets |
| G1-H8 Differentiators agreed | required | Each bullet traces to a scorecard gap, a `COMP-` row or a source; a bullet that rests on an axis outside the scorecard (openness, licensing, ecosystem, availability) or a lead over a named subset says so; the line after the bullets records the product manager's dated agreement |
| G1-H9 Business case refreshed | required | `business-case.md` has an S2 section linking the competitive brief and the weighted totals |
| G1-H10 Risks updated | advisory | Business and competitive risks found in S1–S2 are in the risk register |
| G1-H11 Evidence tags | required | `npu-trace evidence` on the ten files reports no number without a tag or trace ID, or each one it reports is justified (a list index, a date, a model name); one tag per table row covers the numbers repeated in that row; spot checks confirm that tags resolve; cross-document citations use document or row IDs, not versions; in as-of mode, no cited source is dated after `as_of` |
| G1-H12 Automotive market needs | required, automotive | The MRD has market requirements for the target ASIL and AEC-Q100 temperature grade, each with evidence (customer, segment norm or source) |

## G2 Spec freeze (closes S3, next S4, freeze: `docs/product-research/**`)

| Item | Kind | Pass when |
| --- | --- | --- |
| G2-A1 `artifacts_exist` | automated | All seven S3 files exist |
| G2-A2 `prd_valid` | automated | PRD table valid |
| G2-A3 `srs_valid` | automated | SRS rows have valid ID, "shall", owner, priority, measurable acceptance criterion, verification and status |
| G2-A4 `spec_valid` | automated | Spec table valid; header block with status `Target` |
| G2-A5 `trace_complete` | automated | No dangling references; every `Must` MR covered |
| G2-A6 `no_placeholders` | automated | No placeholder tokens in machine tables |
| G2-A7 `budget_valid` | automated | Budget rows sum to their parents with consistent units and no cycles |
| G2-A8 `frozen_intact` | automated | `docs/product-research/concept/mrd.md` (frozen at G1) unchanged since G1, or changed only under an ECO |
| G2-A9 `docs_versioned` | automated | Every requirements document (not `traceability.md`) has a valid control table and a revision row matching its version |
| G2-A10 `automotive_requirements` | automated | Automotive off: passes ("automotive profile off"). On: at least one `REQ-SAF-NNN` row, a `Safety` spec row naming an ASIL, and a spec row naming an AEC-Q100 grade |
| G2-A9 `state_valid` | automated | State matches its schema; G0 and G1 records exist and agree with the state's digests |
| G2-H1 Requirement quality | required | Sampled `REQ-` rows are single, unambiguous and testable; acceptance criteria name a number and a condition |
| G2-H2 Budget closes | required | Margins are stated and sensible, and the spec sheet's power, area and performance rows agree with the budget roots; power-state and interface numbers cite budget rows |
| G2-H3 Power states and interfaces | required | Every power state and interface row links to a `REQ-`; latencies and rates carry tags; for a microcontroller-class SoC, peripheral instance counts are sized from use cases |
| G2-H4 Spec-sheet coverage | required | Every `Must` REQ appears in a `SPEC` row or has a non-`Test` verification with a reason |
| G2-H5 Decisions recorded | required | ADRs in `docs/decisions/` cover: the pilot form and node (shuttle and PDK; FPGA device; or "no build" with the reason; for `--pdk other`, the node chosen elsewhere); the number formats when the `NUM` area applies, or the core ISA or datapath width for a non-ML SoC; and the host or system interface (host bus for an accelerator, bus fabric and debug access for a microcontroller, integration interface for an IP block) |
| G2-H6 Accountable sign-off | required | The chief architect's review of the PPA budget and spec sheet is recorded (ADR or a dated line in the spec-sheet header) |
| G2-H7 Change control configured | required | `config/gates.toml` lists `docs/product-research/**` as G2 freeze globs and `CLAUDE.md` describes the ECO procedure. The user's acceptance of change control is asked by the main session before recording, not judged by the reviewer |
| G2-H8 Back-propagation | required | Workload targets in `workload-catalogue.md` agree with the SRS and spec sheet, or an ADR records the change |
| G2-H9 Risks updated | advisory | Technical risks from S3 (for example budget margin, unproven IP) are in the risk register |
| G2-H10 Tile fit | required, tile fit | Estimate mode: the PPA budget's pilot area tree gives a die-area estimate with planned utilisation, and the smallest tile configuration and slot count that fit are recorded (spec sheet or NRE model). Fixed mode: the pilot area tree's root equals the fixed area (so `budget_valid` enforces the fit), a ranked fit plan with estimated savings exists (scaled array or datapath, less SRAM, lower precision, bit-serial or time-multiplexed compute, FPGA companion, split across tiles or slots, critical block only), and an ADR records the choice |
| G2-H11 ISO 26262 safety requirements | required, automotive | `REQ-SAF-NNN` rows state the safety goals, the ASIL of each goal, SPFM and LFM targets for that ASIL, and the fault-tolerant time interval (FTTI), each with a measurable acceptance criterion and a verification method |
| G2-H12 AEC-Q100 grade | required, automotive | A spec row names the AEC-Q100 temperature grade, justified by the mission profile in the SRS or an ADR, and the thermal and reliability rows agree with it |
| G2-H13 Cybersecurity | advisory, automotive | ISO/SAE 21434 cybersecurity goals were considered (`REQ-SEC-` rows or a stated reason why not) |
| G2-H14 Evidence tags | required | `npu-trace evidence docs/product-research/requirements` reports no number without a tag or trace ID, or each one is justified; one tag per table row covers the numbers repeated in that row; documents cite each other by document or row ID, not by version; concept documents edited after G1 are listed for re-approval by `approve-docs` |
