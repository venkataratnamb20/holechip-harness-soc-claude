# SCS-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-ARCHITECTURE-SPEC | 0.2 | Draft | 2026-12-17 | chief-architect |

**Selected design point:** DP-02 — CAND-02, a 32 x 32 INT8 weight-stationary systolic array at the frozen 500 MHz with a 32-lane vector unit, fused post-processing and a 512 KiB buffer (SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION, ADR-0006, ADR-0009, ADR-0010, RUN-e15112b943).
**Pilot:** the WL-14 slice on TTIHP27a (IHP SG13G2) is a 16-MAC output-stationary instance of the same multiplier, post-processing and control, with one 2 KiB SRAM macro (DP-07, RUN-9ecae4f30e).
**Review:** chief-architect, 2026-12-17: this specification, the selection (ADR-0006), the operating point and DRAM traffic (ADR-0009) and the datapath (ADR-0010) reviewed against the independent review of 2026-12-16 and the KPIs of RUN-45f2714edb.

## 1. Overview

SCS-1 is a camera SoC: one 4-lane MIPI CSI-2 sensor feeds an ISP; the ISP writes its main YUV frame and, from the same pass, the 640 x 360 sub-stream frame and the 640 x 640 RGB NPU input to the in-package DDR3L, and filters its 3D noise reduction against the previous main frame (ADR-0009); the encoder makes the H.265 main stream, the H.264 sub-stream and JPEG snapshots; the NPU detects persons and vehicles; one RV64GC core runs Linux, 3A, rate control, NMS, tracking and the network stack [S1][S2]. The NPU has five blocks: the systolic array (`BLK-npu-array`), the post-processing unit (`BLK-npu-ppu`), the vector unit (`BLK-npu-vector`), the buffer (`BLK-npu-buffer`) and the command processor with its DMA (`BLK-npu-ctrl`). The pilot slice instantiates `BLK-npu-array` (16 MACs), `BLK-npu-ppu` (requantisation and ReLU), `BLK-npu-buffer` (one 2 KiB macro) and `BLK-npu-ctrl` (sequencer and read-out), and adds one pilot-only block, `BLK-pilot-io`: the SPI slave, the pin synchronisers and the scan-mode entry on the tile pins [S3].

## 2. Block diagram

