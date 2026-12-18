# RTL design: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-DE-RTL-DESIGN | 0.1 | Draft | 2026-12-18 | rtl-designer |

**Product:** SIM-1 secure wireless microcontroller, pilot tile on the Tiny Tapeout sky130 shuttle TTSKY27a
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `register-map.md`, `clock-reset.md`, `block-budget.md` and `docs/architecture-and-plan/architecture/isa.md`, `numerics.md`; `eda/config.toml`

G5 judges the pilot tile: the three pilot blocks BLK-pilot-mac, BLK-pilot-aes and BLK-pilot-hostif (`power-intent.md`, pilot die; `block-budget.md`, Area (pilot)). The production die is not built in this program (ADR-0008).

## 1. Conventions

- Tile sources are Verilog-2005 in `pilot/tt/src/`, one module per file named after it, every hand-written module prefixed `sim1_`; the generated register block is SystemVerilog, so the `pilot` target of `eda/config.toml` is read as SystemVerilog. Tools as `npu-eda doctor` reported them: Icarus Verilog 14, Verilator 5.055 and Yosys 0.72 from the OSS CAD Suite [A1]. Coding rules follow the plugin's sv-rtl-coding-standards skill and the Verilator warning guide [S1].
- Every control flop (state machines, counters, valid flags, the generated registers) is reset by rst_pilot_n. Data registers are not reset, because a reset would add a multiplexer or a larger flop to each of them and the tile has no area to spare: the buffer, the accumulators, the requantiser's operands, the AES state and key, and the two pin registers of the host interface. Each is written before it is read: PILOT.LOADW always defines all the buffer bytes, the sequencer clears the accumulators after reset, PILOT.MAC and PILOT.AES carry their operands, and the AES state reads as zero until an encryption has finished.
- Between the blocks only the ports of the Port table exist: byte streams with valid and ready, and `acc_o`. A command therefore travels in the stream itself, as a frame that starts with its opcode of `isa.md`; a block holds its ready low from the last byte of a frame until the command has finished, and the host interface takes ready going high again as the end of the frame.

### How the pilot blocks implement the frozen micro-architecture

- **BLK-pilot-mac** (`sim1_mac`): sub-blocks `buf` (`sim1_mac_buf`, the 32-byte flip-flop buffer of REQ-MEM-006, a byte-wide shift register), `lanes` (`sim1_mac_lanes`, four INT32 accumulators) and `rq` (`sim1_mac_rq`, the requantisation of `numerics.md` and ReLU). One PILOT.MAC step adds the buffer's 16 products to the four lanes, pair p to lane p modulo 4, and, unless the lane count is 0, requantises the lanes named, sends their bytes and clears all four.
- **BLK-pilot-aes** (`sim1_aes`): the 8-bit serial AES-128 encryption of sub-block `aes8`: state and key as four byte-wide rows each, one S-box (`sim1_aes_sbox`, the 128-gate circuit of Boyar and Peralta [S2]) shared with the key schedule, MixColumns on one column (`sim1_aes_mixcol`), 24 clock cycles per round [A2].
- **BLK-pilot-hostif** (`sim1_hostif`, `pilot_hostif_regs`, the tile top and `sim1_reset_sync`): sub-block `cmd` decodes the opcode into the generated CMD register, passes the frame to the block that runs it and reports STATUS on the pins; sub-block `testmux` selects the read-out of PILOT.TEST by the generated TESTSEL register: 0 the accumulators (from `acc_i`), 1 the AES state, 2 the buffer.

### Simplifications against the frozen documents

These are choices S6 made inside the frozen ports, registers and commands; each is also a finding in `quality/phase3-findings.md` for the chief architect and the product owner.

- **One multiplier for the four lanes.** The lanes are four accumulators that take turns on one signed 8 x 8 multiplier and one adder, one lane per clock cycle, as the timing note of `microarch-spec.md` says ("one MAC lane per cycle step"). Four multipliers do not fit: one multiplier and its adder are about 3,400 µm² by the same estimate as the synthesis run [A3], so three more would add about 10,200 µm² to the 42,758.5 µm² of RUN-b28f765dd5 and pass the tile's limit. The bytes arrive one per clock cycle over the pins, so a second multiplier would wait for data.
- **Bias as products.** PILOT.MAC has no bias operand in `isa.md`. The host adds the INT32 bias of a channel to each lane as extra INT8 products (a multiple of the largest INT8 value plus a remainder), which is exact.
- **ReLU always.** PILOT.MAC has no ReLU flag; the tile always clamps at zero, as the pointwise layer of `numerics.md` does.
- **Layer time.** The WL-15 layer takes about 3.14 million clock cycles through the pins [A4], 126 ms at 25 MHz, against the 10 ms of REQ-PERF-011 (priority Could). The requirement's own estimate counted every byte once; a 32-byte buffer needs the weights again for every position.
- **Requantisation is serial**: 31 shift-and-add cycles and one cycle per bit of right shift on one adder [A2], not the two-stage parallel multiplier of the production NPU.

### Blocks deferred to the commercial track

