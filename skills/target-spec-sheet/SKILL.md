---
name: target-spec-sheet
description: Use when creating or updating the target specification sheet at the end of S3, a datasheet-style summary of the chip's target parameters (Min, Typ, Max, unit, conditions) built from the SRS, the PPA budget, the power-state and interface specs and the competitor gaps, when docs/requirements/target-spec-sheet.md is opened or edited, when SPEC-NNN rows must trace to REQ IDs, or when the user asks for a spec sheet, key features, a block diagram or a comparison against the top competitors, for an NPU, a microcontroller, configurable soft IP or any other SoC.
when_to_use: Trigger phrases include "target spec sheet", "spec sheet", "datasheet targets", "SPEC- rows", "key features", "compare our target with competitors", "preliminary datasheet".
paths: docs/requirements/target-spec-sheet.md
---

# Target spec sheet (S3)

## Purpose

Produce the one document a customer, investor or reviewer reads first: a datasheet-style **target** specification that states each headline parameter with Min, Typ, Max, unit and conditions, says where the value comes from and how sure the team is, and traces every row to the `REQ-` that makes it binding. It is the last S3 document before the trace matrix and is checked at G2 (`spec_valid`). It covers the **production** target and the **pilot** in separate tables, as the project has them.

It is a target, not a datasheet: values are design goals until silicon is characterized (S15), so the header status is `Target`. Vendors mark the same idea with a document status; NXP, for example, calls a data sheet built from the objective specification "Objective" during development, "Preliminary" during qualification and "Product" in production [S1 in References].

The `chief-architect` owns the numbers (contract §8); the `requirements-engineer` keeps the traces; the `product-manager` checks the key features and the competitor comparison.

**Other SoCs:** keep the table and categories; start from the brief's own success criteria (readability, logic size, boot policy, battery life), then the parameters (CPU core and ISA, MHz, SRAM and flash, peripherals by role, crypto, sleep current, certification target), with benchmark scores such as CoreMark only when the brief asks for them. For configurable soft IP, describe the configuration space. See `references/non-npu-socs.md`.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model`.
- `docs/requirements/srs.md`: every `REQ-` row (the trace target of each SPEC row); `Must` rows verified by `Test` need a SPEC row (`npu-trace matrix` warns otherwise).
- `docs/requirements/ppa-budget.md`: root budgets and headroom (power, idle and retention power, area, SRAM capacity, bandwidth, latency).
- `docs/requirements/power-states.md` and `docs/requirements/interfaces.md`: state list, retained memory, duty-cycle average power, interface standards, widths and rates.
- `docs/competition/scorecard.md`, `docs/competition/competitive-brief.md`, `docs/competition/benchmarks.md`, `docs/competition/competitors.md`: top competitors, normalized values, gaps.
- `docs/business/workload-catalogue.md`: `WL-` IDs used in conditions and as Basis.
- `${CLAUDE_SKILL_DIR}/templates/target-spec-sheet.md`: template with header block, key features, Mermaid block diagram, production and pilot tables, categories not covered, comparison, open items.
- `${CLAUDE_SKILL_DIR}/references/non-npu-socs.md`: success criteria first, parameter map for other SoCs, configurable soft IP, CoreMark reporting rules, security certification levels.

## Outputs

`docs/requirements/target-spec-sheet.md` (contract §2). It **starts with a header block** naming `Product`, `Revision`, `Date` and `Status: Target` (not `Datasheet`), then: `## 1. Key features`, `## 2. Block diagram`, `## 3. Production target`, `## 4. Pilot tile target`, `## 5. Categories not covered`, `## 6. Comparison with top competitors`, `## 7. Open items`, `## 8. Revision history`, `## Sources`, `## Assumptions`.

Spec tables use this exact header (contract §4):

```text
| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
```

| Column | Rule |
| --- | --- |
| `ID` | `SPEC-NNN`, unique across the file. Production rows use `SPEC-001` to `SPEC-499`, pilot rows `SPEC-501` to `SPEC-999` (the validator warns otherwise) |
| `Category` | One of `Compute`, `Numerics`, `Memory`, `Interfaces`, `Power`, `Thermal`, `Process`, `Package`, `Area`, `Clock`, `Software`, `Security`, `Reliability`, `Debug` |
| `Parameter` | What is specified, with the workload or configuration when it matters ("Decode throughput, WL-01") |
| `Min`, `Typ`, `Max` | At least one filled; empty cells are `—`. "At least" requirements go in Min, "at most" in Max, nominal values in Typ. Qualitative values (`PCI Express 4.0 x4`) go in Typ with Unit `—`. For configurable IP: default in Typ, range in Min and Max |
| `Unit` | SI or customary unit; `—` for qualitative rows |
| `Conditions` | Workload, configuration, corner, voltage, temperature, measurement method; `—` when none |
| `Req` | One or more `REQ-` IDs; the scope must match (production rows cite `[Prod]` or `[Both]` REQs, pilot rows `[Pilot]` or `[Both]`) |
| `Basis` | `[S#]` source, `[A#]` assumption, `WL-` or `COMP-` ID |
| `Confidence` | `High` (cited document, hard limit, or a decision already made), `Medium` (derived from a model or analysis with cited inputs), `Low` (estimate or open decision) |

