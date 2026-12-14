---
name: system-requirements-spec
description: Use when deriving the system requirements specification (SRS) from the PRD at S3, when writing, reviewing or fixing REQ- rows (REQ-PERF-001 style) in docs/product-research/requirements/srs.md, when a requirement needs an owner, MoSCoW priority, verification method, measurable acceptance criterion or status, when pilot and production requirements must be kept apart, or when a requirement has to change through an ECO after G2 spec freeze.
when_to_use: Trigger phrases include "SRS", "system requirements", "REQ- IDs", "shall statements", "acceptance criteria", "verification method", "spec freeze", "change a frozen requirement".
paths: docs/product-research/requirements/srs.md
---

# System requirements specification (S3)

## Purpose

Turn each product requirement (`PR-`) into system requirements (`REQ-<AREA>-NNN`) that a design team can build to and a verification team can close: one `shall` per row, a measurable acceptance criterion, a verification method, an owner, a MoSCoW priority and a status. The SRS is the hub of the trace chain (`SPEC.Req → REQ`, `REQ.Source → PR or MR`) and the main input to G2 spec freeze. It holds up to two requirement sets in one file, marked in every row: the **production** target and the **pilot**. It is the second S3 artifact; the PPA budget, power states, interfaces and the spec sheet all build on it.

The `requirements-engineer` writes and maintains the SRS; the `chief-architect` is accountable for its numbers (contract §8).

**Other SoCs:** keep the same areas and rules; replace the NLP patterns with the SoC's own (for a secure microcontroller: boot time under PERF, sleep current and retention SRAM under PWR and MEM, crypto engines, crypto-agility and the certification target under SEC, peripheral instances under IF). See "Other products" in `references/area-patterns.md`.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model`, `as_of`, `pdk` (default `sky130`), `tile` (`estimate` or `fixed` with the booked tiles), `automotive`, gates, frozen globs, ECOs.
- `docs/product-research/requirements/prd.md`: PR rows, use cases, non-goals, release criteria.
- `docs/product-research/concept/mrd.md` (frozen at G1): MR rows that a REQ may cite directly when no PR fits.
- `docs/product-research/concept/workload-catalogue.md`: `WL-` IDs for conditions.
- `docs/product-research/competition/benchmarks.md`, `scorecard.md`: normalized competitor values behind targets.
- `docs/product-research/concept/nre-cost-model.md` and `shuttle-selection` output: pilot shuttle, tile count, IO limits.
- `${CLAUDE_SKILL_DIR}/templates/srs.md`: template with an example row in every area.
- `${CLAUDE_SKILL_DIR}/references/area-patterns.md`: requirement patterns per area, pilot and production columns, crypto-agility prompt, configuration options, the SAF area.
- `${CLAUDE_SKILL_DIR}/references/automotive-safety.md` (automotive profile only): ISO 26262 metric targets per ASIL, AEC-Q100 grades, FTTI, safe states, ISO/SAE 21434, and EXAMPLE `REQ-SAF` and Safety rows.
- `${CLAUDE_PLUGIN_ROOT}/skills/prd-writer/references/requirement-quality.md`: the 29148 checklist, verification methods, MoSCoW.

## Outputs

`docs/product-research/requirements/srs.md` (contract §2, layout v2): the H1 title, the document control table (phase1-update-1 §4), a short block naming product, accountable role and inputs, then `## 1. Scope and profiles`, `## 2. Conventions`, `## 3. MVP scale`, `## 4. Requirements` (one SRS table per area, under `### <AREA>` headings), a sizing section where a formula backs a requirement, `## 6. Change control`, `## 7. Withdrawn requirements`, `## Sources`, `## Assumptions` and, last, `## Revision history`.

The document control table comes right after the H1, and the revision history holds `| Version | Date | Author | Change |` with a row for the current Version:

```text
| Document | Version | Status | Date | Owner |
| {{DOC_PREFIX}}-PR-SRS | 0.1 | Draft | <today> | requirements-engineer |
```

Every SRS table uses this exact header (contract §4); the validator concatenates all of them:

```text
| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
```