The Module table lists modules that exist. The 14 production blocks of the architecture spec have no RTL in this program and therefore no row: BLK-app-core, BLK-sec-core, BLK-crypto, BLK-otp-lc, BLK-npu, BLK-afe, BLK-nvm, BLK-sram, BLK-sys-bus, BLK-periph, BLK-radio, BLK-aon, BLK-debug and BLK-io. Reason: the production die is built on a 40 nm node with licensed radio, memory and analog IP on the deferred commercial track (ADR-0008); the pilot tile holds only the three pilot blocks (ADR-0001). Their register RTL can be generated at any time with `regmap.py --emit-sv`.

## 2. Modules

| Module | File | Block | Target | Status | Note |
| --- | --- | --- | --- | --- | --- |
| tt_um_secure_iot_mcu | pilot/tt/src/tt_um_secure_iot_mcu.v | BLK-pilot-hostif | pilot | Implemented | Tile top: the eight template ports, the reset synchronizer and the three blocks; pins as in tile-integration.md |
| sim1_reset_sync | pilot/tt/src/sim1_reset_sync.v | BLK-pilot-hostif | pilot | Implemented | rst_pilot_n: two-stage reset synchronizer with the test-mode bypass, from the cdc-implementation library (IP-002) |
| sim1_hostif | pilot/tt/src/sim1_hostif.v | BLK-pilot-hostif | pilot | Implemented | Sub-blocks cmd and testmux: pin handshake, command decoder and sequencer, read-out multiplexer |
| pilot_hostif_regs | pilot/tt/src/pilot_hostif_regs.sv | BLK-pilot-hostif | pilot | Implemented | Generated by regmap.py --emit-sv; never edited by hand |
| sim1_mac | pilot/tt/src/sim1_mac.v | BLK-pilot-mac | pilot | Implemented | Frame decoder and sequencer of a pilot step |
| sim1_mac_buf | pilot/tt/src/sim1_mac_buf.v | BLK-pilot-mac | pilot | Implemented | Sub-block buf: 32-byte flip-flop buffer |
| sim1_mac_lanes | pilot/tt/src/sim1_mac_lanes.v | BLK-pilot-mac | pilot | Implemented | Sub-block lanes: four INT32 accumulators on one INT8 multiplier |
| sim1_mac_rq | pilot/tt/src/sim1_mac_rq.v | BLK-pilot-mac | pilot | Implemented | Sub-block rq: TFLM requantisation and ReLU, serial |
| sim1_aes | pilot/tt/src/sim1_aes.v | BLK-pilot-aes | pilot | Implemented | Sub-block aes8: state, key schedule and round sequencer |
| sim1_aes_sbox | pilot/tt/src/sim1_aes_sbox.v | BLK-pilot-aes | pilot | Implemented | S-box as a gate network; proven against FIPS 197 in formal/sim1_aes_sbox.sby |
| sim1_aes_mixcol | pilot/tt/src/sim1_aes_mixcol.v | BLK-pilot-aes | pilot | Implemented | MixColumns of one column; proven in the same job |

## 3. IP

| ID | IP | Source | Version | License | Blocks | Interface | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IP-001 | Tiny Tapeout sky130 Verilog template (tile top, cocotb bench, CI workflows) | https://github.com/TinyTapeout/ttsky-verilog-template | 9b7c4c5441c83268b3e53596b471a4e92a3e2ab5 | Apache-2.0 | BLK-pilot-hostif | The eight tile ports | Vendored by npu-eda tt init into pilot/tt/ with its LICENSE and NOTICE; top, bench, Makefile and info files edited for SIM-1 |
| IP-002 | Reset synchronizer cdc_reset_sync of the npu plugin's cdc-implementation library | https://github.com/venkataratnamb20/holechip-harness-soc-claude | 0.6.0 | Apache-2.0 | BLK-pilot-hostif | clk, asynchronous reset in, test_mode, synchronised reset out | Copied as pilot/tt/src/sim1_reset_sync.v, module renamed; logic unchanged |

The S-box circuit is a published gate list [S2], written out in `sim1_aes_sbox.v`; it is not third-party code.

## 4. Registers

BLK-pilot-hostif is the only pilot block with registers (CMD, STATUS, TESTSEL). `regmap.py --emit-sv --out pilot/tt/src --block BLK-pilot-hostif` writes `pilot_hostif_regs.sv`, an APB subordinate, because the block has no register-bus port in the Port table; `regmap.py --check --emit-sv --out pilot/tt/src --block BLK-pilot-hostif` reports no drift. `sim1_hostif` is its APB master: it writes each opcode to CMD and each read-out select to TESTSEL in a setup and an access phase, routes the frame by CMD and TESTSEL, and drives STATUS (IDLE, DONE, TEST) to the register's input and to `uio[4]`, `uio[5]` and `uio[6]`. The first line of the generated file names the register map's version: when G4 approves the register map at a new version, the file is generated again.

## 5. Constraints and quick synthesis

