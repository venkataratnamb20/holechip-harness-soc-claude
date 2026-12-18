---
name: low-power-upf
description: Use when S5 writes the power intent - power domains, supplies, switchable domains with isolation and retention, the device states each domain is on in - and drafts the IEEE 1801 UPF file from it, or when docs/architecture-and-plan/micro-architecture/power-intent.md or a UPF file is created, edited or reviewed.
when_to_use: Trigger phrases include "power intent", "UPF", "IEEE 1801", "power domain", "power gating", "isolation", "retention", "power switch", "always-on".
paths:
  - docs/architecture-and-plan/micro-architecture/power-intent.md
  - "**/*.upf"
---

# Power intent and UPF draft (S5)

## Purpose

Turn the S3 power states into power domains the RTL and the flow can implement: which blocks share a supply, which domains switch off, how their outputs are isolated and what they retain, and in which device states each domain is powered. The Power-domain table is the source and describes the production die; `upf_draft.py` writes an IEEE 1801 (UPF 2.1) draft to `constraints/upf/top.upf` with `create_power_domain` per domain, the supplies, a `create_power_switch` per switchable domain switched on the die, `set_isolation` with `-domain` (plus one `-elements` strategy per isolation exception), and `set_retention` with `-domain` for every switchable domain that retains state in flops. G4's `power_intent_valid` checks the table, that every state exists in `power-states.md`, and that the UPF declares every domain and names isolation for every switchable one and retention for every switchable one that retains something: a domain with Retention `none` needs no `set_retention` (the draft writes a `# Retention:` comment instead of an empty strategy that UPF tools reject), and contract §4.2 gives a Retention cell that starts with `sram:` (an SRAM macro's own retention mode) the same rule.

The `rtl-designer` writes both files; the `chief-architect` checks them against the power budget.

**Other SoCs:** a microcontroller usually has an always-on domain (RTC, wake logic, retention SRAM), a switchable core domain and an IO domain at the pad voltage; an IP block without power gating has one always-on domain.

**Isolation exceptions.** A blanket clamp is rarely right for every port: an active-low reset or chip select must clamp high, DRAM `RESET_n` and `CKE` must stay driven while the DRAM self-refreshes, and a wake or doorbell line may need to cross unisolated. State them in the Isolation cell after the prose, separated by `;`, as `<kind>[@<SUPPLY>]: BLK-<id>/<port>, ...` with kind `clamp0`, `clamp1`, `latch`, `io-retention`, `no-isolation` or `analog` (a net with no logic level, such as an antenna: no isolation cell), for example `clamp 0 on outputs into PD_AON; clamp1: BLK-ddr/ddr_reset_n`. The full syntax, the UPF each kind becomes and worked examples are in `${CLAUDE_SKILL_DIR}/references/isolation-and-paths.md`.

**Rails switched off the die.** By default every switchable domain gets an on-die power switch fed from the top domain's supply. When a PMIC (or any regulator outside the die) switches the rail, write the Supply cell `VDD_CORE (PMIC-switched)` (also `(off-chip)` or `(external)`): the rail enters the die on its own supply port, the domain gets no `create_power_switch`, and its isolation and retention stay. An on-die switch fed from another supply port of the die, such as that PMIC rail, is `VDD_NPU (from <NET>)`, for example `VDD_NPU (from VDD_CORE)`. Notes go on switchable rows only. **Ground net:** `upf_draft.py --ground VGND` names the ground net of every supply set (default `VSS`; the Tiny Tapeout harness uses `VGND`); write the command you used in `## 3. UPF draft` so the next regeneration uses it too. With these, the UPF needs no hand edits; see `${CLAUDE_SKILL_DIR}/references/isolation-and-paths.md` §4.

**Pilot die.** `power-intent.md`'s Power-domain table and `constraints/upf/top.upf` describe the production die only: `upf_draft.py` rejects a pilot-die domain there (a `PD_PILOT` name, or pilot-only states). A shuttle pilot is a second die: describe it under `## 4. Pilot die` in the pilot-die table, exact header `| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |` (the Power-domain rules; G4 `power_intent_valid` checks its states and blocks, never against `top.upf`), and draft `constraints/upf/pilot.upf` (linted, not gated) with `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --pilot`. A pilot without power switches is one always-on domain; a pilot block may keep its production `BLK-` ID, and a block may sit in one domain of each table.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk` (core voltage of the pilot).
- `docs/product-research/requirements/power-states.md` (frozen at G2): the device states, what each keeps and its latency.
- `docs/product-research/requirements/ppa-budget.md` (frozen at G2): idle and retention power trees.
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md`: blocks, their power-domain names and their ports (the names the isolation exceptions use).
- `${CLAUDE_SKILL_DIR}/templates/power-intent.md`: template. `${CLAUDE_SKILL_DIR}/scripts/upf_draft.py`: checker and UPF generator. `${CLAUDE_SKILL_DIR}/references/isolation-and-paths.md`: isolation exceptions, the Path table and the pilot table.

## Outputs

`docs/architecture-and-plan/micro-architecture/power-intent.md` (Document `{{DOC_PREFIX}}-AP-POWER-INTENT`, Owner `rtl-designer`) with `## 1. Power domains`, `## 2. Sequences` (with the Path table), `## 3. UPF draft`, `## 4. Pilot die` (when there is one, with the Pilot power-domain table), `## Sources`, `## Assumptions` and `## Revision history`; `constraints/upf/top.upf` (generated draft of the production die, refined in S6); optionally `constraints/upf/pilot.upf` for the pilot die.

