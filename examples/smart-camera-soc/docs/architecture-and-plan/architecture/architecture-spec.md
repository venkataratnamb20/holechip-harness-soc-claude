# SCS-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-ARCHITECTURE-SPEC | 0.1 | Draft | 2026-12-16 | chief-architect |

**Selected design point:** DP-03 — CAND-02, a 32 x 32 INT8 weight- or output-stationary systolic array at 600 MHz with a vector unit, fused post-processing and a 512 KiB buffer (SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION, ADR-0006, RUN-d5c4f4eff1).
**Pilot:** the WL-14 slice on TTIHP27a (IHP SG13G2) is a 16-MAC instance of the same PE, post-processing and control, with one 2 KiB SRAM macro (DP-07, RUN-f6f7d31e92).

## 1. Overview

SCS-1 is a camera SoC: one 4-lane MIPI CSI-2 sensor feeds an ISP; the ISP writes frames to the in-package DDR3L; the encoder makes the H.265 main stream, the H.264 sub-stream and JPEG snapshots; a scaler in the ISP makes the 640 x 640 NPU input; the NPU detects persons and vehicles; one RV64GC core runs Linux, 3A, rate control, NMS, tracking and the network stack [S1][S2]. The NPU has five blocks: the systolic array (`BLK-npu-array`), the post-processing unit (`BLK-npu-ppu`), the vector unit (`BLK-npu-vector`), the buffer (`BLK-npu-buffer`) and the command processor with its DMA (`BLK-npu-ctrl`). The pilot slice instantiates `BLK-npu-array` (16 MACs), `BLK-npu-ppu` (requantisation and ReLU), `BLK-npu-buffer` (one 2 KiB macro) and `BLK-npu-ctrl` (SPI slave and sequencer) [S3].

## 2. Block diagram

