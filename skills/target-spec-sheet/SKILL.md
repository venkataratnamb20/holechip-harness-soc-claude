---
name: target-spec-sheet
description: Use when creating or updating the target specification sheet at the end of S3, a datasheet-style summary of the chip's target parameters (Min, Typ, Max, unit, conditions) built from the SRS, the PPA budget, the power-state and interface specs and the competitor gaps, when docs/product-research/requirements/target-spec-sheet.md is opened or edited, when SPEC-NNN rows must trace to REQ IDs, or when the user asks for a spec sheet, key features, a block diagram or a comparison against the top competitors, for an NPU, a microcontroller, configurable soft IP or any other SoC.
when_to_use: Trigger phrases include "target spec sheet", "spec sheet", "datasheet targets", "SPEC- rows", "key features", "compare our target with competitors", "preliminary datasheet".
paths: docs/product-research/requirements/target-spec-sheet.md
---

# Target spec sheet (S3)

## Purpose

Produce the one document a customer, investor or reviewer reads first: a datasheet-style **target** specification that states each headline parameter with Min, Typ, Max, unit and conditions, says where the value comes from and how sure the team is, and traces every row to the `REQ-` that makes it binding. It is the last S3 document before the trace matrix and is checked at G2 (`spec_valid`). It covers the **production** target and the **pilot** in separate tables, as the project has them.

It is a target, not a datasheet: values are design goals until silicon is characterized (S15), so the header status is `Target`. Vendors mark the same idea with a document status; NXP, for example, calls a data sheet built from the objective specification "Objective" during development, "Preliminary" during qualification and "Product" in production [S1 in References].

The `chief-architect` owns the numbers (contract §8); the `requirements-engineer` keeps the traces; the `product-manager` checks the key features and the competitor comparison.

**Other SoCs:** keep the table and categories; start from the brief's own success criteria (readability, logic size, boot policy, battery life), then the parameters (CPU core and ISA, MHz, SRAM and flash, peripherals by role, crypto, sleep current, certification target), with benchmark scores such as CoreMark only when the brief asks for them. For configurable soft IP, describe the configuration space. See `references/non-npu-socs.md`.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model`, `pdk` (default `sky130`), `tile`, `automotive`.
- `docs/product-research/concept/mrd.md`: the differentiators and the MVP scale it declares against the market references, if any.
- `docs/product-research/requirements/srs.md`: every `REQ-` row (the trace target of each SPEC row); `Must` rows verified by `Test` need a SPEC row (`npu-trace matrix` warns otherwise).
- `docs/product-research/requirements/ppa-budget.md`: root budgets and headroom (power, idle and retention power, area, SRAM capacity, bandwidth, latency).
- `docs/product-research/requirements/power-states.md` and `docs/product-research/requirements/interfaces.md`: state list, retained memory, duty-cycle average power, interface standards, widths and rates.
- `docs/product-research/competition/scorecard.md`, `docs/product-research/competition/competitive-brief.md`, `docs/product-research/competition/benchmarks.md`, `docs/product-research/competition/competitors.md`: top competitors, normalized values, gaps.
- `docs/product-research/concept/workload-catalogue.md`: `WL-` IDs used in conditions and as Basis.
- `${CLAUDE_SKILL_DIR}/templates/target-spec-sheet.md`: template with the control table, datasheet header block, key features, Mermaid block diagram, production and pilot tables, categories not covered, MVP scale, comparison, open items and revision history.
- `${CLAUDE_PLUGIN_ROOT}/skills/system-requirements-spec/references/automotive-safety.md` (automotive profile only): ASIL, ISO 26262 metric targets, AEC-Q100 grades and EXAMPLE Safety rows.
- `${CLAUDE_SKILL_DIR}/references/non-npu-socs.md`: success criteria first, parameter map for other SoCs, configurable soft IP, CoreMark reporting rules, security certification levels.

## Outputs