Power-domain table (exact header, phase2-contract §4.2):

```text
| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
```

| Column | Rule |
| --- | --- |
| `Domain` | Unique identifier (`PD_AON`); the first always-on row is the UPF top domain; no pilot-die domain |
| `Supply` | Supply net name (`VDD_CORE`); a switchable domain's net is switched on the die from the top supply, or from the net that a `(from <NET>)` note names; `(PMIC-switched)` marks a rail switched off the die (no on-die switch) |
| `Voltage (V)` | Plain number > 0; cite its `[S#]` or `[A#]` tag in the prose above the table |
| `States` | Names from the Power-state table of `power-states.md` in which the domain is powered, comma-separated |
| `Switchable` | `Yes` or `No` |
| `Isolation`, `Retention` | Strategy text; required for a switchable domain (`clamp 0 on outputs`, `state flops in retention cells`, Retention `none` with the reason and how state is restored, or `sram:` when an SRAM macro's own retention mode keeps the array: no `set_retention`). Isolation may add `;`-separated exceptions (`clamp1: BLK-ddr/ddr_reset_n`) |
| `Blocks` | `BLK-` IDs; each block in one domain of the table only, and every sub-block of the block (`microarch-spec.md`) in that same domain: a block whose parts need different domains is split into two blocks |
| `Req` | `REQ-` IDs or `—` |

Path table (optional, `| Path | Blocks | States |`): a path that must work in a low-power state, the blocks it passes through and the states; every block must be in a domain that is on in each state. Pilot power-domain table: the Power-domain columns with `Pilot domain` as the first header cell.

## Procedure

1. **Read the state and the power states.** Copy `${CLAUDE_SKILL_DIR}/templates/power-intent.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-POWER-INTENT`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **Group blocks into domains** by the states in which they must be powered: wake logic and the host interface stay on in every non-off state; compute is on only when active or idle. Do not split more finely than the power states need. A block whose parts need different domains is two blocks: split its `BLK-` ID in the micro-architecture first.
3. **Fill States** for each domain from the S3 state names; a state where every domain is off (D3cold-off) appears in no row.
4. **For each switchable domain**, write the isolation (clamp value on outputs into always-on logic) and the retention (what must survive: control state, SRAM contents, or `none` with the reason and how it is restored); retained memory sizes come from `power-states.md`. Retention `none` gets no `set_retention` in the UPF. When what survives is an SRAM bank kept by the macro's own retention mode (array held on its retention supply, periphery off, a `ret` pin), start the cell with `sram:` (`sram: 64 KiB bank in its retention mode (ret_ctrl), periphery off`): `set_retention` describes retention flops with save and restore, which such a domain does not have, so the draft writes a comment for S6 instead (connect the macro's array supply and retention pins). A domain with both retained flops and a retained macro keeps a flop strategy; S6 narrows its elements. Then go through the domain's output ports in the Port table and state every port the default clamp would break as an exception: active-low resets, chip selects and error lines `clamp1:`, pads that stay driven (DRAM `RESET_n`, `CKE`) `io-retention:`, held levels `latch:`, ports that need no isolation `no-isolation:`, analog nets (antenna, analog references) `analog:`. Mark a rail the PMIC switches `(PMIC-switched)` in its Supply cell, and the switches it feeds `(from <NET>)`.
5. **Write a sequence for every S3 power state, the lowest first.** In `## 2. Sequences` name each state of `power-states.md` by its S3 name and say how it is entered and left, step by step: drain, isolate, assert reset, save, switch off; switch on, settle, release reset, restore, release isolation, release IO retention (G4 `power_intent_valid` fails a state the section does not name; pilot states need none). Then check each one three ways:
   - **Against S3.** Compare the state's Description and Power with the domains this table leaves on in it. A state S3 calls fully gated at microwatts cannot keep an always-on bus front end without an ADR and a block-budget row; a block S3 keeps alive in Off (a PMU, a wake comparator) is in a domain that is on there.
   - **On paper, step by step.** At each step the block that acts is powered, clocked, out of reset and not behind an isolation clamp: a boot ROM cannot restore settings through a bus that isolation still clamps, and a memory cannot leave self-refresh before its IO retention releases. State level shifters between domains at different voltages.
   - **Against the latency.** The steps of each entry and exit, every one counted (a mailbox suspend, a PLL relock, a secure boot), fit the state's S3 entry and exit latency, and the block budget splits that root by block (G4 `block_budget_valid`).

   Add a Path table row for every path that must work in a low-power state (wake, doorbell, watchdog, safety reporting). The Retention cell, the UPF and the S3 state agree on what is retained (one bank, not the whole domain): fix the table and regenerate, never "correct it in S6", because the UPF freezes at G4.
