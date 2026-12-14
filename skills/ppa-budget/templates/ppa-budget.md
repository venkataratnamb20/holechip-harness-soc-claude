# PPA budget: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-PPA-BUDGET | 0.1 | Draft | 2026-12-14 | chief-architect |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Inputs:** `docs/product-research/requirements/srs.md`, `docs/product-research/concept/workload-catalogue.md`

> Template from the `ppa-budget` skill. Every row, anchor and assumption marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly and give every number an `[S#]` or `[A#]` tag. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. How to read this budget

- Each `Metric` value is one budget tree, written `<Quantity> (<scope>)` where the scope is `pilot` or `production`.
- Budgets are additive caps: power, area, energy, latency of serial stages, cycles, memory capacity or a bandwidth share. At every parent: children sum ≤ parent budget − parent margin.
- `Margin` is an absolute value in the unit or a percentage of the row's own budget. It is reserve held at that level, not handed to children.
- The root of each tree has `—` as its parent. Every row links to the `REQ-` ID that sets or consumes the budget.
- The pilot trees exist only when the project has a pilot; the production trees only when it has a production target (for configurable IP, budget the reference configuration).
- The Idle power, Retention power, SRAM capacity and transition-latency trees feed `power-states.md`; the SRAM capacity and DRAM bandwidth trees feed `interfaces.md`.

## 2. Pilot tile budgets

**Tile fit.** EXAMPLE: The pilot is a SkyWater SKY130 design on a Tiny Tapeout shuttle, and the state's `tile` is fixed at 2x2 [A1]. A 2x2 Sky130 digital block is 334.88 × 225.76 µm = 75602.5 µm² [S2], so the pilot area root is that outline and the leaves must fit under it after the 30% margin; `budget_valid` fails at G2 if they do not. One tile is about 167 × 108 µm [S1]; four of them (72144 µm²) understate the block, which also spans the channels between tiles [S1][S2].

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Pilot tile | Area (pilot) | 75602.5 [S2] [A1] | µm² | 30% [A2] | — | REQ-AREA-002 |
| EXAMPLE: Latch memory, 512 bits | Area (pilot) | 18036 [S1] [S3] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002, REQ-MEM-003 |
| EXAMPLE: MAC array | Area (pilot) | 15000 [A3] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002 |
| EXAMPLE: Softmax, norm and GELU units | Area (pilot) | 8000 [A3] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002 |
| EXAMPLE: Control, DMA and SPI target | Area (pilot) | 5000 [A3] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002, REQ-IF-002 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Pilot tile | Power (pilot) | 20 [A4] | mW | 10% [A2] | — | REQ-PWR-002 |
| EXAMPLE: MAC array | Power (pilot) | 9 [A4] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: Softmax, norm and GELU units | Power (pilot) | 3 [A4] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: Latch memory, 512 bits | Power (pilot) | 2 [A4] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: Control, DMA and SPI target | Power (pilot) | 3 [A4] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |

### Idle power (pilot)

Leakage with the clock stopped; feeds the clock-stopped state in `power-states.md`.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Pilot tile | Idle power (pilot) | 1 [A13] | mW | 10% [A2] | — | REQ-PWR-004 |
| EXAMPLE: MAC array | Idle power (pilot) | 0.4 [A13] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-004 |
| EXAMPLE: Softmax, norm and GELU units | Idle power (pilot) | 0.2 [A13] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-004 |
| EXAMPLE: Latch memory, 512 bits | Idle power (pilot) | 0.2 [A13] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-004 |
| EXAMPLE: Control, DMA and SPI target | Idle power (pilot) | 0.1 [A13] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-004 |

### Latency (pilot)

Serial stages of one forward pass of the tiny transformer workload; the pilot does not overlap them [A5].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Forward pass of WL-03 | Latency (pilot) | 50000 [A5] | cycles | 10% [A2] | — | REQ-PERF-003 |
| EXAMPLE: Load activations over SPI | Latency (pilot) | 8000 [A6] | cycles | 0 | EXAMPLE: Forward pass of WL-03 | REQ-PERF-003, REQ-IF-002 |
| EXAMPLE: MatMul on the MAC array | Latency (pilot) | 25000 [A6] | cycles | 0 | EXAMPLE: Forward pass of WL-03 | REQ-PERF-003 |
| EXAMPLE: Softmax, norm and GELU | Latency (pilot) | 7000 [A6] | cycles | 0 | EXAMPLE: Forward pass of WL-03 | REQ-PERF-003 |
| EXAMPLE: Read result over SPI | Latency (pilot) | 2000 [A6] | cycles | 0 | EXAMPLE: Forward pass of WL-03 | REQ-PERF-003, REQ-IF-002 |

