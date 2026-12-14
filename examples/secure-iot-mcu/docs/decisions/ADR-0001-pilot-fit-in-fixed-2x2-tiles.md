# ADR-0001: Pilot fit in the fixed 2x2 Tiny Tapeout tiles

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner, who fixed the tile size at `/npu:init`
- Stage: S1 (re-checked in S3)
- Related: RISK-007, WL-15, WL-16, ADR-0002

## Context

The product owner fixed the pilot at 2x2 Tiny Tapeout tiles on Sky130 (state `tile` = fixed, 2x2). One tile is about 167 × 108 µm [S1], so the 2x2 holds about 0.0721 mm², or 0.0433 mm² usable at the planned 60% utilisation [S1][A1]. The pilot the team would like to tape out, a 16-lane INT8 MAC slice of the NPU with a 256-byte buffer, its sequencer, an AES-128 core and the host interface, needs about 27,764 gate equivalents, or 0.1042 mm² of cells at 3.7536 µm² per NAND2 [S2][A2]. The gap is about 0.0609 mm² [S1][S2][A1][A2]; in estimate mode the full wish would need a 6x2 configuration [S1][A1][A2]. Without a decision the pilot cannot be taped out on TTSKY27a.

## Options

Savings are from `docs/product-research/concept/tile-fit.toml` as ranked by `tile_fit.py`.

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Cut the on-tile buffer from 256 to 32 bytes and stream weights and activations over the tile pins (saves about 0.0370 mm²) | Largest saving; datapath and numerics unchanged | Throughput bound by the byte-wide pin bus | [S2][A3]; 8 in, 8 out, 8 bidirectional pins [S1] |
| B | Scale the MAC slice from 16 to 4 INT8 lanes (saves about 0.0270 mm²) | Same INT8 numerics and 32-bit accumulation as production | Four times lower pilot peak throughput | [S2][A3] |
| C | Bit-serial multipliers (saves about 0.0150 mm²) | Keeps more lanes | Datapath no longer matches the production NPU | [S2][A3] |
| D | INT4 weights (saves about 0.0090 mm²) | Small saving | Numerics differ from production; accuracy must be re-checked | [S2][A3] |
| E | Move the AES-128 core off the tile to the FPGA companion or a second 2x2 design (saves about 0.0090 mm²) | Frees area | The security half of the pilot is lost, or a second slot must be paid for | [S2][S3][A3] |
| F | Host-driven sequencer, no on-tile loop counters (saves about 0.0056 mm²) | Datapath unchanged; adds headroom | More host traffic; lower throughput | [S2][A3] |
| G (do nothing) | Ask the product owner for a 6x2 configuration | Pilots the full wish | Breaks the fixed size the owner set | [S1] |

## Decision

We choose A + B + F. A and B close the gap in the script's ranking; F adds headroom against a cell area that is still an estimate. We rejected C and D because the pilot exists to prove the production NPU datapath and INT8 numerics bit-exact, and E because the AES core is the security half of the pilot and costs only about 0.0090 mm² [S2][S3]. The selected design is about 9,208 GE, or 0.0346 mm², filling about 80% of the usable 2x2 area with 0.0087 mm² headroom (`tile-fit-selected.toml`) [S1][S2][A1][A3].

## Consequences

- Positive: the pilot fits the owner's 2x2 on TTSKY27a and proves both the NPU datapath (WL-15) and an AES datapath (WL-16) bit-exact on silicon.
- Negative and accepted trade-offs: the pilot runs four times fewer lanes than the 16-lane production slice and streams data over the pins, so it says nothing about product speed or energy per inference; masking and side-channel resistance are not piloted (FPGA and simulation instead).
- Follow-ups: S3 carries the pilot area budget with the fixed 2x2 area as its root (`ppa-budget.md`) and pilot `SPEC` rows 501 and up; RISK-007 stays open until the post-layout area is known; the full SoC is prototyped on FPGA boards (NRE model).
- How to revisit: a synthesised cell area above 0.0433 mm² at 60% utilisation, or a product-owner decision to allow a larger tile configuration.

## Assumptions

- [A1] Planned placement utilisation 60%; usable area = 4 tiles × 167 µm × 108 µm × 0.6.
- [A2] Gate-equivalent estimates per block as listed in `docs/product-research/concept/nre-cost-model.md` (MAC lane 600 GE, sequencer 3,000 GE, buffer flip-flop 5.5 GE, host interface 1,500 GE).
- [A3] Option savings as estimated in `docs/product-research/concept/tile-fit.toml`.

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a tile is about 167 × 108 µm; valid sizes 1x1 to 8x2; 8 inputs, 8 outputs, 8 bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] SkyWater `sky130_fd_sc_hd__nand2_1` liberty data, read 2026-12-14: area 3.7536 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/23c9281bdb9d2bbcc75a2efa0b8077ec9f77fca6/cells/nand2/sky130_fd_sc_hd__nand2_1__ff_100C_1v95.lib.json
- [S3] Banik, Bogdanov and Regazzoni, "Atomic-AES", IACR ePrint 2016/927, read 2026-12-14: compact AES-128 encryption in about 2400 gates. https://eprint.iacr.org/2016/927
