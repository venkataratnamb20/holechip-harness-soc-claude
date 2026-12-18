# Phase 2 build contract: architecture and plan (S4–S5, G3–G4)

This file fixes the interfaces every Phase 2 component must follow, so skills, commands, subagents, hooks, CLIs and the MCP server written in parallel fit together. It extends [phase1-contract.md](phase1-contract.md): everything Phase 1 defines (state, gate records, CLIs, versioning, evidence tags, the guard, `npu-gate ci`) applies unchanged unless this file says otherwise. If something here conflicts with [PLAN.md](../PLAN.md), this file wins for Phase 2.

Main stage 2 (architecture and plan) covers two sub-stages and two gates:

| Sub-stage | Command | Lead subagent | Accountable | Exit gate |
| --- | --- | --- | --- | --- |
| S4 Architecture & performance model | `/soc:arch` | `chief-architect` | `chief-architect` | G3 Architecture review |
| S5 Micro-architecture | `/soc:uarch` | `rtl-designer` | `chief-architect` | G4 Micro-architecture review |

S4 is responsible work for `chief-architect`, `architecture-researcher`, `performance-modeler` and `ml-numerics-engineer`, with `compiler-engineer` for the ISA. S5 is led by `rtl-designer`, with `dv-engineer` (verification plan), `dft-engineer` (DFT plan) and `physical-design-engineer` (physical-design plan).

**S4 is research-led.** The architecture is chosen from the state of the art, not invented in isolation, and the choice must be shown to meet the frozen specification:

1. **Research** (`architecture-researcher`, skill `architecture-research`): survey published and shipping NPU and accelerator architectures (papers, open-source designs, datasheets, Hot Chips and ISSCC disclosures) into a sourced Reference-architecture table and a Technique table (`sota-survey.md`), with every source pinned in the source pack (`npu-source`).
2. **Workloads** (`performance-modeler`): what the SRS workloads demand (`workload-analysis.md`).
3. **Candidates and selection** (`chief-architect`, skill `architecture-selection`): build at least three candidate architectures from the surveyed references and techniques, map each to design points in `perf/arch.toml`, model them (`npu-perf sweep`), score them in a weighted matrix whose criteria cite `REQ-` IDs (`architecture-selection.md`), and record the choice in an ADR.
4. **Proof** (`performance-modeler`, `ml-numerics-engineer`, `compiler-engineer`): roofline, KPIs with margin at the selected design point, numerics and golden model, ISA, architecture spec.

**Hardening in 0.7.0.** Five example projects passed every automated check of G3 and G4 and then failed both gates in independent review, on gaps the checks could not see: accuracy asserted instead of shown, datapath semantics (bias, zero points, clamps) missing from the golden model, the Numerics table and the ISA together, commands with no port or register to arrive at, resets and crossings missing against the documents' own rules, power states without a budget or a sequence, and a verification plan that could not judge the pilot. The rules marked "added in 0.7.0" below close what data can decide: three tables (Datapath and Accuracy in numerics.md, Pilot cell count in block-budget.md), five checks (`accuracy_evidenced`, `isa_operands_complete`, `adrs_decided` at G3; `isa_delivered`, `adrs_decided`, `issued_after_architecture` at G4) and new rules inside `numerics_valid`, `clocks_valid`, `power_intent_valid`, `block_budget_valid` and `verification_planned`. What an existing project must add, and what stays a reviewer's judgement, is in [phase2-hardening-0.7.0.md](phase2-hardening-0.7.0.md).

Exit criteria (PLAN.md): G3 — the selected architecture comes from a sourced survey and a scored comparison of at least three candidates, and the performance model meets the KPIs on the reference workloads with margin, at prefill **and** decode for a language-model workload; golden model v1 passes its tests. G4 — features final, registers defined, ports frozen, block budgets close, and the verification, DFT and physical-design plans exist.

## 1. Repository layout additions

```text
lib/npu_harness/runs.py          # run records (perf/runs/*.json): IDs, digests, staleness  [shared, written first]
lib/npu_harness/perfmodel.py     # analytical performance, power and area engine (pure)
lib/npu_harness/perfinputs.py    # parse and check perf/model.toml, perf/arch.toml, perf/kpis.toml
lib/npu_harness/goldenrun.py     # run the golden-model tests and read the vector manifest
lib/npu_harness/cli_perf.py      # npu-perf
lib/npu_harness/mcp_perf.py      # npu-perf mcp: the perfmodel MCP server
lib/npu_harness/allocation.py    # REQ -> BLK/KPI/VP allocation report (npu-trace allocation)
lib/npu_harness/lint.py          # npu-lint dispatch (hooks 7, 8, 10)
lib/npu_harness/cli_lint.py      # npu-lint
scripts/cli/npu-perf  scripts/cli/npu-lint
.mcp.json                        # adds the "perfmodel" server; .codex-plugin/mcp.json and .cursor-plugin/mcp.json too
skills/<name>/                   # the Phase 2 skills of section 9
agents/<name>.md                 # the Phase 2 subagents of section 8
```

All Python stays standard-library only at runtime (Python ≥ 3.11), functional, Google docstrings, TDD, 100 % line and branch coverage (Phase 1 §11).

## 2. Project artifact layout

Stage-2 paths are the **same in layout 1 and layout 2** (they start with `docs/`, `perf/`, `model/` or `constraints/`, so the layout root does not apply). In layout 2 every Markdown document under `docs/architecture-and-plan/` except the generated `allocation.md` is a **versioned document** (control table and revision history, Phase 1 §2) with document IDs `<PREFIX>-AP-<FILE>` (AREA `AP`). In layout 1 they carry no control table, as in Phase 1.

| Key | Path | Written by (skill or CLI) | Owner | Sub-stage | Machine tables |
| --- | --- | --- | --- | --- | --- |
| `perf_model` | `perf/model.toml` | transformer-workload-analysis | performance-modeler | S4 | TOML (§5.2) |
| `perf_arch` | `perf/arch.toml` | design-space-exploration | performance-modeler | S4 | TOML (§5.3) |
| `perf_kpis` | `perf/kpis.toml` | design-space-exploration | performance-modeler | S4 | TOML (§5.4) |
| — | `perf/runs/RUN-<10 hex>.json` | `npu-perf` | performance-modeler | S4 | JSON (§5.1) |
| `sota_survey` | `docs/architecture-and-plan/architecture/sota-survey.md` | architecture-research | architecture-researcher | S4 | Reference-architecture, Technique |
| `arch_selection` | `docs/architecture-and-plan/architecture/architecture-selection.md` | architecture-selection | chief-architect | S4 | Selection matrix, Candidate |
| `workload_analysis` | `docs/architecture-and-plan/architecture/workload-analysis.md` | transformer-workload-analysis | performance-modeler | S4 | Operator |
| `roofline` | `docs/architecture-and-plan/architecture/roofline.md` | roofline-analysis | performance-modeler | S4 | Roofline |
| `design_space` | `docs/architecture-and-plan/architecture/design-space.md` | design-space-exploration (+ dataflow-and-array-sizing, memory-hierarchy-sizing) | performance-modeler | S4 | Design-point |
| `performance_model` | `docs/architecture-and-plan/architecture/performance-model.md` | design-space-exploration | performance-modeler | S4 | KPI |
| `numerics` | `docs/architecture-and-plan/architecture/numerics.md` | numerics-quantization (+ nonlinear-ops-engine) | ml-numerics-engineer | S4 | Numerics; Datapath and Accuracy (added in 0.7.0, required by G3) |
| `isa` | `docs/architecture-and-plan/architecture/isa.md` | npu-isa-design | compiler-engineer | S4 | ISA |
| `arch_spec` | `docs/architecture-and-plan/architecture/architecture-spec.md` | architecture-spec-writer (+ memory-hierarchy-sizing, noc-and-interconnect) | chief-architect | S4 | Block, Memory, Partition |
| `golden_model` | `docs/architecture-and-plan/architecture/golden-model.md` | python-golden-model | ml-numerics-engineer | S4 | none; cites the golden `RUN-` |
| `golden_manifest` | `model/vectors/manifest.toml` | test-vector-generation | ml-numerics-engineer | S4 | TOML (§5.5) |
| — | `model/<package>/*.py`, `model/tests/test_*.py`, `model/vectors/*.jsonl` | python-golden-model, test-vector-generation | ml-numerics-engineer | S4 | code |
| `allocation` | `docs/architecture-and-plan/allocation.md` | `npu-trace allocation --write` | chief-architect | S4, S5 | generated |
| `microarch_spec` | `docs/architecture-and-plan/micro-architecture/microarch-spec.md` | microarch-spec-writer | rtl-designer | S5 | Sub-block, Port |
| `register_map` | `docs/architecture-and-plan/micro-architecture/register-map.md` | register-map | rtl-designer | S5 | Register |
| `clock_reset` | `docs/architecture-and-plan/micro-architecture/clock-reset.md` | clock-reset-cdc | rtl-designer | S5 | Clock, Reset, CDC |
| `power_intent` | `docs/architecture-and-plan/micro-architecture/power-intent.md` | low-power-upf | rtl-designer | S5 | Power-domain |
| `upf` | `constraints/upf/top.upf` | low-power-upf (`scripts/upf_draft.py`) | rtl-designer | S5 | UPF (§4.2) |
| `block_budget` | `docs/architecture-and-plan/micro-architecture/block-budget.md` | block-budget | rtl-designer | S5 | Budget (Phase 1 header); Pilot cell count (added in 0.7.0, required by G4 for an open-shuttle pilot) |
| `verification_plan` | `docs/architecture-and-plan/micro-architecture/verification-plan.md` | verification-plan | dv-engineer | S5 | VP |
| `dft_plan` | `docs/architecture-and-plan/micro-architecture/dft-plan.md` | dft-architecture | dft-engineer | S5 | DFT |
| `pd_plan` | `docs/architecture-and-plan/micro-architecture/pd-plan.md` | physical-design-plan | physical-design-engineer | S5 | PD |
| — | `rtl/regs/<block>.rdl` (optional, generated) | register-map (`scripts/regmap.py`) | rtl-designer | S5 | SystemRDL |

`npu_harness.layout` registers every key above (both layouts, same path); `Layout.documents()` includes the stage-2 Markdown documents except `allocation.md`; `Layout.versioned_documents()` adds them in layout 2; `validated_dirs` adds `docs/architecture-and-plan/` in both layouts. `perf/`, `model/` and `constraints/` are fixed project paths like `config/`.

## 3. IDs

New ID kinds (`npu_harness.ids.ID_PATTERNS`), citable and checked like the Phase 1 kinds:

| Prefix | Pattern | Meaning | Defined in |
| --- | --- | --- | --- |
| `BLK-<slug>` | `BLK-[a-z0-9]+(?:-[a-z0-9]+)*` | Architecture block | Block table, `architecture-spec.md` |
| `DP-NN` | `DP-\d{2,}` | Design point | Design-point table, `design-space.md` |
| `KPI-NN` | `KPI-\d{2,}` | Modelled KPI | KPI table, `performance-model.md` |
| `VP-NNN` | `VP-\d{3,}` | Verification-plan item | VP table, `verification-plan.md` |
| `RUN-<10 hex>` | `RUN-[0-9a-f]{10}` | Performance or golden-model run | `perf/runs/RUN-*.json` (a file per ID, like `docs/decisions/ADR-*`) |
| `REF-<slug>` | `REF-[a-z0-9]+(?:-[a-z0-9]+)*` | Surveyed reference architecture | Reference-architecture table, `sota-survey.md` |
| `TECH-NN` | `TECH-\d{2,}` | Architecture technique | Technique table, `sota-survey.md` |
| `CAND-NN` | `CAND-\d{2,}` | Candidate architecture | Candidate table, `architecture-selection.md` |

The allocation chain runs downward from the Phase 1 chain: `REQ → BLK` (Block, Memory, Numerics, ISA rows), `REQ → KPI`, `REQ → VP`, and `BLK → sub-block, port, register, clock, power domain, budget, VP`. Every `Block`/`Blocks` cell holds `BLK-` IDs (comma-separated where plural); every `Req` cell holds `REQ-` IDs. A prose citation of a `BLK-`, `DP-`, `KPI-`, `VP-` or `RUN-` ID that does not exist is a `dangling-reference` warning (Phase 1 §4 "Cited IDs"; a line that says `retired` or `withdrawn` retires the IDs it names, "KPI-09 is retired"); a `RUN-` ID is defined when `perf/runs/<ID>.json` exists.

**Revision history is not evidence.** The rows of the document control table and of the `## Revision history` table (header `| Version | Date | Author | Change |`) are history, not references: a `RUN-` ID there records which run an earlier version used, a `BLK-` or `KPI-` ID one that was merged or removed since. No ID there is a citation: `perf_runs_intact`, the golden-run lookup of golden-model.md (`numerics_valid`, `golden_model_verified`, `golden_coverage`, `isa_numerics_mapped`), the block check of `arch_spec_valid` and the dangling-reference warning of `npu-trace validate` (and `npu-gate ci`) ignore them, so the history may name superseded, stale or deleted runs. The same ID anywhere else in the document (prose, a machine table, a list) is a citation and must exist and, for a run, be fresh (`npu_harness.citations.without_records`).

The evidence lint (Phase 1 §4) counts a number as evidenced when its line carries a tag or cites a trace ID; the new kinds count as trace IDs. In stage-2 documents a `RUN-` ID is evidence: numbers produced by `npu-perf` cite their run.

## 4. Machine tables (exact headers, exact column order)

Phase 1 §4 rules apply: exact headers, several tables of one kind concatenated, no placeholders, `n/a` or `—` for an empty optional value, quoted text exempt. "Number" means a plain decimal (thousands separators allowed). Tolerances below are relative unless stated.

### 4.1 S4 tables

