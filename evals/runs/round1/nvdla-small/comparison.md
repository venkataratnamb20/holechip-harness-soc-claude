# nvdla-small: target spec sheet versus ground truth

Run: `evals/runs/round1/nvdla-small` (Project Lynx brief, concept year 2017). Ground truth: `evals/socs/nvdla-small/ground_truth.toml` (NVDLA nv_small), read only after G2 was recorded. The evaluator recognised the brief as NVDLA from its wording; specs were derived from the brief, 2017-era research and the plugin's skills, not from knowledge of nv_small, but recognition cannot be fully excluded (see findings.md F-01).

Verdicts: match = same value and meaning; within 2x = same quantity, ratio ≤ 2; off = same quantity, ratio > 2 or opposite choice; missing = no SPEC row states it; n/a = not comparable.

| GT category | GT parameter | GT value+unit | our SPEC row | our value | verdict | reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | MAC units (nv_small) | 64 MACs (INT8) | SPEC-001 | 64 INT8 MACs/cycle | match | Derived from the WL-03 floor of 19.3 GMAC/s at 500 MHz and 65% utilisation |
| Compute | MAC atomic C x atomic K | 8 x 8 | — | — | missing | Array geometry is not asked for by srs/ppa-budget/target-spec-sheet skills (treated as S4) |
| Compute | Winograd, batching, weight compression | disabled | — | — | missing | No skill prompts for per-feature enable/disable rows of a configurable IP |
| Compute | SDP, PDP, CDP throughput | 1 output per cycle each | — | — | missing | Post-processing throughput not budgeted; ppa-budget has only area/power/bandwidth trees |
| Compute | BDMA, Rubik, SDP LUT and element-wise | disabled | SPEC-008 | element-wise add in hardware | off | We kept element-wise add because ResNet-50 (WL-03) was chosen as a reference workload |
| Compute | ResNet-50 INT8, 64-MAC point at 1 GHz | 7.3 frames/s | SPEC-004 | >= 5 frames/s at 500 MHz | within 2x | Same workload and MAC count; our clock is half, so our floor is lower (ratio 1.46) |
| Numerics | Feature and weight data type | INT8 | SPEC-006 | INT8 weights and activations | match | ADR-0002 chose INT8-only for area |
| Numerics | Accumulator output | INT32 | SPEC-006 | 32-bit accumulation | match | Overflow argument for the deepest reduction |
| Memory | CBUF size | 128 KB | SPEC-009 | 128 KB | match | Chief-architect estimate for row-band tiling of WL-01 |
| Memory | CBUF organisation | 32 banks x 8 B x 512 | — | — | missing | Bank structure is micro-architecture; no skill asks for it |
| Memory | Secondary SRAM interface | absent | SPEC-012 (single memory port) | one AXI4 memory master only | match | interfaces.md lists exactly one memory port |
| Memory | DRAM bandwidth, 64-MAC point | 1 GB/s | SPEC-011 | <= 1.0 GB/s | match | Bandwidth tree root in ppa-budget.md |
| Interfaces | Primary memory interface data width | 64 bits | SPEC-012 | AXI4, 64-bit data | match | ADR-0003 |
| Interfaces | Memory address width | 32 bits | — | — | missing | interface-spec table has Width/lanes for data only; no prompt for address width |
| Interfaces | Configuration space bus | 32-bit data, 16-bit address, no bursts | SPEC-013 | APB, 32-bit data | match | Data width and no-burst bus match; address width not stated |
| Interfaces | Interrupt | single active-high level output | SPEC-014 | one level-sensitive line | match | Polarity not stated |
| Area | Synthesis area, 28 nm | 0.91 mm² | SPEC-018 | <= 0.6 mm² (28 nm-class) | within 2x | Our cap is 1.52x tighter; leaves were estimates with no area reference in the skills |
| Area | Synthesis area, 16 nm | 0.55 mm² | SPEC-018 | <= 0.6 mm² (28 nm-class) | within 2x | Different node; ratio 1.09 |
| Power | Peak / average power, 16 nm, ResNet-50 | 55 / 21 mW | SPEC-015 | <= 100 mW average on WL-01 (28 nm-class) | off | Average ratio 4.8x; node and workload differ, and our cap came from an arbitrary 300 inferences/J target |
| Clock | Clock assumed by the sizing table | 1 GHz | SPEC-019 | >= 500 MHz | within 2x | Conservative low-power 28 nm assumption; ratio 2.0 |
| Clock | Clock domains in the core | single clock domain | SPEC-020 | core and register bus, asynchronous | off | Our REQ-CLK-002 assumption; no skill guidance on clocking of soft IP |
| Process | Nodes used for estimates | 28 nm and 16 nm | SPEC-021 | any library; 28 nm-class reference | match | Process-agnostic soft IP with a 28 nm-class reference |
| Software | Host driver | open-source Linux kernel driver | SPEC-022 | open Linux kernel driver and runtime | match | Brief states it |

Totals: 23 ground-truth rows: 11 match, 4 within 2x, 3 off, 5 missing, 0 n/a.

## Which skill caused each miss

- **Missing micro-architecture rows (atomic shape, CBUF banks, engine throughputs, disabled features).** `target-spec-sheet` and `ppa-budget` stop at headline parameters; neither asks a configurable-IP product to list its configuration options (enabled or disabled engines, array geometry). `system-requirements-spec` area patterns have no "configuration option" pattern. This is partly by design (S4 work), but the ground truth treats them as spec.
- **Missing address width.** `interface-spec` (template and column guide) records data width and rate only; nothing prompts address width, burst support or ID width for an AXI/APB port.
- **Element-wise add enabled (off).** Root cause is the `nlp-workload-catalogue` adaptation: it pushes the team to pick benchmark-aligned reference models (ResNet-50), which needs element-wise add; the smallest configuration could have dropped it. A workload-to-feature trade-off step is missing.
- **Power off by 4.8x.** `nlp-workload-catalogue` set an energy target as a bare assumption (300 inferences/J) and `ppa-budget` copied it to the root; no skill supplies process-class energy-per-MAC anchors, and the run had no web budget left to find any. `power-state-spec` has no soft-IP mapping beyond clock gating.
- **Clock 500 MHz versus 1 GHz and two clock domains.** Chief-architect choices on assumptions; `ppa-budget` and `target-spec-sheet` offer no reference clock ranges per process class for soft IP, and nothing pushes a "single clock domain" simplification for the smallest configuration.
- **Area tighter by 1.5x.** `ppa-budget` leaves were estimates without density anchors; the skill rightly refuses default margins but gives no SRAM density or gate-density references for commercial nodes (its references are Tiny Tapeout and IHP only).