## 3. Production budgets

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Device | Power (production) | 5000 [A7] | mW | 5% [A2] | — | REQ-PWR-001 |
| EXAMPLE: NPU cluster | Power (production) | 3000 [A8] | mW | 5% [A2] | EXAMPLE: Device | REQ-PWR-001 |
| EXAMPLE: MAC arrays | Power (production) | 2000 [A8] | mW | 0 | EXAMPLE: NPU cluster | REQ-PWR-001 |
| EXAMPLE: Nonlinear engines | Power (production) | 400 [A8] | mW | 0 | EXAMPLE: NPU cluster | REQ-PWR-001 |
| EXAMPLE: DMA and scheduler | Power (production) | 300 [A8] | mW | 0 | EXAMPLE: NPU cluster | REQ-PWR-001 |
| EXAMPLE: LPDDR controller and PHY | Power (production) | 800 [A8] | mW | 0 | EXAMPLE: Device | REQ-PWR-001, REQ-MEM-001 |
| EXAMPLE: PCIe controller and PHY | Power (production) | 400 [A8] | mW | 0 | EXAMPLE: Device | REQ-PWR-001, REQ-IF-001 |
| EXAMPLE: Shared SRAM | Power (production) | 300 [A8] | mW | 0 | EXAMPLE: Device | REQ-PWR-001 |
| EXAMPLE: Control core and always-on | Power (production) | 100 [A8] | mW | 0 | EXAMPLE: Device | REQ-PWR-001 |

### Idle power (production)

Power in D0-idle: everything powered, compute clocks gated, so mostly leakage; feeds `power-states.md`.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Device | Idle power (production) | 300 [A14] | mW | 10% [A2] | — | REQ-PWR-003 |
| EXAMPLE: NPU cluster | Idle power (production) | 150 [A14] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |
| EXAMPLE: LPDDR controller and PHY | Idle power (production) | 60 [A14] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |
| EXAMPLE: PCIe controller and PHY | Idle power (production) | 30 [A14] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |
| EXAMPLE: Shared SRAM | Idle power (production) | 20 [A14] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |
| EXAMPLE: Control core and always-on | Idle power (production) | 10 [A14] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |

### Retention power (production)

Power in D3hot-retention: compute power-gated, retained SRAM and always-on logic powered; feeds `power-states.md`.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Device | Retention power (production) | 50 [A15] | mW | 10% [A2] | — | REQ-PWR-003 |
| EXAMPLE: Retained weight SRAM | Retention power (production) | 20 [A15] | mW | 0 | EXAMPLE: Device | REQ-PWR-003, REQ-MEM-004 |
| EXAMPLE: DRAM self-refresh | Retention power (production) | 15 [A15] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |
| EXAMPLE: Always-on logic and PCIe in L1.2 | Retention power (production) | 8 [A15] | mW | 0 | EXAMPLE: Device | REQ-PWR-003 |

### Transition latency (production)

