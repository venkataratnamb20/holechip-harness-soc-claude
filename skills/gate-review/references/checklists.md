# Gate checklists: G0 to G4

Used by the `gate-review` skill, `/npu:gate` and `npu:gate-reviewer`. Kinds:

- **automated**: copy the result of `npu-gate check G<n>`; cite the check line.
- **required**: human judgement; a fail makes the verdict `fail`.
- **advisory**: human judgement; a fail goes into the notes only.

Read every item against the project facts in `npu-state show --json` and `CLAUDE.md`: product kind (NPU, SoC, IP block), `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle`, `none`), `pdk`, `shuttle`, `tile`, `automotive`, `business_model` and `as_of`. Items marked **automotive** apply only when `automotive` is true (otherwise `n/a`, which counts as pass); items marked **tile fit** apply only to a shuttle pilot.

**Versioning.** Every product-research and architecture-and-plan document (not the generated `traceability.md` and `allocation.md`) and the risk register carry a control table and a revision history; `docs_versioned` checks them. At a pass, `/npu:gate` runs `npu-gate approve-docs`, which sets the gate's versioned documents to `Approved` at the next major version with a revision row: the risk register at every gate (from G0), the stage's documents, at G2 any concept or competition document edited after G1, which it re-approves (for example `1.0` → `2.0`), and at G4 any S4 document not already approved at its current version. The gate then commits the project path, records the gate (which tags the commit) and commits the record. The reviewer checks the documents as they stand (normally `Draft` or `Review`); approval comes after the verdict.

**Unattended runs.** A gate recorded with a reviewer ending in `(unattended)` passed on the automated checks only; its notes list the human-judgement items as "pending human confirmation". Treat those items as not yet judged: an attended run confirms them or reopens the gate.

**Evidence.** `npu-trace evidence` lists numbers in prose and tables that carry neither an evidence tag (`[S#]`, `[A#]`) nor a trace ID. In main stage 2 a `RUN-` ID is evidence only while the run is fresh: `npu-perf check` lists stale or missing runs (`perf_runs_intact` fails on them). One tag in a table row covers every number repeated in that row. Documents cite each other by document ID (`EDGELLMM2-PR-SRS`) or row ID (`REQ-PERF-001`), never by version, because versions change at every approval.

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

## G3 Architecture review (closes S4, next S5, freeze: `docs/architecture-and-plan/architecture/**`, `perf/**`, `model/**`)

S4 is research-led: the architecture is chosen from a sourced survey of the state of the art and a scored comparison of at least three candidates, then shown to meet the frozen specification. Read every item against `docs/dev/phase2-contract.md` §4.1 and §6 and the G3 params in `config/gates.toml` (`kpi_margin_pct`, `min_references`, `min_candidates`).

