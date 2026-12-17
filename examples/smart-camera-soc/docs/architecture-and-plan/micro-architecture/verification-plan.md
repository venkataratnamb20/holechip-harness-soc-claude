# Verification plan: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-VERIFICATION-PLAN | 0.4 | Draft | 2026-12-17 | dv-engineer |

**Inputs:** SMARTCAMERASOC-PR-SRS (testable `Must` requirements), SMARTCAMERASOC-AP-MICROARCH-SPEC, SMARTCAMERASOC-AP-REGISTER-MAP, SMARTCAMERASOC-AP-CLOCK-RESET, SMARTCAMERASOC-AP-POWER-INTENT, SMARTCAMERASOC-AP-PERFORMANCE-MODEL, the golden model and its vectors (`model/vectors/`, golden run RUN-05fb406876)

## 1. Strategy

- **Block benches (S7).** cocotb benches on Verilator per block [A1]; every datapath bench replays the golden model's vector files bit for bit (`model/vectors/*.jsonl`, 20 files, the first vectors at the production reduction lengths of 4,608 and 2,304 terms and softmax rows of 400) and adds constrained-random stimulus checked against the golden functions [S1].
- **Formal (S7).** SymbiYosys properties for the register files, the NPU buffer arbiter, the debug lock and every clock-domain crossing of SMARTCAMERASOC-AP-CLOCK-RESET (FIFO order and no loss, handshake data stability, pulse capture), plus a structural CDC check of the whole design.
- **Power-aware simulation (S7).** `constraints/upf/top.upf` with the PMIC-switched core rail and the switches fed from it and the IO-retention strategy on CKE and RESET_n, with isolation and reset checks for every sequence of SMARTCAMERASOC-AP-POWER-INTENT.
- **Analysis (S7, S9).** The `Must` requirements verified by Analysis close on signed-off numbers, not on the S4 model: the peak from the signed-off clock, the DRAM traffic from the RTL's transfer counts, the DRAM bandwidth from the PHY timing, and the package power from gate-level activity.
- **System emulation and FPGA (S9, S11).** Whole-network cycle counts for WL-01 and WL-03 on the NPU RTL; Linux, the camera pipeline and the interfaces on an FPGA prototype.
- **Silicon (S14).** The pilot's bit-exact check on the Tiny Tapeout dev kit, and the production device's frame rates, power and interfaces on the reference board.
- **Reference.** The golden model is the only datapath reference; a mismatch is a bug in the RTL or an ECO on the golden model, never a waiver.

