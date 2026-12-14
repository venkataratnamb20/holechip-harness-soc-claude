# Power states: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-POWER-STATES | 0.1 | Draft | 2026-12-14 | requirements-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Numbers:** chief-architect
**Integration:** EXAMPLE: PCIe module (production); Tiny Tapeout Sky130 project (pilot)
**Numbers from:** `docs/product-research/requirements/ppa-budget.md` (Power, Idle power, Retention power, SRAM capacity and transition-latency trees)

> Template from the `power-state-spec` skill. Every row and assumption marked EXAMPLE shows the format only: replace it and delete the marker. Keep the Power-state table header exactly, link every row to `REQ-` IDs, and give every number an `[S#]` or `[A#]` tag. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: D0-active | Inference running; clocks on at the selected operating point; link in L0 | 5000 [A1] | mW | — | — | — | REQ-PWR-001, REQ-PWR-003 |
| EXAMPLE: D0-idle | Power on, compute clocks gated; firmware, weights and KV cache kept; link may enter L1 | 300 [A2] | mW | <= 10 µs [A3] | <= 10 µs [A3] | Host doorbell write, DMA descriptor, firmware timer | REQ-PWR-003 |
| EXAMPLE: D3hot-retention | Compute tiles power-gated; 4 MB [A14] of weight SRAM in retention; DRAM in self-refresh; link in L1.2 | 50 [A4] | mW | <= 1000 µs [A5] | <= 2000 µs [A5] | PME, host configuration access | REQ-PWR-003, REQ-MEM-004 |
| EXAMPLE: D3cold-off | Main supply removed; nothing kept; firmware and weights reload on exit | 0 [A6] | mW | <= 10000 µs [A7] | <= 100000 µs [A7] | Host restores power | REQ-PWR-003 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Active (pilot) | Clock running; design enabled | 20 [A8] | mW | — | — | — | REQ-PWR-002 |
| EXAMPLE: Clock-stopped (pilot) | Host stops the clock; registers and latch memory hold their values | 1 [A9] | mW | 1 clock cycle [A10] | 1 clock cycle [A10] | Host restarts the clock | REQ-PWR-004, REQ-DBG-002 |
| EXAMPLE: Reset (pilot) | rst_n held low; registers cleared; latch memory contents not guaranteed | 1 [A9] | mW | 1 clock cycle [A10] | 1 clock cycle [A10] | Host releases rst_n | REQ-PWR-004 |
| EXAMPLE: Off (pilot) | Project or chip unpowered; nothing kept | 0 [A6] | mW | <= 1 ms [A12] | <= 10 ms [A12] | Power applied, then reset | REQ-PWR-004 |

## 3. Host mapping

| Device state | PCIe D-state [S1] | Link state [S2] | Host system state | Notes |
| --- | --- | --- | --- | --- |
| EXAMPLE: D0-active | D0 | L0 | S0 | LTR reports the short tolerance while busy |
| EXAMPLE: D0-idle | D0 | L1 or L1.1 | S0, S0ix entry allowed | LTR raised when idle so the host can go deeper |
| EXAMPLE: D3hot-retention | D3hot | L1.2 | S0ix | L1.2 needs LTR support [S2] |
| EXAMPLE: D3cold-off | D3cold | L2 or L3 | S0ix, S3, S4, S5 | Wake from D3cold needs auxiliary power [S1] |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| EXAMPLE: D0-active | D0-idle | Command queue empty | Finish the current token; gate compute clocks; raise LTR | Entry latency of D0-idle |
| EXAMPLE: D0-idle | D3hot-retention | Host writes D3hot | Drain DMA; retain weight SRAM; DRAM self-refresh; link to L1.2 | Entry latency of D3hot-retention |
| EXAMPLE: D3hot-retention | D0-active | Host writes D0 or PME | Link to L0; ungate tiles; restore registers from always-on state | Exit latency of D3hot-retention |
| EXAMPLE: D3cold-off | D0-active | Host restores power | Boot ROM; verify and load firmware (REQ-SEC-001); reload weights | Exit latency of D3cold-off |