| Item | Kind | Pass when |
| --- | --- | --- |
| G3-A1 `artifacts_exist` | automated | The ten S4 documents, `allocation.md`, `perf/model.toml`, `perf/arch.toml`, `perf/kpis.toml` and `model/vectors/manifest.toml` exist |
| G3-A2 `state_valid` | automated | State matches its schema; G0 to G2 records exist and agree with the state's digests |
| G3-A3 `docs_versioned` | automated | Every S4 document has a valid control table (`<PREFIX>-AP-<FILE>`) and a revision row matching its version |
| G3-A4 `sota_survey_valid` | automated | Reference-architecture and Technique tables valid: at least `min_references` sourced references, two or more dataflows, years not after `as_of`, every Technique's Refs defined, every `[S#]` listed under `## Sources`; every `COMP-` of the S2 Competitor table cited in a REF row or noted under `## Competitor coverage`. A `warning:` in the detail lists REF rows resting only on URLs the source pack does not pin |
| G3-A5 `selection_valid` | automated | Selection matrix and Candidate table valid: weights sum to 1, every criterion cites existing `REQ-` IDs, every candidate scored, totals equal the Candidate scores, at least `min_candidates` candidates, exactly one `Selected` with the highest score, every `REF-`, `TECH-` and `DP-` defined, and the selected candidate's design points include the design point selected in `design-space.md` |
| G3-A6 `workload_analysis_valid` | automated | Operator table valid and equal to its `workload` run; every `WL-` modelled (or listed under `## Not modelled`); decoder workloads have prefill and decode rows |
| G3-A7 `roofline_valid` | automated | Roofline arithmetic consistent and equal to its `sweep` run; every Point is a design point |
| G3-A8 `design_space_valid` | automated | At least three design points equal to their `sweep` runs; exactly one `Yes` and at most one `Pilot`, each feasible in its run |
| G3-A9 `kpis_met` | automated | KPI rows equal their `kpi` runs, each at the `Yes` or the `Pilot` point; every Verdict `Pass` with Margin ≥ `kpi_margin_pct` (exact `= X` targets: within 0.5 %, no margin); every `Must` `REQ-PERF-` verified by `Analysis` or `Simulation` covered by a KPI, Numerics or ISA row (`Test`, `Inspection` and `Demonstration` ones are covered by VP rows at G4); prefill and decode rows present for a language-model workload |
| G3-A10 `numerics_valid` | automated | Numerics table valid; every Golden function measured in the golden run within its Max error |
| G3-A11 `golden_model_verified` | automated | `golden-model.md` cites one fresh, `ok` golden run; the vector manifest's hashes match |
| G3-A12 `isa_valid` | automated | ISA table valid; every Block defined |
| G3-A13 `arch_spec_valid` | automated | Block, Memory and Partition tables valid; the selected `DP-` named in prose; every cited `BLK-` defined |
| G3-A14 `perf_runs_intact` | automated | Every cited `RUN-` exists, has the right kind and is not stale |
| G3-A15 `allocation_complete` | automated | Every `Must` REQ in `PERF`, `PWR`, `AREA`, `MEM`, `NUM`, `IF`, `CLK` allocated to a Block, Memory, Numerics, ISA or KPI row; `allocation.md` current |
| G3-A16 `frozen_intact` | automated | Files frozen at G1 and G2 unchanged, or changed only under an ECO |
| G3-A17 `no_placeholders` | automated | No placeholder tokens or template example rows in the S4 documents |
| G3-H1 State of the art covered | required | `sota-survey.md` covers the state of the art relevant to the product segment and kind: open-source designs, research (papers, ISSCC and Hot Chips disclosures) and commercial products (datasheets, IP briefs), including the S2 competitors that disclose an architecture; segments or vendors that disclose nothing are named as gaps, not skipped. G3-A4 only checks that every `COMP-` is mentioned; judge the depth: a competitor whose architecture is disclosed (paper, talk, white paper, datasheet block diagram) is surveyed as a REF row, not dismissed as a gap, and each gap's reason holds. For a non-NPU SoC or an IP block, the survey covers its own class of design (for example open RISC-V microcontrollers and their security blocks) |
| G3-H2 Sources pinned and dated | required | Every reference's source is pinned in the source pack (`npu-source check` green) or is a stable URL, with the page cited for numbers; `npu-source check` says nothing about unpinned URLs, so read G3-A4's warning and judge each unpinned key reference; every source is dated on or before `as_of`; Confidence is honest (`Low` for marketing claims and for numbers derived rather than published); no reference number is invented to fill a cell (`n/a` instead) |
| G3-H3 Candidates genuinely different | required | At least `min_candidates` candidates that differ in a way the workloads care about (dataflow, memory hierarchy, numerics, non-GEMM support or compute organisation), not sizes of one design; each is built from surveyed references and techniques (`Based on`, `Techniques`) and modelled as design points in the same `sweep` run |
| G3-H4 Criteria reflect the SRS priorities | required | Every selection criterion cites the `REQ-` IDs it measures; weights follow the requirements' priorities (`Must` criteria carry most of the weight) and are justified in prose; scores rest on modelled results (`RUN-`) or survey evidence (`REF-`, `[S#]`), not opinion; the Rationale of each rejected candidate names the criterion or KPI it misses |
| G3-H5 Selection ADR | required | An ADR records the decision: the options (every candidate), the trade-offs, the selected candidate and design point, why the runner-up lost, and the consequences for S5 and the risk register; it cites `architecture-selection.md` and the sweep run |
| G3-H6 Dataflow and sizing justified | required | The selected dataflow, array shape, on-chip memory and DRAM bandwidth follow from the workload analysis and the roofline (for example a decode phase that is memory-bound is sized by bandwidth and weight compression, not by peak compute) |
| G3-H7 Fits the S3 budget | required | The selected design point's area, power and peak compute fit the PPA budget roots with their margins; numbers that changed against S3 are recorded in an ADR |
| G3-H8 Tile fit | required, tile fit | Estimate mode: the selected design point's area at the planned utilisation fits the tile configuration recorded in S3, or the new estimate and slot count are recorded. Fixed mode: it fits the fixed tile, or the fit plan in the ADR says how |
| G3-H9 KPI margins credible | required | Margins meet `kpi_margin_pct` and rest on stated, tagged assumptions (`[tech]` constants, utilisation and every per-point override in `perf/arch.toml`, each with its basis in `design-space.md`); a KPI met only through an optimistic utilisation or bandwidth assumption is a finding; pilot KPIs use the pilot PDK's constants; an exact target copies a requirement that fixes a value; no contrived KPI stands in for a requirement a Numerics, ISA or VP row should cover; prefill and decode both covered for language-model workloads; **power and energy are at the plane the requirement states**: a battery, module or board target is compared with supply-referred figures (`regulator_efficiency` set in `perf/arch.toml` with its topology tagged in `design-space.md`) or with a conversion written out, never with core-rail power |
| G3-H10 Numerics accuracy | required | The chosen number formats keep the workloads' accuracy targets (`WL-` rows) within the stated delta against the floating-point reference, by a cited quantization result or a measured evaluation; every non-GEMM operator has a method and an error bound; output formats fit the production sizes (a softmax output LSB below `1/(2 × row length)` for the longest sequence the requirements name, and its row sum within the stated tolerance in the manifest) |
| G3-H11 Golden-model coverage | required | Every ISA operation that transforms data (GEMM, elementwise, pooling, masking, gated multiply, convolution, crypto or DSP modes, each mode of a multi-mode command) has a Numerics row with a golden-model function, tests and vectors in the manifest; only data movement and configuration commands are exempt. The vectors include the production sizes (the longest sequence and the hidden size), not only short rows; probability outputs record a row-sum check. The model is bit-exact integer arithmetic where the hardware is, and its tests pass in the cited run |
| G3-H12 ISA reviewed against compiler needs | required | The compiler engineer's ISA covers every operator in the workload analysis or names its CPU or host fallback; operand widths and descriptor fields fit the memory map and the lowering path; for a SoC without its own ISA, the programming model's commands or descriptors are complete |
| G3-H13 Accountable sign-off | required | The chief architect's review of the selection and the architecture spec is recorded (ADR or a dated line in the `architecture-spec.md` header) |
| G3-H14 Change control configured | required | `config/gates.toml` lists the G3 freeze globs. The user's acceptance that G3 freezes the architecture documents, `perf/**` and the golden model is asked by the main session before recording, not judged by the reviewer |
| G3-H15 Evidence tags | required | `npu-trace evidence docs/architecture-and-plan/architecture` reports no number without a tag, trace ID or fresh `RUN-`, or each one is justified; `npu-perf check` is green |
| G3-H16 Risks updated | advisory | Architecture risks (model uncertainty, unproven technique, bandwidth or utilisation margin, IP availability) are in the risk register |
| G3-H17 Security allocation | advisory | Every `REQ-SEC-` requirement is allocated to a block (debug lock, secure boot, key storage) or the architecture spec says why not |
| G3-H18 Safety mechanisms | required, automotive | Every `REQ-SAF-` requirement is allocated to a block with its safety mechanism (ECC, parity, lockstep, watchdog) and the mechanism's diagnostic coverage target |
| G3-H19 Partition consistent with the power states | required | Every function of the Partition table and every host or CPU fallback of `isa.md` runs on a block that is powered in each S3 power state in which the function must run (`power-states.md`): no front end, decision step or fallback on a core that a listening or sleep state turns off; wake latencies of the states allow the blocks that must wake |

