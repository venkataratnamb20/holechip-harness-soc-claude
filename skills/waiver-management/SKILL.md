---
name: waiver-management
description: Use when a lint, synthesis, DFT, SDC, CDC, Tiny Tapeout, IP-licence or gate finding is to be accepted instead of fixed - writing, approving, closing or reviewing a WAIV- row in docs/design/waivers.md - or when G5 waivers_valid is red, a waiver expired or waives nothing, or someone asks who may approve a waiver.
when_to_use: Trigger phrases include "waive", "waiver", "WAIV-", "accept this warning", "approve the waiver", "waivers.md", "expired waiver", "stale waiver".
paths:
  - docs/design/waivers.md
---

# Waivers (S6–S12)

## Purpose

A waiver is a recorded decision that a finding is acceptable: who proposed it, who approved it, why the code is right, and when the decision ends. Only `Approved` waivers waive findings; everything else counts as an open finding at the gate. A waiver waives only findings of its own Tool (`verilator` or `verible` for lint, `dft` for `npu-eda dftcheck`, `yosys` for synthesis, `ip` with Rule `IP-NNN` for a licence), and it cannot carry a finding through its expiry gate. The Waiver table is the only place a finding may be accepted: G5 `waivers_valid` checks the table, and `lint_clean`, `synth_fits`, `dft_rules_clean`, `sdc_valid`, `cdc_reviewed` and `ip_valid` honour only its Approved rows (contract §3, §4, §6). The table lives in `docs/design/waivers.md`, which G5 leaves open: waivers continue to S12.

**Other SoCs:** identical; a third-party core's own warnings are waived here with the IP's ID in the reason, never by editing the vendor's files.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, the gates recorded (an expiry gate that is recorded has expired), frozen paths.
- The finding: from `npu-eda show RUN-...` (its `tool`, `rule`, `file`, `line`, `message`), a failing G5 check's detail, or an IP row with a non-permissive licence.
- `${CLAUDE_SKILL_DIR}/templates/waivers.md`: template.

## Outputs

`docs/design/waivers.md` (Document `{{DOC_PREFIX}}-DE-WAIVERS`, Owner `rtl-designer`; the owner of each row is its author) with `## 1. Rules`, `## 2. Waivers`, `## Sources`, `## Assumptions` and `## Revision history`.

Waiver table (exact header, contract §4):

```text
| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |
```

| Column | Rule |
| --- | --- |
| `ID` | `WAIV-NNN`, next free number; never reused, never renumbered |
| `Tool` | `verilator`, `verible`, `yosys`, `sdc`, `cdc`, `dft`, `tt`, `ip` or `gate` |
| `Rule` | The rule exactly as the finding prints it (`UNUSEDSIGNAL`, `latch`, `comb-loop`), or the check name; `io-delay` for an SDC port without an IO delay; for `ip`, the IP's `IP-NNN` |
| `Location` | `path`, `path:line` or a glob, as narrow as the finding allows; for an `io-delay` waiver the port name or a glob of ports |
| `Reason` | Why the code is right and what covers the risk, in a sentence a reviewer can check |
| `Owner`, `Approver` | Roles of contract §8 or names; the Approver differs from Owner |
| `Expiry` | A gate ID or an ISO date. The waiver is expired while its gate, or a later one, is judged, and once that gate is passed: it never carries a finding through its expiry gate |
| `Status` | `Proposed`, `Approved` or `Closed` |

## Procedure