```mermaid
flowchart LR
  SENSOR([4MP sensor]) --> CSI[BLK-csi-rx]
  CSI --> ISP[BLK-isp]
  subgraph NPU[NPU, clk_npu 500 MHz]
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
  DDR <--> DDRIO[BLK-ddr-io]
  DDRIO <--> DRAM[(2 Gb DDR3L x16 in package)]
  CLK[BLK-clkrst] -.-> NOC
  AON[BLK-aon] -.-> CLK
  DBG[BLK-dbg] -.-> CPU
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-npu-array | NPU systolic array | 32 x 32 weight-stationary PEs with double-buffered INT8 weights and a 9-bit activation input (INT8 and UINT8 operands), 22-bit partial sums per 32-row column, 32 INT32 accumulator lanes at the array's foot; INT16 activations and the UINT16 attention-value product in two passes (pilot: 16 output-stationary MACs, INT24) (RUN-e15112b943, DP-07, ADR-0010) | Operand ports from BLK-npu-buffer; partial-sum port to BLK-npu-ppu | REQ-PERF-001, REQ-PERF-005, REQ-NUM-001, REQ-NUM-002, REQ-CLK-002, REQ-PERF-501 |
| BLK-npu-ppu | NPU post-processing unit | 16 lanes of per-channel requantisation, ReLU, SiLU, hardswish and sigmoid tables, max pooling, two-pass combine (40-bit) (SMARTCAMERASOC-AP-NUMERICS) | Partial sums from BLK-npu-array; results to BLK-npu-buffer | REQ-NUM-001, REQ-NUM-002, REQ-SW-002, REQ-NUM-501 |
| BLK-npu-vector | NPU vector unit | 256-bit SIMD (32 INT8 MACs per cycle) with 32 KiB local memory: depthwise convolution, softmax (UINT8 and UINT16), element-wise add and multiply, upsample, concat, global average pooling, distribution focal loss [A1][A5] | Read and write ports on BLK-npu-buffer; command queue from BLK-npu-ctrl | REQ-SW-002, REQ-PERF-002, REQ-PERF-004 |
| BLK-npu-buffer | NPU buffer | 512 KiB SRAM: 416 KiB scratchpad in eight 32-byte banks, 64 KiB accumulator store in eight two-port 32-byte banks, 32 KiB vector local memory; layer fusion keeps activations on chip (pilot: one 2 KiB macro) [S2][A1] | Bank ports to BLK-npu-array, BLK-npu-ppu, BLK-npu-vector and BLK-npu-ctrl | REQ-MEM-004, REQ-MEM-501, REQ-PERF-001 |
| BLK-npu-ctrl | NPU command processor and DMA | Fetches descriptor jobs, runs load, compute and store queues with dependency tokens, plain-copy DMA, completion interrupt; pilot: the command sequencer and the accumulator read-out | 128-bit AXI4 manager on BLK-noc (clk_noc), AXI4-Lite registers, interrupt to BLK-cpu; pilot: byte stream from BLK-pilot-io | REQ-MEM-003, REQ-PERF-014, REQ-SW-001, REQ-DBG-501, REQ-CLK-501 |
| BLK-pilot-io | Pilot host interface | Pilot only: SPI mode 0 slave on the tile pins (clk_spi, up to 10 MHz), two-flop synchronisers of the start and debug-select pins, the byte handshake into clk_pilot, the tile clock and reset fan-out, and the scan-mode entry (start held high at reset release, ADR-0008) | Tiny Tapeout tile pins; byte stream to BLK-npu-ctrl | REQ-IF-501, REQ-DBG-501 |
| BLK-isp | Image signal processor | Black level, two-exposure HDR merge, demosaic, 3D noise reduction in the YUV domain against the previous output frame, tone mapping, colour, and a three-output scaler (main frame, 640 x 360 sub-stream, 640 x 640 RGB NPU input) in one pass; 2 pixels per clock at 150 MHz [A3] | Pixel stream from BLK-csi-rx; AXI4 manager on BLK-noc; registers; interrupt | REQ-PERF-006, REQ-PERF-007, REQ-PERF-012 |
| BLK-venc | Video encoder | H.265 Main and H.264 High encoding of the main stream and the sub-stream, JPEG snapshots, CBR and VBR rate control hardware; 1 pixel per clock at 200 MHz [A3] | AXI4 manager on BLK-noc; registers; interrupt | REQ-PERF-008, REQ-PERF-009, REQ-PERF-010, REQ-PERF-011 |
| BLK-csi-rx | MIPI CSI-2 receiver | 4-lane D-PHY v1.2 receiver at up to 1.5 Gbit/s per lane [S1], CSI-2 protocol layer, line-interleaved HDR virtual channels | D-PHY pins; pixel stream to BLK-isp | REQ-IF-001, REQ-PERF-007 |
| BLK-cpu | Application core | One RV64GC core with an MMU at 1.0 GHz, 32 KiB instruction and 32 KiB data L1, 128 KiB L2 [S2]; runs Linux, the boot ROM code, 3A, rate control, NMS and tracking | 64-bit AXI4 manager on BLK-noc; interrupts | REQ-PERF-015, REQ-CLK-001, REQ-PERF-014 |
| BLK-ddr | DDR3L controller and PHY logic | DDR3L-1866 x16 controller with self-refresh and power-down, and the PHY's core-side logic (delay lines, read and write training, ZQ calibration control) on the core rail | AXI4 subordinate on BLK-noc; pad-side bus to BLK-ddr-io | REQ-MEM-001, REQ-MEM-002, REQ-MEM-003, REQ-PWR-003 |
| BLK-ddr-io | DDR3L IO ring | SSTL-135 drivers and receivers with on-die termination and the ZQ comparator for the in-package 2 Gb die, on the DRAM rail that stays powered in Standby; IO-retention latches on its CKE and RESET_n inputs hold CKE low and RESET_n high while PD_SOC is off (SMARTCAMERASOC-AP-POWER-INTENT) | Pad-side bus from BLK-ddr; DDR3L pins in the package | REQ-MEM-001, REQ-MEM-002, REQ-PWR-003 |
| BLK-noc | System interconnect | AXI4 crossbar at 500 MHz [A2] with six managers, QoS for the ISP and encoder real-time traffic and width converters for the 64-bit managers; AXI4-Lite and APB register bridges | Manager and subordinate ports of every block | REQ-PERF-012, REQ-MEM-003 |
| BLK-periph | Peripherals | 10/100 Ethernet MAC (RMII), SDIO 3.0 host, USB 2.0 dual-role, SD host, quad SPI boot flash, I2S and 2-channel PDM, 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO [S1] | Pins; APB and AXI4 on BLK-noc | REQ-IF-002, REQ-IF-003, REQ-IF-004, REQ-IF-005, REQ-IF-006, REQ-IF-007, REQ-IF-008 |
| BLK-sec | Security subsystem | Boot ROM, ECDSA P-256 and SHA-256 verification engines, AES-128 and AES-256, SHA-256, TRNG, 8 kbit OTP [S1], anti-rollback counter, debug-lock control, security DMA | AXI4 subordinate (boot ROM, key-protected crypto data) and AXI4 manager (security DMA) on BLK-noc; registers; OTP | REQ-SEC-001, REQ-SEC-002, REQ-SEC-003, REQ-SEC-004, REQ-SEC-005, REQ-SEC-006 |
| BLK-aon | Always-on domain | RTC on the 32.768 kHz crystal, wake logic for GPIO, Wi-Fi host-wake and RTC alarm, a hardware power-state sequencer (PMIC enables, power switches, isolation, IO retention, resets), 32 KiB retained SRAM [S2] | Wake GPIOs; PMIC enables; APB on BLK-noc | REQ-MEM-005, REQ-PWR-002, REQ-PWR-003, REQ-PWR-004, REQ-PWR-005, REQ-PERF-013 |
| BLK-clkrst | Clock and reset generation | 24 MHz crystal oscillator [S1], PLLs for the CPU, NPU, interconnect, DDR, ISP and encoder clocks, clock gates, reset sequencing | Crystal pins; clocks and resets to every block | REQ-CLK-003, REQ-CLK-001, REQ-CLK-002 |
| BLK-dbg | Debug | IEEE 1149.1 JTAG TAP and RISC-V debug module, boundary scan, UART console mux; gated by the debug lock of BLK-sec | JTAG pins; debug bus to BLK-cpu | REQ-DBG-001, REQ-SEC-006 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L1 NPU scratchpad | BLK-npu-buffer | 416 | 128 | Weight tiles in flight, activations of fused layer groups, skip connections [S2][A1] | REQ-MEM-004, REQ-PERF-001 |
| L1 NPU accumulator store | BLK-npu-buffer | 64 | 128 | INT32 partial sums of reductions longer than 32 rows and two-pass results [S2][A1] | REQ-MEM-004, REQ-NUM-001 |
| L1 vector local memory | BLK-npu-vector | 32 | 32 | Softmax rows, depthwise line buffers, attention tiles [S2][A1] | REQ-MEM-004, REQ-SW-002 |
| ISP line buffers | BLK-isp | 96 | 2.4 | Demosaic, HDR merge, noise-reduction and scaler line buffers [S2][A5] | REQ-PERF-006 |
| Encoder buffers | BLK-venc | 64 | 1.6 | Coding-tree rows, reference-window cache [S2][A5] | REQ-PERF-008 |
| CPU L1 and L2 | BLK-cpu | 192 | 16 | Instructions and data of Linux and the camera application [S2][A5] | REQ-PERF-015 |
| Always-on SRAM | BLK-aon | 32 | 0.1 | Wake context retained in standby and off [S2][A5] | REQ-MEM-005 |
| DRAM | — | 262144 | 3.732 | Frames, references, NPU weights and spill, Linux; 2.612 GB/s sustained cap [S1][S5] | REQ-MEM-001, REQ-MEM-002, REQ-MEM-003 |

On-chip SRAM totals 512 + 96 + 64 + 192 + 32 = 896 KiB, the PPA budget's allocation under its 1,024 KiB cap [S2].

**NPU buffer bandwidth at 500 MHz** [A1]:

- Scratchpad [A1]: eight 32-byte banks, 256 bytes per cycle, 128 GB/s. Peak demand 160 bytes per cycle (80 GB/s): the array's activations (32 bytes per cycle) and weight preload (32 bytes per cycle, double-buffered behind the stream), the post-processing unit's 16 INT8 results per cycle, the vector unit's 32 bytes in and 32 out, and the DMA's 16-byte AXI beat. Headroom 1.6 times for bank conflicts.
- Accumulator store [A1]: when a reduction is longer than 32 rows, every cycle the array's 32 columns leave one pixel's partial sums, which the 32 accumulator lanes add to the stored INT32 values: 128 bytes read and 128 written per cycle, 128 GB/s, served by eight two-port (one read, one write) 32-byte banks. A reduction of 32 rows or fewer bypasses the store.
- Vector local memory [A1]: two 32-byte ports, 32 GB/s, for the vector unit's 32-byte loads and stores.

## 5. Hardware and software partition

| Function | Partition | Block | States | Rationale |
| --- | --- | --- | --- | --- |
| Standard and pointwise convolution, attention matrix products, classifiers | HW | BLK-npu-array | Active | 6.454 + 0.0614 of 6.555 GOP per WL-01 frame (RUN-b1f4cbaeb3) |
| Requantisation, ReLU, SiLU, hardswish, sigmoid, max pooling | HW | BLK-npu-ppu | Active | Fused on the array output so activations never leave the NPU (REQ-SW-002) |
| Depthwise convolution, softmax, element-wise operations, upsample, concat, global average pooling | HW | BLK-npu-vector | Active | Programmable kernels cover operators the array handles poorly or not at all (REQ-SW-002, REQ-PERF-002) |
| Vector-unit kernels (softmax, depthwise, distribution focal loss) | FW | BLK-npu-vector | Active | Microcode in the vector local memory, versioned with the descriptor format |
| Job scheduling and DMA | HW | BLK-npu-ctrl | Active | The CPU issues one job per frame and is free during inference (TECH-09) |
| Person pre-filter (WL-07) | HW | BLK-npu-array | Active | Runs right after a wake, before the encoder and the network start; SCS-1 cannot run it without leaving Standby (section 7) |
| Layer fusion, tiling and command-stream generation | Host | — | — | Offline compiler from ONNX opset 13 or later (REQ-SW-001) [S1] |
| Box decoding and non-maximum suppression, tracking, counting | SW | BLK-cpu | Active | Post-processing outside the network graph; excluded from the frames/s metric of WL-01 [S1] |
| ISP pipeline, noise reduction and scaling | HW | BLK-isp | Active | 245 MPixel/s fixed-function datapath (REQ-PERF-006) [S1] |
| Auto exposure, white balance and focus (3A) | FW | BLK-cpu | Active | Statistics from the ISP, control loop on the CPU |
| Video and JPEG encoding | HW | BLK-venc | Active | Real-time 4MP at 30 frames/s plus sub-stream [S1] |
| Encoder rate control | FW | BLK-cpu | Active | Per-frame QP decisions from hardware statistics |
| Secure boot verification | FW | BLK-cpu | Active | The application core runs the boot-ROM code of BLK-sec at reset |
| ECDSA, SHA-256, AES and TRNG engines | HW | BLK-sec | Active, Idle | Hardware acceleration for boot and for encrypted streams (REQ-SEC-002) |
| Network, storage, RTSP and ONVIF stack | SW | BLK-cpu | Active, Idle | Linux and the reference application; Idle keeps the network connected (REQ-PWR-002) |
| Suspend and resume (context save to DRAM, self-refresh request) | SW | BLK-cpu | Active, Idle | Linux suspend to RAM; the core is powered only in Active and Idle |
| DRAM self-refresh entry and exit | HW | BLK-ddr | Active, Idle | The controller enters self-refresh before PD_SOC switches off and leaves it after PD_SOC returns (SMARTCAMERASOC-AP-POWER-INTENT) |
| DRAM pin hold through Standby | HW | BLK-ddr-io | Active, Idle, Standby | The IO ring stays on the DRAM rail; its retention latches keep CKE low and RESET_n high, so the DRAM stays in self-refresh with the logic die off (REQ-PWR-003) |
| Power-state sequencing: wake detection, PMIC enables, switches, isolation, IO retention, domain resets | HW | BLK-aon | Active, Idle, Standby, Off | A hardware sequencer in the always-on domain; BLK-aon has no processor, so no firmware runs there |
| RTC and wake-source monitoring | HW | BLK-aon | Active, Idle, Standby, Off | The only logic powered in Standby and Off (REQ-PWR-004) |
| Pilot vector load, start and read-back | Host | — | — | The Tiny Tapeout dev kit drives the SPI port (REQ-IF-501) |
| Pilot SPI slave, pin synchronisers and scan-mode entry | HW | BLK-pilot-io | Active (pilot) | The tile pins run on the dev kit's SPI clock; one block owns that clock domain and its crossings (REQ-IF-501) |
| Pilot WL-14 layer | HW | BLK-npu-array | Active (pilot) | The slice's 16 MACs and sequencer (REQ-PERF-501) |

## 6. Interconnect and interfaces

- **Topology.** One AXI4 crossbar (`BLK-noc`) at 500 MHz with six managers (NPU, ISP, encoder, CPU, peripheral DMA, security DMA) and two subordinates (the DDR controller and the boot ROM and crypto data port of BLK-sec), each on its own crossbar port; the two 64-bit managers (CPU, peripheral DMA) and the 64-bit security port pass through width converters to the 128-bit DRAM path. A crossbar suffices for six managers, as in REF-sg2002's class of camera SoC [S4]. QoS gives the ISP and the encoder priority, because a late frame breaks REQ-PERF-008 while the NPU tolerates jitter within its 50 ms frame budget.
- **Memory path.** The DDR3L port must carry 3.732 GB/s peak; a 128-bit AXI port at 500 MHz carries 8.0 GB/s, 2.1 times that [S5][A2].
- **NPU port.** `BLK-npu-ctrl`'s 128-bit AXI4 manager with 32-bit addresses runs on the 500 MHz interconnect clock as SMARTCAMERASOC-PR-INTERFACES specifies (8,000 MB/s peak); the NPU core runs on its own 500 MHz PLL behind an asynchronous FIFO, so it can drop to the 250 MHz DVFS point of the power-state specification while the interconnect stays at 500 MHz [S5][S6].
- **Address map.** DRAM sits at 0x80000000 for 256 MiB [A6], inside the 4 GiB the NPU's 32-bit port addresses (SMARTCAMERASOC-AP-ISA); the CPU's 40-bit port sees the same map.
- **Fixed-function throughput** (not modelled by the engine, SMARTCAMERASOC-AP-PERFORMANCE-MODEL section 5): the ISP at 2 pixels per clock and 150 MHz accepts 300 MPixel/s against the 245.1 MPixel/s of WL-09, 22 % headroom; the encoder at 1 pixel per clock and 200 MHz encodes 200 MPixel/s against 2688 x 1520 x 30 = 122.6 MPixel/s of main stream, 6.9 MPixel/s of sub-stream and 4.1 MPixel/s of JPEG (133.6 MPixel/s), 50 % headroom [S1][A3]. The ISP's scaler writes 35 MB/s of scaled outputs from its own pass (ADR-0009).
- **DRAM traffic.** The WL-12 pipeline moves 1,925 MB per second, 73.7 % of the 2,612 MB/s cap of REQ-MEM-003 and 51.6 % of the DDR3L-1866 peak (RUN-b1f4cbaeb3) [S1].
- **Camera link.** 2.94 Gbit/s of two-exposure RAW before blanking fits the 4 lanes x 1.5 Gbit/s = 6 Gbit/s of REQ-IF-001 [S1].
- **Host and boot.** Weights and the command stream of WL-01 (2.6 MB) load from quad SPI flash at up to 100 MHz x 4 bits = 50 MB/s in about 52 ms at boot, then stay in DRAM [S5][A4].
- **Pilot.** The slice's SPI slave (`BLK-pilot-io`) on the tile pins carries 7,296 bytes per WL-14 layer in 5.84 ms at 10 MHz (RUN-9ecae4f30e).

## 7. Power states and the pre-filter

The person pre-filter of WL-07 (REQ-PERF-004, a `Could` row) was meant to run "before full wake" (MR-013) [S3]. In SCS-1 every function except the RTC, the wake logic and the always-on SRAM is off in Standby, and the NPU sits in PD_NPU, which needs PD_SOC; the pre-filter therefore runs after the Standby exit, on the first frames, before the encoder, the Wi-Fi upload and the application start. It saves the upload and the encoder of a false wake but not the Standby exit itself, about 50 ms of the 500 ms wake budget (SMARTCAMERASOC-PR-POWER-STATES). A pre-filter in the always-on domain would need its own small engine and sensor path there; it is not part of this architecture.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): the REQ- rows cited in the tables; section 5 sizing (camera link 2.94 Gbit/s, 4 lanes x 1.5 Gbit/s); WL-01 metric excludes pre- and post-processing.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): SRAM capacity tree (NPU 512, ISP 96, encoder 64, L2 128, L1 64, always-on 32 KiB of 1,024 KiB), production logic and power leaves, pilot area leaves.
- [S3] Project files `docs/product-research/concept/workload-catalogue.md` (SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE): WL-07 pre-filter and WL-14 pilot slice.
- [S4] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): REF-sg2002, REF-gemmini, REF-coral-npu, REF-ti-am62a, REF-ethos-u55, REF-vta.
- [S5] Project file `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): NPU DMA port AXI4 128-bit with 32-bit address at 500 MHz, 8,000 MB/s; DDR3L x16 at 1,866 MT/s, 3,732 MB/s; quad SPI up to 100 MHz.
- [S6] Project file `docs/product-research/requirements/power-states.md` (SMARTCAMERASOC-PR-POWER-STATES): NPU DVFS points of 500 and 250 MHz; Standby exit within 500 ms; the PMIC's rail groups.