6. **Generate the UPF**: `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --check`, fix every error and resolve every warning, then `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py` to write `constraints/upf/top.upf`. Instance names `u_<block slug>` and control signals `<domain>_en`, `_iso`, `_ioret`, `_save` and `_restore` are placeholders that S6 confirms against the RTL. For a pilot die, fill the Pilot power-domain table, run `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --pilot` to write `constraints/upf/pilot.upf` (add `--ground VGND` for a Tiny Tapeout tile), and run `npu-lint constraints/upf/pilot.upf`.
7. **Run the Quality checks.**

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/power-intent.md
python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --check
python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py
python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --pilot --check   # only with a pilot die
npu-gate check G4
```

- `upf_draft.py --check` reports 0 errors and no unexplained warning; `constraints/upf/top.upf` was regenerated after the last table change.
- Every state in States exists in `power-states.md`; every block of the micro-architecture is in exactly one domain per die, and its sub-blocks are in that domain (G4 `power_intent_valid`).
- Every Partition function of `architecture-spec.md` runs on a block whose domain is powered in each state of its States cell (G4 `power_intent_valid`, G3-H19): a keyword front end, a doorbell decoder or a wake decision must sit in a domain that is on in the low-power state it serves.
- A `set_isolation ... -no_isolation` exception does not isolate a domain: every switchable domain also needs its default `set_isolation` strategy.
- Each switchable domain has isolation and retention in the table, a `set_isolation` line with `-domain` in the UPF, and a `set_retention` line unless its Retention is `none` or starts with `sram:`; every port the prose says is held, retained or not isolated is an exception.
- Every Path row is clean: no path crosses a domain that is off in a state the path must work in.
- The voltages' tags are in the prose; G4's `docs_versioned` passes.

## Pitfalls

- **Isolation on the wrong side**: clamps belong on the outputs of the switched domain, powered by the always-on supply.
- **A blanket clamp 0**: it pulls active-low resets and chip selects into reset and lets a self-refreshing DRAM lose its `RESET_n`; state `clamp1:` or `io-retention:` exceptions (`isolation-prose` warns when the prose names one and the cell states none).
- **Wake paths through an off domain**: a doorbell decoder, bus segment or interconnect in a switched domain cannot carry a wake or watchdog signal in a state where that domain is off; list the path in the Path table and move the logic to an always-on domain or add an always-on route.
- **Retention without a size**: the retained bytes must match the retention state in `power-states.md` and its budget.
- **Flop retention for an SRAM retention mode**: a macro that keeps its array by its own retention mode is `sram:` in the Retention cell, not a `set_retention` strategy with save and restore signals.
- **A domain per block**: every extra switch adds area, sequencing and verification; follow the power states, not the block list.
- **Hand-edited UPF drifting from the table**: regenerate instead, or record the hand edits in the table: a PMIC-switched rail and the switches it feeds are Supply notes, a non-`VSS` ground is `--ground`, an antenna is `analog:`.
- **Open-PDK limits**: the shuttle flows offer no power switches by default; keep the pilot to always-on domains unless the PDK and flow provide switch and isolation cells.
- **Pilot domains in the production UPF**: a `PD_PILOT` row in the Power-domain table is an error; the pilot die belongs in the Pilot power-domain table under `## 4. Pilot die` and `pilot.upf`.
- **The Off state left out.** Three of five reviewed projects had an S3 Off (or D3cold) state with no S5 budget, no sequence, or an always-on domain still powered in it. The lowest state is where S3 and S5 disagree most cheaply now and most expensively later.
- **A sequence nobody ran.** Writing the steps is not checking them: walk each one and ask who is powered and unclamped at that moment.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §2, §4.2 (Power-domain table and UPF), §6 (G4 `power_intent_valid`).
- Isolation exceptions, the Path table and the pilot table: `${CLAUDE_SKILL_DIR}/references/isolation-and-paths.md`.
- IEEE 1801 Unified Power Format: https://standards.ieee.org/ieee/1801/7347/
- Accellera, UPF overview and tutorials: https://www.accellera.org/activities/working-groups/upf
- OpenROAD documentation (power intent in the open flow): https://openroad.readthedocs.io/en/latest/main/README.html
