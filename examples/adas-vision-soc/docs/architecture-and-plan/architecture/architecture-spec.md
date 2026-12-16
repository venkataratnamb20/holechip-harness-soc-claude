# AVS-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-ARCHITECTURE-SPEC | 0.2 | Draft | 2026-12-16 | chief-architect |

The AVS-1 architecture at block level: what each block does, which requirements it carries, where data lives, and what runs in hardware, firmware, software or on a host. S5 refines every block into sub-blocks, ports and registers.

**Selected design point:** DP-03 (ADASVISIONSOC-AP-DESIGN-SPACE; CAND-02 of ADASVISIONSOC-AP-ARCHITECTURE-SELECTION; ADR-0006).

## 1. Overview

- One-camera front-camera SoC on the 16 nm automotive node (ADR-0002): a CSI-2 camera feeds a fixed-function image pipeline; a CNN engine runs the detection, lane and sign networks on every frame; two application cores do post-processing and tracking; a dual-core lockstep safety island supervises everything and owns the safe state; object and lane lists leave on CAN-FD and Ethernet (REQ-PERF-001 to REQ-PERF-004, REQ-SAF-009).
- The CNN engine is the selected candidate: a weight-stationary 64 x 40 INT8 systolic array (TECH-01, REF-tpu-v1) with a programmable vector DSP for the non-GEMM layers (TECH-06, REF-ti-tda4vm), both duplicated in lockstep (TECH-12, REF-arc-npx6fs), sized by the sweep at 5.12 TOPS useful, 20.06 mm² of die and 46.68 frames/s on WL-03 (RUN-9e0ecdda0d).
- The GF180MCU pilot tile (ADR-0001) is a 4-lane slice of the same engine: four MAC lanes of BLK-cnn-array with the lockstep shadow of BLK-cnn-safety, 96 bytes of SECDED buffers of BLK-sram, and the pilot stream interface BLK-pilot-io. It proves the numerics (WL-12) and the safety mechanisms (WL-13) on silicon.

## 2. Block diagram