| Column | Rule (contract §4 and this skill) |
| --- | --- |
| `ID` | `REQ-<AREA>-NNN`, AREA one of PERF, PWR, AREA, MEM, NUM, IF, SW, SEC, PKG, REL, DBG, CLK, PROC, and SAF when `automotive` is true; unique in the file; never reused |
| `Title` | Starts with `[Pilot]`, `[Prod]` or `[Both]`, then a short name (the validator warns otherwise) |
| `Requirement` | Contains `shall`, exactly once; subject matches the scope ("The pilot tile shall", "The production device shall", "The device shall", "The IP shall") |
| `Rationale` | Why it exists and which MR it serves |
| `Source` | One or more `PR-` IDs (or `MR-` IDs when no PR fits), comma-separated |
| `Owner` | A Phase 1 subagent from contract §8 (defaults below) |
| `Priority` | `Must`, `Should` or `Could` |
| `Acceptance criterion` | Measurable: a number, a comparison (`>=`, `<=`, `<`, `>`, `=`, `±`) or the word `pass` with what passes |
| `Verification` | `Test`, `Analysis`, `Inspection`, `Demonstration` or `Simulation` |
| `Status` | `Draft`, `Proposed` or `Approved` (`Frozen` stays a valid value, but no step sets it) |

**Default owners** (only Phase 1 agents are valid; `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md` names the later owners, who take over by ECO when they exist):

| Areas | Phase 1 owner | Later owner in the plugin plan |
| --- | --- | --- |
| PERF, PWR, AREA, MEM, NUM, CLK | `chief-architect` | performance-modeler, power-integrity-engineer, ml-numerics-engineer |
| SEC | `chief-architect` | security-architect |
| SAF (automotive profile only) | `chief-architect` | safety-engineer |
| IF, DBG, PKG, REL | `requirements-engineer` | rtl-designer, dft-engineer, package-engineer, quality-engineer |
| SW | `product-manager` | compiler-engineer |
| PROC, pilot rows (PDK, flow) | `cad-engineer` | silicon-ops (shuttle logistics) |
| PROC, production rows (node decision) | `chief-architect` | chief-architect |

## Procedure

1. **Read the state and the PRD; start the file.** Run `npu-state show --json`. If G2 has passed, go to step 12 (change control). List every PR row and every `Must` MR. Note `pilot`, `business_model`, `pdk`, `tile`, `automotive`, and the MVP scale the MRD declares, if any. Start from `${CLAUDE_SKILL_DIR}/templates/srs.md` and fill the control table: Document `{{DOC_PREFIX}}-PR-SRS` with `{{DOC_PREFIX}}` replaced by the prefix recorded in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `requirements-engineer`, plus the matching first row of `## Revision history`.
2. **Plan the areas.** For each PR, name the areas it touches using `references/area-patterns.md`. A PR usually yields one to three REQ rows; a performance PR usually also needs a MEM row (bandwidth or capacity) and a PWR row.
3. **Write the sets the project has.** Production rows when there is a production target (for configurable IP: the reference configuration plus one configuration-option row per customer parameter, such as array geometry, vector length, buffer sizes or optional engines). Pilot rows only when `pilot` is not `none`: an open or commercial shuttle pilot reflects the shuttle's limits (pins, tile area, clock, memory), cited with `[S#]`; an `fpga` pilot reflects the board's resources. The PDK comes from the state's `pdk` (default `sky130`: 1.8 V core cells, latch or flip-flop memory, Tiny Tapeout Sky130 tiles). When `tile` is fixed, the AREA footprint row names the booked shape; in estimate mode, write it after `ppa-budget` has derived the tile configuration. The pilot proves the flow rather than production PPA. Where one sentence binds both, use `[Both]` and "The device shall". When the pilot chip is the product (no separate production target, for example a teaching chip on a shuttle), there is only one set: tag every row `[Both]`, or leave the tag out, since a missing tag is only a validator warning; do not invent `[Prod]` rows.
4. **Write each requirement.** Pattern: "The `<subject>` shall `<verb>` `<object>` `<measurable condition>`." Put workload conditions in a `WL-` ID, never in prose. Tag every number. One `shall` per row; split compound rows.
   - **Architecture-parameter checklist (IP blocks, accelerators, processors).** Parameters already chosen in S1 (ideation, workload catalogue, business case, ADRs) must not be lost on the way to the spec sheet. For each one, write an Inspection row ("The IP shall implement …") with the chosen value, or an open item if it is still undecided: the **ISA string** and extensions (for example RV32IMF_Zicsr with the vector extension), vector length **VLEN**, **datapath widths** (MAC input, accumulator and internal output widths), **pipeline depth**, **supported precisions** per tensor role, array geometry, buffer sizes and banking, bus data and address widths, and optional engines enabled or disabled. Search the S1 documents for each term before deciding it is undecided.
   - **Headline figures need rows.** Every figure the spec sheet should show (absolute throughput at a clock, average power over a duty cycle, retained memory, logic size) needs a REQ row, even when it is derived with Analysis; a number that lives only in a sizing section cannot reach the spec sheet.
   - **Crypto-agility (security SoCs).** For each security function (boot signature, key exchange, hashing, MAC, randomness) ask which algorithm the certification target needs today, which successor standards are approved or announced as of `as_of`, and which may replace today's choice during the product's life. Write a row for each engine, and a crypto-agility row (field-updatable or programmable) where a change is likely. See the SEC section of the area patterns.
   - **Readability, flow runtime and licences** have no area of their own: put software licences and documentation under SW, and RTL licence, RTL readability (lines per module, logic size) and open-flow runtime under PROC, each with an Inspection, Demonstration or Test criterion.
   - **Automotive profile (`automotive` true).** Add the SAF area from `${CLAUDE_SKILL_DIR}/references/automotive-safety.md`: the safety goals the chip supports, the ASIL per function, SPFM, LFM and PMHF targets for that ASIL (ISO 26262-5 values, cited), the fault reaction time inside the FTTI, the safe state, and the AEC-Q100 grade with its temperature range; ISO/SAE 21434 cybersecurity rows are optional and live in SEC. G2's `automotive_requirements` check needs at least one `REQ-SAF-NNN` row here and, in the spec sheet, a Safety row naming an ASIL and a row naming an AEC-Q100 grade. With `automotive` off, write no SAF rows.
   - **MVP scale.** When the MRD declares the product a minimum viable or scaled-down version of its market references (for example half the context length), set the affected rows at the declared scale, start their `Rationale` with `MVP-scaled:` and the market reference value, and list them in `## 3. MVP scale` with both values and the scale. Reviewers then judge these rows against the declared scale instead of reading them as shortfalls. Rows not marked are expected to meet the market references.
