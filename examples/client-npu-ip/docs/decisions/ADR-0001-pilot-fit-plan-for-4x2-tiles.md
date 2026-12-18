# ADR-0001: Pilot fit plan for the fixed 4x2 Tiny Tapeout tile

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner, who fixed the tile size at `/soc:init`
- Stage: S1 (NRE model and shuttle selection); S3 carries it into the PPA budget
- Related: RISK-007, RISK-008, WL-13, WL-14, IDEA-01

## Context

The product owner fixed the pilot at 4x2 Tiny Tapeout tiles on Sky130 (state `tile` = fixed, `4x2`). One tile is about 167 × 108 µm [S1], so 4x2 is about 0.1443 mm²; at a planned 60% placement utilisation [A1] the usable cell area is about 0.0866 mm² [S1][A1]. A scaled replica of one MVP compute slice (an 8 × 8 INT8 MAC array, a 2,048-bit operand buffer, one requantisation unit per column, a full non-GEMM unit, control and IO) needs about 0.3079 mm² of cells [A2], a gap of 0.2213 mm² [S1][A1][A2]. The pilot must still prove what the IP sells: the INT8 and INT4-weight MAC datapath, the fixed-point softmax and normalisation, and the dataflow, bit-exact against the golden model (WL-13, WL-14). Without a decision the pilot cannot be sized, costed or scheduled for TTSKY27a.

## Options

All savings come from the tile fit in `docs/product-research/concept/tile-fit-replica.toml`; areas use the sky130 NAND2 (3.7536 µm²) [S2] and flip-flop (20.0192 µm²) [S3] cell areas.

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Apply four compatible savings: 4 × 4 array (0.132 mm²), one time-multiplexed requantisation unit (0.049 mm²), weight-stationary streaming with 192 skew bits instead of the 2,048-bit buffer (0.0372 mm²), reduced non-GEMM unit with softmax and RMSNorm only (0.0094 mm²) | Keeps the production datapath, numerics (INT8 and INT4 weights) and the differentiating non-GEMM operators; closes the gap with 0.0063 mm² headroom [S1][A1][A2] | One sixteenth of the replica's MACs per cycle; throughput bound by the 8-bit input port; GELU and SiLU not proven on silicon; 92.7% fill leaves little routing margin | tile_fit.py runs in the NRE model; a 4 × 4 8-bit systolic array with 20-bit accumulators and SPI loading has been submitted to Tiny Tapeout Sky130 before [S4] |
| B | Bit-serial 8 × 8 array instead of a parallel 4 × 4 array (saves about 0.112 mm² against the replica's parallel 8 × 8) [A3] | More processing elements in the same area | The bit-serial datapath is not the one licensees receive, so the pilot would not prove the production MAC [A3] | Estimate from the processing-element count [A3] |
| C | Pilot only the non-GEMM unit with its control (saves about 0.269 mm²) [A3] | Large headroom; proves the main differentiator | The MAC datapath and INT4-weight mode stay unproven | Estimate from the block areas [A2][A3] |
| D | Split the design across two 4x2 slots | Room for the 8 × 8 array | Violates the owner's fixed 4x2 size and doubles tile cost | State `tile` |
| E (do nothing) | Keep the replica | Representative of the MVP slice | Does not fit: 0.3079 mm² of cells against 0.0866 mm² usable [S1][A1][A2] | tile_fit.py |

## Decision

We choose option A, because it is the only option that fits the fixed 4x2 tile while keeping the production MAC datapath, the INT4-weight mode and the hardware softmax and RMSNorm on silicon; the INT4 mode (a further 0.0024 mm² [A2]) is kept on purpose.

## Consequences

- Positive: the pilot proves bit-exact INT8 and INT4-weight MACs, the fixed-point softmax and RMSNorm, and the weight-stationary dataflow of the MVP core; the chosen design's cell area is about 0.0803 mm² [A2].
- Negative and accepted trade-offs: peak 16 MACs per cycle, about 1.6 GOPS at 50 MHz [A4]; throughput bound by the 8-bit IO stream; GELU and SiLU run on the host in the pilot; 92.7% fill of the usable area.
- Follow-ups: S3 sets the pilot area root in `ppa-budget.md` equal to the 4x2 area so `budget_valid` enforces the fit; RISK-007 moves to Mitigating; RISK-008 tracks the thin routing margin; pilot SRS rows carry the 4 × 4 array, the IO streaming and the operator set.
- How to revisit: if the hardened layout misses timing or routing at 92.7% fill, drop the INT4 mode or reduce the control logic first; if the owner releases the fixed size, an 8x2 tile would hold an 8 × 4 array.

## Assumptions

- [A1] Planned placement utilisation of 60% for Tiny Tapeout tiles, covering routing, power grid and clock tree.
- [A2] Block cell areas from a gate-level count (processing element 2,750 µm², requantisation unit 7,000 µm², full non-GEMM unit 22,500 µm² and reduced 13,100 µm², control and IO 12,400 µm², 2,048-bit buffer about 41,000 µm², 192 skew bits about 3,844 µm²), as listed in `docs/product-research/concept/nre-cost-model.md`.
- [A3] A bit-serial processing element is taken at about 1,000 µm², so 64 of them save about 0.112 mm² against 64 parallel elements; option C keeps only the reduced non-GEMM unit, control and skew registers.
- [A4] 16 MACs × 2 operations × 50 MHz = 1.6 × 10⁹ operations per second at the 50 MHz pilot clock.

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, retrieved 2026-12-14: a single tile is about 167 × 108 µm; valid tiles 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml
- [S2] SkyWater `sky130_fd_sc_hd__nand2_1` liberty JSON, retrieved 2026-12-14: area 3.7536 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/cda3df2a40a56fbc51a320205445be338492363e/cells/nand2/sky130_fd_sc_hd__nand2_1__ss_100C_1v40.lib.json
- [S3] SkyWater `sky130_fd_sc_hd__dfxtp_1` liberty JSON, retrieved 2026-12-14: area 20.0192 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/e95890ac25f7109e8cb0347b586a41edb48f52f3/cells/dfxtp/sky130_fd_sc_hd__dfxtp_1__tt_100C_1v80.lib.json
- [S4] Tiny Tapeout, project 495 on TTSKY26a, "4x4 Systolic Matrix MAC Accelerator", retrieved 2026-12-14: 16 processing elements in a 4 × 4 grid, unsigned 8-bit operands, 20-bit accumulators, 50 MHz clock, matrices loaded over SPI. https://tinytapeout.com/chips/ttsky26a/495