## G4 Micro-architecture review (closes S5, next S6, freeze: `docs/architecture-and-plan/**`, `constraints/upf/**`)

S5 is produced by `/npu:uarch` (lead `npu:rtl-designer`). G4 cannot be recorded before G3 is passed: `npu-gate check G4` prints a warning while it is not, and a review of S5 then is a pre-review. The S5 documents are `microarch-spec.md`, `register-map.md`, `clock-reset.md`, `power-intent.md`, `block-budget.md`, `verification-plan.md`, `dft-plan.md` and `pd-plan.md` under `docs/architecture-and-plan/micro-architecture/`, plus `constraints/upf/top.upf` (written by `skills/low-power-upf/scripts/upf_draft.py`) and `rtl/regs/<block>.rdl` (written by `skills/register-map/scripts/regmap.py`). Before scoring, run both scripts with `--check` (read-only) and cite their output.

| Item | Kind | Pass when |
| --- | --- | --- |
| G4-A1 `artifacts_exist` | automated | The eight S5 documents, `constraints/upf/top.upf` and `allocation.md` exist |
| G4-A2 `state_valid` | automated | State matches its schema; G0 to G3 records exist and agree with the state's digests |
| G4-A3 `docs_versioned` | automated | Every S5 document has a valid control table and a revision row matching its version |
| G4-A4 `microarch_valid` | automated | Sub-block and Port tables valid; every block has sub-blocks and ports; clocks and power domains exist |
| G4-A5 `regmap_valid` | automated | Register table valid: alignment, no overlaps, fields inside the width and not overlapping, reset values fit |
| G4-A6 `clocks_valid` | automated | Clock, Reset and CDC tables valid; every clock crossing has a CDC row |
| G4-A7 `power_intent_valid` | automated | Power-domain table valid; states exist in the S3 power-state table; `constraints/upf/top.upf` (the production die) declares every domain and names isolation for every switchable one and retention for every switchable one whose Retention is not `none` |
| G4-A8 `block_budget_valid` | automated | Block budgets add up, roots tie to the S3 PPA budget, every block has an `Area (pilot)` or `Area (production)` row (cell area) |
| G4-A9 `verification_planned` | automated | VP table valid; every block and every testable `Must` REQ (Verification `Test`, `Simulation`, `Demonstration` or `Inspection`) has a VP row |
| G4-A10 `dft_plan_valid` | automated | DFT table valid; scan and JTAG rows for a shuttle or commercial pilot (a row whose Approach starts with `Deferred` or `Not in pilot` may have Target `n/a`) |
| G4-A11 `pd_plan_valid` | automated | PD table valid; die area, utilisation and clock given (the pilot die's for a shuttle pilot); the blocks' cell-area leaves fit the die at the utilisation and the die fits a fixed tile |
| G4-A12 `allocation_complete` | automated | REQ to block allocation complete and every testable `Must` REQ verified by a VP row; `allocation.md` current |
| G4-A13 `frozen_intact` | automated | Files frozen at G1 to G3 (including `perf/**` and `model/**`) unchanged, or changed only under an ECO |
| G4-A14 `no_placeholders` | automated | No placeholder tokens or template example rows in the S5 documents |
| G4-H1 Features final | required | Every block's sub-blocks implement exactly the functions of the architecture spec and the selected candidate; no feature is left "optional" or "later" without an ADR, so S6 implements this and nothing else |
| G4-H2 Ports frozen | required | The Port table is complete for every block; widths, protocols and clocks agree with `interfaces.md` and the architecture spec; every master and slave port has its counterpart; firmware-facing ports (interrupts, mailboxes, DMA requests) are reviewed by the compiler engineer; the RTL designer and the chief architect have signed off the port list with a dated sign-off line in `microarch-spec.md` (or an ADR) |
| G4-H3 Registers reviewed for firmware | required | The compiler engineer (driver and firmware view) has reviewed the register map and signed it off with a dated line in `register-map.md`: access types, reset values, field layout, interrupt and status semantics (`RW1C`), nothing firmware needs is missing (every ISA command, mode and key or table location it needs has its registers); `python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py --check` is clean, which also compares the existing `rtl/regs/*.rdl` with the table (`rdl-drift`); the SystemRDL compiles where PeakRDL is installed (`npu-lint` is clean) |
| G4-H4 Clock, reset and CDC strategy | required | Every crossing uses a synchronizer that fits the signal (level, pulse, bus); reset assertion and release are stated per domain; the strategy is recorded in `clock-reset.md` or an ADR |
| G4-H5 Power intent matches the power states | required | Power domains, switchability, isolation and retention implement the S3 power-state table (entry and exit latencies achievable); no function runs in a state on a domain that state turns off (G3-H19); the UPF draft agrees (`python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py --check` and `npu-lint constraints/upf/top.upf` clean) |
| G4-H6 Block budgets close | required | Block area and power budgets sum within the S3 roots with margin and agree with the selected design point's modelled area and power |
| G4-H7 Verification plan covers the design | required | Every `Must` REQ and every block has a VP row with a sensible method (simulation against the golden model for datapaths, formal for control and protocols), a measurable coverage goal and a stage |
| G4-H8 DFT plan fits the pilot | required | Shuttle or commercial pilot: scan and JTAG access planned with coverage targets (typ. ≥ 99 % stuck-at) or reasons; FPGA or no-build pilot: DFT deferred with the reason |
| G4-H9 PD plan fits the tile | required, tile fit | Die area, utilisation, clock and macro plan fit the tile (fixed size) or the estimate, and respect the shuttle's IO count and pad ring |
| G4-H10 Change control configured | required | `config/gates.toml` lists the G4 freeze globs. The user's acceptance that G4 freezes `docs/architecture-and-plan/**` and the UPF is asked by the main session before recording |
| G4-H11 Evidence tags | required | `npu-trace evidence docs/architecture-and-plan/micro-architecture` reports no number without a tag or trace ID, or each one is justified |
| G4-H12 Risks updated | advisory | Micro-architecture risks (timing at the target clock, CDC, power-gating, IP integration) are in the risk register |
| G4-H13 Safety in the micro-architecture | required, automotive | Safety mechanisms for every `REQ-SAF-` requirement appear in the sub-blocks (ECC on SRAM, parity, watchdog, lockstep) and have VP rows |
