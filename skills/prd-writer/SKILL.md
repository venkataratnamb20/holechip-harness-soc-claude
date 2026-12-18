---
name: prd-writer
description: Use when turning the market requirements document (docs/product-research/concept/mrd.md) into the product requirements document at the start of S3, when the user asks for a PRD, product scope, use cases, non-goals or release criteria, when PR-NNN rows are written or reviewed, or when requirements must be checked against the ISO/IEC/IEEE 29148 characteristics of a good requirement. Writes docs/product-research/requirements/prd.md with the PRD machine table, every row traced to MR IDs.
when_to_use: Trigger phrases include "write the PRD", "product requirements", "MRD to PRD", "use cases", "non-goals", "release criteria", "is this a good requirement".
paths: docs/product-research/requirements/prd.md
---

# PRD writer (S3)

## Purpose

Write the product requirements document: what the product must do for its users, in measurable terms, with every row traced to the market requirements (`MR-`) it satisfies. The PRD is the first S3 artifact; `/soc:requirements` then runs the SRS, the PPA budget, power states and interfaces, the target spec sheet and the trace matrix, in that order. It states product scope, users and use cases, non-goals, product requirements (`PR-NNN`) and release criteria, for the **production** target and for the **pilot** when the project has one.

The `requirements-engineer` writes it; the `product-manager` confirms scope and priorities; the `chief-architect` is accountable for S3 (contract §8).

**Other SoCs:** unchanged except the use cases and metrics. Lead with the brief's own success criteria (for a teaching chip: readability and logic size; for a root of trust: boot policy and certification), then performance (boot time, crypto throughput, CoreMark only if the brief asks for CPU performance), instead of tokens/s and TTFT.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile` (edge, client, datacenter or embedded), `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model` (for example chip, module or IP licensing), `as_of` (the concept date for any research), `pdk`.
- `docs/product-research/concept/mrd.md`: the MRD table (`MR-` IDs, priority, evidence) and `## Differentiators` (contract §4). Frozen after G1; read only.
- `docs/product-research/concept/workload-catalogue.md`: `WL-` IDs that carry model, precision, sequence lengths and batch (or use cases for a non-ML SoC).
- `docs/product-research/concept/business-case.md` and `docs/product-research/concept/nre-cost-model.md`: price, volume, shuttle and cost limits.
- `docs/product-research/competition/competitive-brief.md`, `scorecard.md`, `benchmarks.md`: gaps to close and normalized competitor numbers.
- `${CLAUDE_SKILL_DIR}/templates/prd.md`: the PRD template.
- `${CLAUDE_SKILL_DIR}/references/requirement-quality.md`: the 29148 checklist, verification methods and MoSCoW rules.

## Outputs

`docs/product-research/requirements/prd.md` (contract §2, layout v2) with: the H1 title, the document control table (phase1-update-1 §4), a short block naming product, accountable role and inputs, then `## 1. Product overview and scope`, `## 2. Users and use cases`, `## 3. Non-goals`, `## 4. Product requirements`, `## 5. Release criteria`, `## 6. Requirement quality review`, `## 7. Open issues`, `## Sources`, `## Assumptions` and, last, `## Revision history`.

The document control table comes right after the H1:

```text
| Document | Version | Status | Date | Owner |
| {{DOC_PREFIX}}-PR-PRD | 0.1 | Draft | <today> | requirements-engineer |
```

`## Revision history` holds `| Version | Date | Author | Change |` with a row whose Version equals the control table's.

Section 4 holds the PRD machine table with this exact header (contract §4):

```text
| ID | Requirement | Source | Priority | Acceptance criterion |
```

| Column | Rule |
| --- | --- |
| `ID` | `PR-NNN`, unique, never reused after deletion |
| `Requirement` | One sentence with exactly one `shall` (the validator rejects a row without it), product level, measurable; numbers tagged `[S#]`/`[A#]` |
| `Source` | One or more `MR-` IDs, comma-separated; nothing else (the trace chain is `PR.Source → MR`) |
| `Priority` | `Must`, `Should` or `Could` |
| `Acceptance criterion` | A number with a comparison (`>=`, `<=`, `<`, `>`, `=`, `±`) or the word `pass` with what passes |

## Procedure

