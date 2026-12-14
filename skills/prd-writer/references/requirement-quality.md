# Requirement quality checklist (ISO/IEC/IEEE 29148)

Used by `prd-writer` for `PR-` rows and by `system-requirements-spec` for `REQ-` rows. Source tags [S#] refer to the list at the end.

## 1. Where the characteristics come from

- ISO/IEC/IEEE 29148:2018 has a subclause 5.2.5 "Characteristics of individual requirements", 5.2.6 "Characteristics of a set of requirements", 5.2.7 "Requirement language criteria" and 5.2.8 "Requirements attributes" [S1].
- Subclause 5.2.5 defines nine characteristics of an individual requirement: necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct and conforming [S2].
- The INCOSE Guide to Writing Requirements v4 uses the same nine names as C1 to C9, and six set characteristics as C10 to C15: complete, consistent, feasible, comprehensible, able to be validated, correct [S3].
- Six of the nine can be judged from the statement alone (unambiguous, singular, complete, verifiable, appropriate, conforming); correct, feasible and necessary need project knowledge [S2].
- ISO restricts the use of its text in AI prompts, so this checklist paraphrases; it does not quote the standard (see `${CLAUDE_PLUGIN_ROOT}/docs/research/lifecycle/asic-lifecycle-teams-gates.md`, "Gaps").

## 2. Individual requirement: nine checks

| Characteristic | Question to ask of one row | Fails when (NPU example) | Fix |
| --- | --- | --- | --- |
| Necessary | Does a market need (`MR-`) or a higher requirement need it? Would anything break if it were deleted? | A PR row with no `MR-` in `Source`; an SRS row copied from a competitor's datasheet with no PR behind it | Trace it, or delete it |
| Appropriate | Is it written at the right level (product in the PRD, system in the SRS, design in S4)? | The PRD says "a 64 × 64 systolic array" | Move design choices to the architecture spec; keep the PRD to what the product must do |
| Unambiguous | Can it be read only one way? | "Low latency", "fast", "supports LLMs" | Name the metric, the workload ID and the number |
| Complete | Does it state the conditions it holds under? | "≥ N tokens/s" with no model, precision, sequence lengths or batch | Point at a `WL-` ID that carries the conditions, or state them |
| Singular | Does it state exactly one requirement? | "shall support PCIe and boot within a time limit" | Split into two rows, one `shall` each |
| Feasible | Can it be met within cost, schedule, technology and the shuttle's limits? | A pilot needing more pins than a Tiny Tapeout project has (8 inputs, 8 outputs, 8 bidirectional [S4]) | Change the number, the scope (pilot or production) or raise a `RISK-` |
| Verifiable | Can a test, analysis, inspection, demonstration or simulation show it is met? | "Best-in-class efficiency" | Give a measurable acceptance criterion and a verification method |
| Correct | Does it say what the source says? | A competitor figure copied with the wrong unit or precision | Re-check against the cited source and the normalized benchmark |
| Conforming | Does it follow the project's template, ID pattern, wording and tags? | No `shall`, an ID like `REQ-PERF-3`, a number without `[S#]`/`[A#]` | Follow the contract's table rules |

## 3. The set of requirements: six checks

Run these over the whole PRD or SRS before asking for G2.

| Set characteristic [S3] | Check in this harness |
| --- | --- |
| Complete | Every `Must` MR is covered by a PR or REQ (`npu-trace matrix`); every SRS area that applies to the profile has rows |
| Consistent | The same quantity has the same number in the SRS, PPA budget, power-state, interface and spec-sheet files; no two rows conflict |
| Feasible | `budget_rollup.py` passes; pilot rows fit the shuttle's IO, area and clock limits |
| Comprehensible | A reviewer outside the team can read each row without the author present |
| Able to be validated | Meeting the set would satisfy the MRD needs; the release criteria say how that is judged |
| Correct | The set reflects the agreed MRD and differentiators, nothing more |

## 4. Wording rules used by the harness

- One `shall` per requirement; `should` and `may` are not requirement words in the machine tables. The SRS validator requires `shall` [contract §4].
- Subject first: "The production device shall…", "The pilot tile shall…", "The software stack shall…".
- Prefer active voice and a measurable object.
- Avoid words that hide a number or a decision: "fast", "low", "high", "efficient", "user-friendly", "state of the art", "as appropriate", "if possible", "etc.", "and/or", "support" with no stated behaviour.
- Put conditions in a `WL-` ID or in the acceptance criterion: model, precision, sequence lengths, batch, temperature, voltage, clock.
- Every number carries `[S#]` or `[A#]` (contract §4, evidence tags).

## 5. Attributes

ISO/IEC/IEEE 29148:2018 lists requirement attributes in 5.2.8 [S1]. The contract's tables carry the ones this harness uses: identifier (`ID`), statement, rationale, source (trace upward), owner, priority, acceptance criterion, verification method and status.

## 6. Verification methods

Definitions follow the NASA Systems Engineering Handbook, section 5.3 [S5]; `Simulation` is the contract's addition for pre-silicon evidence.

| Method | Use it when | NPU example |
| --- | --- | --- |
| Test | The end product is run to obtain data that verifies performance | Tokens/s measured on silicon or the FPGA prototype |
| Analysis | Mathematical models or calculation predict suitability | DRAM bandwidth from the roofline; die area from the floorplan; STA |
| Inspection | Visual examination of the product or its documents | Pin map uses no more pins than the shuttle allows; GDS passes the shuttle precheck |
| Demonstration | Showing that using the product achieves the requirement, without detailed data | ONNX import runs a model end to end |
| Simulation | RTL, gate-level or model simulation before silicon | Bit-exact match with the golden model on every test vector |

## 7. Priorities (MoSCoW)

The `Priority` column uses Must, Should and Could. The Agile Business Consortium defines them as [S6]:

- **Must:** the minimum usable subset the project guarantees to deliver.
- **Should:** important but not vital.
- **Could:** wanted or desirable but less important.
- **Won't have this time:** agreed not to be delivered in this timeframe. The tables do not allow this value; put such items in the PRD's non-goals.

The same source suggests keeping Must effort to no more than 60% of the total [S6]; a PRD where nearly every row is `Must` has not been prioritized.

## Sources

- [S1] ISO/IEC/IEEE 29148:2018 table of contents (preview), https://cdn.standards.iteh.ai/samples/72089/62bb2ea1ef8b4f33a80d984f826267c1/ISO-IEC-IEEE-29148-2018.pdf
- [S2] Inthongsuk et al., "ImReq: An LLM-Powered Tool for Assessing and Improving Software Requirements Quality", section II and Table I, https://arxiv.org/pdf/2611.36969
- [S3] INCOSE Guide to Writing Requirements v4, summary sheet (INCOSE-TP-2010-006-04, June 2023), https://www.incose.org/docs/default-source/working-groups/requirements-wg/guidetowritingrequirements/incose_rwg_gtwr_v4_summary_sheet.pdf
- [S4] Tiny Tapeout project template (`ui_in[7:0]`, `uo_out[7:0]`, `uio_*[7:0]`, `clk`, `rst_n`, `ena`), https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/src/project.v
- [S5] NASA Systems Engineering Handbook, 5.3 Product Verification, https://www.nasa.gov/seh/5-3-product-verification
- [S6] Agile Business Consortium, "What is MoSCoW Prioritization?", https://www.agilebusiness.org/resource/what-is-moscow-prioritization/