```mermaid
flowchart LR
  SENSOR([4MP sensor]) --> CSI[BLK-csi-rx]
  CSI --> ISP[BLK-isp]
  subgraph NPU[NPU, clk_npu 600 MHz]
    CTRL[BLK-npu-ctrl] --> BUF[BLK-npu-buffer]
    BUF --> ARR[BLK-npu-array]
    ARR --> PPU[BLK-npu-ppu]
    PPU --> BUF
    BUF <--> VEC[BLK-npu-vector]
  end
  ISP <--> NOC[BLK-noc]
  VENC[BLK-venc] <--> NOC
  CTRL <--> NOC
  CPU[BLK-cpu] <--> NOC
  PER[BLK-periph] <--> NOC
  SEC[BLK-sec] <--> NOC
  NOC <--> DDR[BLK-ddr]
  DDR <--> DRAM[(2 Gb DDR3L x16 in package)]
  CLK[BLK-clkrst] -.-> NOC
  AON[BLK-aon] -.-> CLK
  DBG[BLK-dbg] -.-> CPU
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-npu-array | NPU systolic array | 32 x 32 INT8 MACs, weight- or output-stationary per layer, INT32 accumulators (pilot: 16 MACs, INT24); INT16 activations in two passes (RUN-d5c4f4eff1, DP-07) | Operand ports from BLK-npu-buffer; partial-sum port to BLK-npu-ppu | REQ-PERF-001, REQ-PERF-005, REQ-NUM-001, REQ-NUM-002, REQ-CLK-002, REQ-PERF-501 |
| BLK-npu-ppu | NPU post-processing unit | Per-channel requantisation, ReLU, SiLU, hardswish and sigmoid tables, max pooling, INT16 two-pass combine (40-bit) (SMARTCAMERASOC-AP-NUMERICS) | Partial sums from BLK-npu-array; results to BLK-npu-buffer | REQ-NUM-001, REQ-NUM-002, REQ-SW-002, REQ-NUM-501 |
| BLK-npu-vector | NPU vector unit | 512-bit SIMD (64 INT8 MACs per cycle) with 32 KiB local memory: depthwise convolution, softmax, attention products, element-wise add and multiply, upsample, concat, distribution focal loss [A1][A5] | Read and write ports on BLK-npu-buffer; command queue from BLK-npu-ctrl | REQ-SW-002, REQ-PERF-002, REQ-PERF-004 |
| BLK-npu-buffer | NPU buffer | 512 KiB banked SRAM: 416 KiB scratchpad for weights and activations, 64 KiB accumulator store, 32 KiB vector local memory; layer fusion keeps activations on chip (pilot: one 2 KiB macro) [S2][A1] | Eight 128-bit banks to BLK-npu-array, BLK-npu-ppu, BLK-npu-vector and BLK-npu-ctrl | REQ-MEM-004, REQ-MEM-501, REQ-PERF-001 |
| BLK-npu-ctrl | NPU command processor and DMA | Fetches descriptor jobs, runs load, compute and store queues with dependency tokens, DMA with weight decompression, completion interrupt; pilot: SPI slave, sequencer and debug read-out | 128-bit AXI4 manager on BLK-noc (clk_noc), AXI4-Lite registers, interrupt to BLK-cpu; pilot SPI pins | REQ-MEM-003, REQ-PERF-014, REQ-SW-001, REQ-IF-501, REQ-DBG-501, REQ-CLK-501 |
| BLK-isp | Image signal processor | Black level, two-exposure HDR merge, demosaic, 3D noise reduction, tone mapping, colour, scaler for the sub-stream and the 640 x 640 NPU input; 2 pixels per clock at 150 MHz [A3] | Pixel stream from BLK-csi-rx; AXI4 manager on BLK-noc; registers | REQ-PERF-006, REQ-PERF-007, REQ-PERF-012 |
| BLK-venc | Video encoder | H.265 Main and H.264 High encoding of the main stream and the sub-stream, JPEG snapshots, CBR and VBR rate control hardware; 1 pixel per clock at 200 MHz [A3] | AXI4 manager on BLK-noc; registers | REQ-PERF-008, REQ-PERF-009, REQ-PERF-010, REQ-PERF-011 |
| BLK-csi-rx | MIPI CSI-2 receiver | 4-lane D-PHY v1.2 receiver at up to 1.5 Gbit/s per lane [S1], CSI-2 protocol layer, line-interleaved HDR virtual channels | D-PHY pins; pixel stream to BLK-isp | REQ-IF-001, REQ-PERF-007 |
| BLK-cpu | Application core | One RV64GC core with an MMU at 1.0 GHz, 32 KiB instruction and 32 KiB data L1, 128 KiB L2 [S2]; runs Linux, 3A, rate control, NMS and tracking | 64-bit AXI4 manager on BLK-noc; interrupts | REQ-PERF-015, REQ-CLK-001, REQ-PERF-014 |
| BLK-ddr | DDR3L controller and PHY | DDR3L-1866 x16 controller with self-refresh and power-down, PHY to the in-package 2 Gb die | AXI4 subordinate on BLK-noc; DDR3L pins in the package | REQ-MEM-001, REQ-MEM-002, REQ-MEM-003, REQ-PWR-003 |
| BLK-noc | System interconnect | AXI4 crossbar at 500 MHz [A2] with QoS for the ISP and encoder real-time traffic; AXI4-Lite and APB register bridges | Manager and subordinate ports of every block | REQ-PERF-012, REQ-MEM-003 |
| BLK-periph | Peripherals | 10/100 Ethernet MAC (RMII), SDIO 3.0 host, USB 2.0 dual-role, SD host, quad SPI boot flash, I2S and 2-channel PDM, 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO [S1] | Pins; APB and AXI4 on BLK-noc | REQ-IF-002, REQ-IF-003, REQ-IF-004, REQ-IF-005, REQ-IF-006, REQ-IF-007, REQ-IF-008 |
| BLK-sec | Security subsystem | Boot ROM with ECDSA P-256 and SHA-256 verification, AES-128 and AES-256, SHA-256, TRNG, 8 kbit OTP [S1], anti-rollback counter, debug-lock control | AXI4 subordinate and manager on BLK-noc; OTP | REQ-SEC-001, REQ-SEC-002, REQ-SEC-003, REQ-SEC-004, REQ-SEC-005, REQ-SEC-006 |
| BLK-aon | Always-on domain | RTC on the 32.768 kHz crystal, wake logic for GPIO, Wi-Fi host-wake and RTC alarm, power controller and PMIC enables, 32 KiB retained SRAM [S2] | Wake GPIOs; PMIC enables; APB on BLK-noc | REQ-MEM-005, REQ-PWR-002, REQ-PWR-003, REQ-PWR-004, REQ-PWR-005, REQ-PERF-013 |
| BLK-clkrst | Clock and reset generation | 24 MHz crystal oscillator [S1], PLLs for the CPU, NPU, interconnect, DDR, ISP and encoder clocks, clock gates, reset sequencing | Crystal pins; clocks and resets to every block | REQ-CLK-003, REQ-CLK-001, REQ-CLK-002 |
| BLK-dbg | Debug | IEEE 1149.1 JTAG TAP and RISC-V debug module, boundary scan, UART console mux; gated by the debug lock of BLK-sec | JTAG pins; debug bus to BLK-cpu | REQ-DBG-001, REQ-SEC-006 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L1 NPU scratchpad | BLK-npu-buffer | 416 | 76.8 | Weight tiles in flight, activations of fused layer groups, skip connections [S2][A1] | REQ-MEM-004, REQ-PERF-001 |
| L1 NPU accumulator store | BLK-npu-buffer | 64 | 76.8 | INT32 partial sums of output-stationary tiles and INT16 two-pass results [S2][A1] | REQ-MEM-004, REQ-NUM-001 |
| L1 vector local memory | BLK-npu-vector | 32 | 38.4 | Softmax rows, depthwise line buffers, attention tiles [S2][A1] | REQ-MEM-004, REQ-SW-002 |
| ISP line buffers | BLK-isp | 96 | 2.4 | Demosaic, HDR merge and 3D noise reduction line buffers [S2][A5] | REQ-PERF-006 |
| Encoder buffers | BLK-venc | 64 | 1.6 | Coding-tree rows, reference-window cache [S2][A5] | REQ-PERF-008 |
| CPU L1 and L2 | BLK-cpu | 192 | 16 | Instructions and data of Linux and the camera application [S2][A5] | REQ-PERF-015 |
| Always-on SRAM | BLK-aon | 32 | 0.1 | Wake context retained in standby and off [S2][A5] | REQ-MEM-005 |
| DRAM | — | 262144 | 3.732 | Frames, references, NPU weights and spill, Linux; 2.612 GB/s sustained cap [S1][S5] | REQ-MEM-001, REQ-MEM-002, REQ-MEM-003 |

On-chip SRAM totals 512 + 96 + 64 + 192 + 32 = 896 KiB, the PPA budget's allocation under its 1,024 KiB cap [S2]. The NPU buffer bandwidth is eight 16-byte banks at 600 MHz; the array draws 32 activation bytes and writes 32 results per cycle (19.2 GB/s each way), the vector unit 64 bytes per cycle at most, and the DMA 2.612 GB/s, so 76.8 GB/s covers the peak demand with arbitration headroom [A1]. The vector local memory has two 32-byte ports at 600 MHz (38.4 GB/s) [A1].

## 5. Hardware and software partition

| Function | Partition | Block | Rationale |
| --- | --- | --- | --- |
| Standard and pointwise convolution, attention matrix products | HW | BLK-npu-array | 6.42 of 6.5 GOP per WL-01 frame (RUN-22631e5813) |
| Requantisation, ReLU, SiLU, hardswish, sigmoid, max pooling | HW | BLK-npu-ppu | Fused on the array output so activations never leave the NPU (REQ-SW-002) |
| Depthwise convolution, softmax, element-wise operations, upsample, concat | HW | BLK-npu-vector | Programmable kernels cover operators the array handles poorly or not at all (REQ-SW-002, REQ-PERF-002) |
| Vector-unit kernels (softmax, depthwise, distribution focal loss) | FW | BLK-npu-vector | Microcode in the vector local memory, versioned with the descriptor format |
| Job scheduling, DMA, weight decompression | HW | BLK-npu-ctrl | The CPU issues one job per frame and is free during inference (TECH-09) |
| Layer fusion, tiling and command-stream generation | Host | — | Offline compiler from ONNX opset 13 or later (REQ-SW-001) [S1] |
| Box decoding and non-maximum suppression, tracking, counting | SW | BLK-cpu | Post-processing outside the network graph; excluded from the frames/s metric of WL-01 [S1] |
| ISP pipeline and scaling | HW | BLK-isp | 245 MPixel/s fixed-function datapath (REQ-PERF-006) [S1] |
| Auto exposure, white balance and focus (3A) | FW | BLK-cpu | Statistics from the ISP, control loop on the CPU |
| Video and JPEG encoding | HW | BLK-venc | Real-time 4MP at 30 frames/s plus sub-stream [S1] |
| Encoder rate control | FW | BLK-cpu | Per-frame QP decisions from hardware statistics |
| Secure boot verification | FW | BLK-sec | Boot ROM code with hardware ECDSA and SHA-256 |
| Power-state sequencing | FW | BLK-aon | Wake, PMIC and DRAM self-refresh sequencing |
| Pilot vector load, start and read-back | Host | — | The Tiny Tapeout dev kit drives the SPI port (REQ-IF-501) |

## 6. Interconnect and interfaces

- **Topology.** One AXI4 crossbar (`BLK-noc`) at 500 MHz with five managers (NPU, ISP, encoder, CPU, security DMA) and one DRAM subordinate; a crossbar suffices for five managers, as in REF-sg2002's class of camera SoC [S4]. QoS gives the ISP and the encoder priority, because a late frame breaks REQ-PERF-008 while the NPU tolerates jitter within its 50 ms frame budget.
- **Memory path.** The DDR3L port must carry 3.732 GB/s peak; a 128-bit AXI port at 500 MHz carries 8.0 GB/s, 2.1 times that [S5][A2].
- **NPU port.** `BLK-npu-ctrl`'s 128-bit AXI4 manager runs on the 500 MHz interconnect clock as SMARTCAMERASOC-PR-INTERFACES specifies (8,000 MB/s peak); the NPU core runs at 600 MHz behind an asynchronous FIFO, so the frozen interface stays unchanged [S5].
- **Fixed-function throughput** (not modelled by the engine, SMARTCAMERASOC-AP-PERFORMANCE-MODEL section 4): the ISP at 2 pixels per clock and 150 MHz accepts 300 MPixel/s against the 245.1 MPixel/s of WL-09, 22 % headroom; the encoder at 1 pixel per clock and 200 MHz encodes 200 MPixel/s against 2688 x 1520 x 30 = 122.6 MPixel/s of main stream, 6.9 MPixel/s of sub-stream and 4.1 MPixel/s of JPEG (133.6 MPixel/s), 50 % headroom [S1][A3].
- **Camera link.** 2.94 Gbit/s of two-exposure RAW before blanking fits the 4 lanes x 1.5 Gbit/s = 6 Gbit/s of REQ-IF-001 [S1].
- **Host and boot.** Weights and the command stream of WL-01 (2.6 MB) load from quad SPI flash at up to 100 MHz x 4 bits = 50 MB/s in about 52 ms at boot, then stay in DRAM [S5][A4].
- **Pilot.** The slice's SPI slave on the tile pins carries 7,296 bytes per WL-14 layer in 5.84 ms at 10 MHz (RUN-f6f7d31e92).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): the REQ- rows cited in the tables; section 5 sizing (camera link 2.94 Gbit/s, 4 lanes x 1.5 Gbit/s); WL-01 metric excludes pre- and post-processing.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): SRAM capacity tree (NPU 512, ISP 96, encoder 64, L2 128, L1 64, always-on 32 KiB of 1,024 KiB), production logic and power leaves, pilot area leaves.
- [S3] Project file `docs/product-research/concept/workload-catalogue.md` (SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE): WL-14 pilot slice.
- [S4] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): REF-sg2002, REF-gemmini, REF-coral-npu, REF-ethos-u55, REF-vta.
- [S5] Project file `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): NPU DMA port AXI4 128-bit at 500 MHz, 8,000 MB/s; DDR3L x16 at 1,866 MT/s, 3,732 MB/s; quad SPI up to 100 MHz.