## 2. Verification items

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | Weight-stationary convolution and matrix products with INT8 and UINT8 operands, 22-bit column sums and the INT32 accumulator lanes | BLK-npu-array | REQ-NUM-001, REQ-PERF-001 | simulation | 100 % of the conv2d_i8, conv2d_u8i8 and gemm_i8 vectors bit-exact, including reductions of 4,608, 2,304 and 2,048 terms [S1]; every kernel size and both operand modes covered | S7 |
| VP-002 | Peak compute: 1,024 MACs at 500 MHz after timing signoff [S2] | BLK-npu-array | REQ-PERF-005 | analysis | peak >= 1.0 TOPS from the signed-off clock and the MAC count | S9 |
| VP-003 | Requantisation, activation tables and max pooling on 16 lanes | BLK-npu-ppu | REQ-NUM-001, REQ-SW-002 | simulation | 100 % of the requantize, conv_layer_i8, silu_i8, hardswish_i8, sigmoid_i8 and maxpool2d_i8 vectors bit-exact [S1] | S7 |
| VP-004 | Two-pass combine: INT16 activations and the UINT16 attention-value product | BLK-npu-ppu | REQ-NUM-002 | simulation | 100 % of the conv2d_a16w8 and gemm_u16i8 vectors bit-exact, including the 400-token attention row [S1] | S7 |
| VP-005 | Quantised accuracy of the detectors through the golden model | BLK-npu-ppu | REQ-NUM-003 | simulation | mAP >= 97 % of FP32 on COCO val2017 for WL-02 and WL-04 [S2] | S7 |
| VP-006 | Vector-unit kernels: depthwise convolution, both softmax widths, element-wise add and multiply, upsample, concat and global average pooling | BLK-npu-vector | REQ-SW-002, REQ-PERF-002 | simulation | 100 % of the depthwise_conv2d_i8, softmax_i8, softmax_i8_u16, eltwise_add_i8, eltwise_mul_i8, upsample2x_i8, concat_i8 and global_avgpool_i8 vectors bit-exact; every softmax row sum within its tolerance [S1]; every ELTWISE and POOL mode covered | S7 |
| VP-007 | NPU buffer arbiter and bank conflicts | BLK-npu-buffer | REQ-MEM-004 | formal | 100 % of the arbiter properties proven: no lost write, no starvation of any requester | S7 |
| VP-008 | Descriptor decode, version check, SYNC ordering and completion interrupt | BLK-npu-ctrl | REQ-SW-001, REQ-PERF-014 | simulation | 100 % of opcodes and error codes covered; a version mismatch sets IRQ_STATUS.VERSION_MISMATCH | S7 |
| VP-009 | WL-01 frame on the NPU RTL with no CPU fallback | BLK-npu-ctrl | REQ-PERF-001, REQ-SW-002 | emulation | YOLO11n frame bit-exact with the golden model; >= 20 frames/s at 500 MHz from the cycle count [S2]; 0 operators on the CPU | S9 |
| VP-010 | WL-03 frame rate with depthwise layers on the vector unit | BLK-npu-vector | REQ-PERF-002 | emulation | >= 30 frames/s at 500 MHz from the cycle count [S2], bit-exact | S9 |
| VP-011 | ISP at the WL-09 pixel rate with two-exposure HDR, YUV-domain noise reduction and the three scaler outputs | BLK-isp | REQ-PERF-006, REQ-PERF-007, REQ-PERF-012 | simulation | >= 245 MPixel/s accepted with every stage and all three outputs enabled over 60 frames, no FIFO overflow [S2] | S7 |
| VP-012 | H.265 main stream, H.264 sub-stream and JPEG concurrently | BLK-venc | REQ-PERF-008, REQ-PERF-010 | fpga | 30 frames/s main stream plus sub-stream and 1 JPEG/s with no dropped frame over 60 s [S2] | S11 |
| VP-013 | CSI-2 packet decoding, lane alignment and HDR virtual channels | BLK-csi-rx | REQ-IF-001, REQ-PERF-007 | simulation | 100 % of CSI-2 packet types and both HDR virtual channels covered; 0 errors over 60 frames | S7 |
| VP-014 | CSI-2 receiver on silicon with a 4MP sensor | BLK-csi-rx | REQ-IF-001 | silicon | pass: WL-09 input error-free for 60 s on 4 lanes at 1.5 Gbit/s per lane [S2] | S14 |
| VP-015 | Concurrent WL-12 pipeline and its DRAM traffic | BLK-noc | REQ-PERF-012, REQ-MEM-003 | emulation | all four workloads meet their targets together for 60 s; DRAM traffic <= 2,612 MB/s from BW_COUNT [S2]; the NPU frame inside 50 ms with every master active | S9 |
| VP-016 | Clock-domain crossings of the clock-reset table | BLK-noc | REQ-PERF-012 | formal | every CDC row proven (FIFO order and no loss, handshake stability, pulse capture); 0 unwaived CDC-lint findings | S7 |
| VP-017 | DDR3L controller with a DDR3L-1866 memory model, refresh and self-refresh | BLK-ddr | REQ-MEM-002, REQ-MEM-003 | simulation | 100 % of DRAM commands covered; peak >= 3,732 MB/s at 1,866 MT/s [S2] | S7 |
| VP-018 | Package power on WL-12 | BLK-aon | REQ-PWR-001 | silicon | <= 1,000 mW average over 60 s at 25 °C on typical silicon [S2] | S14 |
| VP-019 | Power-state transitions with isolation and resets (UPF-aware) | BLK-aon | REQ-PWR-002, REQ-PWR-003, REQ-PERF-013 | simulation | 100 % of the power-intent sequences pass with 0 isolation or reset violations | S7 |
| VP-020 | Reference clocks, PLL lock and the RTC in Off | BLK-clkrst | REQ-CLK-003 | simulation | pass: every PLL locks from the 24 MHz model; the RTC counts on 32.768 kHz with only PD_AON powered [S2] | S7 |
| VP-021 | Linux boot on the application core | BLK-cpu | REQ-PERF-015 | fpga | pass: Linux boots and runs the reference application | S11 |
| VP-022 | Ethernet RMII streaming | BLK-periph | REQ-IF-002 | fpga | pass: RTSP stream of WL-10 over a 100 Mbit/s link for 60 s [S2] | S11 |
| VP-023 | SDIO Wi-Fi host streaming | BLK-periph | REQ-IF-003 | fpga | pass: RTSP stream of WL-10 through an SDIO Wi-Fi module for 60 s [S2] | S11 |
| VP-024 | Quad SPI boot from SPI NOR and SPI NAND | BLK-periph | REQ-IF-006, REQ-SEC-001 | simulation | pass: secure boot from both flash models | S7 |
| VP-025 | Secure boot and anti-rollback through the boot ROM and the public-key engine | BLK-sec | REQ-SEC-001, REQ-SEC-005 | simulation | 100 % of unsigned, modified and rolled-back images rejected at every boot stage | S7 |
| VP-026 | AES, SHA-256, the security DMA and the TRNG | BLK-sec | REQ-SEC-002, REQ-SEC-003 | simulation | 100 % of the NIST AES and SHA test vectors pass in register mode and through the security DMA; TRNG health tests trip on injected faults | S7 |
| VP-027 | TRNG statistics on silicon | BLK-sec | REQ-SEC-003 | silicon | pass: NIST SP 800-22 statistical suite on 1 Gbit of output [S2] | S14 |
| VP-028 | OTP key isolation, OTP programming lock and debug unlock by token | BLK-sec | REQ-SEC-004, REQ-SEC-006 | formal | all properties proven: key words of OTP read as 0; PROGRAM refused without the unlock pattern; JTAG refused while locked unless the token's hash matches | S7 |
| VP-029 | JTAG TAP, boundary scan and core halt | BLK-dbg | REQ-DBG-001, REQ-SEC-006 | simulation | pass: IDCODE, BYPASS and EXTEST; the debug module halts the core when unlocked | S7 |
| VP-030 | Register reset values and access policies of every block | BLK-npu-ctrl | REQ-SW-001 | simulation | 100 % of the 138 registers of the register map checked for reset value and access policy [S3] | S7 |
| VP-031 | ONNX models compile and run without hand-written kernels | BLK-npu-ctrl | REQ-SW-001 | fpga | pass: WL-01, WL-03, WL-05 and WL-07 compile from ONNX and meet their WL targets | S11 |
| VP-032 | Pilot slice RTL: WL-14 layer and cycle count | BLK-npu-array | REQ-NUM-501, REQ-PERF-501 | simulation | 100 % of the conv_layer_i8 vectors bit-exact; one WL-14 layer <= 20,000 cycles [S2] | S7 |
| VP-033 | Pilot SPI slave, byte handshake and the five commands at 10 MHz, run row by row | BLK-pilot-io | REQ-IF-501, REQ-DBG-501 | simulation | 100 % of the five pilot SPI commands at 10 MHz; 16 rounds of PWRITEX, PSTART and PREADY give the full WL-14 output bit-exact; every accumulator bank readable [S2] | S7 |
| VP-034 | Pilot SRAM macro | BLK-npu-buffer | REQ-MEM-501 | silicon | pass: march C- over the 1024 x 16 macro through the SPI port | S14 |
| VP-035 | Pilot bit-exact WL-14 on silicon | BLK-npu-ppu | REQ-NUM-501 | silicon | 100 % of output bytes equal to the golden model on the WL-14 vector [S2] | S14 |
| VP-036 | Production frame rates and accuracy on silicon | BLK-npu-ctrl | REQ-PERF-001, REQ-PERF-002, REQ-NUM-003 | silicon | >= 20 and >= 30 frames/s on WL-01 and WL-03; mAP >= 97 % of FP32 on WL-02 and WL-04 [S2] | S14 |
| VP-037 | Concurrent pipeline on silicon | BLK-isp | REQ-PERF-012, REQ-PERF-006, REQ-PERF-008 | silicon | pass: WL-12 for 60 s at 25 °C with every target met | S14 |
| VP-038 | Supply-chain declarations under FAR 52.204-25 | BLK-sec | REQ-PROC-002 | inspection | pass: signed supplier declarations for every die, IP block, package and test step [S2] | S13 |
| VP-039 | NPU clock: static timing of clk_npu on the typical corner | BLK-npu-array | REQ-CLK-002 | analysis | 0 setup violations at 500 MHz on the typical corner of the signed-off netlist [S2] | S9 |
| VP-040 | DRAM traffic of the WL-12 pipeline from the RTL's transfers | BLK-noc | REQ-MEM-003 | analysis | traffic model fed with the per-master transfer counts of the S7 benches <= 2,612 MB/s on WL-12 [S2] | S7 |
| VP-041 | DRAM peak bandwidth from the PHY timing | BLK-ddr | REQ-MEM-002 | analysis | 1,866 MT/s x 2 bytes >= 3,732 MB/s from the signed-off PHY and IO timing [S2] | S9 |
| VP-042 | Structural CDC check of the whole design | BLK-clkrst | REQ-CLK-003 | analysis | 45 of 45 crossing rows recognised by the CDC tool; 0 unwaived violations; every asynchronous input synchronised [S4] | S7 |
| VP-043 | Standby entry and exit with IO retention of CKE and RESET_n (power-aware) | BLK-ddr-io | REQ-PWR-003, REQ-PERF-013 | simulation | 100 % of Standby entries and exits keep CKE low and RESET_n high while PD_SOC is off; the DRAM model's contents intact after resume | S7 |
| VP-044 | Pre-silicon package power on WL-12 | BLK-aon | REQ-PWR-001 | analysis | gate-level power of the WL-12 activity on the signed-off netlist plus the DRAM model <= 1,000 mW average [S2] | S9 |

