# Verification plan: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-VERIFICATION-PLAN | 0.2 | Draft | 2026-12-16 | dv-engineer |

**Inputs:** SMARTCAMERASOC-PR-SRS (testable `Must` requirements), SMARTCAMERASOC-AP-MICROARCH-SPEC, SMARTCAMERASOC-AP-REGISTER-MAP, SMARTCAMERASOC-AP-CLOCK-RESET, SMARTCAMERASOC-AP-POWER-INTENT, the golden model and its vectors (`model/vectors/`, golden run RUN-deff6df7e2)

## 1. Strategy

- **Block benches (S7).** cocotb benches on Verilator per block [A1]; every datapath bench replays the golden model's vector files bit for bit (`model/vectors/*.jsonl`) and adds constrained-random stimulus checked against the golden functions [S1].
- **Formal (S7).** SymbiYosys properties for the register files, the NPU buffer arbiter, the debug lock and every clock-domain crossing of SMARTCAMERASOC-AP-CLOCK-RESET (FIFO order and no loss, handshake data stability, pulse capture).
- **Power-aware simulation (S7).** The UPF draft `constraints/upf/top.upf` with isolation and reset checks for every sequence of SMARTCAMERASOC-AP-POWER-INTENT.
- **System emulation and FPGA (S9, S11).** Whole-network cycle counts for WL-01 and WL-03 on the NPU RTL; Linux, the camera pipeline and the interfaces on an FPGA prototype.
- **Silicon (S14).** The pilot's bit-exact check on the Tiny Tapeout dev kit, and the production device's frame rates, power and interfaces on the reference board.
- **Reference.** The golden model is the only datapath reference; a mismatch is a bug in the RTL or an ECO on the golden model, never a waiver.