## 5. Duty-cycle average power

Average power = sum over states of (residency × state power). It is the always-on figure of merit for battery-powered products (REQ-PWR-005).

| State | Residency | Power | Contribution |
| --- | --- | --- | --- |
| EXAMPLE: D0-active | 10% [A13] | 5000 mW [A1] | 500 mW |
| EXAMPLE: D0-idle | 30% [A13] | 300 mW [A2] | 90 mW |
| EXAMPLE: D3hot-retention | 60% [A13] | 50 mW [A4] | 30 mW |
| EXAMPLE: Average | 100% [A13] | — | 620 mW, within the 800 mW [A15] target |

## 6. DVFS operating points

| Point | Core voltage | NPU clock | Power | Used for |
| --- | --- | --- | --- | --- |
| EXAMPLE: OPP-high | 0.80 V [A11] | 1000 MHz [A11] | 5000 mW [A1] | Prefill, REQ-PERF-002 |
| EXAMPLE: OPP-mid | 0.70 V [A11] | 700 MHz [A11] | 3000 mW [A11] | Decode at REQ-PERF-001 |
| EXAMPLE: OPP-low | 0.60 V [A11] | 400 MHz [A11] | 1500 mW [A11] | Background tasks |

EXAMPLE: The pilot tile has a single operating point: 1.8 V core [S3] at the REQ-CLK-001 clock.

## 7. Platform hooks

- Latency tolerance reporting: the device reports its tolerance per state so the host's package idle states are not blocked [S4].
- EXAMPLE: Thermal: an on-die temperature sensor and a throttle input from the host; on throttle the device drops to the next lower operating point.
- EXAMPLE: Power limits: the device stays within the module power cap of REQ-PWR-001 at every operating point.

## Sources

- [S1] Linux kernel documentation, "PCI Power Management" (D0, D3hot, D3cold, PME and auxiliary power), https://www.kernel.org/doc/html/v5.7/power/pci.html
- [S2] Synopsys, "Using L1 Sub-States to Reduce Power Consumption in PCI Express-Based Devices" (L1.1, L1.2, LTR), https://www.synopsys.com/articles/reduce-power-consumption.html
- [S3] SkyWater PDK documentation, foundry-provided standard cell libraries (sky130_fd_sc_hd at 1.8 V), https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html
- [S4] Intel Core Ultra 200S Series Processors Datasheet, Volume 1 (doc 832586, rev 007), package C-states pp. 82–87 (entry depends on device LTR); online edition, https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/

## Assumptions

- [A1] EXAMPLE: Active power equals the Power (production) budget root and the REQ-PWR-001 cap at the highest operating point.
- [A2] EXAMPLE: Idle power equals the Idle power (production) budget root.
- [A3] EXAMPLE: Idle entry and exit latency equal the D0-idle entry and exit latency budget roots.
- [A4] EXAMPLE: Retention power equals the Retention power (production) budget root.
- [A5] EXAMPLE: Retention entry and exit latency equal the D3hot-retention entry and exit latency budget roots (power-gate sequence, register restore, L1.2 exit).
- [A6] EXAMPLE: No supply, no power.
- [A7] EXAMPLE: Off entry and exit latency equal the D3cold-off entry and exit latency budget roots (boot ROM, firmware signature check, weight reload).
- [A8] EXAMPLE: Pilot active power equals the Power (pilot) budget root.
- [A9] EXAMPLE: Pilot power with the clock stopped equals the Idle power (pilot) budget root.
- [A10] EXAMPLE: The pilot stops and starts on the next clock edge.
- [A11] EXAMPLE: Operating points from the S4 power model; voltages pending production PDK data.
- [A12] EXAMPLE: Demo-board supply ramp-down and ramp-up, then reset release.
- [A13] EXAMPLE: Residency per state from the PRD's usage profile for a laptop assistant.
- [A14] EXAMPLE: Retained SRAM size from the SRAM capacity (production) budget tree and REQ-MEM-004.
- [A15] EXAMPLE: Average-power target from REQ-PWR-005.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | EXAMPLE: First draft from PPA budget version 0.1 |