5. **Fill the remaining columns.**
   - `Rationale`: the user-visible reason and the `MR-` it serves.
   - `Source`: the PR IDs (or MR IDs) it derives from.
   - `Owner`: from the defaults table.
   - `Priority`: inherit from the source; a row may be lower than its source, not higher, without a stated reason. Keep `Must` rows to the minimum usable product.
   - `Acceptance criterion`: what is measured, how, and the threshold; for a qualitative requirement write `pass:` and the observable outcome.
   - `Verification`: Test (measured on the product), Analysis (calculation or model), Inspection (examining the product or its documents), Demonstration (showing it works without detailed data), Simulation (RTL, gate-level or model simulation before silicon). Pick the method that closes the requirement; a pilot row is often closed by Simulation and confirmed by Test at bring-up.
   - `Status`: `Draft`.
6. **Link the detail files.** Requirements whose detail lives elsewhere name the file and keep the headline number: block budgets (`ppa-budget`), power states (`power-state-spec`, `power-states.md`), interfaces (`interface-spec`, `interfaces.md`), datasheet rows (`target-spec-sheet`). Those files are written after the SRS and link back with `REQ-` IDs in their `Req` columns. One number lives in one place; the others reference it.
7. **Check each row** against the nine 29148 characteristics (necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming) in `requirement-quality.md`.
8. **Check the set.** Complete (every PR and `Must` MR covered; every area that applies has rows), consistent (same numbers as the budget, power-state, interface and spec files once they exist), feasible (`budget_rollup.py` passes; the pilot fits its shuttle or board), comprehensible, able to be validated.
9. **Write `## Sources` and `## Assumptions`.** Each `[S#]` and `[A#]` used is listed once. Cite external documents (URLs), not plugin files.
10. **Validate** with the commands in Quality checks; fix every error and repeat.
11. **Review and approve.** After the requirements-engineer's self-check, set rows to `Proposed`, raise the document's minor version and add a revision row for each review round. When the chief-architect and the `gate-reviewer` accept them, set `Approved`. The gate skill sets the document's control-table Status to `Approved` at the next major version; never set `1.0` yourself. Rows stay `Approved` through G2: `npu-gate record G2` adds the freeze glob for `docs/product-research/**`, and that freeze glob is the change control. Do not edit the file after the reviewer's verdict.
12. **Change control after G2.** `npu-guard` denies edits to frozen files unless an open ECO lists them. To change a requirement:
    1. Ask the user to approve an ECO; the `program-manager` then opens it: `npu-state eco open --path docs/product-research/requirements/srs.md --reason "<why>"` (one `--path` per file the change touches). It records the ECO in `.npu/state.json` (contract §5), which `npu-guard` reads.
    2. Edit the rows; set each changed row to `Proposed`. Never renumber or reuse an ID; move a withdrawn row to `## 7. Withdrawn requirements` with the ECO ID.
    3. Update every dependent file listed in step 6 under the same ECO, raise the version, add a `## Revision history` row naming the ECO, and re-run the checks.
    4. After approval set the rows to `Approved`, then close the ECO: `npu-state eco close ECO-NNN`.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements/srs.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/requirements/srs.md