## 2. Verification items

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | Standard, pointwise and matrix-product modes of the systolic array, weight- and output-stationary | BLK-npu-array | REQ-NUM-001, REQ-PERF-001 | simulation | 100 % of the conv2d_i8 and gemm_i8 vectors bit-exact; every dataflow mode and kernel size covered | S7 |
| VP-002 | Peak compute: 1,024 MACs at 600 MHz after timing signoff [S2] | BLK-npu-array | REQ-PERF-005 | analysis | peak >= 1.0 TOPS from the signed-off clock and the MAC count | S9 |
| VP-003 | Requantisation, activation tables and max pooling | BLK-npu-ppu | REQ-NUM-001, REQ-SW-002 | simulation | 100 % of the requantize, silu_i8, hardswish_i8, sigmoid_i8 and maxpool2d_i8 vectors bit-exact | S7 |
| VP-004 | INT16 two-pass combine | BLK-npu-ppu | REQ-NUM-002 | simulation | 100 % of the conv2d_a16w8 vectors bit-exact | S7 |
| VP-005 | Quantised accuracy of the detectors through the golden model | BLK-npu-ppu | REQ-NUM-003 | simulation | mAP >= 97 % of FP32 on COCO val2017 for WL-02 and WL-04 [S2] | S7 |
| VP-006 | Depthwise convolution, softmax and element-wise kernels of the vector unit | BLK-npu-vector | REQ-SW-002, REQ-PERF-002 | simulation | 100 % of the depthwise_conv2d_i8 and softmax_i8 vectors bit-exact; every ELTWISE mode covered | S7 |
| VP-007 | NPU buffer arbiter and bank conflicts | BLK-npu-buffer | REQ-MEM-004 | formal | 100 % of the arbiter properties proven: no lost write, no starvation of any requester | S7 |
| VP-008 | Descriptor decode, version check, SYNC ordering and completion interrupt | BLK-npu-ctrl | REQ-SW-001, REQ-PERF-014 | simulation | 100 % of opcodes and error codes covered; a version mismatch sets IRQ_STATUS.VERSION_MISMATCH | S7 |
| VP-009 | WL-01 frame on the NPU RTL with no CPU fallback | BLK-npu-ctrl | REQ-PERF-001, REQ-SW-002 | emulation | YOLO11n frame bit-exact with the golden model; >= 20 frames/s at 600 MHz from the cycle count [S2]; 0 operators on the CPU | S9 |
| VP-010 | WL-03 frame rate with depthwise layers on the vector unit | BLK-npu-vector | REQ-PERF-002 | emulation | >= 30 frames/s at 600 MHz from the cycle count [S2], bit-exact | S9 |
| VP-011 | ISP at the WL-09 pixel rate with two-exposure HDR and 3D noise reduction | BLK-isp | REQ-PERF-006, REQ-PERF-007 | simulation | >= 245 MPixel/s accepted with every stage enabled over 60 frames, no FIFO overflow [S2] | S7 |
| VP-012 | H.265 main stream, H.264 sub-stream and JPEG concurrently | BLK-venc | REQ-PERF-008, REQ-PERF-010 | fpga | 30 frames/s main stream plus sub-stream and 1 JPEG/s with no dropped frame over 60 s [S2] | S11 |
| VP-013 | CSI-2 packet decoding, lane alignment and HDR virtual channels | BLK-csi-rx | REQ-IF-001, REQ-PERF-007 | simulation | 100 % of CSI-2 packet types and both HDR virtual channels covered; 0 errors over 60 frames | S7 |
| VP-014 | CSI-2 receiver on silicon with a 4MP sensor | BLK-csi-rx | REQ-IF-001 | silicon | pass: WL-09 input error-free for 60 s on 4 lanes at 1.5 Gbit/s per lane [S2] | S14 |
| VP-015 | Concurrent WL-12 pipeline and its DRAM traffic | BLK-noc | REQ-PERF-012, REQ-MEM-003 | emulation | all four workloads meet their targets together for 60 s; DRAM traffic <= 2,612 MB/s from BW_COUNT [S2] | S9 |
| VP-016 | Clock-domain crossings of the clock-reset table | BLK-noc | REQ-PERF-012 | formal | every CDC row proven (FIFO order and no loss, handshake stability, pulse capture); 0 unwaived CDC-lint findings | S7 |
| VP-017 | DDR3L controller with a DDR3L-1866 memory model, refresh and self-refresh | BLK-ddr | REQ-MEM-002, REQ-MEM-003 | simulation | 100 % of DRAM commands covered; peak >= 3,732 MB/s at 1,866 MT/s [S2] | S7 |
| VP-018 | Package power on WL-12 | BLK-aon | REQ-PWR-001 | silicon | <= 1,000 mW average over 60 s at 25 °C on typical silicon [S2] | S14 |
| VP-019 | Power-state transitions with isolation and resets (UPF-aware) | BLK-aon | REQ-PWR-002, REQ-PWR-003, REQ-PERF-013 | simulation | 100 % of the power-intent sequences pass with 0 isolation or reset violations | S7 |
| VP-020 | Reference clocks, PLL lock and the RTC in Off | BLK-clkrst | REQ-CLK-003 | simulation | pass: every PLL locks from the 24 MHz model; the RTC counts on 32.768 kHz with only PD_AON powered [S2] | S7 |
| VP-021 | Linux boot on the application core | BLK-cpu | REQ-PERF-015 | fpga | pass: Linux boots and runs the reference application | S11 |
| VP-022 | Ethernet RMII streaming | BLK-periph | REQ-IF-002 | fpga | pass: RTSP stream of WL-10 over a 100 Mbit/s link for 60 s [S2] | S11 |
| VP-023 | SDIO Wi-Fi host streaming | BLK-periph | REQ-IF-003 | fpga | pass: RTSP stream of WL-10 through an SDIO Wi-Fi module for 60 s [S2] | S11 |
| VP-024 | Quad SPI boot from SPI NOR and SPI NAND | BLK-periph | REQ-IF-006, REQ-SEC-001 | simulation | pass: secure boot from both flash models | S7 |
| VP-025 | Secure boot and anti-rollback | BLK-sec | REQ-SEC-001, REQ-SEC-005 | simulation | 100 % of unsigned, modified and rolled-back images rejected at every boot stage | S7 |
| VP-026 | AES, SHA-256 and the TRNG | BLK-sec | REQ-SEC-002, REQ-SEC-003 | simulation | 100 % of the NIST AES and SHA test vectors pass; TRNG health tests trip on injected faults | S7 |
| VP-027 | TRNG statistics on silicon | BLK-sec | REQ-SEC-003 | silicon | pass: NIST SP 800-22 statistical suite on 1 Gbit of output [S2] | S14 |
| VP-028 | OTP key isolation and debug lock | BLK-sec | REQ-SEC-004, REQ-SEC-006 | formal | all properties proven: non-secure reads of key OTP return 0; JTAG refused while locked without the token | S7 |
| VP-029 | JTAG TAP, boundary scan and core halt | BLK-dbg | REQ-DBG-001, REQ-SEC-006 | simulation | pass: IDCODE, BYPASS and EXTEST; the debug module halts the core when unlocked | S7 |
| VP-030 | Register reset values and access policies of every block | BLK-npu-ctrl | REQ-SW-001 | simulation | 100 % of the 59 registers of the register map checked for reset value and access policy [S3] | S7 |
| VP-031 | ONNX models compile and run without hand-written kernels | BLK-npu-ctrl | REQ-SW-001 | fpga | pass: WL-01, WL-03, WL-05 and WL-07 compile from ONNX and meet their WL targets | S11 |
| VP-032 | Pilot slice RTL: WL-14 layer and cycle count | BLK-npu-array | REQ-NUM-501, REQ-PERF-501 | simulation | 100 % of the conv_layer_i8 vectors bit-exact; one WL-14 layer <= 20,000 cycles [S2] | S7 |
| VP-033 | Pilot SPI commands and accumulator read-back at 10 MHz | BLK-npu-ctrl | REQ-IF-501, REQ-DBG-501 | simulation | 100 % of the five pilot SPI commands at 10 MHz; every accumulator bank readable [S2] | S7 |
| VP-034 | Pilot SRAM macro | BLK-npu-buffer | REQ-MEM-501 | silicon | pass: march C- over the 1024 x 16 macro through the SPI port | S14 |
| VP-035 | Pilot bit-exact WL-14 on silicon | BLK-npu-ppu | REQ-NUM-501 | silicon | 100 % of output bytes equal to the golden model on the WL-14 vector [S2] | S14 |
| VP-036 | Production frame rates and accuracy on silicon | BLK-npu-ctrl | REQ-PERF-001, REQ-PERF-002, REQ-NUM-003 | silicon | >= 20 and >= 30 frames/s on WL-01 and WL-03; mAP >= 97 % of FP32 on WL-02 and WL-04 [S2] | S14 |
| VP-037 | Concurrent pipeline on silicon | BLK-isp | REQ-PERF-012, REQ-PERF-006, REQ-PERF-008 | silicon | pass: WL-12 for 60 s at 25 °C with every target met | S14 |
| VP-038 | Supply-chain declarations under FAR 52.204-25 | BLK-sec | REQ-PROC-002 | inspection | pass: signed supplier declarations for every die, IP block, package and test step [S2] | S13 |