## 3. Coverage of requirements

Every testable `Must` requirement (Verification `Test`, `Simulation`, `Demonstration` or `Inspection`) has at least one row, every `Must` requirement verified by `Analysis` has an `analysis` row (REQ-PERF-005 VP-002, REQ-MEM-003 VP-040, REQ-MEM-002 VP-041), and every `BLK-` block of SMARTCAMERASOC-AP-ARCHITECTURE-SPEC has at least one row; `npu-trace allocation` lists them per requirement (`docs/architecture-and-plan/allocation.md`). REQ-PWR-001 is checked before silicon by VP-044 and on silicon by VP-018.

## Sources

- [S1] Project files `model/vectors/manifest.toml` and `docs/architecture-and-plan/architecture/golden-model.md` (SMARTCAMERASOC-AP-GOLDEN-MODEL, golden run RUN-05fb406876): 20 vector files of 19 functions; first vectors at reductions of 4,608, 2,304 and 2,048 terms and softmax rows of 400.
- [S2] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): the acceptance criteria quoted in the Coverage goal cells (20 and 30 frames/s, 1.0 TOPS, 500 MHz, 245 MPixel/s, 30 frames/s and 60 s, 4 lanes at 1.5 Gbit/s, 2,612 and 3,732 MB/s, 1,866 MT/s, 1,000 mW at 25 °C, 24 MHz and 32.768 kHz, 100 Mbit/s, NIST SP 800-22, 20,000 cycles, 10 MHz, 97 % of FP32, FAR 52.204-25 supplier declarations); DP-02's 500 MHz clock from SMARTCAMERASOC-AP-DESIGN-SPACE.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/register-map.md` (SMARTCAMERASOC-AP-REGISTER-MAP): 138 registers.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/clock-reset.md` (SMARTCAMERASOC-AP-CLOCK-RESET): 45 crossing rows.

