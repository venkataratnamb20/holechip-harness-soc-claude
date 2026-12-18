---
name: risk-register
description: Use when a project risk is found, changes, or closes; when /soc:init seeds the register; when /soc:risk adds, reviews or closes a RISK-NNN entry; before any gate to refresh likelihood and impact; or when the status report needs the top risks by score.
paths:
  - docs/program/risk-register.md
---

# Risk register

## Purpose

Keep one list of what could stop the chip, who owns each threat, what is being done about it and what event would show it is happening. The register is a machine table, so the harness can sort risks by score for status reports and gate packages.

**Other SoCs:** the table, scales and scoring are the same; only the seed rows change (for example a secure microcontroller adds certification and side-channel risks).

## Inputs

- `docs/program/risk-register.md`, or the template `${CLAUDE_SKILL_DIR}/templates/risk-register.md` when the register does not exist yet.
- The request: `add` (new risk text), `review` (re-rate all open risks), `close RISK-NNN` (with the closing evidence), or a gate package refresh.
- Stage artifacts that raise or retire risks: NRE model, competitive brief, PPA budget, gate records in `.npu/gates/`.

## Outputs

`docs/program/risk-register.md` with the Risk table (contract §4), exact header and column order:

```text
| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
```

- `ID`: `RISK-NNN`, three digits, never reused or renumbered.
- `Likelihood`, `Impact`: integers 1–5 on the scales in the file.
- `Owner`: a subagent name, for example `chief-architect`, `program-manager`, `cad-engineer`.
- `Status`: `Open`, `Mitigating` or `Closed`.
- Before the risks: the document control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-PRG-RISK-REGISTER`).
- Below the tables: `## Revision history` (`| Version | Date | Author | Change |`), `## Assumptions` (`[A#]`) and `## Sources` (`[S#]`).

## Procedure

1. **Open or seed.** If the register is missing, copy the template and fill `{{PROJECT}}`, `{{DOC_PREFIX}}` (project name upper-cased, letters and digits only) and `{{CREATED}}` (today, `YYYY-MM-DD`). A seed row that does not fit this project (for example the shuttle-deadline risk when the pilot is `fpga` or `none`) is closed as in step 4 with the reason "does not apply", never deleted.
2. **Add a risk.**
   1. Next ID = highest existing `RISK-NNN` + 1, zero-padded to three digits.
   2. Write the risk as cause → event → consequence in one sentence ("Because X, Y may happen, which would Z").
   3. Rate Likelihood and Impact with the scale definitions in the file; state the reason in the Mitigation or in prose below the table if it is not obvious.
   4. Name one owner (a subagent), one concrete mitigation and one observable trigger.
   5. Tag any number inside the Risk, Mitigation or Trigger text with `[S#]` or `[A#]` and add the entry to `## Sources` or `## Assumptions`.
3. **Review.** For each `Open` or `Mitigating` risk: re-rate, update the mitigation, and move to `Mitigating` when the mitigation has started. Compute Score = Likelihood × Impact and band it: 15–25 High, 8–12 Medium, 1–6 Low. List High risks in the report.
4. **Close.** Set `Status` to `Closed` only with evidence (a file path, gate record or ADR). Move the row under `## Closed risks` with the same table header, and add one line of evidence beneath it.
5. **Gate refresh.** Before each gate, add risks found in that sub-stage (S1: market, cost and business model; S2: competitor moves, stale data, fewer real leads than differentiators; S3: budget margin, unproven IP, interface availability), then review all open risks. `/soc:compete` asks for this refresh before G1.
6. **Version.** After any change, raise the control table's minor version (`0.1` → `0.2`; `1.0` → `1.1`), set its Date, and add a matching `## Revision history` row naming the change (for example "Added RISK-008 at S2").
7. **Validate** (see Quality checks) and report the top five risks by score with owners.

## Quality checks

```bash
npu-trace validate docs/program/risk-register.md
grep -nE '^\| RISK-[0-9]{3} ' docs/program/risk-register.md | wc -l    # number of risks
grep -nE '\b(TBD|TBC|TODO|XXX)\b' docs/program/risk-register.md        # must print nothing
```

## Pitfalls

- Adding a `Score` column breaks the machine-table header; show scores in prose or in the status report instead.
- Likelihood and Impact ratings are ordinal judgements defined by the scales in the file, so they need no evidence tag; numbers inside the text cells do.
- Vague triggers ("schedule slips") cannot be watched. Name an observable event.
- An owner of "team" or a person's name breaks the owner rule; use the subagent role name.
- Never delete a risk row to make the register look better; close it with evidence.

## References

- Phase 1 interface contract, §3 and §4: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Risk table seed rows come from the harness plan's risk section: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