One tree per state transition: the serial steps of the entry or wake path add up to the latency that `power-states.md` states for that transition. A transition with a single step is a one-row tree.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Gate compute clocks | D0-idle entry latency (production) | 10 [A17] | µs | 0 | — | REQ-PWR-003 |
| EXAMPLE: Ungate compute clocks | D0-idle exit latency (production) | 10 [A17] | µs | 0 | — | REQ-PWR-003 |
| EXAMPLE: Enter D3hot-retention | D3hot-retention entry latency (production) | 1000 [A18] | µs | 10% [A2] | — | REQ-PWR-003 |
| EXAMPLE: Drain DMA | D3hot-retention entry latency (production) | 300 [A18] | µs | 0 | EXAMPLE: Enter D3hot-retention | REQ-PWR-003 |
| EXAMPLE: Retain weight SRAM and gate tiles | D3hot-retention entry latency (production) | 200 [A18] | µs | 0 | EXAMPLE: Enter D3hot-retention | REQ-PWR-003, REQ-MEM-004 |
| EXAMPLE: DRAM self-refresh entry | D3hot-retention entry latency (production) | 100 [A18] | µs | 0 | EXAMPLE: Enter D3hot-retention | REQ-PWR-003 |
| EXAMPLE: Link to L1.2 | D3hot-retention entry latency (production) | 200 [A18] | µs | 0 | EXAMPLE: Enter D3hot-retention | REQ-PWR-003 |
| EXAMPLE: Wake from D3hot-retention | D3hot-retention exit latency (production) | 2000 [A18] | µs | 10% [A2] | — | REQ-PWR-003 |
| EXAMPLE: Link L1.2 to L0 | D3hot-retention exit latency (production) | 500 [A18] | µs | 0 | EXAMPLE: Wake from D3hot-retention | REQ-PWR-003 |
| EXAMPLE: Ungate tiles | D3hot-retention exit latency (production) | 300 [A18] | µs | 0 | EXAMPLE: Wake from D3hot-retention | REQ-PWR-003 |
| EXAMPLE: Restore registers | D3hot-retention exit latency (production) | 500 [A18] | µs | 0 | EXAMPLE: Wake from D3hot-retention | REQ-PWR-003 |
| EXAMPLE: DRAM self-refresh exit | D3hot-retention exit latency (production) | 200 [A18] | µs | 0 | EXAMPLE: Wake from D3hot-retention | REQ-PWR-003 |
| EXAMPLE: Save context and remove power | D3cold-off entry latency (production) | 10000 [A19] | µs | 0 | — | REQ-PWR-003 |
| EXAMPLE: Wake from D3cold-off | D3cold-off exit latency (production) | 100000 [A19] | µs | 10% [A2] | — | REQ-PWR-003 |
| EXAMPLE: Power ramp and reset | D3cold-off exit latency (production) | 5000 [A19] | µs | 0 | EXAMPLE: Wake from D3cold-off | REQ-PWR-003 |
| EXAMPLE: Boot ROM | D3cold-off exit latency (production) | 5000 [A19] | µs | 0 | EXAMPLE: Wake from D3cold-off | REQ-PWR-003 |
| EXAMPLE: Load and verify firmware | D3cold-off exit latency (production) | 30000 [A19] | µs | 0 | EXAMPLE: Wake from D3cold-off | REQ-PWR-003, REQ-SEC-001 |
| EXAMPLE: Reload weights | D3cold-off exit latency (production) | 40000 [A19] | µs | 0 | EXAMPLE: Wake from D3cold-off | REQ-PWR-003 |
| EXAMPLE: PCIe link training | D3cold-off exit latency (production) | 5000 [A19] | µs | 0 | EXAMPLE: Wake from D3cold-off | REQ-PWR-003, REQ-IF-001 |

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Die | Area (production) | 40 [A9] | mm² | 5% [A2] | — | REQ-AREA-001 |
| EXAMPLE: NPU cluster | Area (production) | 20 [A9] | mm² | 0 | EXAMPLE: Die | REQ-AREA-001 |
| EXAMPLE: Shared SRAM | Area (production) | 8 [A9] | mm² | 0 | EXAMPLE: Die | REQ-AREA-001, REQ-MEM-002 |
| EXAMPLE: LPDDR PHY | Area (production) | 4 [A9] | mm² | 0 | EXAMPLE: Die | REQ-AREA-001 |
| EXAMPLE: PCIe PHY | Area (production) | 2 [A9] | mm² | 0 | EXAMPLE: Die | REQ-AREA-001 |
| EXAMPLE: Control core and IO ring | Area (production) | 3 [A9] | mm² | 0 | EXAMPLE: Die | REQ-AREA-001 |

### SRAM capacity (production)

Feeds the retained-memory size in `power-states.md` and the memory rows in `interfaces.md`.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Shared SRAM | SRAM capacity (production) | 8 [A16] | MB | 0 | — | REQ-MEM-002, REQ-MEM-004 |
| EXAMPLE: Retained weight buffer | SRAM capacity (production) | 4 [A16] | MB | 0 | EXAMPLE: Shared SRAM | REQ-MEM-004 |
| EXAMPLE: KV-cache window | SRAM capacity (production) | 2 [A16] | MB | 0 | EXAMPLE: Shared SRAM | REQ-MEM-002 |
| EXAMPLE: Activations | SRAM capacity (production) | 1.5 [A16] | MB | 0 | EXAMPLE: Shared SRAM | REQ-MEM-002 |

### DRAM bandwidth (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: LPDDR interface | DRAM bandwidth (production) | 100 [A10] | GB/s | 5% [A2] | — | REQ-MEM-001 |
| EXAMPLE: Weight streaming | DRAM bandwidth (production) | 78 [A10] | GB/s | 0 | EXAMPLE: LPDDR interface | REQ-MEM-001, REQ-PERF-001 |
| EXAMPLE: KV-cache reads and writes | DRAM bandwidth (production) | 12 [A10] | GB/s | 0 | EXAMPLE: LPDDR interface | REQ-MEM-001, REQ-MEM-002 |
| EXAMPLE: Activations and DMA | DRAM bandwidth (production) | 3 [A10] | GB/s | 0 | EXAMPLE: LPDDR interface | REQ-MEM-001 |

## 4. Technology anchors

Densities and sizes behind the leaf estimates, researched as of the project's concept date. Replace them when the PDK or node changes.