```mermaid
flowchart LR
  CAM["Camera (AR0233-class)"] --> CSI["BLK-csi2: CSI-2 D-PHY receiver"]
  CSI --> ISP["BLK-isp: HDR image pipeline"]
  ISP --> NOC["BLK-noc: AXI interconnect"]
  NOC --> DDR["BLK-ddr: LPDDR4X controller + PHY"]
  DDR --> DRAM[("LPDDR4X x32")]
  NOC --> SRAM["BLK-sram: 2 MB SRAM, SECDED"]
  DMA["BLK-cnn-dma: DMA + scheduler"] --> NOC
  DMA --> ARR["BLK-cnn-array: 64x40 systolic array x2 (lockstep)"]
  DMA --> VEC["BLK-cnn-vector: vector DSP x2 (lockstep)"]
  ARR --> SAFE["BLK-cnn-safety: lockstep comparators, monitors"]
  VEC --> SAFE
  SAFE --> SI["BLK-safety-island: R52-class lockstep pair"]
  CPU["BLK-cpu: 2x A55-class"] --> NOC
  SI --> NOC
  NOC --> CAN["BLK-can: 2x CAN-FD"]
  NOC --> ETH["BLK-eth: Ethernet MAC, RGMII"]
  NOC --> OSPI["BLK-ospi: octal-SPI flash"]
  NOC --> PER["BLK-periph: I2C, GPIO, PMIC SPI, error pin"]
  NOC --> SEC["BLK-security: boot ROM, OTP, crypto"]
  SYS["BLK-sys-ctrl: clocks, resets, power, monitors"] -.-> NOC
  DBG["BLK-debug: JTAG, CoreSight, debug lock"] -.-> CPU
  PIO["BLK-pilot-io: pilot stream interface (pilot tile only)"] -.-> ARR
  IOR["BLK-io-ring: pads and ESD"] -.-> CSI
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-cnn-array | CNN MAC array | Weight-stationary 64 x 40 INT8 systolic array (2560 MACs) at 1.0 GHz with INT32 accumulators and requantisation on write-back, two copies in lockstep (DP-03); on the pilot, four INT8 MAC lanes with 24-bit accumulators | Operand and result ports to BLK-sram through BLK-noc; descriptor port from BLK-cnn-dma; compare outputs to BLK-cnn-safety | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-005, REQ-NUM-001, REQ-NUM-005, REQ-SAF-010 |
| BLK-cnn-vector | Vector DSP | Non-GEMM layers: SiLU and sigmoid tables, ReLU, max pool, upsampling, concatenation, residual add, arg-max; two copies in lockstep | SRAM port; descriptor port from BLK-cnn-dma; compare outputs to BLK-cnn-safety | REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-SW-001 |
| BLK-cnn-dma | CNN DMA and scheduler | Descriptor fetch, dependency tokens, weight streaming with prefetch, activation spill and fill, completion interrupts | AXI manager on BLK-noc; descriptor ring in DRAM; interrupt to BLK-cpu | REQ-PERF-004, REQ-MEM-003 |
| BLK-cnn-safety | CNN lockstep comparators and safety monitor | Cycle-by-cycle compare of both engine copies, error injection for the self-test, watchdog window per frame, error report to the safety island; on the pilot, the lockstep shadow comparator with fault injection | Compare inputs from BLK-cnn-array and BLK-cnn-vector; error lines to BLK-safety-island | REQ-SAF-007, REQ-SAF-010, REQ-SAF-017 |
| BLK-sram | Shared SRAM | 2048 KB of banked SRAM with (72,64) SECDED: activation buffers, weight cache, image-pipeline line buffers, safety-island memory; on the pilot, 96 bytes of flip-flop buffers as 12 codewords | Banked subordinate ports on BLK-noc; error lines to BLK-safety-island | REQ-MEM-002, REQ-MEM-005, REQ-SAF-011, REQ-SAF-018 |
| BLK-noc | On-chip interconnect | AXI crossbar with QoS for the CNN engine, image pipeline, CPUs and safety island | Managers: BLK-cnn-dma, BLK-isp, BLK-cpu, BLK-safety-island, BLK-debug; subordinates: BLK-sram, BLK-ddr, peripherals | REQ-PERF-004, REQ-MEM-003 |
| BLK-ddr | LPDDR4X controller and PHY | 32-bit LPDDR4/4X at up to 3200 MT/s with inline ECC and QoS arbitration; self-refresh in D-Standby | LPDDR4X pins; AXI subordinate on BLK-noc | REQ-MEM-001, REQ-MEM-003, REQ-MEM-004, REQ-SAF-011 |
| BLK-isp | Image pipeline | Three-exposure HDR merge, demosaic, denoise, tone mapping and a scaler producing YUV frames and the 640 x 640 network copy, 2 pixels per clock at 400 MHz | Pixel stream from BLK-csi2; AXI manager on BLK-noc | REQ-PERF-007, REQ-PERF-004 |
| BLK-csi2 | CSI-2 receiver and D-PHY | One 4-lane MIPI CSI-2 input at up to 2.5 Gbps per lane with CRC and ECC checks | D-PHY pins; pixel stream to BLK-isp | REQ-IF-001 |
| BLK-cpu | Application CPU cluster | Two Arm Cortex-A55-class cores at 1.2 GHz with L2: box decoding, non-maximum suppression, lane fitting, tracking, list formatting | AXI manager on BLK-noc; interrupts from every block | REQ-PERF-010, REQ-PERF-004 |
| BLK-safety-island | Safety island | Dual-core lockstep Cortex-R52-class pair with its own SRAM region: error aggregation, safe-state control, PMIC watchdog service, list invalidation | AXI manager on BLK-noc; error lines from every block; error pin through BLK-periph | REQ-SAF-007, REQ-SAF-008, REQ-SAF-009 |
| BLK-can | CAN-FD controllers | Two ISO 11898-1 CAN FD controllers at up to 5 Mbit/s data phase; wake-frame detection in D-Standby | CAN TX/RX pins; APB on BLK-noc | REQ-IF-002, REQ-SAF-014 |
| BLK-eth | Ethernet MAC | One 1 Gbit/s MAC with RGMII to an external 1000BASE-T1 PHY | RGMII pins; AXI on BLK-noc | REQ-IF-003, REQ-SAF-014 |
| BLK-ospi | Octal-SPI flash controller | Boot and image load from octal-SPI NOR flash at up to 200 MHz | Flash pins; AXI on BLK-noc | REQ-IF-004 |
| BLK-periph | Sensor and system peripherals | Two I2C controllers, eight GPIOs, the SPI port of the safety PMIC, the error output pin | IO pins; APB on BLK-noc | REQ-IF-005, REQ-IF-006, REQ-SAF-008 |
| BLK-security | Security subsystem | Boot ROM, OTP keys and monotonic counter, AES-256, SHA-256, TRNG and a public-key accelerator | APB and AXI on BLK-noc | REQ-SEC-001, REQ-SEC-002, REQ-SEC-003, REQ-SEC-006 |
| BLK-sys-ctrl | Clock, reset and power control | PLLs from the 25 MHz reference, reset sequencing, power-state control (D-Active to D-Off), clock and supply monitors | Reference clock pin; clocks, resets and power switches to every block | REQ-CLK-002, REQ-SAF-013, REQ-PWR-003, REQ-PWR-004 |
| BLK-debug | Debug and test access | IEEE 1149.1 boundary scan and CoreSight behind the signed-token debug lock | JTAG pins; debug manager on BLK-noc | REQ-DBG-001, REQ-SEC-004 |
| BLK-io-ring | IO ring | Signal and power pads with ESD protection (2 kV HBM, 500 V CDM, 750 V on corner pins [S2]), IO level shifters and the bump map of the FCBGA package | Package balls; pad-side ports of every interface block | REQ-REL-001, REQ-REL-002, REQ-PKG-001 |
| BLK-pilot-io | Pilot stream interface | Pilot tile only: byte stream on the Tiny Tapeout pins, handshake, stream CRC and watchdog, fault-injection commands, status mode with error flags and a cycle counter | `ui_in[7:0]`, `uo_out[7:0]`, `uio[7:0]`, `clk`, `rst_n` | REQ-IF-007, REQ-AREA-002, REQ-PERF-009, REQ-DBG-002, REQ-CLK-001 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 array registers | BLK-cnn-array | 5 | 104 | Stationary 64 x 40 weight tile of each lockstep copy and the partial sums | REQ-PERF-005, REQ-NUM-001 |
| L0 vector registers | BLK-cnn-vector | 64 | 64 | Vector operands, the SiLU and sigmoid tables | REQ-NUM-002 |
| L2 shared SRAM | BLK-sram | 2048 | 128 | Activation buffers, weight cache, image-pipeline line buffers, safety-island memory | REQ-MEM-002, REQ-MEM-005 |
| DRAM | — | 2097152 | 12.8 | Network weights, activation spill, camera frames, software | REQ-MEM-001, REQ-MEM-004 |
| Boot flash | — | 32768 | 0.2 | Signed boot images, firmware and networks | REQ-IF-004 |

- The SRAM size and DRAM bandwidth are the selected point's: 2048 KB and 12.8 GB/s peak, 8.96 GB/s sustained in the model (DP-03, RUN-9e0ecdda0d) [S1]. The S3 SRAM tree splits the 2048 KB into 960 KiB of activation buffers, 512 KiB of weight cache, 128 KiB of line buffers, 96 KiB for the safety island and 96 KiB shared [S2].
- L0 array bandwidth: each cycle the array takes 64 INT8 activations and emits 40 requantised INT8 results; at 1.0 GHz, with weights loaded once per tile, its operand demand is (64 + 40) bytes x 1.0 GHz = 104 GB/s per copy [A1].
- L2 bandwidth: 8 banks of 16 bytes at 1.0 GHz = 128 GB/s [A2], more than the 104 GB/s the array streams, leaving the image pipeline and the DMA their share. Vector registers: 64 KB at 64 bytes per cycle [A3].
- DRAM: 2 GB addressed (REQ-MEM-004) = 2,097,152 KB; boot flash 32 MB holds the images of about 21 MB with room for an update slot [S2] [A4].

## 5. Hardware and software partition

| Function | Partition | Block | Rationale |
| --- | --- | --- | --- |
| Convolutions and fully connected layers of WL-01, WL-04 and WL-06 | HW | BLK-cnn-array | Carry the 43.87 G operations per frame of WL-03 (RUN-182a0807b9); the non-GEMM layers add little |
| SiLU, sigmoid, pooling, upsampling, concatenation, residual add, arg-max | FW | BLK-cnn-vector | Kernels on the vector DSP; new operators need firmware, not a respin (REQ-SW-001) |
| Requantisation and ReLU on write-back | HW | BLK-cnn-array | Fused into the array's output stage; exact per ADASVISIONSOC-AP-NUMERICS |
| Layer sequencing and weight prefetch | HW | BLK-cnn-dma | Descriptor chains run without a CPU round trip per layer |
| Descriptor-chain building and frame scheduling | SW | BLK-cpu | Driver on the application cores, once per network load |
| Box decoding, non-maximum suppression, lane fitting, tracking | SW | BLK-cpu | Branchy, small; 5 ms in the S3 latency tree [S2] |
| HDR merge, demosaic, denoise, tone map, scaling | HW | BLK-isp | Fixed-function at the camera's pixel rate (REQ-PERF-007) |
| Safety monitoring, error aggregation, safe state | FW | BLK-safety-island | Independent of the ASIL B path (REQ-SAF-009) |
| Secure boot and update verification | FW | BLK-security | Boot ROM plus firmware-updatable signature code (REQ-SEC-006) |
| List CRC and frame counter | SW | BLK-cpu | End-to-end protection checked by the receiving ECU (REQ-SAF-014) |
| Quantisation and network compilation | SW | — | Offline toolchain on the Tier-1's computers (REQ-SW-001, REQ-SW-002) |
| Pilot weight, input and result streaming | Host | — | The Tiny Tapeout devkit's microcontroller drives the pilot pins (WL-12) |

## 6. Interconnect and interfaces

- Memory path: LPDDR4X-3200 x32 gives 3200 MT/s x 4 bytes = 12.8 GB/s [S2]; the DDR controller's AXI port is 256 bits at 800 MHz = 25.6 GB/s [A5], twice the DRAM peak, so the fabric does not lower the roofline's memory roof.
- Topology: one AXI crossbar with QoS classes (image pipeline real-time, CNN DMA bulk, CPU low latency), as the S3 DRAM budget assumes; a NoC is not needed for six managers [A5]. The CNN DMA is the only CNN manager, so the array never stalls on CPU traffic directly.
- Host and vehicle links: CAN-FD at 5 Mbit/s and 1 Gbit/s Ethernet carry the object list, about a kilobyte per frame [A6], far below either link's rate; they never carry weights.
- Cross-check with the model: WL-03 moves 161.5 MB per frame (RUN-182a0807b9), 4.84 GB/s at 30 frames/s, 38% of the 12.8 GB/s peak, inside REQ-MEM-003's 6.4 GB/s.

## Sources

- [S1] Project file `docs/architecture-and-plan/architecture/design-space.md` (ADASVISIONSOC-AP-DESIGN-SPACE) and its sweep run RUN-9e0ecdda0d: DP-03, 5120 MACs in lockstep, 1000 MHz, 2048 KB, 8.96 GB/s.
- [S2] Project files `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS: REQ-MEM-001 LPDDR4X 3200 MT/s x32, 12.8 GB/s; REQ-MEM-004 2 GB; REQ-IF-004 about 21 MB of firmware and networks; REQ-REL-001 2000 V HBM; REQ-REL-002 500 V CDM and 750 V on corner pins) and `ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET: SRAM tree, 5 ms post-processing leaf).

## Assumptions

- [A1] Array operand bandwidth: 64 activation bytes in and 40 requantised bytes out per cycle at 1.0 GHz = 104 GB/s per copy; INT32 partial sums stay in the array; weights load once per tile.
- [A2] SRAM organisation for S5: 8 banks, 16-byte words plus SECDED, one access per bank per cycle at 1.0 GHz.
- [A3] Vector DSP with 64 KB of local memory and a 64-byte load path per cycle, the class of the TDA4VM's C71 vector DSP (REF-ti-tda4vm); sized in S5.
- [A4] 32 MB octal-SPI NOR flash: two image slots of up to 16 MB for authenticated updates (REQ-SEC-003); octal SPI at 200 MHz moves about 200 MB/s.
- [A5] AXI data width 256 bits at an 800 MHz fabric clock; six managers on one crossbar; confirmed in S5 clock planning.
- [A6] Object and lane list of at most 100 objects at about 10 bytes each plus lane points, about 1 KB per frame, 30 KB/s at 30 frames/s.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First draft for DP-03: 19 blocks, memory hierarchy, partition, interconnect arithmetic |
| 0.2 | 2026-12-16 | chief-architect | Added BLK-io-ring: the S5 area split found the pad ring and ESD protection (S3 leaf "IO, clocking and test") without a block |