`docs/product-research/requirements/target-spec-sheet.md` (contract §2, layout v2). It starts with the H1 and the **document control table** (phase1-update-1 §4), then keeps the **datasheet header block** naming `Product`, `Revision` (equal to the control table's Version), `Date` and `Status: Target` (not `Datasheet`), then: `## 1. Key features`, `## 2. Block diagram`, `## 3. Production target`, `## 4. Pilot tile target`, `## 5. Categories not covered`, `## 6. MVP scale`, `## 7. Comparison with top competitors`, `## 8. Open items`, `## Sources`, `## Assumptions` and, last, `## Revision history`.

```text
| Document | Version | Status | Date | Owner |
| {{DOC_PREFIX}}-PR-TARGET-SPEC-SHEET | 0.1 | Draft | <today> | chief-architect |
```

The control table's Status is the review state (Draft, Review, Approved, Frozen); `**Status:** Target` says what kind of datasheet this is. Both stay. `## Revision history` holds `| Version | Date | Author | Change |` with a row for the current Version.

Spec tables use this exact header (contract §4):

```text
| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
```

| Column | Rule |
| --- | --- |
| `ID` | `SPEC-NNN`, unique across the file. Production rows use `SPEC-001` to `SPEC-499`, pilot rows `SPEC-501` to `SPEC-999` (the validator warns otherwise) |
| `Category` | One of `Compute`, `Numerics`, `Memory`, `Interfaces`, `Power`, `Thermal`, `Process`, `Package`, `Area`, `Clock`, `Software`, `Security`, `Reliability`, `Debug`, `Safety` |
| `Parameter` | What is specified, with the workload or configuration when it matters ("Decode throughput, WL-01") |
| `Min`, `Typ`, `Max` | At least one filled; empty cells are `—`. "At least" requirements go in Min, "at most" in Max, nominal values in Typ. Qualitative values (`PCI Express 4.0 x4`) go in Typ with Unit `—`. For configurable IP: default in Typ, range in Min and Max |
| `Unit` | SI or customary unit; `—` for qualitative rows |
| `Conditions` | Workload, configuration, corner, voltage, temperature, measurement method; `—` when none |
| `Req` | One or more `REQ-` IDs; the scope must match (production rows cite `[Prod]` or `[Both]` REQs, pilot rows `[Pilot]` or `[Both]`) |
| `Basis` | `[S#]` source, `[A#]` assumption, `WL-` or `COMP-` ID |
| `Confidence` | `High` (cited document, hard limit, or a decision already made), `Medium` (derived from a model or analysis with cited inputs), `Low` (estimate or open decision) |

## Procedure

1. **Read the state and inputs.** Run `npu-state show --json`. Collect the SRS rows by scope, the budget roots, the power-state and interface tables, and the scorecard's top competitors (highest weighted totals; usually three).
2. **Write the control table and the header block.** Start from `${CLAUDE_SKILL_DIR}/templates/target-spec-sheet.md`. Control table: Document `{{DOC_PREFIX}}-PR-TARGET-SPEC-SHEET` with `{{DOC_PREFIX}}` replaced by the prefix recorded in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date (`YYYY-MM-DD`), Owner `chief-architect`, plus the first `## Revision history` row. Header block: product, `Revision` equal to the Version, date, `Status: Target` and the input files. Raise the minor version and add a revision row for each review round; the gate skill sets `Approved` and the next major version at G2.
3. **Fill the production table** (when there is a production target). For each SRS requirement a customer would care about, add a SPEC row:
   - copy the number from the SRS row and cite that REQ in `Req`; list the number's source again in this file (tags are file-local); never introduce a new number here;
   - place it in Min, Typ or Max by the requirement's direction, with conditions from the `WL-` ID or the SRS acceptance criterion;
   - cover every `Must` REQ verified by `Test` (the trace matrix warns about missing ones);
   - **headline figures:** each headline performance figure (absolute throughput at a clock, for example frames/s or tokens/s, not only a speed-up) needs a REQ; if it has none, ask the requirements-engineer to add one first, then add the SPEC row.
4. **Run the architecture-parameter checklist** for any IP block, accelerator or processor: **ISA string** and extensions, vector length **VLEN**, **datapath widths** (MAC input, accumulator, internal output), **pipeline depth**, **supported precisions** per tensor role, array geometry, buffer sizes and banking. Each parameter chosen in S1 or in an ADR gets a SPEC row (Category Compute, Numerics or Memory) through its REQ; if the REQ is missing, ask the requirements-engineer to add it rather than dropping the parameter. Then **check these rows, which the eval runs often missed,** and add those that apply, each through its REQ:
   - **always-on average power** over the duty cycle (from `power-states.md`), next to peak active power;
   - **retention memory**: SRAM kept in the retention or always-on state and its size;
   - **ISA and encoding** of any processor: base ISA, extensions, compressed encoding, vector length;
   - **address width** of every bus port, next to its data width (from `interfaces.md`);
   - **configurable IP rows:** default versus maximum configuration of array geometry, VLEN, buffer and memory sizes and banking, and optional engines enabled or disabled;
   - **logic size** in kGE when size or readability is a success criterion.
5. **Fill the pilot table** (when `pilot` is not `none`) the same way from `[Pilot]` and `[Both]` rows: process and PDK (default SkyWater SKY130), tile footprint (the booked shape when `tile` is fixed), clock, cycles per forward pass, on-tile memory, host link and pin budget, power at the PDK's core voltage, golden-model match, debug read-out, software, package, characterization conditions, flow runtime.
   - **Automotive profile (`automotive` true).** Add rows in category `Safety` from the `REQ-SAF` rows: the ASIL per safety-relevant function (for example "ASIL B"), SPFM and LFM as Min and PMHF as Max for that ASIL, and the AEC-Q100 grade with its ambient temperature range as Min and Max (for example "AEC-Q100 Grade 2", -40 °C to +105 °C); see the automotive reference for the cited values. G2's `automotive_requirements` check looks for a `Safety` row naming an ASIL and a row naming an AEC-Q100 grade. With `automotive` off, list Safety as `n/a` in step 6.
   - **MVP scale.** When the MRD declares a scale against the market references, rows whose SRS requirement starts its Rationale with `MVP-scaled:` say `MVP-scaled` in `Conditions`, and `## 6. MVP scale` lists each with the MVP target, the market reference value and the scale. Reviewers judge those rows against the declared scale; unmarked rows are judged against the market references.
6. **List the categories not covered.** For each table, every category of the fifteen with no row goes in `## 5. Categories not covered` as `n/a` (does not apply, for example Thermal, Package and Reliability for soft IP, or Safety when the automotive profile is off) or `deferred` (decided at a later stage), with the reason. Do not force a row to fill a category.
7. **Set Basis and Confidence.** Basis is the evidence of the value itself (the `[S#]` or `[A#]` behind it, the `WL-` it is measured on, or the `COMP-` it was matched to). Confidence follows the definitions above; Low is honest, not a failure.
8. **Write the key features.** Four to eight bullets, each pointing at SPEC IDs, leading with the differentiators from the MRD. No number that is not in a SPEC row.
9. **Draw the block diagram** in Mermaid (`flowchart LR`): host link, interconnect, compute cluster, memories, control and security, debug. Keep it at the level of the PPA budget's blocks; the architecture spec (S4) replaces it with the real one.
10. **Write the comparison.** Columns `OURS (target)` and the top `COMP-` IDs from the scorecard; rows for the scorecard's heaviest criteria. Take competitor values from `benchmarks.md` (normalized) or `competitors.md`, with their source tags, and say in `Basis` when a value is not normalized. Link `docs/product-research/competition/scorecard.md`.
11. **List the open items.** Each with an ID, the question, owner, due gate and linked `RISK-`. Unresolved values stay out of the tables: use the best current value with Confidence `Low` and an open item, never a placeholder word.
12. **Write `## Sources` and `## Assumptions`** for every tag used; cite external documents (URLs), not plugin files.
13. **Validate** with the Quality checks, then hand the file to the `gate-reviewer` for G2 together with the SRS and the trace matrix.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements/target-spec-sheet.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/requirements/target-spec-sheet.md
npu-trace matrix --write
npu-gate check G2
```

- `npu-trace validate docs/product-research/requirements/target-spec-sheet.md` enforces the contract rules: header block with Product, Revision, Date and Status `Target`; IDs `SPEC-NNN` unique; Category from the list; at least one of Min, Typ, Max; Req only `REQ-` IDs; Basis an `[S#]`, `[A#]`, `WL-` or `COMP-`; Confidence High, Medium or Low; no placeholder words. It warns on SPEC IDs outside the production and pilot ranges.
- `npu-trace matrix --write` reports orphan SPEC rows (Req not in the SRS) and `Must` + `Test` REQs with no SPEC row.
- `npu-gate check G2` runs `spec_valid`, `docs_versioned` (control table after the H1, revision row for the current Version) and `automotive_requirements` (passes with "automotive profile off" when the profile is off) with the other G2 checks.
- Manual checks: every number equals its SRS, budget, power-state or interface value; production and pilot rows cite REQs of the matching scope; every category is either covered or listed as n/a or deferred; the comparison uses normalized competitor values or says it does not.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker or `{{DOC_PREFIX}}`, and `npu-gate check G2` fails on it.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **New numbers in the spec sheet.** Every value must already exist in the SRS, the budget, the power-state or interface spec, or a cited source; the spec sheet summarizes, it does not decide. A missing headline figure means a missing REQ.
- **Calling it a datasheet.** Status `Datasheet` fails the check; a target sheet has no measured limits.
- **Peak-only rows.** Peak TOPS or peak power without sustained throughput on a named workload and an always-on average misleads.
- **Forced categories.** A Thermal or Package row for soft IP is noise; list the category as n/a with the reason.
- **Unnormalized comparisons.** Competitor tokens/s on a different model, precision or sequence length is not comparable; say so in `Basis` or use `benchmarks.md`.
- **Pilot and production mixed.** A pilot clock in the production table (or the reverse) breaks the trace scope; keep the two tables and ID ranges apart.
- **Overconfidence.** `High` confidence on an estimate hides risk from G2 reviewers.
- **Scaled rows with no mark.** A row set below the market references for the MVP but not marked `MVP-scaled` (and listed in section 6) reads as a shortfall in the quality review.
- **Junction versus ambient.** AEC-Q100 grades are ambient ranges; a junction-temperature row belongs in Thermal with its own number.

## References

- [S1] NXP product data sheet status table (Objective, Preliminary, Product), for example in the PN5331B3HN short data sheet: https://www.chipfind.net/static/pdf/nxp/pn5331b3hn.pdf
- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §3 (trace chain), §4 (Spec table and header block), §6 (G2 `spec_valid`, `trace_complete`); amendment `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md` §3 (layout v2), §4 (versioning), §5 (automotive), §8 (MVP examples and quality review).
- AEC-Q100 temperature grades (ambient ranges): https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018 ; ISO 26262-5 hardware metrics as tabulated by TI: https://www.ti.com/lit/SLOA294
- Plugin research note: `${CLAUDE_PLUGIN_ROOT}/docs/research/references/npu-datasheets.md`, "What a production NPU datasheet must contain" and "Metrics an edge NPU requirements spec should pin down".
- Plan: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope" (production envelope and pilot target).
- MLPerf Client metrics: https://mlcommons.org/benchmarks/client/
- EEMBC CoreMark reporting rules: https://opentitan.org/book/sw/vendor/eembc_coremark/docs/html/files/readme-txt.html
- PSA Certified levels: https://psacertified.org/getting-certified/ ; FIPS 140-3: https://csrc.nist.gov/pubs/fips/140-3/final