| Anchor | Value | Used for | Source |
| --- | --- | --- | --- |
| EXAMPLE: Tiny Tapeout Sky130 tile | about 167 × 108 µm [S1] | Latch-memory leaf; tile count in estimate mode | Shuttle template |
| EXAMPLE: Tiny Tapeout Sky130 2x2 digital block | 334.88 × 225.76 µm [S2] | Pilot area root | Shuttle tools' block outlines |
| EXAMPLE: Latch storage per tile | up to 512 bits [S3] | Pilot memory leaf | Shuttle memory page |
| EXAMPLE: Sky130 RAM32 macro, 32 × 32 bits | 401 × 136 µm, needs a 3x2 tile project [S3] | Larger on-chip memories | Shuttle memory page |
| EXAMPLE: sky130_fd_sc_hd core supply | 1.8 V [S4] | Pilot power leaves | PDK documentation |
| EXAMPLE: Standard-cell density | measured from a synthesis of the pilot's MAC array in the open flow [A11] | Logic leaves, kGE to µm² | Own synthesis run |
| EXAMPLE: IO cell footprint | not needed: the shuttle provides the pads [A12] | Pad-ring area for a full die | PDK IO library |

## 5. Roll-up summary

Paste the text output of `budget_rollup.py` here after every change, so reviewers see the headroom per parent without running the script.

## Sources

- [S1] Tiny Tapeout Sky130 Verilog template, `info.yaml`: "A single tile is about 167x108 uM", https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] Tiny Tapeout tt-support-tools, Sky130 block outlines `tech/sky130A/tile_sizes.yaml` (2x2: 334.88 × 225.76 µm, the DIEAREA of the 2x2 digital template; the analog specification rounds the same block to about 334 × 225 µm), https://github.com/TinyTapeout/tt-support-tools/blob/main/tech/sky130A/tile_sizes.yaml
- [S3] Tiny Tapeout memory specification (up to 512 latch bits per tile; RAM32 macro 401 × 136 µm in a 3x2 project), https://tinytapeout.com/specs/memory/
- [S4] SkyWater PDK documentation, foundry-provided standard cell libraries (sky130_fd_sc_hd at 1.8 V), https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html

## Assumptions

- [A1] EXAMPLE: The pilot books a 2x2 tile project (state `tile` fixed at 2x2), recorded in the shuttle-selection ADR. The outline is the digital block template's; re-read it in the chosen run's template before G2.
- [A2] EXAMPLE: Margins: 30% of pilot area reserved for routing congestion and late changes; 10% at other pilot roots and at the idle and retention roots; 5% at production power, area and bandwidth parents. Set by the chief-architect.
- [A3] EXAMPLE: Pilot block areas estimated from the standard-cell density anchor; Low confidence until S4. The latch-memory leaf takes one whole tile, the area the shuttle gives for 512 latch bits.
- [A4] EXAMPLE: Pilot power at the 1.8 V core supply and the pilot clock, typical corner, from a spreadsheet estimate; Low confidence.
- [A5] EXAMPLE: The tiny transformer WL-03 needs at most 50000 cycles per forward pass; the pilot runs load, compute and read-back in series.
- [A6] EXAMPLE: Cycle split per stage from the S1 workload operation counts.
- [A7] EXAMPLE: Production module power cap set by the M.2 form-factor target in the PRD.
- [A8] EXAMPLE: Production block power from scaled estimates; Medium confidence after the S4 power model.
- [A9] EXAMPLE: Production die area cap from the NRE model's die-cost target.
- [A10] EXAMPLE: Sustained DRAM bandwidth target and its split from the decode roofline of WL-01.
- [A11] EXAMPLE: Density from one synthesis run of a reference block; repeat when the cell library changes.
- [A12] EXAMPLE: A Tiny Tapeout project uses the shuttle's pad ring; a full die needs the PDK's IO cell dimensions.
- [A13] EXAMPLE: Pilot leakage with the clock stopped, typical corner, from the PDK's cell data.
- [A14] EXAMPLE: Production idle power: leakage of the powered domains plus clock-tree residue.
- [A15] EXAMPLE: Production retention power: retained SRAM leakage, DRAM self-refresh and always-on logic.
- [A16] EXAMPLE: SRAM split from the S1 workload footprint: resident weights, KV-cache window and activations.
- [A17] EXAMPLE: Clock gating and ungating within a few microseconds, below the host's polling interval.
- [A18] EXAMPLE: Retention entry and wake steps estimated from the power-gate sequence and the PCIe L1.2 exit; Low confidence until S5.
- [A19] EXAMPLE: Cold-boot steps estimated from firmware and weight sizes over the host link; Low confidence until S13.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | EXAMPLE: First budget from SRS version 0.1; no ECO |