1. **Read the state.** Run `npu-state show --json`. If `docs/design/waivers.md` does not exist, copy `${CLAUDE_SKILL_DIR}/templates/waivers.md` and fill the control table (Document `{{DOC_PREFIX}}-DE-WAIVERS`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **Decide that a waiver is right.** Fix first. A waiver fits when the finding is a false alarm for this code (a fixed interface bit that carries nothing, a latch memory by design, a template's file name), when the risk is covered elsewhere (a march test for latches scan cannot reach), or when an external rule cannot be met yet and a named later stage closes it. Never waive to pass a gate on time: a waiver whose reason is "schedule" goes to the user as a risk, not into the table.
3. **Write one row per rule and location.** Copy Tool, Rule, file and line from the finding; widen Location to a file or glob only when the same reason covers every match. Owner is you; Approver is a role with authority over the rule who did not write the code: the `chief-architect` for design, lint, synthesis, SDC, CDC, IP and gate waivers; the `dft-engineer` for DFT waivers someone else proposes; the user (by name) for `gate` waivers. Expiry is the gate by which the waiver must be gone, always later than the gate it has to pass (`G6` for a test gap, `G7` for netlist DFT; a waiver with Expiry `G5` fails G5 itself), or a date. Status `Proposed`.
4. **Tool notes.**
   - `verilator`, `verible`: one row per warning code and location (`rtl-lint`).
   - `dft`: findings of `npu-eda dftcheck`, Rule copied from the finding (`dft-implementation`). A latch is waived here, as a `dft` `latch` finding: `synth_fits` passes a latch only when the dftcheck `latch` findings of the same target are all waived, and a `yosys` waiver does not waive it. `yosys`: other synthesis findings a check reads (`synthesis-check`).
   - `sdc`: a top-level port without an IO delay (Rule `io-delay`, Location the port), or an exception whose comment cannot carry the reason; an SDC exception line cites its waiver as `;# WAIV-NNN` (`sdc-constraints`).
   - `cdc`: a crossing whose review found a deviation; the CDC review row's Status names the waiver (`cdc-implementation`).
   - `tt`: a Tiny Tapeout check finding; `ip`: a licence outside the contract's permissive list, with Rule the `IP-NNN` and the IP row's Note naming the waiver (`ip-integration`).
   - `gate`: a G5 rule that cannot be met with a reason; it needs the user's decision at `/npu:gate G5`.
5. **Get the approval.** The approver reads the finding and the reason and sets Status `Approved` (add a revision row naming them). Only `Approved` waivers waive findings: re-run the tool (`npu-eda lint`, `synth`, `dftcheck`) so the new run's `waived_by` fields carry the IDs. `waivers.md` is an input of the lint and dftcheck runs, so every edit of it makes them stale: finish the table, then run the tools, and never write a `RUN-` ID of a lint or dftcheck run into `waivers.md` (cite it in `rtl-design.md` or `dft-implementation.md`), or the run you cite is stale as soon as you save.
6. **Keep the table true.** When the code is fixed, set the row `Closed`; never delete a row, the record of what was accepted matters at the gate review. A waiver that waives nothing in the tool's latest run is stale and fails `waivers_valid`, and so does one past its expiry: close it or ask for a new decision. Raise the document version and add a revision row on every change, and run `npu-gate check G5` before asking for the gate.

## Quality checks

```bash
npu-trace validate docs/design/waivers.md
npu-eda lint --target pilot          # the waived_by fields name the Approved waivers
npu-gate check G5
```

- `waivers_valid`: table rules; Approver differs from Owner; no open waiver at or past its expiry gate and no expiry date before today; every `Approved` `verilator`, `verible` or `dft` waiver is named by the `waived_by` of a finding of its own tool in the latest fresh run.
- `lint_clean`, `dft_rules_clean`, `synth_fits`, `sdc_valid`, `ip_valid` and `cdc_reviewed` count only `Approved` rows.

## Pitfalls

- **Waivers as a to-do list**: a `Proposed` row waives nothing; the finding still fails its check.
- **Owner approving their own waiver**: the table fails; ask the accountable role.
- **Globs that hide new findings**: `rtl/**` with `UNUSEDSIGNAL` silences every future unused signal; keep Location narrow.
- **Deleting a fixed waiver**: the reviewer loses the history; set `Closed`.
- **Expiry at the gate it is meant to pass**: a waiver with Expiry `G5` is already expired when G5 is judged; give a later gate, the one by which the cause is removed.
- **The wrong Tool**: a `verilator` waiver does not waive a `verible` finding of the same line, and a `yosys` waiver does not waive a latch; copy the tool and the rule from the finding.
- **Inline suppressions** (`verilator lint_off`, an SDC exception with no comment): unapproved waivers by another name; the gate reviewer treats them as such.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§3 `WAIV-NNN`, §4 Waiver table, §6 `waivers_valid` and the checks that read waivers).
- Verilator warning codes, the Rule names of `verilator` waivers: https://veripool.org/guide/latest/warnings.html
- OpenTitan lint and CDC waiver practice (a reason and a reviewer per waiver): https://github.com/lowRISC/opentitan/tree/master/hw/lint