## Assumptions

- [A1] Open tools: cocotb with Verilator for simulation, SymbiYosys for formal, an FPGA board large enough for the CPU and the media path at reduced clocks for S11; the production-speed media path is checked on silicon; the structural CDC check and the gate-level power analysis need tools of the deferred commercial track or an open equivalent chosen in S7.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First verification plan: 37 items covering all 16 blocks and every testable Must requirement |
| 0.2 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
| 0.3 | 2026-12-17 | dv-engineer | Review round 2: DP-02 at 500 MHz; golden vectors of every data-transforming mode (UINT8 operands, UINT16 softmax and attention-value product, element-wise, upsample, concat, average pooling) at production sizes (RUN-b4fe6750a1); analysis rows for REQ-MEM-002, REQ-MEM-003, REQ-CLK-002 and pre-silicon package power; structural CDC check; Standby IO retention on BLK-ddr-io; pilot SPI on BLK-pilot-io; 138 registers |
| 0.4 | 2026-12-17 | dv-engineer | Golden-run citations moved to the re-recorded golden run RUN-05fb406876 (replaces RUN-b4fe6750a1 after a ruff format and lint clean-up of `model/` with no behaviour change; identical results); power-aware simulation item no longer mentions UPF hand edits, since `upf_draft.py` now drafts the PMIC-switched rail (SMARTCAMERASOC-AP-POWER-INTENT); no other change |