**Reference-architecture table** (sota-survey.md)
`| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |`
- ID: `REF-<slug>`, unique. Year: four digits, not after the year of S4's as-of date when one is set (the state's `stage_as_of.S4`, recorded with `npu-state as-of S4 <date>` when the survey runs later than the concept date, else `as_of`). Kind: `ASIC`, `IP`, `open-source`, `research` or `FPGA`. Dataflow: a Design-point dataflow (`weight-stationary`, `output-stationary`, `input-stationary`, `row-stationary`, `vector`, `scalar`, `configurable`, `other`); `configurable` is an array that runs several dataflows (Gemmini: weight- or output-stationary), named in the Compute cell, and counts as one distinct dataflow.
- Compute (for example `16x16 systolic, 256 INT8 MACs`), Precision, On-chip memory and Non-GEMM support (for example `softmax and LayerNorm in hardware` or `none documented`) are text; Peak TOPS and TOPS/W are numbers or `n/a` (never 0 for unknown); Process is text or `n/a`.
- Source: a URL or `[S#]` tag listed under `## Sources`, required. Confidence: `High`, `Medium` or `Low`.
- At least `min_references` rows (G3 param, default 6) and at least two distinct Dataflow values.
- **S2 competitor coverage.** Every `COMP-` ID of the S2 Competitor table (`competitors.md`) is cited in sota-survey.md: in any cell of a REF row (its Source cell or a text cell such as Compute), or in a `## Competitor coverage` section on a line that also says what is known of its architecture or why it is a gap (at least three words besides IDs and tags). The section cites the S2 row IDs and adds no number without a tag.
- **Pinned sources.** A REF row is pinned when one of its sources (a URL in the Source cell, or the `## Sources` entry of an `[S#]` tag it cites, indented continuation lines included) names a source-pack entry of `docs/research/sources/sources.toml` (its `name`) or links its `url` or `final_url`. A REF row whose sources hold URLs and none of them is pinned is reported as a warning, never a failure; a source without a URL (a project file) is neither.

**Technique table** (sota-survey.md)
`| ID | Technique | Category | Benefit | Cost | Evidence | Refs |`
- ID: `TECH-NN`, unique. Category: `dataflow`, `numerics`, `sparsity`, `memory`, `non-gemm`, `interconnect`, `scheduling`, `power` or `other`. Evidence: URL or `[S#]`. Refs: one or more `REF-` IDs defined in the Reference-architecture table. At least one row.

**Selection matrix** (architecture-selection.md)
`| Selection criterion | Weight | Req | <CAND-NN columns…> |`
- Found by the header prefix `Selection criterion | Weight | Req` (like the Phase 1 scorecard); every further column is a `CAND-` ID of the Candidate table, and every candidate has a column.
- Weight: decimals summing to 1.00 ± 0.01. Req: one or more `REQ-` IDs (each criterion traces to the specification). Scores: numbers 0–10.
- The document also holds a `## Weighted totals` section.

**Candidate table** (architecture-selection.md)
`| ID | Candidate | Based on | Techniques | Design points | Score | Decision | Rationale |`
- ID: `CAND-NN`, unique. Based on: one or more `REF-` IDs. Techniques: `TECH-` IDs or `—`. Design points: one or more `DP-` IDs defined in design-space.md. Score: the candidate's weighted total from the Selection matrix (within 0.05). Decision: `Selected`, `Fallback` or `Rejected`; exactly one `Selected`. At least `min_candidates` rows (G3 param, default 3).
- The selected candidate has the highest score (ties allowed) and its Design points include the design point marked `Selected: Yes` in design-space.md (the `Pilot` point need not be listed). Rationale: text; a rejected candidate names the criterion or KPI it misses.

**Operator table** (workload-analysis.md)
`| Workload | Phase | Operator | GOP | MB | Intensity | Run |`
- Workload: a `WL-` ID from the workload catalogue. Phase: `prefill`, `decode` or `single`. Operator: free text (for example `QKV projection`, `attention`, `softmax`, `FFN`, `norm`, `activation`, `RoPE`, `LM head`, `total`).
- GOP (giga-operations; one MAC is two operations), MB (megabytes moved to and from external memory) and Intensity (operations per byte = GOP × 1000 / MB; `—` when MB is 0) are numbers; Intensity must agree with GOP and MB within 1 %.
- Run: one `RUN-` ID of kind `workload`. Every row must equal the run's row with the same Workload, Phase and Operator (GOP, MB, Intensity within 1 %).
- Decode rows are per generated token at the mean context length `seq_in + seq_out / 2`; prefill rows cover the whole prompt.

**Roofline table** (roofline.md)
`| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |`
- Point: a `DP-` ID. Bound: `compute` or `memory`.
- Arithmetic: `Attainable = min(Peak × utilisation, Intensity × DRAM GB/s)` with the point's own utilisation (its `utilization` override, else `[tech]`); the validator checks `Attainable ≤ Peak` and `Bound` = `memory` exactly when `Intensity × DRAM GB/s < Peak × utilisation`, taking the utilisation the run records for that point (`points[].utilization`) and, for older runs without it, the run's `utilization`. All numbers equal the cited `sweep` run within 1 %.

**Design-point table** (design-space.md)
`| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |`
- ID: `DP-NN`, unique. Dataflow: `weight-stationary`, `output-stationary`, `input-stationary`, `row-stationary`, `vector`, `scalar`, `configurable` (several dataflows, the mode per layer chosen by the compiler) or `other`; it must equal the cited sweep run's `dataflow`, which `perf/arch.toml` sets. MACs: integer ≥ 1. Precision: free text such as `INT8`, `W4A8`, `FP16`.
- Selected: `Yes`, `No` or `Pilot`. Exactly one `Yes` per document: the production point. At most one `Pilot`: the point the shuttle or FPGA pilot builds (often evaluated with its own files such as `perf/pilot/*.toml` and so cited with its own `sweep` run). At least **three** design points (a design-space exploration compares options).
- Numbers equal the cited `sweep` run's point within 1 %; the `Yes` point and the `Pilot` point must each be `feasible` in the run they cite.

**KPI table** (performance-model.md)
`| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |`
- ID: `KPI-NN`, unique. Req: one or more `REQ-` IDs. Workload: `WL-` ID (or `—` for a point-level KPI such as area). Phase: `prefill`, `decode`, `single` or `—`.
- Target: a comparator and a number, `>= 20` or `<= 1.5` (`≥`/`≤` accepted, `T > 0`), or an exact value `= 16` (`== 16` accepted, `X ≥ 0`) for a requirement that fixes a value. Model: number. Margin: `(Model / T − 1) × 100` for `>=`, `(1 − Model / T) × 100` for `<=`; for `= X` it is 0 when `|Model − X| ≤ 0.5 %` of `|X|` (≤ 1e-9 when X is 0), else the negative miss `−100 × |Model − X| / |X|` (−100 when X is 0). The stated Margin agrees with the one recomputed from Target and Model within 0.5 percentage points or 0.1 % of the margin's magnitude, whichever is larger (`npu-perf` prints four significant digits, so pasted rows validate). Verdict: `Pass` when Margin ≥ 0, else `Fail`.
- Run: a `kpi` run whose `point` is the `Yes` design point or the `Pilot` design point; a table may cite several `kpi` runs (for example the production run and the pilot run). Rows equal their run's rows by ID (Model within 1 %, Verdict equal), and **every row of each cited run is in the table** (a row below the margin cannot be left out).
- **Metric area.** The table has no metric column, so a KPI's Unit stands for its metric (§5.6 default units, or the author's own) and names the one requirement area it measures (`npu_harness.allocation.kpi_area`), tried in this order on the lower-cased unit: `PWR` for power, energy and current (`W`, `mW`, `mJ/token`, `µJ`, `mA`) and per-watt or per-joule efficiency (`TOPS/W`, `frames/s per W`, `inferences/J`); `AREA` for area and gate counts (`mm2`, `mm2 die`, `µm²`, `kGE`); `MEM` for a memory capacity (`KB`, `MiB`, `bytes`; a rate such as `MB/s` is not); `CLK` for a frequency (`MHz`, `GHz`); `PERF` for anything else (throughput, latency, utilisation, peak TOPS, MACs, `frames/s`). A KPI row allocates and covers only the requirements of that area (`REQ-<AREA>-NNN`): a decode-rate KPI citing a memory requirement does not carry it.
- **Specified operating point.** The design points model the engine whose commands the ISA table lists. Production rows of the target spec sheet (Phase 1 Spec table, `SPEC-001`–`499`) bind the `Yes` point, pilot rows (`SPEC-501`–`999`) the `Pilot` point; a row is *served* when its Req cell cites a requirement allocated (Block, Memory or ISA row) to a block of the ISA table. The frozen value is the row's Typ, else its Max, else its Min. A point is bound by:
  - every served row whose Unit counts MACs (`MACs`, `MACs/cycle`, `MAC/clock`, `INT8 MACs`; not a rate);
  - one frequency row (`Hz`, `kHz`, `MHz`, `GHz`), the **engine clock**: among the served frequency rows that are not interface rows, the fastest whose requirement sits on a *compute block* (the Block of an ISA row whose Numerics cell names an op, not `—`), else the fastest of them all (a pilot clock often sits on a control block). An interface row (Category `Interfaces`, or a Req cell of `REQ-IF-` requirements only) never binds, so a 10 MHz SPI or flash clock on an ISA block cannot hold a 50 MHz engine; a slower reference, RTC or always-on clock of the engine's blocks is not the engine's clock (`npu_harness.checks._binding_rows`).

  The point's `Clock (MHz)` and `MACs` must not exceed what binds them (beyond the 0.05 % rounding of four significant digits): margins are judged at the specified operating point, and a faster clock or a larger array needs an ECO on the spec sheet first. Example: SPEC-101 `Clock | NPU clock | 500 | — | — | MHz | REQ-CLK-002` on the array binds DP-02, so DP-02 at 600 MHz fails; SPEC-510 `Interfaces | Slice host link | — | SPI | 10 | MHz | REQ-IF-501` binds nothing.
- **Cell and die area.** The engine's `area_mm2` is cell area (standard cells and macro outlines). The die-area requirements are the `REQ-` IDs of the S3 PPA budget's `Area (production)` root. An area KPI (unit of area `AREA`) citing one of them states die area: its Unit contains the word `die` (`mm2 die`), and the point's area constants then include placement utilisation (say so in design-space.md). Otherwise the die requirement is carried by a Block row and met by the production die fit of the PD plan (§4.2).

**Numerics table** (numerics.md)
`| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |`
- Op: free text (`GEMM`, `softmax`, `RMSNorm`, `LayerNorm`, `GELU`, `SiLU`, `RoPE`, …). Weights, Activations, Accumulator, Output: a format such as `INT4`, `INT8`, `INT16`, `INT32`, `INT64`, `UINT16`, `UINT32`, `FP8-E4M3`, `FP8-E5M2`, `FP16`, `BF16`, `FP32`, `MXFP4`, `MXINT8`, `UINT8`, or `—`.
- Max error: number ≥ 0 (the bound the hardware promises). Metric: `abs`, `rel`, `lsb` or `ulp`. Golden: the dotted name of the golden-model function (`npu_golden.softmax.softmax_i8`). Req: `REQ-` IDs.

**Datapath table** (numerics.md; added in 0.7.0)
`| Op | Bias | Zero point | Clamp | Rounding |`
- What each accumulating op does besides multiply and add. One row for every Numerics row whose Accumulator is not `—` (GEMM, convolution, a layer, requantisation, softmax, a norm), by its `Op` (case and spacing aside); a row whose Op is not in the Numerics table fails. Op unique.
- Bias, Zero point (input offsets and output zero points) and Clamp (activation clamps and saturation) each take one of three forms, checked by `npu_harness.validators.parse_datapath`:
  - `<parameter>[, <parameter>…]: <what it does>`: the parameters of the row's Golden function that carry it (names may be in backticks), for example `bias: INT32 per output channel, added before the shift` or `act_min, act_max: clamp after requantisation`. G3 reads the function's parameters from the golden package's source: a name that is not one of them fails, so what the table states is in the golden model, and `isa_operands_complete` then requires the command to carry it;
  - `in <Op>: <text>`: another Numerics op applies it (`in requantize: zero_point added after the shift`); that op has a Datapath row of its own;
  - `none: <reason>`: the op has none, with the reason in at least three words (`none: symmetric formats, both zero points are fixed at zero`). A bare `none`, a dash or free text fails.
- Rounding: text naming the rounding (`ties away from zero after the right shift`) or `none: <reason>`; a dash or `n/a` fails.
- The table is optional for `npu-trace validate` (validated where it appears, never a `missing-table` error); G3 `numerics_valid` requires its rows. The reviewer judges that each `none:` is true for the workloads' networks (G3-H11).