1. **Read the state and the MRD.** Run `npu-state show --json`. Note `profile`, `pilot`, `business_model`, `as_of`, `pdk` (default `sky130`), `tile` and `automotive`. List every MR row with its priority, and the differentiators. Note which needs apply to the pilot, the production part or both, and the MVP scale the MRD declares, if any.
2. **Start the file** from `${CLAUDE_SKILL_DIR}/templates/prd.md`. Fill the control table: Document `{{DOC_PREFIX}}-PR-PRD` with `{{DOC_PREFIX}}` replaced by the document prefix recorded in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `requirements-engineer`; add the matching first row of `## Revision history`. Raise the minor version and add a revision row for each review round. Never set `Approved` or `1.0` yourself: the gate skill does that when G2 passes.
3. **Write the scope (section 1).** State the problem, the product and its form (module, chip, configurable IP), and a scope table. Include the pilot row only when `pilot` is not `none`; describe an `fpga` pilot as a prototype, not silicon. Include the production row only when there is a production target; for IP licensing, the production row is the reference configuration a licensee receives. Pilot facts (PDK, shuttle, tile booking) come from the state, the NRE model and `shuttle-selection`, with `[S#]` tags. When the MRD declares an MVP scale (for example half the market references' context length), say so in the scope and cite the MRD's assumption, so the SRS and spec sheet can mark the rows it scales.
4. **Write the use cases (section 2).** One row per use case: actor, `WL-` workload, trigger, successful outcome. Every Must MR should appear in at least one use case; a use case with no MR behind it is scope creep.
5. **Write the non-goals (section 3).** List what the product will not do this time (MoSCoW "won't have this time"): training, profiles that are off, certifications not targeted, production PPA from the pilot. Non-goals stop later stages from gold-plating.
6. **Write the PR rows (section 4).** For each MR, write the fewest PR rows that satisfy it:
   - Pattern: "The product shall `<do something>` `<measurable condition>` on `<WL-xx>`." Use "A pilot tile … shall" for pilot-only rows.
   - State what, not how: no array sizes, dataflows or IP vendors (those are S4 decisions); the exception is a constraint the market imposes (for example "M.2 module").
   - Every figure the spec sheet should later show as a headline (absolute throughput at a clock, average power, size) needs a PR or SRS row behind it; the spec sheet may only repeat numbers that requirements carry.
   - Reuse the MR's number when it has one: cite the MR ID and list the number's source again in this file's `## Sources` (tags are file-local). Otherwise add an `[A#]` assumption saying who set the number and why.
   - Priority: a PR inherits the highest priority of its MRs and may be lower, never higher, unless the row's assumption says why.
   - The acceptance criterion says what is measured and the pass threshold; conditions come from the `WL-` ID.
   - With `automotive: true`, write PR rows for the safety goals and ASIL the integrator allocates and for the AEC-Q100 temperature grade; `system-requirements-spec` turns them into `REQ-SAF` rows. With it off, list functional safety among the non-goals.
7. **Check every row against the nine characteristics** in `references/requirement-quality.md`: necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming. Split rows with two `shall`s, move design choices out, and quantify vague words.
8. **Check the set.** Every `Must` MR is covered by at least one PR (or will be covered directly by an SRS row; say which in section 7). No two rows conflict. Must rows stay a minority of the effort.
9. **Write the release criteria (section 5).** For the pilot (tapeout and validated silicon, or a demonstrated FPGA prototype) and for production (deferred), name the gates (G8, G10, G11, G12) and the evidence that shows the PRD is met.
10. **Fill sections 6 and 7.** Record the quality review results. Put anything unresolved in open issues with an owner, a due gate and a `RISK-` ID; never leave an unresolved value inside the table.
11. **Write `## Sources` and `## Assumptions`.** Every `[S#]` and `[A#]` used in the file is listed; nothing listed is unused. Cite external documents (URLs), not plugin files.
12. **Validate** (Quality checks), including the versioning check, and hand off to `system-requirements-spec`, which derives `REQ-` rows from each PR.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements/prd.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/requirements/prd.md
npu-trace matrix
npu-gate check G2
```

- `npu-trace validate docs/product-research/requirements/prd.md` passes: header exact, IDs `PR-NNN` and unique, every Requirement contains `shall`, `Source` only `MR-` IDs, priority values valid, no placeholder words or lone `?` in any cell.
- `npu-trace matrix` shows no dangling `MR-` references and no uncovered `Must` MR (it exits 1 otherwise). Run `npu-trace matrix --write` once the SRS and spec sheet exist.
- `npu-gate check G2` runs `prd_valid` with the other G2 checks; early in S3 the other artifacts are still missing, so read only the `prd_valid` line until then.
- Every row has exactly one `shall`; every acceptance criterion is measurable; every number carries a tag defined in `## Sources` or `## Assumptions`.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker or `{{DOC_PREFIX}}`, and `npu-gate check G2` fails on it.
- G2's `docs_versioned` check passes: the control table follows the H1, the Document ID matches `^[A-Z0-9]+(-[A-Z0-9]+)+$`, Version is `MAJOR.MINOR`, Status is Draft, Review, Approved or Frozen, and `## Revision history` has a row for the current Version.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **Copying the MRD.** A PR that repeats an MR word for word adds nothing; the PR states the product behaviour that meets the need, with a number.
- **Design in the PRD.** "Systolic array", "RISC-V control core" or "8 MB SRAM" in a PR fixes S4 decisions too early; write the user-visible effect instead.
- **Unconditioned performance.** Tokens/s without model, precision, sequence lengths and batch cannot be verified; point at a `WL-` ID.
- **Everything is Must.** Without Should and Could rows there is nothing to trade when the PPA budget does not close.
- **Forcing a pilot or a production part.** Follow `pilot` and `business_model` in the state; an IP product has no package, and a project without a pilot has no pilot rows.
- **Won't rows in the table.** `Won't` is not a valid priority; list such items as non-goals.
- **Editing the MRD.** The MRD is frozen at G1; a missing market need goes back through an ECO, not a silent edit.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §2, §3 (trace chain), §4 (PRD table, evidence tags), §6 (G2), §8; amendment `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md` §3 (layout v2), §4 (document versioning), §5 (automotive profile).
- ISO/IEC/IEEE 29148:2018 contents (5.2.5 individual characteristics, 5.2.6 set characteristics, 5.2.8 attributes): https://cdn.standards.iteh.ai/samples/72089/62bb2ea1ef8b4f33a80d984f826267c1/ISO-IEC-IEEE-29148-2018.pdf
- Nine characteristics of 29148 §5.2.5 listed and grouped: https://arxiv.org/pdf/2611.36969
- INCOSE Guide to Writing Requirements v4 summary sheet (C1–C15): https://www.incose.org/docs/default-source/working-groups/requirements-wg/guidetowritingrequirements/incose_rwg_gtwr_v4_summary_sheet.pdf
- MoSCoW definitions: https://www.agilebusiness.org/resource/what-is-moscow-prioritization/
- MLPerf Client metrics (TTFT, tokens/s) for performance acceptance criteria: https://mlcommons.org/benchmarks/client/