## Assumptions

- [A1] NPU buffer organisation chosen by the chief architect: scratchpad in eight banks of 32 bytes at 500 MHz (128 GB/s); accumulator store in eight two-port banks of 32 bytes (64 GB/s read plus 64 GB/s write); vector local memory with two 32-byte ports (32 GB/s); peak scratchpad demand of 32 + 32 + 16 + 64 + 16 = 160 bytes per cycle as listed in section 4.
- [A2] Interconnect at 500 MHz with 128-bit data paths; 16 bytes x 500 MHz = 8.0 GB/s per port.
- [A3] Fixed-function datapath rates chosen by the chief architect: ISP 2 pixels per clock at 150 MHz; encoder 1 pixel per clock at 200 MHz; the clocks are confirmed by the 22 nm library in S5 and S10.
- [A4] Quad SPI flash read at 100 MHz on 4 data lines, 50 MB/s; 2.6 MB of WL-01 weights take about 52 ms.
- [A5] On-chip bandwidths of the non-NPU memories, chief-architect estimates: ISP line buffers 4 accesses of 2 pixels x 2 bytes at 150 MHz (2.4 GB/s); encoder buffers 8 bytes at 200 MHz (1.6 GB/s); CPU L1 16 bytes per cycle at 1 GHz (16 GB/s); always-on SRAM 4 bytes at 25 MHz on its APB port (0.1 GB/s). The vector unit's 32 INT8 MACs per cycle are not counted in the 1.024 TOPS peak of DP-02.
- [A6] Address map by the compiler engineer and the rtl-designer (SMARTCAMERASOC-AP-ISA): the 2 Gb (256 MiB) DDR3L at 0x80000000, inside the 4 GiB of a 32-bit address.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First architecture spec for CAND-02: 16 blocks, memory hierarchy, partition, interconnect and fixed-function sizing (engine version 1 runs, since deleted) |
| 0.2 | 2026-12-17 | chief-architect | Review round 2: DP-02 at the frozen 500 MHz; weight-stationary array with UINT8 operands and INT32 accumulator lanes, 16 requantisation lanes, 32-lane vector unit, no weight compression (ADR-0010); ISP three-output scaler and YUV noise-reduction reference (ADR-0009); buffer bandwidth with the partial-sum traffic; Partition States; power sequencing as a hardware sequencer, secure boot on the core; six crossbar managers; pilot SPI slave split out as BLK-pilot-io so the 10 MHz host link and the 50 MHz engine clock sit in different blocks; DDR3L IO ring split out as BLK-ddr-io on the DRAM rail so IO retention has a powered home in Standby; dated chief-architect review |
