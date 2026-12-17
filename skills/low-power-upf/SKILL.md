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

Turn the S3 power states into power domains the RTL and the flow can implement: which blocks share a supply, which domains switch off, how their outputs are isolated and what they retain, and in which device states each domain is powered. The Power-domain table is the source and describes the production die; `upf_draft.py` writes an IEEE 1801 (UPF 2.1) draft to `constraints/upf/top.upf` with `create_power_domain` per domain, the supplies, a `create_power_switch` per switchable domain, `set_isolation` with `-domain`, and `set_retention` with `-domain` for every switchable domain that retains state. G4's `power_intent_valid` checks the table, that every state exists in `power-states.md`, and that the UPF declares every domain and names isolation for every switchable one and retention for every switchable one that retains something: a domain with Retention `none` needs no `set_retention` (the draft writes a `# Retention:` comment instead of an empty strategy that UPF tools reject).

The `rtl-designer` writes both files; the `chief-architect` checks them against the power budget.

**Other SoCs:** a microcontroller usually has an always-on domain (RTC, wake logic, retention SRAM), a switchable core domain and an IO domain at the pad voltage; an IP block without power gating has one always-on domain.

**Pilot die.** `power-intent.md` and `constraints/upf/top.upf` describe the production die. A shuttle pilot is a second die: give its domains in a pilot-die table under `## 4. Pilot die`, exact header `| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |` (the Power-domain rules; G4 checks its states and blocks but not against `top.upf`), and, optionally, write `constraints/upf/pilot.upf` (linted, not gated). A block may sit in one domain of each table. A pilot without power switches is one always-on domain; draft it by putting its one-row Power-domain table in a working file such as `constraints/upf/pilot-domains.md` and running `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py constraints/upf/pilot-domains.md --out constraints/upf/pilot.upf`.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk` (core voltage of the pilot).
- `docs/product-research/requirements/power-states.md` (frozen at G2): the device states, what each keeps and its latency.
- `docs/product-research/requirements/ppa-budget.md` (frozen at G2): idle and retention power trees.
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md`: blocks and their power-domain names.
- `${CLAUDE_SKILL_DIR}/templates/power-intent.md`: template. `${CLAUDE_SKILL_DIR}/scripts/upf_draft.py`: checker and UPF generator.

## Outputs

`docs/architecture-and-plan/micro-architecture/power-intent.md` (Document `{{DOC_PREFIX}}-AP-POWER-INTENT`, Owner `rtl-designer`) with `## 1. Power domains`, `## 2. Sequences`, `## 3. UPF draft`, `## 4. Pilot die` (when there is one), `## Sources`, `## Assumptions` and `## Revision history`; `constraints/upf/top.upf` (generated draft of the production die, refined in S6); optionally `constraints/upf/pilot.upf` for the pilot die.

Power-domain table (exact header, phase2-contract §4.2):

```text
| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
```

| Column | Rule |
| --- | --- |
| `Domain` | Unique identifier (`PD_AON`); the first always-on row is the UPF top domain |
| `Supply` | Supply net name (`VDD_CORE`); a switchable domain's net is switched from the top supply |
| `Voltage (V)` | Plain number > 0; cite its `[S#]` or `[A#]` tag in the prose above the table |
| `States` | Names from the Power-state table of `power-states.md` in which the domain is powered, comma-separated |
| `Switchable` | `Yes` or `No` |
| `Isolation`, `Retention` | Strategy text; required for a switchable domain (`clamp 0 on outputs`, `state flops in retention cells`, or Retention `none` with the reason and how state is restored) |
| `Blocks` | `BLK-` IDs; each block in one domain of the table only, and every sub-block of the block (`microarch-spec.md`) in that same domain: a block whose parts need different domains is split into two blocks |
| `Req` | `REQ-` IDs or `—` |

## Procedure

1. **Read the state and the power states.** Copy `${CLAUDE_SKILL_DIR}/templates/power-intent.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-POWER-INTENT`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **Group blocks into domains** by the states in which they must be powered: wake logic and the host interface stay on in every non-off state; compute is on only when active or idle. Do not split more finely than the power states need.
3. **Fill States** for each domain from the S3 state names; a state where every domain is off (D3cold-off) appears in no row.
4. **For each switchable domain**, write the isolation (clamp value on outputs into always-on logic) and the retention (what must survive: control state, SRAM contents, or `none` with the reason and how it is restored); retained memory sizes come from `power-states.md`. Retention `none` gets no `set_retention` in the UPF.
5. **Write the sequences**: power-down (drain, isolate, save, switch off) and power-up (switch on, settle, restore, release isolation) per switchable domain.
6. **Generate the UPF**: `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --check`, fix every error, then `python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py` to write `constraints/upf/top.upf`. Instance names `u_<block slug>` and control signals `<domain>_en`, `_iso`, `_save` and `_restore` are placeholders that S6 confirms against the RTL. For a pilot die, draft `constraints/upf/pilot.upf` as described under Pilot die and run `npu-lint constraints/upf/pilot.upf`.
7. **Run the Quality checks.**

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/power-intent.md
python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --check
python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py
npu-gate check G4
```

- `upf_draft.py --check` reports 0 errors; `constraints/upf/top.upf` was regenerated after the last table change.
- Every state in States exists in `power-states.md`; every block of the micro-architecture is in exactly one domain per die, and its sub-blocks are in that domain (G4 `power_intent_valid`).
- Every Partition function of `architecture-spec.md` runs on a block whose domain is powered in each state of its States cell (G4 `power_intent_valid`, G3-H19): a keyword front end, a doorbell decoder or a wake decision must sit in a domain that is on in the low-power state it serves.
- A `set_isolation ... -no_isolation` exception does not isolate a domain: every switchable domain also needs its default `set_isolation` strategy.
- Each switchable domain has isolation and retention in the table, a `set_isolation` line with `-domain` in the UPF, and a `set_retention` line unless its Retention is `none`.
- The voltages' tags are in the prose; G4's `docs_versioned` passes.

## Pitfalls

- **Isolation on the wrong side**: clamps belong on the outputs of the switched domain, powered by the always-on supply.
- **Retention without a size**: the retained bytes must match the retention state in `power-states.md` and its budget.
- **A domain per block**: every extra switch adds area, sequencing and verification; follow the power states, not the block list.
- **Hand-edited UPF drifting from the table**: regenerate instead, or record the hand edits in the table.
- **Open-PDK limits**: the shuttle flows offer no power switches by default; keep the pilot to always-on domains unless the PDK and flow provide switch and isolation cells.
- **Pilot domains in the production UPF**: a `PD_PILOT` row in the Power-domain table lands in `top.upf`; the pilot die belongs in `## 4. Pilot die` and `pilot.upf`.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §2, §4.2 (Power-domain table and UPF), §6 (G4 `power_intent_valid`).
- IEEE 1801 Unified Power Format: https://standards.ieee.org/ieee/1801/7347/
- Accellera, UPF overview and tutorials: https://www.accellera.org/activities/working-groups/upf
- OpenROAD documentation (power intent in the open flow): https://openroad.readthedocs.io/en/latest/main/README.html