## Assumptions

- [A1] NPU buffer organisation chosen by the chief architect: eight banks of 16 bytes at 600 MHz (76.8 GB/s); vector local memory with two 32-byte ports (38.4 GB/s); peak demand 19.2 GB/s in plus 19.2 GB/s out for the array, up to 38.4 GB/s for the vector unit, and 2.612 GB/s of DMA.
- [A2] Interconnect at 500 MHz with 128-bit data paths; 16 bytes x 500 MHz = 8.0 GB/s per port.
- [A3] Fixed-function datapath rates chosen by the chief architect: ISP 2 pixels per clock at 150 MHz; encoder 1 pixel per clock at 200 MHz; the clocks are confirmed by the 22 nm library in S5 and S10.
- [A4] Quad SPI flash read at 100 MHz on 4 data lines, 50 MB/s; 2.6 MB of WL-01 weights take about 52 ms.
- [A5] On-chip bandwidths of the non-NPU memories, chief-architect estimates: ISP line buffers 4 accesses of 2 pixels x 2 bytes at 150 MHz (2.4 GB/s); encoder buffers 8 bytes at 200 MHz (1.6 GB/s); CPU L1 16 bytes per cycle at 1 GHz (16 GB/s); always-on SRAM 4 bytes at 25 MHz on its APB port (0.1 GB/s). The vector unit's 64 INT8 MACs per cycle are not counted in the 1.229 TOPS peak of DP-03.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First architecture spec for CAND-02 at DP-03: 16 blocks, memory hierarchy, partition, interconnect and fixed-function sizing |