## Procedure

1. **Read the state and inputs.** Run `npu-state show --json`. Collect the SRS rows by scope, the budget roots, the power-state and interface tables, and the scorecard's top competitors (highest weighted totals; usually three).
2. **Write the header block.** Product, revision, date (today, `YYYY-MM-DD`), `Status: Target`, owner and the input files.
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
5. **Fill the pilot table** (when `pilot` is not `none`) the same way from `[Pilot]` and `[Both]` rows: process and PDK, tile footprint, clock, cycles per forward pass, SRAM, host link and pin budget, power, golden-model match, debug read-out, software, package, characterization conditions, flow runtime.
6. **List the categories not covered.** For each table, every category of the fourteen with no row goes in `## 5. Categories not covered` as `n/a` (does not apply, for example Thermal, Package and Reliability for soft IP) or `deferred` (decided at a later stage), with the reason. Do not force a row to fill a category.
7. **Set Basis and Confidence.** Basis is the evidence of the value itself (the `[S#]` or `[A#]` behind it, the `WL-` it is measured on, or the `COMP-` it was matched to). Confidence follows the definitions above; Low is honest, not a failure.
8. **Write the key features.** Four to eight bullets, each pointing at SPEC IDs, leading with the differentiators from the MRD. No number that is not in a SPEC row.
9. **Draw the block diagram** in Mermaid (`flowchart LR`): host link, interconnect, compute cluster, memories, control and security, debug. Keep it at the level of the PPA budget's blocks; the architecture spec (S4) replaces it with the real one.
10. **Write the comparison.** Columns `OURS (target)` and the top `COMP-` IDs from the scorecard; rows for the scorecard's heaviest criteria. Take competitor values from `benchmarks.md` (normalized) or `competitors.md`, with their source tags, and say in `Basis` when a value is not normalized. Link `docs/competition/scorecard.md`.
11. **List the open items.** Each with an ID, the question, owner, due gate and linked `RISK-`. Unresolved values stay out of the tables: use the best current value with Confidence `Low` and an open item, never a placeholder word.
12. **Write `## Sources` and `## Assumptions`** for every tag used; cite external documents (URLs), not plugin files.
13. **Validate** with the Quality checks, then hand the file to the `gate-reviewer` for G2 together with the SRS and the trace matrix.

## Quality checks

```bash
npu-trace validate docs/requirements/target-spec-sheet.md
npu-trace matrix --write
npu-gate check G2
```

- `npu-trace validate docs/requirements/target-spec-sheet.md` enforces the contract rules: header block with Product, Revision, Date and Status `Target`; IDs `SPEC-NNN` unique; Category from the list; at least one of Min, Typ, Max; Req only `REQ-` IDs; Basis an `[S#]`, `[A#]`, `WL-` or `COMP-`; Confidence High, Medium or Low; no placeholder words. It warns on SPEC IDs outside the production and pilot ranges.
- `npu-trace matrix --write` reports orphan SPEC rows (Req not in the SRS) and `Must` + `Test` REQs with no SPEC row.
- `npu-gate check G2` runs `spec_valid` with the other G2 checks.
- Manual checks: every number equals its SRS, budget, power-state or interface value; production and pilot rows cite REQs of the matching scope; every category is either covered or listed as n/a or deferred; the comparison uses normalized competitor values or says it does not.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker, and `npu-gate check G2` fails on it.

## Pitfalls

- **New numbers in the spec sheet.** Every value must already exist in the SRS, the budget, the power-state or interface spec, or a cited source; the spec sheet summarizes, it does not decide. A missing headline figure means a missing REQ.
- **Calling it a datasheet.** Status `Datasheet` fails the check; a target sheet has no measured limits.
- **Peak-only rows.** Peak TOPS or peak power without sustained throughput on a named workload and an always-on average misleads.
- **Forced categories.** A Thermal or Package row for soft IP is noise; list the category as n/a with the reason.
- **Unnormalized comparisons.** Competitor tokens/s on a different model, precision or sequence length is not comparable; say so in `Basis` or use `benchmarks.md`.
- **Pilot and production mixed.** A pilot clock in the production table (or the reverse) breaks the trace scope; keep the two tables and ID ranges apart.
- **Overconfidence.** `High` confidence on an estimate hides risk from G2 reviewers.

## References

- [S1] NXP product data sheet status table (Objective, Preliminary, Product), for example in the PN5331B3HN short data sheet: https://www.chipfind.net/static/pdf/nxp/pn5331b3hn.pdf
- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §3 (trace chain), §4 (Spec table and header block), §6 (G2 `spec_valid`, `trace_complete`).
- Plugin research note: `${CLAUDE_PLUGIN_ROOT}/docs/research/references/npu-datasheets.md`, "What a production NPU datasheet must contain" and "Metrics an edge NPU requirements spec should pin down".
- Plan: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope" (production envelope and pilot target).
- MLPerf Client metrics: https://mlcommons.org/benchmarks/client/
- EEMBC CoreMark reporting rules: https://opentitan.org/book/sw/vendor/eembc_coremark/docs/html/files/readme-txt.html
- PSA Certified levels: https://psacertified.org/getting-certified/ ; FIPS 140-3: https://csrc.nist.gov/pubs/fips/140-3/final