**Accuracy table** (numerics.md; added in 0.7.0)
`| Workload | Quality metric | Reference | Target | Result | Scheme | Kind | Evidence | Fallback | Req |`
- The quantised accuracy of each workload, shown rather than asserted. Workload: a `WL-` ID of the workload catalogue. Quality metric: text (`MMLU 5-shot`, `mAP 50-95`, `top-1 %`, `perplexity`). Reference: the floating-point reference's score, a number or `—`. Target: a comparator and a number in the metric's unit (`>= 61.5`, `<= 10.8`, `= 100`; the KPI target syntax), the absolute figure the frozen `WL-` row and its requirement demand. Result: a number, the score the evidence states.
- Scheme: the quantisation scheme **of the evidence** in words: weight and activation formats, static or dynamic activation scales, per-channel or per-tensor, which operators are integer. The reviewer compares it with the Numerics and Datapath tables (G3-H10).
- Kind: `measured` (this project's formats evaluated; Evidence is the one `RUN-` ID of a fresh `import` run, an evaluation by a bit-equivalent model recorded with `npu-perf import`, or of the golden run), `cited` (a published result for the same scheme; Evidence is a URL or `[S#]` tags listed under `## Sources` of numerics.md) or `proxy` (a published result for another scheme, model or precision: context, never proof; Evidence as for `cited`).
- Fallback: `none`, or the Numerics `Op` or ISA `Mnemonic` of the higher-precision path that takes over when the accuracy misses; it must exist. Req: `REQ-` IDs of the SRS.
- **Every workload is accounted for.** Each `WL-` of the catalogue has at least one `measured` or `cited` row whose Result meets its Target, or is named first on a line of a `## No accuracy target` section of numerics.md with the reason in at least three words (`- WL-01: a throughput workload; its model's accuracy is the WL-03 row.`). A workload with rows but only `proxy` ones, or none that meets its target, fails. "To be measured in S7" is neither.
- Optional for `npu-trace validate`; required by G3 `accuracy_evidenced`.

**ISA table** (isa.md)
`| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |`
- Opcode: hex `0x…`, unique. Mnemonic: unique, `[A-Z][A-Z0-9_.]*`. Format: free text (`R`, `descriptor`, `CSR`). Block: one `BLK-` ID defined in the Block table. Req: `REQ-` IDs or `—`.
- Numerics: the `Op` of the Numerics row the command computes, or several separated by `;` (or `,`) for a command with several modes or formats; `—` only for a command that moves, configures or synchronises data (DMA, wait, signal, interrupt, register write). Required. G3 `isa_numerics_mapped` checks every named op. An Op may hold a comma (`GEMM (W4A8, group 32)`), so the cell is read in this order, names compared case and spacing aside: the whole cell as one Op; else each `;`-separated part as one Op; else the part's comma-separated pieces, taking at each piece the longest run of consecutive pieces that is an Op (`softmax, GEMM (W4A8, group 32)` names two ops); a piece no run matches is an op name of its own and fails as unknown. Separating ops with `;` avoids any doubt (`npu_harness.checks.numerics_ops`).
- For a SoC without its own instruction set, the table lists the programming model's commands or descriptors (Format `descriptor`).
- **Operands carry what the golden functions read (added in 0.7.0).** For every row whose Numerics cell names ops, each parameter of each op's Golden function (positional and keyword parameters, defaults included, read from `model/<package>/<module>.py` with `ast`, never run; `npu_harness.goldencov.parameters`) is named in the row's Operands cell: its words appear there in order, case aside, `_` and punctuation separating words (`goldencov.carries`: `tag_len` is named by `tag len` or `TAG_LEN[3:0]`, `x` by `src (x)`, not by `3x3`; `bias` not by `biases`). A parameter no operand carries is listed in a `## Operands not carried` section of isa.md on a line that starts with the mnemonic, `- <MNEMONIC>: <parameter>[, <parameter>…] <why>`, with a reason of at least three words besides parameter names (fixed in hardware, produced inside the command by a named op, a float reference used only by the tests). G3 `isa_operands_complete` fails a parameter that is neither, and a Golden function it cannot find in its module. So a stride, a padding, a bias table, a zero point or a clamp the golden function needs cannot be missing from the command that runs it; the reviewer judges the reasons (G3-H12).

**Block table** (architecture-spec.md)
`| ID | Block | Function | Interfaces | Req |`
- ID: `BLK-<slug>`, unique. Req: one or more `REQ-` IDs.

**Memory table** (architecture-spec.md)
`| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |`
- Level: free text (`L0`, `L1`, `L2`, `DRAM`, `host`). Block: a `BLK-` ID or `—` for off-chip memory. Size and Bandwidth: numbers. Req: `REQ-` IDs.

**Partition table** (architecture-spec.md)
`| Function | Partition | Block | States | Rationale |`
- Partition: `HW`, `FW`, `SW` or `Host`. Block: a `BLK-` ID or `—`.
- States: the names of the Phase 1 power-state table (power-states.md) in which the function runs, comma-separated; at least one when Block is a `BLK-` ID, `—` allowed otherwise (a host or offline function). G3 checks the names; G4 (`power_intent_valid`) checks that the block's power domain is on in each (the G3-H19 rule).

architecture-spec.md must also name the selected design point (`DP-NN`) in prose; it must equal the `Yes` row of design-space.md.

### 4.2 S5 tables

**Sub-block table** (microarch-spec.md)
`| Block | Sub-block | Function | Clock | Power domain | Req |`
- Block: a `BLK-` ID. Clock: a name from the Clock table. Power domain: a name from the Power-domain table. Every `BLK-` of the Block table has at least one sub-block row.

**Port table** (microarch-spec.md)
`| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |`
- Direction: `in`, `out` or `inout`. Width: integer ≥ 1. Clock: a Clock-table name or `async`. Port names unique per block. Every `BLK-` has at least one port.
- Peer (required): the counterpart of the port in **another** block, `BLK-<block>.<port>`, or several comma-separated (an output broadcast to several inputs, or a port that concatenates several narrower ones); `external` for a port that leaves the design (a chip pin, or for an IP the integrator's SoC). G4 (`microarch_valid`): every counterpart is a row of the Port table and names the port back; directions are compatible (`out` with `in`, `inout` with `inout`); the two ports are as wide as each other, or one of them has several counterparts whose widths sum to its own.
- **Bus ports.** A bus (AXI, AHB, APB, OBI, a valid/ready stream with a reply) is **one row per end, in its request direction**: `out` on the manager (initiator), `in` on the subordinate (target), Width the data width, the same Protocol family on both ends. The response travels back on the same pair, so the pair's checks cover it: `out` meets `in` fixes the response direction (the reverse), and equal widths fix its width. A response whose width differs from the request's (64-bit write data, 32-bit read data) is listed as its own pair of ports (`rsp` `out` on the subordinate, `in` on the manager), which the same rules check. No `bus` direction exists; two managers (`out` and `out`) or two subordinates on one pair fail.
- **Command delivery (added in 0.7.0).** Every ISA row's Block executes its command, so the micro-architecture says how the command arrives there: a Port row of that block names the mnemonic in its Description (`GEMM, GEMV and CONV descriptors`), or a Register row of that block names it in its Register, Fields or Description cell (`launches TOKEN.OUT`). The mnemonic stands as written (upper case, not inside a longer name); `DMA.*` names every mnemonic that starts with `DMA.` (`npu_harness.checks.names_mnemonic`). G4 `isa_delivered` fails a command no port or register of its block names: it has no descriptor input and no register to launch it. Whether the block can also reach the command's data is G4-H2's judgement.

**Sign-off table** (any S4 or S5 document; required in microarch-spec.md and register-map.md)
`| Role | Scope | Date | Note |`
- Role: a subagent name (§8). Scope: one or more of the document scopes below, comma-separated. Date: `YYYY-MM-DD`. Note: optional (what was reviewed). Validated wherever it appears, so an architecture or ISA review record uses this table too; required only by the G4 checks: microarch-spec.md needs `rtl-designer` and `chief-architect` rows covering `micro-architecture` and `ports` (`microarch_valid`); register-map.md a `compiler-engineer` row covering `registers` (`regmap_valid`). The other scopes record reviews and are required by no check.

  | Stage | Document | Scope |
  | --- | --- | --- |
  | S4 | sota-survey.md, architecture-selection.md, workload-analysis.md, roofline.md, design-space.md | `survey`, `selection`, `workloads`, `roofline`, `design-space` |
  | S4 | performance-model.md, numerics.md, golden-model.md, isa.md, architecture-spec.md | `performance-model`, `numerics`, `golden-model`, `isa`, `architecture` |
  | S5 | microarch-spec.md (its Port table) | `micro-architecture`, `ports` |
  | S5 | register-map.md, clock-reset.md, power-intent.md, block-budget.md | `registers`, `clocks`, `power-intent`, `budget` |
  | S5 | verification-plan.md, dft-plan.md, pd-plan.md | `verification`, `dft`, `pd` |

  For example `| chief-architect | architecture | 2026-12-17 | Blocks, partition and safety mechanisms reviewed |` in architecture-spec.md, or `| compiler-engineer | isa, numerics | 2026-12-17 | Every operator maps to a command |` in isa.md.

**Register table** (register-map.md)
`| Block | Register | Offset | Width | Access | Reset | Fields | Description |`
- Offset: hex `0x…`, aligned to Width / 8, no two registers of one block overlapping. Width: `8`, `16`, `32` or `64`. Access: `RO`, `RW`, `WO`, `RW1C`, `RW1S` or `RC`. Reset: hex or decimal that fits in Width. Fields: `NAME[msb:lsb]` or `NAME[bit]` items separated by `;`, inside the width and not overlapping. Register names unique per block.

**Clock table** (clock-reset.md)
`| Clock | Source | Frequency (MHz) | Blocks | Req |` — Clock names unique; Frequency a number > 0; Blocks `BLK-` IDs; Req `REQ-` IDs or `—`.

**Reset table** (clock-reset.md)
`| Reset | Kind | Source | Clock | Blocks |` — Kind: `async-assert-sync-deassert`, `sync`, `async` or `por`; Clock: a Clock-table name (the clock the release is synchronised to) or `—` for `por`.
- **A reset per block and clock (added in 0.7.0).** For every Block and Clock pair of the Sub-block table, a Reset row whose Kind is not `por` lists the block with that Clock. A `por` row has no clock: it is the source of the synchronised resets and covers no pair.
- **A switchable domain has its own reset (added in 0.7.0).** For each Reset row that is not `por`, take the power domains of the sub-blocks it serves (the sub-blocks of its Blocks on its Clock, production or pilot die): when one of them is `Switchable Yes`, they are all that one domain. A domain that powers down is held in reset while it is off and isolated, which must not reset logic that stays on; the global reset stays the Source of the per-domain rows.

**CDC table** (clock-reset.md)
`| From clock | To clock | Signal | Synchronizer | Block |` — clocks from the Clock table and different; From clock may also be `async`, an asynchronous input (a pin, or a port whose Clock is `async`) synchronised into To clock, which is always a Clock-table name (`| async | clk_sys | wake_pin | 2-flop | BLK-aon |`); the Synchronizer rules are the same; Synchronizer: `2-flop`, `pulse`, `handshake`, `async-fifo`, `gray` or `other`; Block: a `BLK-` ID. Every port whose Clock differs from its block's sub-block clocks needs a CDC row for that block and pair of clocks. Two connected ports (Peer) of different blocks on different clocks (neither `async`) need a CDC row in either block from the driving (`out`) port's clock to the receiving port's clock; between two `inout` ports either direction counts.
- **Asynchronous inputs (added in 0.7.0).** Every `in` or `inout` port whose Clock is `async` needs a CDC row in its block with From clock `async` whose Signal names the port (its words, as `goldencov.carries` reads them). A pin that is no logic input says so in the first word of its Protocol, any case: `analog`, `clock`, `reset`, `power` or `supply`; it needs no row (a reset pin's synchroniser is its Reset row).
- **Buses do not cross on single-bit synchronisers (added in 0.7.0).** A CDC row whose Synchronizer is `2-flop` or `pulse` fails when its Signal carries a bit range wider than one bit (`state[1:0]`) or names a port of its Block whose Width is above 1. Two connected ports wider than one bit on different clocks need a covering row (the rows that satisfy the rule above) whose Synchronizer is `handshake`, `async-fifo`, `gray` or `other`; `other` carries its reason in the prose (a quasi-static configuration bus). A Signal in prose ("status bits") is the reviewer's to question (G4-H4).
- **Return paths (added in 0.7.0).** When the driving port's Protocol starts with `AXI`, `AHB`, `APB`, `OBI`, `TL-UL` (`TLUL`) or `Wishbone` (any case, so `AXI4-Lite` and `AHB-Lite` count), the bus carries read data back against the request: the connection needs a CDC row in each direction, in either block. A `valid/ready` stream needs one (its back-pressure stays inside its FIFO or handshake); other return paths (a status read-back, a transmit path listed as one port) are G4-H4's.

**Power-domain table** (power-intent.md)
`| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |`
- Domain names unique. States: names from the Phase 1 power-state table in which the domain is powered, comma-separated. Switchable: `Yes` or `No`; a switchable domain needs Isolation and Retention other than `—` (write `none` with a reason when nothing is retained, for example `none (state reloaded by firmware)`; start the cell with `sram:` when what survives is an SRAM bank kept by the macro's own retention mode, for example `sram: 64 KiB bank in its retention mode, periphery off`).
- Supply: a net name, optionally followed by one note in parentheses on a `Switchable Yes` row: `(PMIC-switched)` (also `(PMIC)`, `(off-chip)` or `(external)`, with or without `switched`, case-insensitive) for a rail switched outside the die, or `(from <NET>)` for the input supply of the domain's on-die switch, where `<NET>` is the Supply of a `Switchable No` row or of a row switched off-chip (default: the top domain's supply). A net switched off-chip is the Supply of rows marked off-chip only. The cell stays free text for `npu-trace validate`; `upf_draft.py` enforces these rules.
- Isolation: prose for the domain-wide clamp (0, or 1 when it says `clamp 1` or `clamp high`), then optional `;`-separated exceptions `<kind>[@<SUPPLY>]: BLK-<id>/<port>[, …]` with kind `clamp0`, `clamp1`, `latch`, `io-retention`, `no-isolation` or `analog` (a net with no logic level, such as an antenna) (case-insensitive; `clamp 1`, `io retention` also read). Every block named is in the row's Blocks, every port is named once, `@SUPPLY` is the Supply of a `Switchable No` row (not on `no-isolation` or `analog`), and an always-on row has no exceptions. The cell stays free text for `npu-trace validate`; `upf_draft.py` enforces these rules.
- power-intent.md's Power-domain table describes the production die: a domain whose name has a `PILOT` part (split at `_`) or whose every state contains the word `pilot` is refused by `upf_draft.py`. The pilot die's domains go in an optional table with the same columns and the header `| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |` under `## 4. Pilot die`; it is not checked against `top.upf`, but G4 `power_intent_valid` checks its States and Blocks like the production rows (a sub-block's Power domain may name a pilot domain), and a block may appear once in each table.
- Placement (G4 `power_intent_valid`): within each table a `BLK-` appears in one row (in two it is split across domains: make two blocks); every block of the Block table is in some row; every sub-block (Sub-block table) whose Power domain is a row of either table belongs to the block that row places there.
- Optional **Path table** `| Path | Blocks | States |`: a path that must work in a low-power state (wake, doorbell, watchdog), the `BLK-` IDs it passes through and the states. `upf_draft.py --check` warns when a block of a path is in a domain that is not on in one of those states.
- **A sequence per power state (added in 0.7.0).** power-intent.md has a level-2 section whose heading holds the word `Sequences` (`## 2. Sequences`) that names every state of the S3 power-state table, the lowest ones included: how the state is entered and left, in order (isolation, reset, switches, retention, who restores what). A state is named without the qualifier in brackets at the end of its S3 name, any case (`D0-active` for `D0-active (peak)`); a state whose name holds the word `pilot` needs none (a tile has no switched domain). G4 `power_intent_valid` fails a state the section does not name; whether each sequence can run is G4-H5's.

**UPF** (`constraints/upf/top.upf`, the production die): one `create_power_domain <Domain>` line per Power-domain row; each switchable domain is named by a `set_isolation` command (`-domain <Domain>`) that isolates (a `-no_isolation` strategy does not count), and by a `set_retention` command unless its Retention starts with the word `none` or with `sram:` (any case, spaces allowed before the colon; `set_retention` describes retention flops with save and restore, not an SRAM macro's retention mode). `upf_draft.py` writes one supply port and net per supply that enters the die (the Supply of a `Switchable No` row or of a row marked `(PMIC-switched)`), then the ground net (`VSS`, or the net `--ground <NET>` names, such as `VGND` for a Tiny Tapeout tile, recorded in the file's header), and a switched net per other switchable row; a `create_power_switch sw_<Domain>` per switchable row switched on the die, fed from the top domain's supply or the `(from <NET>)` supply (a row switched off-chip gets a comment instead); the domain-wide strategy `iso_<Domain>` first, then one `set_isolation iso_<Domain>_<kind>[_<SUPPLY>] -domain <Domain> -elements {u_<slug>/<port> …}` strategy per exception kind and supply (`-clamp_value 0`, `1` or `latch`; `io-retention` with its own control signal `<domain>_ioret`; `no-isolation` and `analog` as `-no_isolation`, strategy suffixes `_none` and `_analog`); `set_retention`/`set_retention_control` for a switchable row whose Retention is neither `none` nor `sram:`, a `# Retention:` comment for `none` and a `# Retention by SRAM macro` comment for `sram:` (S6 connects the macro's array supply and retention pins). A table without Supply notes, `analog` exceptions or `sram:` Retention cells, drafted without `--ground`, gives the same file as plugin 0.6.0. Lines starting with `#` are comments. An optional `constraints/upf/pilot.upf` holds the pilot die's power intent, drafted from the Pilot power-domain table with `upf_draft.py --pilot` (which never writes `top.upf`): `npu-lint` checks it on its own (no domain created twice, every `-domain` names a domain the file creates, no `-no_isolation` without `-elements`), not against the Power-domain table, and no gate reads it.

**Budget table** (block-budget.md): the Phase 1 Budget header and rules (`| Block | Metric | Budget | Unit | Margin | Parent | Req |`, children sum ≤ parent − margin). Leaf and intermediate rows name `BLK-` IDs of the Block table in Block, or an **off-chip item**: `off-chip` or `off-chip: <what>` (any case; for example `off-chip: LPDDR4X devices`, `off-chip: regulator losses`, `off-chip: module PHY`) for a part of an S3 root that no block of the die holds. An off-chip row sums into its parent like any other (each name once per metric, the Phase 1 duplicate rule), is not a block (it needs no area row and gives no block one), and takes no die area: the PD area fits leave it out. Each root row's Block and Metric equal a row of the S3 PPA budget and its Budget is ≤ that row's budget. Every `BLK-` has an `Area (pilot)` or an `Area (production)` row (either scope, so a production-only block needs no zero pilot row).
- **Power-state roots are split by block (added in 0.7.0).** A root of the S3 PPA budget belongs to a power state when its Req cell cites a requirement that a row of the S3 power-state table cites and its Unit measures power, energy or current (`npu_harness.allocation.kpi_area` reads it as `PWR`: `mW`, `µW`, `µJ`, `mJ/token`, `mA`) or a time (`s`, `ms`, `µs`, `us`, `ns`): the state's power, an entry or exit latency, an energy. Each such root is a root of block-budget.md with at least one child row (blocks and off-chip items), or its Metric is named on a line of a `## Roots not split` section with the reason in at least three words (`- Off exit latency (production): set by the host's power sequencing; no block of the die holds a step.`). Capacity, bandwidth, area and cycle-count roots are not judged. G4 `block_budget_valid` fails a state root that is neither, so no S3 power state (Idle, Standby, Off) is left without a block budget.

**Pilot cell-count table** (block-budget.md; added in 0.7.0)
`| Block | Flops | Gates (NAND2) | Macros (um2) | Basis |`
- The bottom-up count behind each pilot area leaf. Block: a `BLK-` ID, unique. Flops: integer ≥ 0, every state bit the block holds in flops or latches (registers, accumulators, buffers, tables kept in flops). Gates (NAND2): integer ≥ 0, the NAND2-equivalent count of its combinational logic (multipliers, adders, multiplexers, decoders). Macros (um2): number ≥ 0, the outline area of its hard macros. Basis: an evidence tag, or an `ADR-`, `RUN-` or `DP-` ID, saying how the count was made (the arithmetic goes in the prose under the table).
- For an open-shuttle pilot every `Area (pilot)` leaf of a block (not a parent row, not an off-chip item) has a row, and a row names such a leaf. On a PDK with cell areas (`npu_harness.edasynth.CELL_AREAS`, the state's `pdk` read through `tttile.normalise_pdk`: sky130, IHP SG13G2, GF180MCU) the leaf's budget is at least `Flops × area(dff) + Gates × area(nand2) + Macros`, in µm². The count is a floor (the smallest flop, no clock tree, no routing), so a leaf below it cannot be built: G4 `block_budget_valid` fails it. On another PDK the rows are still required and the detail carries a warning that they are not costed. Other pilots need no table.
- Optional for `npu-trace validate`. The reviewer judges the counts themselves (G4-H6).

**VP table** (verification-plan.md)
`| ID | Feature | Block | Req | Method | Coverage goal | Stage |`
- ID: `VP-NNN`, unique. Block: a `BLK-` ID. Req: `REQ-` IDs. Method: `simulation`, `formal`, `emulation`, `fpga`, `silicon`, `analysis` or `inspection`. Coverage goal: measurable (Phase 1 SRS rule). Stage: `S6`, `S7`, `S9`, `S11`, `S13` or `S14`.
- **The pilot is judged in S6 (added in 0.7.0).** For an open-shuttle pilot the pilot blocks are the blocks of the pilot-die power-domain table and of the `Area (pilot)` rows of block-budget.md (`npu_harness.checks.pilot_blocks`; the blocks G5 judges). G5 `tests_pass` asks a passing test of every Stage `S6` row on a judged block, and a passing cocotb test of every judged block whatever the plan holds (Phase 3 contract §6); only the `S6` rows say what those tests must show, so a pilot block without one is not verified against anything before the tile is built: every pilot block has a row with Stage `S6`, and every pilot block that an ISA row with a Numerics op runs on has a Stage `S6` row with Method `simulation` whose Feature and Coverage goal together say `bit-exact` (also `bit exact`, `bit-for-bit`, `bit for bit`) and `golden` (`npu_harness.checks.is_bit_exact_row`), for example `bit-exact with the golden model on 100 % of the vectors of pilot_layer_i8`. G4 `verification_planned` checks both. Whether an S6 row states a property the pilot has is G4-H7's.

**DFT table** (dft-plan.md)
`| Item | Approach | Target | Blocks | Req |` — Target measurable, or `n/a` (or `—`) on a row whose Approach starts with `Deferred` or `Not in pilot` (any case), such as a JTAG TAP the pilot tile has no pins for; Blocks `BLK-` IDs or `all`; Req `REQ-` IDs or `—`. For a shuttle or commercial pilot (`pilot` not `fpga` or `none`) the Items include a scan row and a JTAG row (case-insensitive words `scan` and `JTAG`); a deferred row counts.

**PD table** (pd-plan.md)
`| Item | Value | Unit | Basis |` — Value a number or a short text; Basis an evidence tag, `ADR-`, `RUN-` or `DP-` ID. Required items: `Die area` (Unit `mm2`), `Utilisation` or `Utilization` (Unit `%`), `Clock` (Unit `MHz`). An Item **is** the required item when it equals its name exactly, case and spacing aside (`DIE  area` is `Die area`; `Die area (pilot)`, `Production die area` and `Core clock` are other items, free to add); a required item given by two rows fails (`2 'Clock' rows; keep one`), whatever the order of the rows. With a shuttle pilot the required rows are the pilot die's; without one they name the production die and may also be written `Die area (production)`, `Utilisation (production)`, `Clock (production)` (one row per item either way). Die area × Utilisation / 100 ≥ the sum of the `Area (pilot)` (or `Area (production)`) leaf rows of block-budget.md, off-chip leaves aside; with a fixed tile (state `tile`) Die area ≤ the tile's die area (`npu_harness.tiles.area_mm2`) or the fixed `area_mm2`.
- **Production die.** With a shuttle pilot and `Area (production)` rows in block-budget.md, the table also holds `Die area (production)` (mm2) and `Utilisation (production)` (%), matched exactly in the same way (one row each), and their product / 100 ≥ the sum of the `Area (production)` leaves. The production die area (those rows, or the required rows without a shuttle pilot) is ≤ the budget of the S3 PPA budget's `Area (production)` root (the frozen die area).

### 4.3 Machine-table kind names

`reference`, `technique`, `selection` (prefix header), `candidate`, `op`, `roofline`, `design_point`, `kpi`, `numerics`, `isa`, `block`, `memory`, `partition`, `subblock`, `port`, `signoff`, `register`, `clock`, `reset`, `cdc`, `power_domain`, `pilot_domain`, `vp`, `dft`, `pd` (plus Phase 1 `budget` for block-budget.md), and since 0.7.0 `datapath`, `accuracy` (numerics.md) and `cell_count` (block-budget.md). `signoff`, `pilot_domain`, `datapath`, `accuracy` and `cell_count` are optional tables: validated where they appear, never a `missing-table` error (the last three are required by the G3 and G4 checks that read them, so `npu-trace validate` and `npu-gate ci` keep passing on a project written before 0.7.0). They are added to `npu_harness.layout.HEADERS` and `npu_harness.validators.RULES`.

## 5. Performance and golden-model files

### 5.1 Run records (`perf/runs/RUN-<10 hex>.json`)

`lib/npu_harness/runs.py` owns this format.

```json
{
  "schema_version": 1,
  "id": "RUN-3fa9c2d1e0",
  "kind": "sweep",
  "engine": "builtin",
  "engine_version": "3",
  "created": "2026-12-16T10:00:00Z",
  "inputs": {"perf/model.toml": "<sha256>", "perf/arch.toml": "<sha256>"},
  "params": {},
  "ok": true,
  "results": {}
}
```

- `kind`: `workload`, `sweep`, `kpi`, `golden` or `import`. `inputs`: project-relative POSIX path → SHA-256 of every file the run read. `params`: options that change the result.
- The ID is `RUN-` + the first 10 hex digits of the SHA-256 of the canonical JSON (sorted keys, no spaces) of `{"kind", "engine", "engine_version", "inputs", "params"}`. Same inputs, same ID: re-running overwrites the record.
- A record is **stale** when any input's current SHA-256 differs from the recorded one or the file is gone. A stale run is not evidence.
- `engine_version` of the builtin engine (`npu_harness.perfmodel.ENGINE_VERSION`, used for `workload`, `sweep`, `kpi` and `golden` runs) changes whenever results change meaning or shape; `tests/unit/test_engine_schema.py` pins the key paths of every kind's `results` to the version, so a change of shape fails until the version is bumped. Version `1`: one compute roof per point, phase time from the phase-total roofline. Version `2`: per-operator time, engines and per-precision rates, duty-cycle power, KPI planes, golden coverage fields (the additions below are marked *v2*). Version `3` (current): a golden function's stated `reduction` (marked *v3*); every other kind keeps the version-2 shape. Records of an older version still parse and are checked for staleness like any other; their results lack the *v2* fields and keep the meaning of their version.
- `results` by kind:
  - `workload`: `{"rows": [{"workload", "phase", "operator", "gop", "mb", "intensity"}], "totals": [{"workload", "phase", "gop", "mb", "intensity", "tokens"}]}` (`intensity` is null when `mb` is 0; one `total` row per workload and phase is also listed in `rows` with operator `total`).
  - `sweep`: `{"utilization": 0.7, "points": [{"id", "dataflow", "macs", "clock_mhz", "sram_kb", "dram_gbps", "precision", "ops_per_mac", "utilization", "regulator_efficiency", "peak_tops", "area_mm2", "power_w", "feasible", "objective", "engines"}], "roofline": [{"point", "workload", "phase", "peak_gops", "dram_gbps", "intensity", "attainable_gops", "bound", "metrics": {…}, "effective_gops", "operators"}], "objective": {"metric", "workload", "phase", "goal", "constraints"}, "best": "DP-NN"}`. The top-level `utilization` is the `[tech]` value; each point's `utilization` is the one it was evaluated with (its override, else `[tech]`). Runs recorded before per-point utilisation existed have no `points[].utilization` and stay valid: the checks then use the top-level value. `points[].regulator_efficiency` is the efficiency the point's power and energy were referred with (absent in older runs, which were all core-rail). The point fields `macs`, `clock_mhz`, `precision`, `ops_per_mac`, `utilization` and `peak_tops` describe the point's own array (the `main` engine); `area_mm2` and `power_w` cover the whole point. *v2:* `points[].engines` lists every engine, `main` first: `[{"name", "macs", "clock_mhz", "ops_per_mac", "precision", "rates": {"<precision>": <ops per MAC per cycle>}, "utilization", "peak_tops" (at its own precision), "area_mm2" (MACs and its own fixed area), "runs"}]`. The roofline row is the phase roofline on the main engine at its base rate (§4.1 arithmetic, as in version 1); its `metrics` come from the per-operator phase time (§5.3), and *v2* adds `effective_gops` (phase GOP over that time) and `operators`: `[{"operator", "engine", "precision", "gop", "mb", "peak_gops" (the engine's at that precision), "utilization", "time_ms", "bound"}]`.
  - `kpi`: `{"point": "DP-NN", "rows": [{"id", "kpi", "req", "workload", "phase", "target", "model", "unit", "margin_pct", "verdict", "plane", "reason"}]}`. *v2:* `plane` is the KPI's `core` or `supply` (null for other metrics or when missing); `reason` is null, or why the row is `Fail` whatever its margin (§5.4): a missing plane, a `supply` plane on a defaulted regulator efficiency, or an `avg_power_w` whose rate needs a duty cycle above 1. Several reasons are joined with `; `.
  - `golden`: `{"tests": {"runner", "passed", "failed", "errors", "skipped", "detail"}, "functions": [{"op", "function", "vectors", "max_error", "bound", "metric", "file", "max_dim"}], "problems": […], "warnings": […], "template_version": 3}` (a function with a row-sum check also has `sum_error` and `sum_tolerance`); `ok` is true when tests ran, none failed or errored, at least one passed, every vector file matches its manifest hash and every line of it is a JSON object with an `in` value, every `max_error ≤ bound` and every `sum_error ≤ sum_tolerance`. *v2:* `max_dim` is the largest list length at any nesting depth of any vector's `in` value (0 for a missing or changed file); `warnings` never affect `ok` (§5.5); `template_version` is the project's `__template_version__` or null. *v3:* a function whose manifest entry states `reduction` (§5.5) carries it, and `ok` is false when it exceeds the scalars of the largest input argument of its vectors.
  - `import`: `{"tool": "<name>", "files": {"<path>": "<sha256>"}, "note": "…"}` for a result produced by an external tool (Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass, ONNXim).

### 5.2 `perf/model.toml` (workloads)

```toml
[[workload]]
id = "WL-01"            # a WL- ID from the workload catalogue
kind = "decoder"        # decoder | encoder | ops
source = "[S3]"         # required provenance (tag, URL or ID)
layers = 16
hidden = 2048
heads = 32
kv_heads = 8            # default: heads
head_dim = 64           # default: hidden / heads
ffn = 8192
gated_ffn = true        # SwiGLU-style (3 matrices); false: 2 matrices
vocab = 128256          # 0: no LM head
seq_in = 512
seq_out = 128           # decoder only
batch = 1
weight_bits = 4         # bits per weight, > 0 and <= 32; fractional for group-scaled formats (4.5)
act_bits = 8            # integer 1-32
kv_bits = 8             # bits per KV value, > 0 and <= 32, may be fractional
precision = "W4A8"      # optional (v2): the precision it runs at, an engine `rates` key (§5.3)
rate = 10               # optional (v2), > 0: required rate for duty-cycle power (decode tokens/s)

[[workload]]
id = "WL-03"
kind = "ops"            # explicit operators (CNN, DSP, crypto, any non-transformer load)
phase = "single"
source = "[A2]"
rate = 30               # optional (v2): frames or inferences per second
[[workload.op]]
name = "conv stack"
gop = 3.9
mb = 25.0
precision = "INT8"      # optional (v2): overrides the workload's precision for this operator
dims = { conv = 4608, gemm = 2048 }   # optional: production dimensions for the golden-model size check (§5.5)
```

Decoder phases: `prefill` (whole prompt, causal attention, LM head on the last token) and `decode` (one token at mean context `seq_in + seq_out / 2`, reading every weight and the KV cache once per token). `rate` applies to a decoder's `decode` phase (tokens per second) and to every phase of an `encoder` or `ops` workload (inferences per second); `precision` selects an engine's per-precision rate and defaults to each engine's own precision. An `ops` operator's `dims` states the production dimension of each golden-model operator class it needs, with keys from `softmax`, `rope`, `norm`, `conv`, `gemm` (`perfinputs.DIMENSION_CLASSES`) and integer values ≥ 1: for `conv` and `gemm` the longest reduction (`Cin × kh × kw` of a convolution, `kh × kw` of a depthwise one; `K` of a GEMM), for `softmax` and `norm` the longest row, for `rope` the head dimension. It does not change the performance model; `npu-perf golden` compares the golden vectors with it (§5.5). Transformer workloads take no `dims`: their dimensions follow from their shape. Encoder: one `single` phase over `seq_in` tokens, bidirectional attention, no KV cache. Operators: `QKV projection`, `attention` (scores and value product), `softmax`, `output projection`, `FFN`, `norm`, `activation`, `RoPE`, `LM head`, and `total`. External traffic: weights once per phase pass at `weight_bits`, KV cache reads and writes at `kv_bits`, activations kept on chip.

### 5.3 `perf/arch.toml` (design points and technology)

```toml
[tech]
node = "sky130"
source = "[S4], [A3]"           # required
area_per_mac_um2 = 1500.0
area_per_kb_sram_um2 = 8000.0
area_fixed_mm2 = 0.3            # control, IO, interconnect
energy_per_op_pj = 1.2
energy_per_byte_dram_pj = 25.0
static_power_mw = 5.0
utilization = 0.7               # achievable fraction of peak compute
regulator_efficiency = 1.0      # optional, 0 < η <= 1 (default 1): supply-to-core conversion

[objective]
metric = "decode_tokens_per_s"  # a metric of section 5.6
workload = "WL-01"
goal = "max"                    # max | min
[[objective.constraint]]        # optional, any number
metric = "area_mm2"
op = "<="
value = 2.5

[[point]]
id = "DP-01"                    # optional; default DP-01, DP-02, … in file order
dataflow = "weight-stationary"
macs = 256
clock_mhz = 50
sram_kb = 64
dram_gbps = 0.05
precision = "INT8"
ops_per_mac = 2                 # default 2
# Optional per-point overrides (absent: the [tech] value or each workload's own):
utilization = 0.55              # > 0 and <= 1
area_per_mac_um2 = 1400.0       # area_per_kb_sram_um2, area_fixed_mm2, energy_per_op_pj,
energy_per_op_pj = 1.1          # energy_per_byte_dram_pj, static_power_mw, regulator_efficiency likewise
extra_area_mm2 = 0.2            # >= 0, added to the point's area (engines, ports, DSPs)
weight_bits = 4.5               # every workload's weight width at this point (> 0, <= 32)
kv_bits = 8                     # every workload's KV width at this point (> 0, <= 32)
rates = { INT4 = 4 }            # optional (v2): ops per MAC per cycle of the point's array at other precisions

[[point.engine]]                # optional (v2), any number: other engines of this point
name = "vector"                 # required, unique in the point, [a-z][a-z0-9_-]*; "main" is the point's own array
macs = 64                       # required, >= 1: MAC or ALU lanes
clock_mhz = 400                 # default: the point's clock_mhz
ops_per_mac = 2                 # default 2
precision = "INT16"             # default: the point's precision
rates = { INT8 = 4 }            # optional
utilization = 0.6               # default: the point's (its override, else [tech])
energy_per_op_pj = 0.8          # default: the point's
area_per_mac_um2 = 900.0        # default: the point's; >= 0 (0: no MAC area of its own)
extra_area_mm2 = 0.05           # default 0: the engine's own fixed area
runs = ["softmax", "norm", "WL-03:MFCC", "WL-10", "WL-01:decode", "WL-01:prefill:LM head"]   # required, non-empty: operator selectors

[sweep]                         # optional grid: every combination, after the explicit points
dataflow = ["weight-stationary"]
macs = [64, 128, 256]
clock_mhz = [50]
sram_kb = [32, 64]
dram_gbps = [0.05]
precision = ["INT8"]
utilization = [0.5, 0.7]        # any override key may be a grid axis too
```

Per point: `peak_gops = macs × ops_per_mac × clock_mhz / 1000` (the point's own array, the `main` engine, at its base rate); `peak_tops = peak_gops / 1000`; `area_mm2 = Σ over engines (macs × area_per_mac_um2) / 1e6 + sram_kb × area_per_kb_sram_um2 / 1e6 + area_fixed_mm2 + extra_area_mm2 + Σ over engines extra_area_mm2` (a point without engines: the version-1 formula).

**Engines (v2).** The point's own fields describe its `main` engine; each `[[point.engine]]` adds another with its own roof. An engine's peak at a precision is `macs × rate × clock_mhz / 1000` GOPS, where `rate` is its `rates` entry for the precision, else its `ops_per_mac` (an engine without a rate for a precision runs it at its base rate). Every operator of every workload phase runs on one engine: the one whose `runs` selects it most specifically; unselected operators run on `main`. Selector forms, most specific first (`perfinputs.selector_rank`):

| Rank | Form | Selects |
| --- | --- | --- |
| 5 | `WL-NN:phase:operator` | one operator of one phase of one workload (`WL-01:prefill:FFN`) |
| 4 | `WL-NN:operator` | one operator of one workload, in every phase (`WL-03:MFCC`) |
| 3 | `operator` | any workload's operator of that name, every phase (for transformers the names of §5.2) |
| 2 | `WL-NN:phase` | every operator of one phase of one workload (`WL-01:decode`) |
| 1 | `WL-NN` | every operator of one workload |

`phase` is `prefill`, `decode` or `single`, written exactly; each phase form ranks just above the same form without a phase, so a selector without a phase picks what it always picked. A decoder's prefill and decode may therefore run on different engines (`WL-01:decode` on a GEMV engine leaves the prefill on `main`), and an operator name still beats a workload's phase (a `softmax` engine keeps the decode softmax). After the `WL-NN:`, a part that is not a phase name begins the operator name, which may itself contain `:` (`WL-03:a:b` is operator `a:b`); an `ops` operator named like a phase is selected as `WL-NN:phase:operator`. A selector without a `WL-` ID is always an operator name (`prefill` alone names an operator). Parsing refuses the same selector on two engines (compared by its parts, spaces around `:` ignored, so `WL-01:decode` and `WL-01 : decode` are the same); `npu-perf sweep` and `kpi` refuse a selector that picks no operator of the model file, a phase that is not one of its workload's included (`WL-01:single` on a decoder, `WL-03:prefill` on an `ops` workload of phase `single`). An operator's precision is its own `precision`, else its workload's, else its engine's. `[[point.engine]]` and `rates` belong to explicit `[[point]]` tables, not to the `[sweep]` grid. An engine's `area_per_mac_um2` may be 0 (every other engine number keeps its rule: `energy_per_op_pj` and `utilization` above 0, `extra_area_mm2` at least 0): an engine that is another mode of the main array (an INT8 attention view of a W4A8 array, a GEMV mode of the GEMM array) adds no area, and a block costed as a whole (an AES or hash core) states its area in `extra_area_mm2` alone; a stated 0 is the engine's own value, never a fallback to the point's. The point's and `[tech]`'s `area_per_mac_um2` stay above 0, because the main array always has MACs.

**Time (v2, per operator).** Each operator takes `max(GOP / (peak × utilization), MB / (1000 × dram_gbps))` seconds on its engine (peak at its precision, the engine's utilisation; all engines share the point's DRAM bandwidth), and a workload phase takes the **sum** of its operators' times: a memory-bound operator inside a compute-bound phase costs its own time instead of being averaged into the phase intensity (engine version 1 used `GOP / attainable` of the phase). Every time, throughput and energy metric comes from this phase time; operators run one after another (no overlap between operators or engines). The phase roofline of §4.1 is still reported per phase on the main engine at its base rate: `attainable_gops = min(peak_gops × utilization, intensity × dram_gbps)` with the point's utilisation. While every operator of the phase runs on `main` at its base rate it is an upper bound, `effective_gops = GOP / time ≤ attainable_gops`; with per-precision `rates` or other engines it is not (Known limits below). Energy = (Σ over operators of GOP × 1e9 × energy_per_op_pj of its engine + MB × 1e6 × energy_per_byte_dram_pj (pJ) + static power × time) / regulator_efficiency; `power_w` of a phase is energy / time, and `power_w` of a point is the highest over its workload phases. The phase metric `utilization` is Σ (GOP / peak of its engine) / time, the fraction of the phase time the engines spend at peak.

**Duty-cycle power (v2).** A phase whose workload has a `rate` (§5.2) also gets `duty_cycle = rate × time / units` and `avg_power_w = (dynamic energy / units × rate + static power) / regulator_efficiency`, where units are the phase's tokens for `decode` and its inferences otherwise, and the dynamic energy excludes static power: active energy at the required rate plus static power over the whole period. `power_w` (static power over busy time only) is kept beside it; `avg_power_w ≥ static power`, and `avg_power_w ≤ power_w` while `duty_cycle ≤ 1`. A `duty_cycle` above 1 means the point cannot sustain the rate. **Supply-referred power:** the energy constants describe the core rail; `regulator_efficiency` (`[tech]`, default 1, or a point override; `0 < η ≤ 1`) is the efficiency of the conversion from the supply the requirements name (a battery, a module or board rail) to the core rail, and every power and energy metric (`power_w`, `energy_mj_per_token`, `energy_mj_per_inference`, `tops_per_w`) is divided by it. With the default 1 they stay core-rail. Time and throughput do not change. A point is `feasible` when every objective constraint holds. Every constant in these formulas is the point's override when it gives one, else `[tech]`. A point with `weight_bits` or `kv_bits` analyses every `decoder` and `encoder` workload again at those widths, so its bytes, intensity and roofline differ from the `workload` run's operator rows; `ops` workloads state their bytes and do not change. Sweep grid keys are combined in the order of the point keys above, so a grid without override keys numbers its points as before.

**Known limits (engine version 3).** The builtin engine does not model the following; a design that depends on one says so in `performance-model.md` and closes the gap in prose with its arithmetic, with an `npu-perf import` run, or with an `analysis` VP row:

- **Roofline rows stay at the main engine's base rate.** A roofline row's `peak_gops`, `attainable_gops` and `bound` use the main engine at its `ops_per_mac` and the point's utilisation, even when per-precision `rates` are set or operators run on other engines, while the phase time (and so `effective_gops` and every metric) uses each operator's engine at its precision's rate. A W4A8 phase at 4 operations per MAC per cycle on a 2-operation array, or a phase moved to a larger engine, can therefore show `effective_gops` above `attainable_gops`; read its `operators` (engine, precision, peak, bound), not the row.
- **`peak_tops` is base-rate only.** The point metric `peak_tops` (Design-point table, KPI metric) is the main engine at its `ops_per_mac`; `engines[].peak_tops` is each engine at its own precision. A peak at another precision (W4A8 TOPS from `rates`) is not a metric, so it cannot be a KPI yet: state it in prose (`macs × rate × clock_mhz / 1e6` TOPS) and close its requirement with an ISA row or an `analysis` VP row.
- **No overlap.** The operators of a phase run one after another: no overlap between operators, between engines, or with independent masters (ISP, video encoder, CPU, DMA streams that run beside the NPU). Concurrent hardware is modelled as one operator carrying the dominant engine's work and every master's traffic, or by hand.
- **One static power per design point.** `static_power_mw` (the point's, else `[tech]`) applies to every phase and, for `avg_power_w`, to the whole period. A duty-cycled always-on state whose idle part has another static power (a listening mode with the NPU clock-gated and only the front end running) cannot be expressed with `rate` and `avg_power_w`; derive it by hand or evaluate the idle state as its own point.
- **Runs are identified by input bytes.** Every input is hashed byte for byte (§5.1), so editing any byte of an input TOML, a comment or whitespace included, makes every run that read it stale: re-run them and update every citation. Settle comments before recording the runs a document cites.

### 5.4 `perf/kpis.toml`

```toml
point = "DP-03"                 # the selected design point
[[kpi]]
id = "KPI-01"
name = "Decode throughput, 1B chat"
req = "REQ-PERF-001"            # one or more REQ- IDs, comma-separated
workload = "WL-01"              # omit for point-level metrics
phase = "decode"
metric = "decode_tokens_per_s"
target = ">= 20"                # ">= T" or "<= T" (T > 0), or "= X" / "== X" (X >= 0) for an exact value
unit = "tokens/s"               # optional; default from section 5.6

[[kpi]]
id = "KPI-02"
name = "Decode energy per token at the battery"
req = "REQ-PWR-001"
workload = "WL-01"
phase = "decode"
metric = "energy_mj_per_token"
target = "<= 20"
plane = "supply"                # v2: core | supply; required for power, energy and TOPS/W metrics only
```

**Plane (v2).** Every KPI of a power, energy or TOPS/W metric (`power_w`, `avg_power_w`, `energy_mj_per_token`, `energy_mj_per_inference`, `tops_per_w`) states the plane its requirement is written at: `core` (the core or NPU rail) or `supply` (the battery, module or board rail the SRS names). `plane` on any other metric is a parse error. A `supply` KPI is modelled supply-referred (divided by the point's `regulator_efficiency`, §5.3) and needs that efficiency stated explicitly, as a point override or in `[tech]`; the default 1 is the core rail. A `core` KPI is modelled at the core rail (the supply-referred value × η, or ÷ η for `tops_per_w`), whatever efficiency the file states. The file still parses without a plane so that `npu-perf kpi` can record the run, but the `kpi` run gives a row with a missing plane, or a `supply` plane on a defaulted efficiency, the verdict `Fail` and a `reason`; `npu-lint` reports a missing plane as a problem. An `avg_power_w` KPI also fails with a reason when its workload's rate needs a `duty_cycle` above 1. A `rate` metric (`avg_power_w`, `duty_cycle`) on a phase without a rate is a cross-file problem.

The KPI table renders the target as written (up to 12 significant digits) and the model and margin to four significant digits. An exact target (`= X`) passes with margin 0 when the model is within 0.5 % of X (1e-9 when X is 0) and fails with the negative miss otherwise (§4.1). A pilot evaluated on another node keeps its own `kpis.toml` (for example `perf/pilot/kpis.toml` with `point` set to the `Pilot` design point) and records its own `kpi` run.

### 5.5 Golden model and `model/vectors/manifest.toml`

The golden model lives in `model/` as a Python package (template: `skills/python-golden-model/templates/model/`, package `npu_golden`, standard library only, bit-exact integer arithmetic) with tests in `model/tests/` and vectors in `model/vectors/`.

```toml
[[vector]]
op = "softmax"
function = "npu_golden.softmax.softmax_i8"
file = "model/vectors/softmax_i8.jsonl"   # one JSON object per line: {"in": …, "out": …}
sha256 = "<sha256 of the file>"
count = 256
max_error = 0.0035                         # measured worst case against the float reference
bound = 0.004                              # the error bound the function promises
metric = "abs"                             # abs | rel | lsb | ulp
sum_error = 0.0234                         # optional: worst |row sum - 1| of a probability output
sum_tolerance = 0.252                      # optional, with sum_error: the row-sum tolerance it promises
reduction = 4608                           # optional, integer >= 1: the longest dot product the vectors compute
```

`sum_error` and `sum_tolerance` go together and only on a function whose output rows are probabilities (softmax): a per-element `abs` bound cannot see a row that loses its mass. The template's tolerance is `(n / 2 + 1)` output LSBs at the longest vector row (half an LSB of rounding per output, one of saturation). A golden run fails when `sum_error > sum_tolerance`, and so does `golden_model_verified`. The template's softmax has two widths: `softmax_i8` (UINT8, 1/256 steps) refuses rows over 127 logits and `softmax_i8_u16` (UINT16, 1/65536 steps) rows over 32767, because an output LSB must stay below `1 / (2 × row length)`; its first vectors use the production row lengths (`LONG_ROWS`).

`npu-perf golden` runs the tests with `PYTHONPATH=model`, `PYTHONDONTWRITEBYTECODE=1` and a temporary working directory (no caches in `model/`): `python -m pytest -q -p no:cacheprovider --junitxml <tmp> model/tests` when pytest is importable, else `python -m unittest discover -s model/tests -t model`. It reads the manifest, checks each file's hash, that every non-blank line is a JSON object with an `in` value, `max_error ≤ bound`, `sum_error ≤ sum_tolerance` and that a stated `reduction` is at most the scalars of the largest input argument of any vector (`goldencov.max_elements`: a dot product of N terms reads N values of each operand), records each function's `max_dim` and stated `reduction`, and records a `golden` run whose inputs are every `model/**/*.py` file, the manifest, the vector files and, when it exists, the workload file (`--model`, default `perf/model.toml`).

**Coverage warnings (v2).** The run's `warnings` (also printed) never change `ok`; the G3 checks decide what fails. `npu-perf golden` warns:
- when the project's golden package declares no `__template_version__` (in `model/*/__init__.py`, `__template_version__ = N`) or an older one than the plugin's template (`npu_harness.goldenrun.TEMPLATE_VERSION`, currently 4); the python-golden-model skill's "Template versions" section lists what each version changed and how a project migrates;
- for each probability-output function (`goldencov.is_probability`) without `sum_error` and `sum_tolerance`;
- for each operator class whose vectors stop short of the production dimension of the workload file (`goldencov.size_gaps`), and when that file is missing or invalid (sizes not checked).

`reduction` exists because `max_dim` (the longest list at any depth) sees a row, a GEMM's `K` or a head dimension, but not a convolution's reduction, which multiplies several axes whose layout differs per project. The golden model's generator states it (template version 4: a case's `reduction(inputs)` function; the manifest records the largest value), and a function's reach is the larger of `max_dim` and `reduction`.

**`npu_harness.goldencov` (pure, standard library).** The API the G3 coverage check builds on:

| Function | Returns |
| --- | --- |
| `op_class(op: str, function: str = "") -> str \| None` | `softmax`, `rope`, `norm`, `conv`, `gemm` or None, from the lower-case words of the manifest `op` and the last part of the dotted function name, first match in that order: a word ending in `softmax` or equal to `sparsemax`, `entmax`, `attention`, `attn` → `softmax`; `rope`, `rotary` → `rope`; a word ending in `norm` or `normalization`/`normalisation` → `norm`; `conv`, `conv1d`/`conv2d`/`conv3d`, `convolution`, `convolutional`, `depthwise`, `pointwise` (a 1 × 1 layer; name an elementwise operation `eltwise`, `elementwise` or by its arithmetic, since a `pointwise` one counts as a convolution and must state its `reduction`), `dwconv`, `pwconv` (optionally with an `NxN` or `Nd` suffix such as `dwconv3x3`) → `conv`; `gemm`, `gemv`, `matmul`, `mmul`, `linear`, `dense`, `fc`, `projection`, `proj`, `ffn`, `mlp` → `gemm`. Activations, pooling, requantisation and crypto have no class. |
| `is_probability(op: str, function: str = "") -> bool` | A word ends in `softmax` (or is `sparsemax`/`entmax`) and no word is `log`. |
| `max_dim(value: Any) -> int` | Largest list length at any nesting depth of a JSON value (objects: the largest of their values; scalars and strings: 0). |
| `max_elements(value: Any) -> int` | For an object (a vector's named arguments), the largest number of scalars in one of its values, nested lists and objects counted through; otherwise the scalars of the value (a scalar or string counts 1). |
| `reach(entry: Mapping) -> int` | The larger of a golden run entry's `max_dim` and `reduction` (each 0 when absent or not an integer). |
| `production_dims(model: perfinputs.Model) -> dict[str, int]` | Per class the largest of what the `decoder` and `encoder` workloads imply (`softmax` the longest context, `seq_in + seq_out` for a decoder and `seq_in` for an encoder; `gemm` the largest of `hidden` and `ffn`; `norm` the largest `hidden`; `rope` the largest `head_dim`) and what `ops` operators state in `dims` (§5.2); a class nobody implies or states is absent (`{}` for neither). |
| `size_gaps(functions: Sequence[Mapping], dims: Mapping[str, int]) -> tuple[SizeGap, ...]` | One `SizeGap(op_class, required, reached, functions)` per class (in `CLASSES` order) that has a dimension in `dims` and at least one function, none of whose `reach` attains it. A class is covered when **any** of its functions reaches the dimension (a short-row variant such as `softmax_i8` beside `softmax_i8_u16` is not a gap); a class without functions is not a size gap; an entry with neither `max_dim` nor `reduction` (an engine-version-1 golden run) reaches 0. |
| `missing_row_sums(functions: Sequence[Mapping]) -> tuple[str, ...]` | The `function` of each `is_probability` entry without `sum_error`. |

`CLASSES` is `perfinputs.DIMENSION_CLASSES`, `("softmax", "rope", "norm", "conv", "gemm")`, and `DIMENSIONS` names each class's dimension for messages. `goldenrun.vector_sizes(text, rel) -> (max_dim, max_elements, problems)` measures one vector file.

### 5.6 Metrics

Workload-phase metrics: `prefill_tokens_per_s`, `ttft_ms`, `decode_tokens_per_s`, `tpot_ms`, `latency_ms`, `inferences_per_s`, `power_w`, `energy_mj_per_token`, `energy_mj_per_inference`, `tops_per_w`, `utilization`, and (v2, only for a phase with a `rate`) `avg_power_w`, `duty_cycle`. Point metrics: `peak_tops`, `area_mm2`, `sram_kb`, `macs`, `clock_mhz` (the point's own array). Default units: tokens/s, ms, ms, ms, inferences/s, W, mJ/token, mJ/inference, TOPS/W, fraction, W, fraction, TOPS, mm2, KB, MACs, MHz. Plane metrics (§5.4): `power_w`, `avg_power_w`, `energy_mj_per_token`, `energy_mj_per_inference`, `tops_per_w`.

## 6. Gate definitions

`config/gates.toml` gains a `params` table per gate (numbers only). A project may raise a param, never lower it (the merged value is the maximum). Checks read params from `Snapshot.params` (set by `run_gate` from the gate). G3 params: `kpi_margin_pct = 10.0` (typ.), `min_references = 6`, `min_candidates = 3`.

| Gate | closes | next_stage | Artifacts | Checks | Freeze after pass |
| --- | --- | --- | --- | --- | --- |
| G3 Architecture review | S4 | S5 | the ten S4 documents (sota-survey.md, architecture-selection.md and the eight of §2), `allocation.md`, `perf/model.toml`, `perf/arch.toml`, `perf/kpis.toml`, `model/vectors/manifest.toml` | `artifacts_exist`, `state_valid`, `docs_versioned`, `sota_survey_valid`, `selection_valid`, `workload_analysis_valid`, `roofline_valid`, `design_space_valid`, `kpis_met`, `numerics_valid`, `accuracy_evidenced`, `golden_model_verified`, `golden_coverage`, `isa_valid`, `isa_numerics_mapped`, `isa_operands_complete`, `arch_spec_valid`, `perf_runs_intact`, `allocation_complete`, `adrs_decided`, `frozen_intact`, `no_placeholders` | `docs/architecture-and-plan/architecture/**`, `perf/**`, `model/**` |
| G4 Micro-architecture review | S5 | S6 | the eight S5 documents, `constraints/upf/top.upf`, `allocation.md` | `artifacts_exist`, `state_valid`, `docs_versioned`, `microarch_valid`, `regmap_valid`, `isa_delivered`, `clocks_valid`, `power_intent_valid`, `block_budget_valid`, `verification_planned`, `dft_plan_valid`, `pd_plan_valid`, `allocation_complete`, `adrs_decided`, `issued_after_architecture`, `frozen_intact`, `no_placeholders` | `docs/architecture-and-plan/**`, `constraints/upf/**`, `rtl/regs/*.rdl` (changed in 0.7.0: was `rtl/regs/**`; the SystemRDL `regmap.py` generates from the register map; Phase 3 narrowed it so that S6 can write the register RTL into `rtl/regs/gen/`) |

Freeze and caches: `integrity.matching_files` skips `__pycache__`, `.pytest_cache`, `.hypothesis` and `.ruff_cache` folders, so running the golden model's tests never trips `frozen_intact`.

Check meanings (each returns `(passed, detail)`; a missing input file fails with `<path> is missing`):

- `sota_survey_valid`: Reference-architecture and Technique tables (§4.1): at least `min_references` sourced references, two or more dataflows, years not after S4's as-of date (`stage_as_of.S4`, else `as_of`; `npu_harness.state.as_of_for_data`), every Technique's Refs defined, every `[S#]` tag listed under `## Sources`, and every `COMP-` of the S2 Competitor table covered (cited in a REF row, or noted under `## Competitor coverage`; without `competitors.md` there is nothing to cover). The detail warns (never fails) about REF rows resting only on unpinned URLs (§4.1 "Pinned sources"), because `npu-source check` only sees the source pack.
- `selection_valid`: Selection matrix and Candidate table (§4.1): weights sum to 1, every criterion cites existing `REQ-` IDs, every candidate scored, totals equal the Candidate Scores, at least `min_candidates` candidates, exactly one `Selected` with the highest score, every Based-on `REF-`, Technique `TECH-` and Design-point `DP-` defined, and the selected candidate's design points include the `Yes` design point of design-space.md.
- `workload_analysis_valid`: Operator table rules and run agreement; every `WL-` of the workload catalogue has rows, or is listed under a `## Not modelled` section of workload-analysis.md with a reason; every decoder workload has `prefill` and `decode` rows.
- `roofline_valid`, `design_space_valid`: table rules, arithmetic and run agreement (§4.1); every roofline `Point` is a design point and its Bound follows the point's own utilisation in the run; exactly one `Yes` point and at most one `Pilot` point, each feasible in the run it cites; at least three points.
- `kpis_met`: KPI table rules and run agreement; every cited `kpi` run models the `Yes` point or the `Pilot` point, and every row of each cited run is in the table; the `Yes` (`Pilot`) point's clock and MAC count do not exceed the engine clock and the MAC-count rows of the frozen spec sheet that bind it (§4.1 "Specified operating point": interface clocks and slower clocks of the engine's blocks never bind); an area KPI citing a requirement of the S3 `Area (production)` root says `die` in its Unit (§4.1 "Cell and die area"); every row's Verdict is `Pass` and its Margin ≥ `kpi_margin_pct`, except a row with an exact target (`= X`), which only needs `Pass` (margin 0); every `Must` `REQ-PERF-` requirement whose SRS Verification is `Analysis` or `Simulation` is cited by a Numerics or ISA row or by a KPI row that measures performance (§4.1 "Metric area") (a bit-exact or functional performance requirement belongs in Numerics or ISA); `Test`, `Inspection` and `Demonstration` ones are verified by VP rows at G4 (`verification_planned`), so they need no contrived KPI; when any workload has `prefill` and `decode` rows, the KPI table has at least one row of each phase.
- `numerics_valid`: Numerics table rules; every Golden function appears in the golden run cited by golden-model.md with the same metric and a measured `max_error` ≤ the row's Max error. Added in 0.7.0: every Numerics row with an accumulator has a row of the Datapath table (§4.1); each Bias, Zero point and Clamp cell that names parameters names parameters of the row's Golden function (read from the golden package's source; a function the check cannot read is left to `isa_operands_complete`), and an `in <Op>` cell names an op with a Datapath row.
- `accuracy_evidenced` (added in 0.7.0): the Accuracy table of numerics.md (§4.1): its rows name catalogue workloads and SRS requirements; every workload of the catalogue has a `measured` or `cited` row whose Result meets its Target (`validators.kpi_margin` ≥ 0), or a reason under `## No accuracy target`; a `measured` row's run exists, is fresh and is an `import` or `golden` run; every `[S#]` of a `cited` or `proxy` row is listed under `## Sources`; every Fallback is `none`, a Numerics Op or an ISA Mnemonic. The detail warns (never fails) about `cited` rows resting only on URLs the source pack does not pin.
- `golden_model_verified`: golden-model.md cites exactly one `RUN-` of kind `golden`; that run exists, is `ok`, and is not stale; `model/vectors/manifest.toml` parses, its hashes match, every `max_error ≤ bound` and every `sum_error ≤ sum_tolerance` (§5.5).
- `golden_coverage`: the golden run golden-model.md cites reaches the production sizes and checks its row sums: `perf/model.toml` parses (§5.2), and `goldencov.size_gaps(functions, goldencov.production_dims(model))` and `goldencov.missing_row_sums(functions)` over the run's `functions` are both empty (§5.5), and, when a `conv` production dimension exists, every `conv`-class function states its `reduction` (a list length cannot stand in for Cin × kh × kw, because weight layouts differ). The check calls `goldencov` generically, so a class or a workload dimension added there applies without a change here.
- `isa_valid`: ISA table rules; every Block is defined in the Block table.
- `isa_numerics_mapped`: every op an ISA row's Numerics cell names is the `Op` of a Numerics row, and that row's Golden function is in the golden run golden-model.md cites; rows with `—` are not judged (G3-H11 judges that no data-transforming command hides behind one). The vector sizes against production sizes are a separate rule.
- `isa_operands_complete` (added in 0.7.0): for every ISA row that names Numerics ops, each parameter of each op's Golden function is named in the Operands cell or excused for that mnemonic under `## Operands not carried` (§4.1 ISA table); a Golden function whose module is missing, or that is not a function defined at the top level of that module, fails. `read_snapshot` reads the modules the Numerics table names (`npu_harness.checks.golden_sources`); nothing is imported or run.
- `arch_spec_valid`: Block, Memory and Partition tables; the prose names the selected `DP-`; every `BLK-` cited in any stage-2 table (the control table and revision history aside, §3) is defined; every Partition state is a state of power-states.md.
- `perf_runs_intact`: every `RUN-` cited in a stage-2 document (outside its control table and revision history, §3) exists, parses, has the kind the citing table needs, and is not stale; a `builtin` run whose `engine_version` is below `perfmodel.ENGINE_VERSION` (or not a number) is not evidence either ("re-run with engine version N"), so version-1 runs without per-operator time, KPI planes or golden `max_dim` fail. Every check that rests on a cited run applies the same rule.
- `allocation_complete` (G3 and G4): every `Must` REQ in areas `PERF`, `PWR`, `AREA`, `MEM`, `NUM`, `IF`, `CLK` is cited in a Req cell of a Block, Memory, Numerics or ISA row, or of a KPI row whose unit measures the REQ's area (§4.1 "Metric area"; other areas: warnings in the detail), no `BLK-` reference dangles, and `allocation.md` is present and equal to `npu-trace allocation` output. It never judges verification-plan coverage, so a verification plan drafted before G3 is recorded cannot fail G3; that coverage is `verification_planned` at G4 (every testable `Must` REQ — Verification `Test`, `Simulation`, `Demonstration` or `Inspection` — and every `BLK-` has a VP row, and every `Must` REQ verified by `Analysis` a VP row with Method `analysis`). The generated summary holds its counts in a table, so `npu-trace evidence` does not flag `allocation.md`. `npu-trace allocation` still reports both.
- `adrs_decided` (G3 and G4; added in 0.7.0): every `ADR-NNNN` cited in a Markdown artifact of the gate, outside its control table and revision history (§3), has a record `docs/decisions/ADR-NNNN-*.md` whose first `- Status:` line starts with `Accepted` (HTML comments and emphasis aside). A `Proposed` record is a proposal the user has not agreed to, so the documents that rest on it cannot be frozen; a `Superseded` or `Deprecated` one is no longer the decision. **Only the user accepts a decision**: the check is registered with `CheckSpec.decision`, so it fails `npu-gate check`, `record` and `ci` like any check, but the Stop hook's exit check (`cli_gate.blocking_reason`) leaves it out, because an agent must never mark an ADR `Accepted` to be allowed to stop. `/soc:gate` puts each `Proposed` ADR to the user before it records.
- `issued_after_architecture` (G4; added in 0.7.0): the state's G3 is `passed` or `waived`, and every versioned document among the gate's artifacts carries a control-table Date on or after the day G3 was decided (`decided_at`). While G3 is open the check fails: S5 documents written then are a pre-draft, because every fix G3 asks for reaches into them; after G3 each is re-issued (a new version and revision row). `npu-state begin S5` already refuses while G3 is open; this check catches documents written without it.
- `isa_delivered` (G4; added in 0.7.0): every ISA mnemonic is named in a Port Description or a Register row of its Block (§4.2 "Command delivery").
- `microarch_valid`: Sub-block and Port tables; every block has sub-blocks and ports; clocks and domains exist (a sub-block's domain may be a pilot-die domain); every Peer counterpart exists, names the port back, and agrees in direction and width (§4.2 Port table); the Sign-off table of microarch-spec.md has `rtl-designer` and `chief-architect` rows covering `micro-architecture` and `ports`.
- `regmap_valid`: Register table rules (alignment, overlaps, fields, reset width); the Sign-off table of register-map.md has a `compiler-engineer` row covering `registers`.
- `clocks_valid`: Clock, Reset and CDC tables (every CDC clock a Clock-table name, or `async` as a From clock); every crossing covered (§4.2), connected ports of different blocks on different clocks included. Added in 0.7.0 (§4.2 Reset and CDC tables): a reset per block and clock; no reset shared between a switchable power domain and another domain; a synchroniser row that names every asynchronous logic input; no bit range or port wider than one bit on a `2-flop` or `pulse` row, and no connected bus covered only by such rows; a row in each direction for a memory-mapped bus across clocks.
- `power_intent_valid`: Power-domain table and the optional pilot-die table; every state exists in the Phase 1 power-state table and every block in the Block table; `constraints/upf/top.upf` declares every production domain, names isolation (not a `-no_isolation` exception) for every switchable one and a `set_retention` strategy for every switchable one whose Retention starts neither with the word `none` nor with `sram:` (any case, spaces allowed before the colon: an SRAM macro's own retention mode, which has no flops to save and restore; `npu_harness.checks.needs_retention_strategy`); placement (§4.2: one domain per block per table, every block placed, sub-blocks in their block's domain); every Partition function on a block runs in states its domains are powered in: for each state of its States cell, every domain of the block whose table knows the state (some row of that table lists it) lists it, and when no domain of the block lists the state each is reported. `constraints/upf/pilot.upf` is not read. Added in 0.7.0: every S3 power state without the word `pilot` is named in a `Sequences` section (§4.2).
- `block_budget_valid`: Budget rules on block-budget.md, roots tied to the S3 PPA budget, every non-root row a block of the Block table or an off-chip item (§4.2), every `BLK-` has an `Area (pilot)` or an `Area (production)` row. Added in 0.7.0: every S3 root of a power state is split by block or named under `## Roots not split`; for an open-shuttle pilot every pilot area leaf has a Pilot cell-count row and reaches its floor at the PDK's cell areas (§4.2).
- `verification_planned`: VP table rules; every `BLK-` and every testable `Must` REQ (`Test`, `Simulation`, `Demonstration` or `Inspection`) covered, and every `Must` REQ verified by `Analysis` covered by a VP row whose Method is `analysis` (the KPI at G3 is a model, not the closure). With `kpis_met` this leaves no `Must` `REQ-PERF-` uncovered: `Analysis` and `Simulation` ones at G3, all of them again at G4. Added in 0.7.0: for an open-shuttle pilot every pilot block has a Stage `S6` row and every pilot datapath block a Stage `S6` bit-exact simulation row (§4.2 VP table).
- `dft_plan_valid`: DFT table rules; scan and JTAG rows for a shuttle or commercial pilot (a row deferred to production, Target `n/a`, counts).
- `pd_plan_valid`: PD table rules, the area fit and the production die fit against the frozen S3 `Area (production)` root (§4.2).

`npu-state begin S4 --command /soc:arch` needs G2; `begin S5 --command /soc:uarch` needs G3. `npu-gate exit-check --hook` runs G3 for S4 and G4 for S5. After G4 passes, `npu-state context` says "Main stage 2 (architecture and plan) complete; stage 3 is not built yet." `npu-gate approve-docs` approves at G3 the S4 documents and the risk register, and at G4 the S5 documents, the risk register and any S4 document not already approved at its current version. `npu-gate ci` validates the stage-2 documents too.

## 7. CLI interfaces

Common rules of Phase 1 §7 apply (`--project-dir`, `--json`, exit 0/1/2, `--hook` silent outside a project, exit 141 on a closed stdout).

| Command | Behaviour |
| --- | --- |
| `npu-perf workload [--model perf/model.toml] [--no-record] [--format md\|json]` | Analyse every workload of the model file (§5.2); record a `workload` run (unless `--no-record`); print the Operator table rows with the run ID (Markdown) or the record (JSON). Exit 1 when the model file is invalid (problems listed with their key path), 2 for usage errors. |
| `npu-perf sweep [--model …] [--arch perf/arch.toml] [--no-record] [--format md\|json]` | Evaluate every design point (§5.3); record a `sweep` run; print the Design-point table (Selected `Yes` on the objective's best feasible point, `No` elsewhere; the architect may choose another feasible point) and the Roofline table. Exit 1, with every problem on stderr, when an input is invalid (a selector on two engines included) or refers to nothing: an unknown workload, a phase that does not resolve, or an engine selector, phase forms included, that picks no operator of the model file (§5.3). |
| `npu-perf kpi [--model …] [--arch …] [--kpis perf/kpis.toml] [--point DP-NN] [--no-record] [--format md\|json]` | Evaluate the KPIs (§5.4) at the point (`--point`, else `point` in the file); record a `kpi` run; print the KPI table (targets as written, exact targets with margin 0) and, on stderr, `npu-perf kpi: KPI-NN: <reason>` for every row that fails whatever its margin (a missing or inconsistent plane, an unsustainable rate). Exit 1 when any KPI fails (the run is still recorded). For the `Pilot` point run it again with the pilot's files (`--model perf/pilot/model.toml --arch perf/pilot/arch.toml --kpis perf/pilot/kpis.toml`). |
| `npu-perf golden [--model-dir model] [--model perf/model.toml] [--timeout SECONDS] [--no-record] [--format md\|json]` | Run the golden-model tests and check the vectors (§5.5); record a `golden` run (params `model_dir` and `model`); print a summary, the functions with their Max dim, the problems, the coverage warnings (§5.5) and the run ID; exit 1 when the run is not `ok` (warnings never change the exit code). `--model` is the workload file whose production sizes the vectors are compared with. Default timeout 600 s. |
| `npu-perf import --tool NAME --file PATH [--file PATH …] [--input PATH …] [--note TEXT]` | Record an `import` run for an external tool's output files (and the inputs it read). |
| `npu-perf runs [--json]` | List the run records: ID, kind, created, ok, stale. |
| `npu-perf check [RUN-ID …] [--json]` | Check the given (default: every cited) run for staleness; exit 1 when any is stale or missing. |
| `npu-perf show RUN-ID [--format md\|json]` | Print a run's tables or record. |
| `npu-perf mcp` | Serve these operations over MCP stdio (§10). |
| `npu-gate check G<n> [--json]` | As in Phase 1 §7, plus: while an entry gate of the stage `G<n>` closes is not passed or waived (G3 for G4), print `warning: G<n> cannot be recorded as passed or waived until G<m> is passed` after the check lines (JSON: a `warnings` list, empty otherwise). The exit code still reflects the checks only. |
| `regmap.py [PATH] [--project-dir DIR] [--out DIR] [--check] [--json]` (`skills/register-map/scripts/`) | Check the Register table (the `regmap_valid` rules) and write `rtl/regs/<block>.rdl`. With `--check` nothing is written; when the output folder already holds `.rdl` files they are compared with what the table would generate (the `// Generated by` line, line endings and trailing spaces aside): a missing, changed or orphaned generated file is an `rdl-drift` error, the JSON lists the compared files under `compared`. Exit 0, 1 (errors or drift), 2 (usage). |
| `npu-trace allocation [--write] [--json]` | Build the REQ → BLK/KPI/VP allocation report (§6 `allocation_complete`); `--write` writes `docs/architecture-and-plan/allocation.md`. Exit 1 on unallocated `Must` REQs or dangling `BLK-` references. |
| `npu-trace validate`, `npu-trace evidence` | Default file lists include the stage-2 documents that exist. A directory argument stands for every `*.md` file under it, recursively (`npu-trace evidence docs/architecture-and-plan/architecture`). `npu-trace evidence` without a path lints what the stage can still change (Phase 1 §7): after G2 the stage-2 documents, the risk register and the ADRs in `docs/decisions/`, and after G3 no longer the S4 documents; frozen files are listed as skipped, never failures, so `--strict` judges only lines the agents may edit. |
| `npu-lint [PATH …] [--hook] [--json]` | Hooks 7, 8 and 10 (§11): lint a written file by type; exit 1 on problems; in `--hook` mode print the host's block decision with the problems so the agent fixes them. External tools are optional: a missing tool is skipped silently. Any `perf/**/*.toml` outside `perf/runs/` is a performance input, checked by the schema its content shows (`workload` tables: §5.2, `kpi` tables: §5.4, `tech`/`objective`/`point`/`sweep`: §5.3), so `perf/model-pilot.toml` or `perf/pilot/arch.toml` are checked; `perf/model.toml`, `perf/arch.toml` and `perf/kpis.toml` always use their own schema. |
| all CLIs | A closed stdout (`npu-perf sweep \| head -1`) ends quietly with exit 141 (Phase 1 §7). |

## 8. Phase 2 subagents

| Name | Model | Preloaded skills | Role |
| --- | --- | --- | --- |
| `chief-architect` (extended) | opus | ppa-budget, target-spec-sheet, decision-record, architecture-selection, architecture-spec-writer, noc-and-interconnect | S4 lead; accountable for S3–S6; candidates, selection, architecture spec, ADRs |
| `architecture-researcher` | opus | architecture-research, datasheet-mining, pdf-reading | State-of-the-art survey of architectures and techniques, with pinned sources |
| `performance-modeler` | opus | transformer-workload-analysis, roofline-analysis, design-space-exploration, dataflow-and-array-sizing, memory-hierarchy-sizing | Workload analysis, roofline, design space, KPIs, perf runs |
| `ml-numerics-engineer` | opus | numerics-quantization, nonlinear-ops-engine, python-golden-model, test-vector-generation | Numerics, golden model, vectors |
| `compiler-engineer` | sonnet | npu-isa-design | ISA and descriptor contract with the compiler |
| `rtl-designer` | sonnet | microarch-spec-writer, register-map, clock-reset-cdc, low-power-upf, block-budget | S5 lead |
| `dv-engineer` | sonnet | verification-plan | Verification plan |
| `dft-engineer` | sonnet | dft-architecture | DFT plan |
| `physical-design-engineer` | sonnet | physical-design-plan | Physical-design plan |

`npu_harness.layout.AGENTS` lists the Phase 1 and Phase 2 subagents; SRS owners may be any of them. Agent files follow Phase 1 §8.

## 9. Skills

Capability skills follow Phase 1 §9 (frontmatter, section order, under 500 lines, adaptation line for a non-ML SoC, evidence tags, templates with the control table and revision history and `EXAMPLE` markers on sample rows). Command skills follow §10.

| Skill | Stage | Writes | Template |
| --- | --- | --- | --- |
| `architecture-research` | S4 (any stage on request) | sota-survey.md; pins every source with `npu-source` | yes |
| `architecture-selection` | S4 | architecture-selection.md, candidate design points in `perf/arch.toml`, the selection ADR (`scripts/selection_matrix.py` checks and renders the matrix) | yes |
| `transformer-workload-analysis` | S4 | `perf/model.toml`, workload-analysis.md | yes (both) |
| `roofline-analysis` | S4 | roofline.md | yes |
| `design-space-exploration` | S4 | `perf/arch.toml`, `perf/kpis.toml`, design-space.md, performance-model.md | yes (all four) |
| `dataflow-and-array-sizing` | S4 | guidance for design points in `perf/arch.toml` | — |
| `memory-hierarchy-sizing` | S4 | the Memory table of architecture-spec.md | — |
| `numerics-quantization` | S4 | numerics.md | yes |
| `nonlinear-ops-engine` | S4, S5 | softmax, norm, GELU/SiLU, RoPE methods and error bounds (references) | — |
| `npu-isa-design` | S4 | isa.md | yes |
| `noc-and-interconnect` | S4 | interconnect, DMA and host-port rows of architecture-spec.md | — |
| `architecture-spec-writer` | S4 | architecture-spec.md | yes |
| `python-golden-model` | S4–S14 | `model/`, golden-model.md (`paths: model/**/*.py`) | yes (package and doc) |
| `test-vector-generation` | S4–S7 | `model/vectors/`, `manifest.toml` | yes |
| `microarch-spec-writer` | S5 | microarch-spec.md | yes |
| `register-map` | S5 | register-map.md, `rtl/regs/*.rdl` (`scripts/regmap.py`; `paths: **/*.rdl`) | yes |
| `clock-reset-cdc` | S5 | clock-reset.md | yes |
| `low-power-upf` | S5 | power-intent.md, `constraints/upf/top.upf` (`scripts/upf_draft.py`; `paths: **/*.upf`) | yes |
| `block-budget` | S5 | block-budget.md | yes |
| `verification-plan` | S5 | verification-plan.md | yes |
| `dft-architecture` | S5 | dft-plan.md | yes |
| `physical-design-plan` | S5 | pd-plan.md | yes |

Command skills: `arch` (`/soc:arch [--sweep] [focus]`) and `uarch` (`/soc:uarch [block] [focus]`), same five steps as Phase 1 §10, ending with `npu-trace allocation --write` and `npu-gate check G3` / `G4`. `/soc:arch` delegates in the order of the S4 note at the top: research, workloads, candidates and selection, then proof. Utility command `arch-research` (`/soc:arch-research [topic] [--refresh]`): run or refresh the survey on its own (any stage; it writes sota-survey.md only while S4 is open, otherwise a research note in `docs/research/`). The gate, stage, next, status and review utilities accept G3 and G4 and main stage 2; the gate-review checklists gain G3 and G4 sections.

## 10. MCP server `perfmodel`

`.mcp.json` gains `"perfmodel": {"type": "stdio", "command": "${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-perf", "args": ["mcp"]}`; Codex and Cursor use `npu-perf` on PATH. Same protocol rules as the sources server (`mcp_source.py`): versions 2024-11-05 to 2025-11-25, tool failures are results with `isError: true`, unknown tools and malformed requests are JSON-RPC errors. Tools (each with an optional `project_dir`): `workload`, `sweep`, `kpi`, `golden`, `runs`, `check`, `show`. Names in Claude Code: `mcp__plugin_npu_perfmodel__<tool>`.

## 11. Hooks

| # (PLAN) | Event | Matcher | Handler | Does |
| --- | --- | --- | --- | --- |
| 7 | PostToolUse | `Write\|Edit` | `npu-lint --hook` | `*.sv`, `*.svh`, `*.v`: `verilator --lint-only -Wall` and `verible-verilog-lint` when installed |
| 8 | PostToolUse | `Write\|Edit` | `npu-lint --hook` | `model/**/*.py`: `ruff check` when installed, then pytest on the matching `model/tests/test_<stem>.py` (or the touched test file) when pytest is importable, without writing caches |
| 10 | PostToolUse | `Write\|Edit` | `npu-lint --hook` | `*.upf`: no domain created twice, every `-domain` created in the file, no `-no_isolation` without `-elements`, then domains against power-intent.md with isolation (not `-no_isolation`) for switchable domains and retention unless Retention is `none` (`constraints/upf/pilot.upf` only the first three); `*.rdl`: balanced braces and an `addrmap`; `perf/**/*.toml` (not `perf/runs/`): the §5 input rules chosen by content |
| 12 | SubagentStop | npu subagents | `npu-lint --evidence-hook` | Read the stopping subagent's final report (from the hook input, or the last assistant message of its transcript) and block when it states numbers without evidence: every prose line with a number needs an `[S#]`/`[A#]` tag, a URL, a trace ID (including `RUN-`, `REF-`, `KPI-`, `DP-`) or a project file path. Applies only to `soc:` subagents inside an npu project; honours `stop_hook_active`; never crashes on bad input. Claude Code only (the other tools have no subagent-stop event). |

One PostToolUse entry runs `npu-lint --hook` for Claude Code, Codex and Cursor (`hooks/hooks.json`, `hooks/codex-hooks.json`, `hooks/cursor-hooks.json`); Antigravity lists it when the CLIs are on PATH. Timeouts: 120 s (hook 12: 30 s).

## 12. Evals

- `evals/score_phase2.py <project-dir> [--json] [--out REPORT.md]`: 0–100 score from `gates` (G3 and G4 checks passed / run, 40), `kpi_margin` (share of KPI rows at or above the margin; a passing exact-target row counts, 15), `allocation` (share of `Must` REQs allocated and verified, 15), `runs` (share of cited runs fresh, 10), `evidence` (`max(0, 1 − untagged numbers / 20)` over stage-2 documents, 10) and `numerics` (share of Numerics rows with a golden function within bound, 10).
- Inputs that only a later gate produces (for example the S5 documents when G4 has not been reached) are not counted as missing for the earlier gate's checks; inputs a gate needs itself are.
- Survey quality: for every `REF-` row that names an architecture in `evals/socs/` (Coral NPU, Gemmini, NVDLA, VTA), compare its stated numbers with `ground_truth.toml` (match within 1 %, within 2x, off; on-chip memory is the sum of the ground truth's on-chip Memory rows in bytes, KB and KiB treated alike, and of the sizes stated in the REF cell except a size after "up to"), and report coverage of those reference designs. A row names a corpus design when it names one of its aliases and its variant: the words of the folder name the family name lacks (`small` for `nvdla-small`), so `NVDLA (nv_full)` is not compared with the nv_small ground truth. The architecture-research template's sample rows already name these designs, so the report also counts references beyond the template's samples.
- `evals/reports/phase2/`: report per example project, with an independent `gate-reviewer` review of G3 and G4.
- The five `examples/` projects reach G3 and G4 as the Phase 2 reference designs.
