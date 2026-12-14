---
name: power-state-spec
description: Use when specifying the chip's device power states at S3 (active, idle, retention, off), mapping them to the host (PCIe D-states, link L1 substates, LTR and S0ix for a module; power and clock enables for an IP block; sleep and deep sleep for a microcontroller host), setting entry and exit latency, wake sources, retained memory, duty-cycle average power and DVFS operating points, or when docs/product-research/requirements/power-states.md is created, edited or reviewed.
when_to_use: Trigger phrases include "power states", "D3hot", "D3cold", "S0ix", "Modern Standby", "LTR", "wake latency", "retention", "always-on power", "DVFS table", "sleep modes".
paths: docs/product-research/requirements/power-states.md
---

# Power-state specification (S3)

## Purpose

Define every power state the device can be in, what each state keeps and how much of it, how much power it draws, how long it takes to enter and leave, what wakes it, how it maps to the host's power management, and what the average power is over the product's duty cycle. This is the power-state model that the plugin plan asks S3 to produce ("D0, D0-idle, D3hot and D3cold states mapped to host S0ix, with LTR reporting, DVFS tables and stated wake latency"; `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope"), for the **production** device and for the **pilot** when the project has one. It is written after the PPA budget and reads its numbers from it. The S5 UPF power intent and the S13 firmware implement this table; S14 bring-up measures it.

The `requirements-engineer` writes the file; the `chief-architect` owns the numbers (contract §8). The SRS keeps the headline requirements (for example `REQ-PWR-003` for the state list, an average-power row and a retained-memory row) that point at this file.

**Other SoCs:** for a microcontroller or root of trust, rename the states to its run, sleep, deep-sleep and shutdown modes, map them to the core's sleep mechanism, and size the always-on SRAM; for soft IP with clock gating only, two states (active, clock-gated) are enough. The table and rules stay the same.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile` (edge, client, datacenter or embedded), `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model`, `pdk` (default `sky130`, which sets the pilot core voltage).
- `docs/product-research/requirements/ppa-budget.md`: written before this skill. The `Power`, `Idle power` and `Retention power` trees give the state powers; the `SRAM capacity` tree gives the retained memory size; the transition-latency trees give every entry and exit latency. If a tree is missing, take the cap from the SRS `REQ-PWR-*` or `REQ-MEM-*` row, tag it, and ask the chief-architect to add the tree so both files agree.
- `docs/product-research/requirements/srs.md`: `REQ-PWR-*` rows (active power cap, average power, idle targets, state list), `REQ-MEM-*` (retained memory), `REQ-PERF-*` operating points, `REQ-SEC-*` (secure boot on wake from off), `REQ-CLK-*`.
- `docs/product-research/requirements/prd.md`: form factor, host type (module, IP, embedded) and the usage profile behind the duty cycle.
- `${CLAUDE_SKILL_DIR}/templates/power-states.md`: template.
- `${CLAUDE_SKILL_DIR}/references/host-power-mapping.md`: PCIe D-states and L1 substates, S0ix and LTR, IP-block handshakes, Cortex-M sleep modes, the pilot's clock and reset pins, duty-cycle averaging, DVFS notes, with sources.

## Outputs

`docs/product-research/requirements/power-states.md` (contract §2) with: the H1, the document control table (phase1-update-1 §4; Document `{{DOC_PREFIX}}-PR-POWER-STATES`, Owner `requirements-engineer`), a short block naming the integration and the budget file, `## 1. Production device states` and `## 2. Pilot tile states` (one Power-state table each, as the project has them), `## 3. Host mapping`, `## 4. Transitions`, `## 5. Duty-cycle average power`, `## 6. DVFS operating points`, `## 7. Platform hooks`, `## Sources`, `## Assumptions` and, last, `## Revision history` (`| Version | Date | Author | Change |` with a row for the current Version).

Power-state tables use this exact header (contract §4):

```text
| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
```

| Column | Rule |
| --- | --- |
| `State` | Unique state name; production states use the host's names where they exist (D0-active, D0-idle, D3hot-retention, D3cold-off); pilot names end in `(pilot)` |
| `Description` | What is on, what is gated or off, and what is kept, with sizes: "4 MB [A14] of weight SRAM in retention", "2 KiB [A3] always-on SRAM" |
| `Power` | A number with a tag, from the matching budget tree, at stated conditions (typical corner unless said) |
| `Unit` | `mW` or `µW` |
| `Entry latency`, `Exit latency` | A bound with unit and tag, for example `<= 2 ms [A5]`; `—` for the active state |
| `Wake sources` | Events that leave the state (doorbell, PME, timer, interrupt, pin, power-on); `—` for the active state |
| `Req` | One or more `REQ-` IDs |

## Procedure

1. **Read the state and pick the mapping style** from `npu-state show --json`, the PRD and the SRS: PCIe module, IP block in an SoC (AXI or another bus), or a microcontroller or root of trust. Read the matching section of `references/host-power-mapping.md`. Start from `${CLAUDE_SKILL_DIR}/templates/power-states.md`: fill the control table (Document `{{DOC_PREFIX}}-PR-POWER-STATES` with the prefix recorded in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `requirements-engineer`) and the first `## Revision history` row; raise the minor version with a revision row for each review round.
2. **List the states.** Start from four: active, idle (clock-gated, all state kept), retention (power-gated logic, memory contents kept) and off (nothing kept). Add a state only when it has a different power, latency or wake behaviour that a user or host would notice; drop the ones the product cannot have (soft IP with clock gating only).
3. **Size the retention memory.** For every state that keeps memory, write what must survive (wake context, boot state, counters, keys, resident weights) and its size in bytes, taken from the budget's `SRAM capacity` tree. If the always-on or retention SRAM has no SRAM-capacity leaf and no SRS row yet, ask the requirements-engineer for a `REQ-MEM-*` row and the chief-architect for the budget leaf, so the size can reach the spec sheet.
4. **For a PCIe module**, map each state to a D-state and a link state: D0 for active and idle, D3hot for retention, D3cold for off. PCI Express devices must support D0 and D3hot; D1 and D2 are optional; wake from D3cold needs auxiliary power. L1.2 needs LTR support. The host reaches S0ix only when the device reaches runtime D3 and reports a usable LTR. Cite each fact from the reference.
5. **For an IP block**, define per state the clock enables, power-domain switches, retained SRAM and its size, the request and acknowledge handshake, and latency in host clock cycles.
6. **For a microcontroller or root of trust**, map states to run, sleep and deep sleep (SLEEPDEEP, WFI/WFE on Cortex-M); name the always-on domain and its retained SRAM size; require an on-chip scheduler if the host should sleep during inference.
7. **For the pilot**, follow `pilot` in the state: on a Tiny Tapeout shuttle use what it gives (clock from the demo board, which can be stopped; `rst_n`; power), usually active, clock-stopped, reset and off, with no DVFS or power gating unless the design adds them; for an `fpga` pilot list functional states only; for `none` leave section 2 out.
8. **Fill the numbers** from the budget: active power = the `Power` root, idle power = the `Idle power` root, retention power = the `Retention power` root, and each entry and exit latency = the root of the matching transition-latency tree (`<State> entry latency (<scope>)`, `<State> exit latency (<scope>)`), whose children are the serial steps of that wake path. Use the tree's unit, and never write a dash or a fresh guess for a non-active state; if a tree is missing, ask the chief-architect to add it. Every number gets `[S#]` or `[A#]`; when a number comes from the budget, say so in the assumption.
9. **Write the transitions table:** from, to, trigger, sequence (what is drained, saved, gated, restored, verified), and which latency bound applies. Include secure boot on the path out of off (`REQ-SEC-*`).
10. **Compute the average power over the duty cycle** for always-on and battery products: residency per state from the PRD's usage profile (as `[A#]`), times state power, summed. Compare it with the SRS average-power row; if there is none and the product is always-on, ask for one, because this always-on average power, not the active peak, is what such products are judged on.
11. **Write the DVFS table:** operating points with voltage, clock, power and the workload phase each serves (prefill, decode, background). Voltage first, then frequency; say where per-part calibration is needed. The pilot has a single point at its PDK's core voltage (sky130 high-density cells: 1.8 V), cited from the PDK documentation.
12. **Write the platform hooks:** LTR values per state, temperature sensor and throttle input, participation in the host's power limits.
13. **Link and check.** Every row's `Req` names the SRS rows it implements; run the Quality checks.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements/power-states.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/requirements/power-states.md
npu-trace matrix --write
npu-gate check G2
```

- `npu-trace validate docs/product-research/requirements/power-states.md` passes: header exact, State, Description, Power, Unit and Req filled, Req holds only `REQ-` IDs, no placeholder words or lone `?`.
- Active, idle and retention powers equal the matching budget roots for the same scope; the retained memory size equals its SRAM-capacity leaf and its SRS row.
- Every non-active state has entry latency, exit latency and at least one wake source; every state that keeps memory states the size.
- Every state that drops memory contents says how they are restored, and the restore time is inside its exit latency.
- The duty-cycle average is at or below the SRS average-power row.
- Every number carries a tag listed in `## Sources` or `## Assumptions`.
- G2's `docs_versioned` check passes: control table after the H1 and a revision row for the current Version.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker or `{{DOC_PREFIX}}`, and `npu-gate check G2` fails on it.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **No runtime D3.** A module that never reaches D3 in idle keeps the host out of S0ix; idle power then looks fine on the device and terrible on the laptop.
- **LTR left at its worst case.** A short latency tolerance reported in idle blocks deep package states.
- **Exit latency without the restore.** Reloading firmware and weights after D3cold can dominate the wake time; count it.
- **Retention without a size.** "SRAM retained" with no byte count cannot be budgeted, verified or put on the spec sheet.
- **Peak instead of average.** For always-on products the duty-cycle average is the figure of merit; state which one each number is, and at which operating point.
- **Host must stay awake.** If firmware on the host CPU drives every inference step, the host's power is part of the NPU's cost; specify an on-chip scheduler.
- **Inventing numbers.** State powers come from the budget trees; if a tree is missing, get it added rather than writing a fresh guess here.
- **Pilot over-specification.** A shuttle pilot has no power switches or DVFS unless designed in; do not copy production states into the pilot table.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §2, §4 (Power-state table), §6 (G2); amendment `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md` §3 (layout v2), §4 (versioning).
- SkyWater sky130 standard cells (1.8 V core): https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html
- Plan: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope" (power-state strawman, host independence) and the S3 row.
- Plugin research note: `${CLAUDE_PLUGIN_ROOT}/docs/research/references/power-and-system.md` (Intel Core Ultra 200S power management, NXP AN14700).
- Linux kernel, PCI power management (D-states, PME, auxiliary power): https://www.kernel.org/doc/html/v5.7/power/pci.html
- Synopsys, L1 substates and LTR: https://www.synopsys.com/articles/reduce-power-consumption.html
- Intel Core Ultra 200S datasheet, volume 1 (power states, package C-states, LTR): https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/
- NXP AN14700 (host must stay awake; energy per inference versus clock): https://www.nxp.com/docs/en/application-note/AN14700.pdf
- Cortex-M System Control Register (SLEEPDEEP, SLEEPONEXIT, SEVONPEND): https://onlinedocs.microchip.com/oxy/GUID-199548F4-607C-436B-80C7-E4F280C1CAD2-en-US-1/GUID-5F7243D9-E9FA-47BC-808F-91204CAE6552.html
- Tiny Tapeout clock specification and template pins: https://tinytapeout.com/specs/clock/, https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/src/project.v