- **Lint.** `npu-eda lint --target pilot` (RUN-c2c74c641c): no error, no warning, nothing waived.
- **Constraints.** `constraints/sdc/pilot.sdc` defines clk_pilot with a period of 40 ns on `clk` [S3][A5], excludes the `rst_n` pin (released by the reset synchronizer) and the static `test_mode` pin, and gives every other port an input or output delay of 8 ns, 20 % of the period, until the demo board is characterised [A5]. `pilot/tt/src/config.json` has `CLOCK_PERIOD` 40 [A5], which is what the Tiny Tapeout flow times.
- **Quick synthesis.** `npu-eda synth --target pilot` (RUN-b28f765dd5): 3,335 cells, 816 flops, no latch, no blackbox, 42,758.5 µm² by the estimate method, 56.557 % of the 2x2 tile of 75,602.5 µm², inside the 60 % that G5 allows [S4]; `fits` is true.
- **Against REQ-AREA-001.** The requirement's limit is 43,286 µm² of cells, 60 % of a tile area it rounded to 72,144 µm². The estimate is 98.8 % of that limit [A6]: the tile fits, with almost no margin, and the estimate is not a layout. RISK-007 stays open until the GDS action has hardened the tile.
- **Against the block budget.** By the same estimate, per block [A3]: BLK-pilot-mac about 23,750 µm² against a budget of 19,924 µm²; BLK-pilot-aes about 16,440 µm² against 9,009 µm²; BLK-pilot-hostif about 2,520 µm² with the reset synchronizer against 5,630 µm². Two of the three leaves are over their budget; the root still closes. The 816 flops alone are about 16,300 µm² at 20.02 µm² each, and 693 of them need an enable multiplexer [A7]. The budget's leaves need an ECO, or the tile a larger shape; the chief architect decides (finding F-07).
- **Scan allowance.** The DFT plan's scan multiplexer on every flop would add about 9,200 µm² [A7] and does not fit; scan insertion is deferred (`dft-implementation.md`).
- **Tiny Tapeout checks.** `npu-eda tt check` (RUN-4ebf013ef1): no error for pdk sky130A and tiles 2x2.

## 6. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | rtl, ip, sdc | 2026-12-18 | Every pilot block implemented; lint clean without a waiver; SDC for clk_pilot; signed by the role agent in the example's S6 work, to be confirmed by the product owner at G5 |
| chief-architect | rtl, ip, waivers | 2026-12-18 | Accepted against the frozen ports, registers and commands, with the simplifications of section 1 recorded as findings F-03 to F-08 for the product owner; no waiver to approve; signed by the role agent, to be confirmed by the product owner at G5 |
| security-architect | rtl | 2026-12-18 | advisory: no command reads the AES key register; the state read-out is zero until an encryption has finished, so a reset in the middle of PILOT.AES cannot expose block XOR key; test_mode only bypasses the reset synchronizer. The pilot holds no secret (DFT plan), so nothing blocks G5; the production BLK-crypto needs the same state lockout (finding F-10) |

## Sources

- [S1] Verilator warning guide, https://veripool.org/guide/latest/warnings.html
- [S2] J. Boyar and R. Peralta, "A depth-16 circuit for the AES S-box", IACR ePrint 2011/332, https://eprint.iacr.org/2011/332 (128 gates, depth 16).
- [S3] Project file `docs/architecture-and-plan/micro-architecture/clock-reset.md` (SECUREIOTMCU-AP-CLOCK-RESET): clk_pilot at 25 MHz.
- [S4] The plugin's `config/gates.toml`, G5 parameter `tile_area_headroom_pct` of 40 %, read by `npu-eda synth` and recorded in the run.

## Assumptions

- [A1] Tool versions as printed by `npu-eda doctor` on the day of the runs.
- [A2] Cycle counts read from the RTL: A_SUB 16, A_KEY 4 and A_MIX 4 cycles per AES round; R_MUL 31 cycles in the requantiser.
- [A3] Per-module areas from Yosys `synth -flatten` of each module alone with the cell areas of `npu-eda synth` (sky130 estimate), run by hand on 2026-12-18; they are not recorded runs and overlap slightly, so they do not add up exactly to RUN-b28f765dd5. One signed 8 x 8 multiplier is about 2,400 µm² and one 32-bit adder about 1,000 µm² by the same method.
- [A4] 125,723,960 ns of simulated time for the WL-15 test in RUN-699c3d5857, at 40 ns per cycle: 3,143,099 cycles, reset included; 125.7 ms.
- [A5] 1 ÷ 25 MHz = 40 ns; 20 % of 40 ns = 8 ns.
- [A6] 42,758.5 ÷ 43,286 = 98.8 %.
- [A7] Cell areas of the estimate: 20.02 µm² for a flop without reset, 11.26 µm² for a 2-input multiplexer; 816 x 20.02 = 16,336 µm²; 816 x 11.26 = 9,188 µm². The count of 693 enable flops is the `$_DFFE_PP_` cells of RUN-b28f765dd5.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-18 | rtl-designer | First RTL of the pilot tile: 11 modules of the three pilot blocks, the generated register block, IP, constraints, lint, synthesis and tile checks |