## 3. Coverage of requirements

Every testable `Must` requirement (Verification `Test`, `Simulation`, `Demonstration` or `Inspection`) has at least one row, and every `BLK-` block of SMARTCAMERASOC-AP-ARCHITECTURE-SPEC has at least one row; `npu-trace allocation` lists them per requirement (`docs/architecture-and-plan/allocation.md`).

## Sources

- [S1] Project files `model/vectors/manifest.toml` and `docs/architecture-and-plan/architecture/golden-model.md` (SMARTCAMERASOC-AP-GOLDEN-MODEL, golden run RUN-deff6df7e2).
- [S2] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): the acceptance criteria quoted in the Coverage goal cells (20 and 30 frames/s, 1.0 TOPS, 245 MPixel/s, 30 frames/s and 60 s, 4 lanes at 1.5 Gbit/s, 2,612 and 3,732 MB/s, 1,000 mW at 25 °C, 24 MHz and 32.768 kHz, 100 Mbit/s, NIST SP 800-22, 20,000 cycles, 10 MHz, 97 % of FP32, FAR 52.204-25 supplier declarations); DP-03's 600 MHz clock from SMARTCAMERASOC-AP-DESIGN-SPACE.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/register-map.md` (SMARTCAMERASOC-AP-REGISTER-MAP): 59 registers.

## Assumptions

- [A1] Open tools: cocotb with Verilator for simulation, SymbiYosys for formal, an FPGA board large enough for the CPU and the media path at reduced clocks for S11; the production-speed media path is checked on silicon.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First verification plan: 37 items covering all 16 blocks and every testable Must requirement |
| 0.2 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
