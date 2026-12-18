---
name: decision-record
description: Use when a significant project choice is made or changed and must be written down with its options and trade-offs, for example PDK and shuttle, target segment or profile, numerics, host interface, memory type, toolchain container tag, or any change to a frozen number under an ECO. Writes docs/decisions/ADR-NNNN-[slug].md.
---

# Decision record (ADR)

## Purpose

Record why the project chose what it chose, so that a later stage, a new teammate or the gate reviewer can see the options that were weighed and the evidence behind the choice. One decision per file, never edited after acceptance except to mark it superseded.

**Other SoCs:** identical; only the typical decisions differ (for example a secure microcontroller records its crypto engine and boot ROM choices).

## Inputs

- The question to decide and who decides it (chief architect for technical choices, product manager for segment and price, program manager for schedule and shuttle logistics; the user agrees to `Accepted` decisions that change scope).
- Evidence: tagged numbers from `docs/product-research/concept/`, `docs/product-research/competition/`, `docs/product-research/requirements/`, research notes.
- Existing ADRs in `docs/decisions/`.
- Template: `${CLAUDE_SKILL_DIR}/templates/adr.md`.

## Outputs

`docs/decisions/ADR-NNNN-<slug>.md`:

- `NNNN`: next free four-digit number (highest existing + 1, starting at `0001`).
- `<slug>`: lower-case kebab form of the title, at most six words, for example `ADR-0002-pilot-pdk-and-shuttle.md`.
- Sections: header (status, date, deciders, stage, related IDs), Context, Options, Decision, Consequences, Assumptions, Sources.

## Procedure

1. **Check for an existing decision.** `ls docs/decisions/` and `grep -il '<topic>' docs/decisions/*.md`. If one exists and still holds, link to it instead of writing a new one; if it no longer holds, write a new ADR that supersedes it.
2. **Number and name.** `ls docs/decisions/ADR-*.md | sort | tail -n 1` gives the highest number; add one.
3. **Fill the template.**
   1. Context: the forcing requirement or finding, with `[S#]`/`[A#]` tags on every number.
   2. Options: at least two real options plus "do nothing" when that is possible; each with for, against and evidence (an `[S#]`, a `COMP-`, `WL-` or `REQ-` ID).
   3. Decision: one choice and the deciding criteria.
   4. Consequences: what gets easier, what gets harder, which IDs change, and what would reopen it.
4. **Status.** Write `Proposed` when a subagent drafts it. It becomes `Accepted` when the decider agrees; for scope, cost or schedule decisions, the user must agree in chat, and the deciders line names them. An agent never sets `Accepted` for the user. From G3 on the gate reads this line: `adrs_decided` fails G3 and G4 while a document of the stage cites an ADR that is not `Accepted` (a missing record, `Proposed`, superseded or deprecated), so list the open proposals for the user before `/soc:gate`, and re-point citations of a superseded ADR to the one that replaced it.
5. **Supersede, never rewrite.** To change an accepted decision, write a new ADR and set the old one's status line to `Superseded by ADR-NNNN`; change nothing else in the old file.
6. **Link back.** Put the ADR ID in the prose of the affected documents (for example under the spec-sheet table) and in the risk register if it mitigates a risk.

Typical Phase 1 decisions: target segment, profile and business model (S1); pilot form and node (open or commercial shuttle and PDK, FPGA board, or no build) (S1); number formats such as INT8 and INT4 when the product computes in reduced precision, else core ISA or datapath width (S3); host or system interface for the pilot and for production (S3); memory type and bandwidth class (S3); a workload target changed in S3 (old value, new value, why); the tile fit plan when the tile size is fixed (S3); the target ASIL and AEC-Q100 grade when automotive is on (S1–S3); toolchain container tag or FPGA flow (S0). The EDA vendor preference needs no ADR in Phase 1; it is a deferred-track setting.

## Quality checks

```bash
ls docs/decisions/
grep -nE '^- Status: (Proposed|Accepted|Superseded by ADR-[0-9]{4}|Deprecated)' docs/decisions/ADR-*.md
grep -nE '\{\{' docs/decisions/ADR-*.md        # must print nothing
npu-gate check G2                               # G2 review samples ADRs (item G2-H5)
```

## Pitfalls

- Writing the ADR after the fact as a justification, with only one option, gives the reviewer nothing to check. List the options you actually rejected.
- Editing an accepted ADR destroys the history; supersede it.
- A budget, target or pilot limit changed in a `RISK-` row or an open item is a decision nobody took. Write the ADR (old value, new value, why) and cite it where the number is used; the risk row links to it.
- Numbers in Context or Options without tags are defects, the same as in any other Phase 1 document.
- Decisions that change frozen files also need an ECO; the ADR records why, and the ECO (`npu-state eco open --paths ... --reason ...`, run only with the user's approval) unlocks the paths.

## References

- Michael Nygard, "Documenting Architecture Decisions" (2011): https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- MADR, Markdown Any Decision Records: https://adr.github.io/madr/