npu-trace matrix --write
npu-gate check G2
```

- `npu-trace validate docs/product-research/requirements/srs.md` enforces the contract rules: ID pattern and uniqueness, `shall`, Owner from §8, Priority, Verification, Status, measurable acceptance criterion, no placeholder words or lone `?`. It warns when a Title lacks `[Pilot]`, `[Prod]` or `[Both]`.
- `npu-trace matrix --write` writes `docs/product-research/requirements/traceability.md`; it exits 1 on dangling references or an uncovered `Must` MR, and warns when a `Must` REQ verified by `Test` has no SPEC row.
- `npu-gate check G2` runs `srs_valid`, `trace_complete`, `frozen_intact`, `docs_versioned`, `automotive_requirements` and the other G2 checks. `docs_versioned` needs the control table right after the H1 (valid Document ID, `MAJOR.MINOR` Version, Draft, Review, Approved or Frozen Status, a date, an owner) and a `## Revision history` row for that Version. `automotive_requirements` passes with "automotive profile off" when `automotive` is false.
- Manual checks the validator cannot do: one `shall` per row; scope tag and matching subject; every number tagged; numbers consistent with `ppa-budget.md`, `power-states.md`, `interfaces.md` and `target-spec-sheet.md`; every `MVP-scaled:` row listed in section 3 with its market reference value.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker or `{{DOC_PREFIX}}`, and `npu-gate check G2` fails on it.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **Unmeasurable criteria.** "Fast enough" or "works" fails the validator; "pass" alone passes it but says nothing, so always say what passes.
- **Hidden conditions.** A tokens/s number without the `WL-` ID, precision and batch is incomplete.
- **Mixing scopes.** A row that says "the device" but gives a pilot-only number confuses the spec sheet and the trace matrix. Mark the scope.
- **Owners outside §8.** Later-phase agents (security-architect, compiler-engineer) are not valid owners yet.
- **Verification by Test only.** Pre-silicon closure needs Simulation or Analysis rows; silicon-only verification leaves S7 with nothing to close.
- **Fixed crypto.** One algorithm per function with no agility row leaves a long-lived security chip with no answer when a standard changes.
- **Editing after the verdict.** Do not touch the file between the reviewer's verdict and `npu-gate record G2`; after G2, edits need an ECO the user approved.
- **Renumbering.** Changing or reusing IDs breaks every downstream link; withdraw instead.
- **Unmarked scaling.** A row below the market references without `MVP-scaled:` reads as a shortfall to reviewers; a row marked scaled that the MRD's declared scale does not cover reads as an excuse.
- **Invented safety numbers.** Take SPFM, LFM and PMHF targets from ISO 26262-5 (cited) for the allocated ASIL; the ASIL itself comes from the integrator's hazard analysis, not from this skill.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §3 (IDs, trace chain), §4 (SRS table rules), §5 (ECO records), §6 (G2), §7 (`npu-trace`, `npu-gate`, `npu-guard`), §8 (owners); amendment `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md` §3 (layout v2), §4 (versioning), §5 (automotive), §7 (tile fit), §8 (MVP examples).
- `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope" (strawman numbers, pilot target) and the S3 row of "Stage-by-stage plan".
- ISO/IEC/IEEE 29148:2018 contents: https://cdn.standards.iteh.ai/samples/72089/62bb2ea1ef8b4f33a80d984f826267c1/ISO-IEC-IEEE-29148-2018.pdf
- NASA Systems Engineering Handbook 5.3, verification methods: https://www.nasa.gov/seh/5-3-product-verification
- MoSCoW definitions: https://www.agilebusiness.org/resource/what-is-moscow-prioritization/
- MLPerf Client (TTFT, TPS, accuracy thresholds): https://mlcommons.org/benchmarks/client/
- NIST FIPS 202 (SHA-3): https://csrc.nist.gov/pubs/fips/202/final ; FIPS 203, 204, 205 approval: https://www.nist.gov/news-events/news/2024/08/announcing-approval-three-federal-information-processing-standards-fips
- Tiny Tapeout specifications (GPIO, clock, memory): https://tinytapeout.com/specs/gpio, https://tinytapeout.com/specs/clock/, https://tinytapeout.com/specs/memory/
- SkyWater SKY130 open PDK (default pilot PDK): https://github.com/google/skywater-pdk ; standard cells at 1.8 V: https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html ; IHP Open PDK (SG13G2): https://github.com/IHP-GmbH/IHP-Open-PDK
- Tiny Tapeout Sky130 template (tile size, valid shapes): https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- Automotive: ISO 26262-5 hardware metrics as tabulated by TI SLOA294A: https://www.ti.com/lit/SLOA294 ; AEC-Q100 grades: https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018 ; ISO/SAE 21434: https://saemobilus.sae.org/standards/isosae21434-road-vehicles-cybersecurity-engineering
