# AVS-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-ARCHITECTURE-SPEC | 0.4 | Draft | 2026-12-17 | chief-architect |

The AVS-1 architecture at block level: what each block does, which requirements it carries, where data lives, how the ASIL B path is protected, and what runs in hardware, firmware, software or on a host. S5 refines every block into sub-blocks, ports and registers.

**Selected design point:** DP-06 (ADASVISIONSOC-AP-DESIGN-SPACE; CAND-02 of ADASVISIONSOC-AP-ARCHITECTURE-SELECTION; ADR-0006).

## 1. Overview

- One-camera front-camera SoC on the 16 nm automotive node (ADR-0002): a CSI-2 camera feeds a fixed-function image pipeline; a CNN engine runs the detection, lane and sign networks on every frame; two application cores do post-processing and tracking; a dual-core lockstep safety island supervises everything and owns the safe state; object and lane lists leave on CAN-FD and Ethernet (REQ-PERF-001 to REQ-PERF-004, REQ-SAF-009).
- The CNN engine is the selected candidate: a weight-stationary 64 x 64 INT8 systolic array (TECH-01, REF-tpu-v1) with a 128 KiB accumulator buffer for reductions longer than its 64 rows, requantisation and activation at write-back, and a programmable vector DSP for the other non-GEMM layers (TECH-06, REF-ti-tda4vm), all duplicated in lockstep (TECH-12, REF-arc-npx6fs). It is sized by the sweep at 8.192 TOPS useful, 20.06 mm² of cell area and 55.78 frames/s on WL-03 (RUN-41d1f7d2ba); its 64 x 64 shape is the fit to the networks' power-of-two channel counts (RUN-2c9dfdb0d9), and its size is what brings the lane network under its 11 ms leaf (ADASVISIONSOC-AP-DESIGN-SPACE).
- The GF180MCU pilot tile (ADR-0001) is a 4-lane slice of the same engine: four MAC lanes of BLK-cnn-array with the lockstep shadow of BLK-cnn-safety, 96 bytes of SECDED buffers of BLK-sram, and the pilot stream interface BLK-pilot-io. It proves the numerics (WL-12) and the safety mechanisms (WL-13) on silicon.

## 2. Block diagram

```mermaid
flowchart LR
  CAM["Camera (AR0233-class)"] --> CSI["BLK-csi2: CSI-2 D-PHY receiver, CRC and frame checks"]
  CSI --> ISP["BLK-isp: HDR image pipeline, per-frame signature test"]
  ISP --> NOC["BLK-noc: AXI crossbar, end-to-end ECC, firewalls"]
  NOC --> DDR["BLK-ddr: LPDDR4X controller + PHY, inline ECC"]
  DDR --> DRAM[("LPDDR4X x32")]
  NOC --> SRAM["BLK-sram: 1952 KiB SRAM, SECDED"]
  DMA["BLK-cnn-dma: DMA, weight streaming, scheduler"] --> NOC
  DMA --> ARR["BLK-cnn-array: 64x64 array + 128 KiB accumulator, x2 lockstep"]
  DMA --> VEC["BLK-cnn-vector: vector DSP x2 (lockstep)"]
  ARR --> SAFE["BLK-cnn-safety: lockstep comparators, monitors"]
  VEC --> SAFE
  SAFE --> SI["BLK-safety-island: R52-class lockstep pair, 96 KiB TCM"]
  CPU["BLK-cpu: 2x A55-class, ECC, redundant post-processing"] --> NOC
  SI --> NOC
  SI --> AON["BLK-aon-bus: always-on APB"]
  NOC --> AON
  AON --> CAN["BLK-can: 2x CAN-FD, wake"]
  AON --> PER["BLK-periph: I2C, GPIO, PMIC SPI, error pin"]
  AON --> SYS["BLK-sys-ctrl: clocks, resets, power, monitors"]
  NOC --> ETH["BLK-eth: Ethernet MAC, RGMII"]
  NOC --> OSPI["BLK-ospi: octal-SPI flash"]
  NOC --> SEC["BLK-security: boot ROM, OTP, crypto"]
  DBG["BLK-debug: JTAG, CoreSight, debug lock"] -.-> NOC
  PIO["BLK-pilot-io: pilot stream interface (pilot tile only)"] -.-> ARR
  IOR["BLK-io-ring: pads and ESD"] -.-> CSI
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-cnn-array | CNN MAC array | Weight-stationary 64 x 64 INT8 systolic array (4096 MACs) at 1.0 GHz, two copies in lockstep (DP-06); 128 KiB accumulator buffer (two banks of 256 positions x 64 columns x INT32, SECDED) for reductions of up to 4,608 terms in 64-term passes; per-column requantisation and activation table (ReLU, SiLU, sigmoid) at write-back; on the pilot, four INT8 MAC lanes with 24-bit accumulators | Operand, weight and result ports to BLK-sram; descriptor port from BLK-cnn-dma; compare outputs to BLK-cnn-safety | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-005, REQ-NUM-001, REQ-NUM-005, REQ-SAF-010, REQ-SAF-003, REQ-AREA-001 |
| BLK-cnn-vector | Vector DSP | Non-GEMM layers: max and average pooling with padding, upsampling, requantising concatenation, residual add, arg-max, standalone SiLU and sigmoid; 64-byte SIMD; 64 KiB data and 32 KiB instruction memory with SECDED, program loaded by the DMA at boot; two copies in lockstep | Operand ports to BLK-sram; descriptor port from BLK-cnn-dma; compare outputs to BLK-cnn-safety | REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-SW-001 |
| BLK-cnn-dma | CNN DMA and scheduler | Descriptor fetch and version check, dependency tokens, strided 3-D transfers, weight streaming through two halves of the weight cache, activation spill and fill, completion interrupts | AXI manager on BLK-noc; descriptor ring in DRAM; interrupt to BLK-cpu | REQ-PERF-004, REQ-MEM-003 |
| BLK-cnn-safety | CNN lockstep comparators and safety monitor | Cycle-by-cycle compare of both copies of the array, accumulator adders, write-back and vector DSP; error injection for the self-test; watchdog window per frame; error report to the safety island; on the pilot, the lockstep shadow comparator with fault injection | Compare inputs from BLK-cnn-array and BLK-cnn-vector; error lines to BLK-safety-island | REQ-SAF-001, REQ-SAF-002, REQ-SAF-007, REQ-SAF-010, REQ-SAF-017 |
| BLK-sram | Shared SRAM | 1952 KiB of SRAM in 16 banks of 16-byte words with (72,64) SECDED and address-in-ECC, background scrubbing: activation buffers, weight cache, image-pipeline line buffers; on the pilot, 96 bytes of flip-flop buffers as 12 codewords | Banked subordinate port on BLK-noc; engine ports; error lines to BLK-safety-island | REQ-MEM-002, REQ-MEM-005, REQ-SAF-011, REQ-SAF-018, REQ-AREA-001 |
| BLK-noc | On-chip interconnect | 256-bit AXI crossbar with QoS for the CNN engine, image pipeline, CPUs, safety island, Ethernet and debug; SECDED code bits carried end to end on the data channels, parity on address and control, a timeout monitor per manager, duplicated arbitration compared, firewalls separating the QM sign path and QM software from ASIL B regions | Managers: BLK-cnn-dma, BLK-isp, BLK-cpu, BLK-safety-island, BLK-eth, BLK-debug; subordinates: BLK-sram, BLK-ddr, BLK-ospi, BLK-security, BLK-aon-bus, the engine registers | REQ-PERF-004, REQ-MEM-003, REQ-SAF-003 |
| BLK-ddr | LPDDR4X controller and PHY | 32-bit LPDDR4/4X at up to 3200 MT/s with inline ECC including the address, QoS arbitration, scrubbing; self-refresh in D-Standby | LPDDR4X pins; AXI subordinate on BLK-noc | REQ-MEM-001, REQ-MEM-003, REQ-MEM-004, REQ-SAF-011, REQ-SAF-003 |
| BLK-isp | Image pipeline | Three-exposure HDR merge, demosaic, denoise, tone mapping and a scaler producing YUV frames and the 640 x 640 network copy, 2 pixels per clock at 400 MHz; a two-line known pattern pushed through the whole pipeline in every vertical blanking with an output signature checked by the safety island, line buffers with SECDED, per-frame statistics bounds | Pixel stream from BLK-csi2; AXI manager on BLK-noc | REQ-PERF-007, REQ-PERF-004, REQ-SAF-003 |
| BLK-csi2 | CSI-2 receiver and D-PHY | One 4-lane MIPI CSI-2 input at up to 2.5 Gbps per lane with packet CRC and header ECC, line and frame counters, and the sensor's embedded frame counter checked against the island's expectation | D-PHY pins; pixel stream to BLK-isp | REQ-IF-001, REQ-SAF-003 |
| BLK-cpu | Application CPU cluster | Two Arm Cortex-A55-class cores at 1.2 GHz with L2: box decoding, non-maximum suppression, lane fitting, tracking, list formatting; ECC on the L1 data cache and L2, parity on the L1 instruction cache; the ASIL B post-processing runs on both cores and the safety island compares their result hashes before a list is published; start-up and periodic software test library | AXI manager on BLK-noc; interrupts from every block | REQ-PERF-010, REQ-PERF-004, REQ-SAF-003 |
| BLK-safety-island | Safety island | Dual-core lockstep Cortex-R52-class pair with its own 96 KiB TCM in the always-on domain: error aggregation, the redundant-result comparison, safe-state control, PMIC watchdog service, list invalidation, standby wake handling | AXI manager on BLK-noc; APB manager on BLK-aon-bus; error lines from every block | REQ-SAF-001, REQ-SAF-002, REQ-SAF-007, REQ-SAF-008, REQ-SAF-009, REQ-MEM-002 |
| BLK-aon-bus | Always-on peripheral bus | APB interconnect in the always-on domain with two managers (the safety island always, BLK-noc while the main domain is on) and the always-on subordinates: the PMIC SPI and error pin, the CAN controllers and the power controller; parity per transfer and a response timeout | APB subordinates from BLK-safety-island and BLK-noc; APB managers to BLK-periph, BLK-can, BLK-sys-ctrl | REQ-PWR-004, REQ-IF-006, REQ-SAF-008 |
| BLK-can | CAN-FD controllers | Two ISO 11898-1 CAN FD controllers at up to 5 Mbit/s data phase; wake-frame detection in D-Standby | CAN TX/RX pins; APB on BLK-aon-bus | REQ-IF-002, REQ-SAF-014, REQ-SAF-003 |
| BLK-eth | Ethernet MAC | One 1 Gbit/s MAC with RGMII to an external 1000BASE-T1 PHY | RGMII pins; AXI on BLK-noc | REQ-IF-003, REQ-SAF-014 |
| BLK-ospi | Octal-SPI flash controller | Boot and image load from octal-SPI NOR flash at up to 200 MHz | Flash pins; AXI on BLK-noc | REQ-IF-004 |
| BLK-periph | Sensor and system peripherals | Two I2C controllers, eight GPIOs, the SPI port of the safety PMIC, the error output pin | IO pins; APB on BLK-aon-bus | REQ-IF-005, REQ-IF-006, REQ-SAF-008 |
| BLK-security | Security subsystem | Boot ROM, OTP keys and monotonic counter, AES-256, SHA-256, TRNG and a public-key accelerator | APB and AXI on BLK-noc | REQ-SEC-001, REQ-SEC-002, REQ-SEC-003, REQ-SEC-006 |
| BLK-sys-ctrl | Clock, reset and power control | PLLs from the 25 MHz reference, reset sequencing, power-state control (D-Active to D-Off), clock and supply monitors | Reference clock pin; clocks, resets and power switches to every block; APB on BLK-aon-bus | REQ-CLK-002, REQ-SAF-013, REQ-PWR-003, REQ-PWR-004 |
| BLK-debug | Debug and test access | IEEE 1149.1 boundary scan and CoreSight behind the signed-token debug lock | JTAG pins; debug manager on BLK-noc | REQ-DBG-001, REQ-SEC-004 |
| BLK-io-ring | IO ring | Signal and power pads with ESD protection (2 kV HBM, 500 V CDM, 750 V on corner pins [S2]), IO level shifters and the bump map of the FCBGA package | Package balls; pad-side ports of every interface block | REQ-REL-001, REQ-REL-002, REQ-PKG-001 |
| BLK-pilot-io | Pilot stream interface | Pilot tile only: byte stream on the Tiny Tapeout pins, handshake, stream CRC and watchdog, fault-injection commands, status mode with error flags and a cycle counter | `ui_in[7:0]`, `uo_out[7:0]`, `uio[7:0]`, `clk`, `rst_n` | REQ-IF-007, REQ-AREA-002, REQ-PERF-009, REQ-DBG-002, REQ-CLK-001 |

## 4. Safety mechanisms of the ASIL B path

REQ-SAF-003 puts the camera input, image pipeline, CNN engine, DRAM path, application CPUs and network output at ASIL B [S2]. Every block on that path has a mechanism with a diagnostic-coverage target; the FMEDA of S11 (VP-033) confirms the targets against REQ-SAF-004 to REQ-SAF-006. ADR-0008 records the choices.

| Block | Mechanism | Faults covered | DC target | Verified by |
| --- | --- | --- | --- | --- |
| BLK-csi2 | Packet CRC and header ECC; line and frame counters; the sensor's embedded frame counter compared by the island | Corrupted, dropped or frozen camera data | 99% [A7] | VP-046 |
| BLK-isp | Two-line known pattern through the pipeline every vertical blanking, output signature compared by the island; line buffers with SECDED; per-frame statistics within bounds; configuration readback | Permanent datapath faults within one frame; memory faults; stuck configuration | 90% [A7] | VP-047 |
| BLK-cnn-array, BLK-cnn-vector | Lockstep of both copies including the accumulator adders and write-back; accumulator and vector memories with SECDED and address-in-ECC; start-up logic BIST | Datapath, control and memory faults of the engine | 99% [A7] | VP-008, VP-010 |
| BLK-sram, BLK-ddr | SECDED with the address in the code, scrubbing; inline ECC with the address on LPDDR4X | Memory bit errors and wrong-address accesses | 99% [A7] | VP-011, VP-014 |
| BLK-noc | SECDED code bits carried end to end; parity on address and control; duplicated arbitration compared; timeout per manager; firewalls for the QM parts | Corrupted, misrouted or lost transfers; interference from QM software and the QM sign classifier | 90% [A7] | VP-048 |
| BLK-cpu | ECC and parity on the caches; ASIL B post-processing on both cores with result hashes compared by the island; software test library at start-up and every 100 ms; program-flow checkpoints in the island's watchdog | Core, cache and control faults in box decoding, NMS, lane fitting and list formatting | 90% [A7] | VP-049 |
| BLK-can, BLK-eth | CRC and frame counter on every list, checked by the receiver (REQ-SAF-014) | Corrupted, repeated or stale lists | 99% [A7] | VP-020, VP-021 |
| BLK-aon-bus, BLK-periph, BLK-sys-ctrl | Parity and response timeout on the always-on bus; PMIC question-and-answer watchdog; clock and supply monitors | Loss of the safe-state path; common-cause clock and supply faults | 90% [A7] | VP-023, VP-025, VP-050 |
| BLK-safety-island | Dual-core lockstep developed to ASIL D | Island faults | 99% [A7] | VP-044 |

## 5. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 array registers | BLK-cnn-array | 16 | 128 | The double-buffered 64 x 64 weight tile of each lockstep copy; activations and partial sums in flight | REQ-PERF-005, REQ-NUM-001 |
| L1 accumulator buffer | BLK-cnn-array | 128 | 512 | INT32 partial sums of up to 256 positions x 64 columns per bank, two banks | REQ-NUM-001, REQ-PERF-005 |
| L1 vector memory | BLK-cnn-vector | 96 | 64 | 64 KiB of vector operands and tables, 32 KiB of DSP program | REQ-NUM-002 |
| L2 shared SRAM | BLK-sram | 1952 | 256 | Activation buffers, weight cache (two 256 KiB halves for streaming), image-pipeline line buffers, shared memory | REQ-MEM-002, REQ-MEM-005 |
| L2 safety-island TCM | BLK-safety-island | 96 | 3.2 | Safety-island code and data, in the always-on domain | REQ-MEM-002, REQ-SAF-009 |
| DRAM | — | 2097152 | 12.8 | Network weights, activation spill, camera frames, software | REQ-MEM-001, REQ-MEM-004 |
| Boot flash | — | 32768 | 0.2 | Signed boot images, firmware and networks | REQ-IF-004 |

- On-chip SRAM: the S3 SRAM tree's 2048 KiB is 1952 KiB of shared SRAM plus the safety island's 96 KiB, which moves into the island's TCM so that it stays powered in D-Standby with the island; both are SECDED-protected, so REQ-MEM-002's 2 MB holds [S1] [S2]. The shared SRAM keeps the tree's 960 KiB of activation buffers, 512 KiB of weight cache and 128 KiB of line buffers, and 352 KiB shared [S2]. The 128 KiB accumulator and the vector DSP's 96 KiB are additional.
- L0 bandwidth: each cycle a copy takes 64 INT8 activations and, on the last pass of a reduction, emits 64 requantised INT8 results, (64 + 64) bytes x 1.0 GHz = 128 GB/s [A1].
- L1 accumulator bandwidth: each pass reads and writes 64 INT32 partial sums per cycle, 2 x 64 x 4 bytes x 1.0 GHz = 512 GB/s, served by position-interleaved single-port sub-banks [A1].
- L2 bandwidth: 16 banks of 16 bytes at 1.0 GHz = 256 GB/s [A2]: the array's 128 bytes per cycle plus at most 16 bytes of weight-tile reloads (4 KiB per 256-position chunk) leave the vector DSP, the DMA and the image pipeline their share.
- DRAM: 2 GB addressed (REQ-MEM-004) = 2,097,152 KB; boot flash 32 MB holds the images of about 21 MB with room for an update slot [S2] [A4].

## 6. Hardware and software partition

| Function | Partition | Block | States | Rationale |
| --- | --- | --- | --- | --- |
| Convolutions and fully connected layers of WL-01, WL-04 and WL-06 | HW | BLK-cnn-array | D-Active | Carry the 43.87 G operations per frame of WL-03 (RUN-91badfb362) |
| Requantisation and ReLU, SiLU or sigmoid at write-back | HW | BLK-cnn-array | D-Active | One table lookup per output in the write-back pipeline; YOLOX's SiLU after every convolution costs no extra pass |
| Pooling, upsampling, concatenation, residual add, arg-max | FW | BLK-cnn-vector | D-Active | Kernels on the vector DSP; new operators need firmware, not a respin (REQ-SW-001) |
| Layer sequencing, weight streaming, spill and fill | HW | BLK-cnn-dma | D-Active | Descriptor chains run without a CPU round trip per layer |
| Descriptor-chain building and network loading | SW | BLK-cpu | D-Active, D-Idle | Driver on the application cores, once per network load |
| Box decoding, non-maximum suppression, lane fitting, tracking | SW | BLK-cpu | D-Active | Branchy, small; 5 ms in the S3 latency tree [S2]; run on both cores for the redundant comparison |
| HDR merge, demosaic, denoise, tone map, scaling | HW | BLK-isp | D-Active | Fixed-function at the camera's pixel rate (REQ-PERF-007) |
| Safety monitoring, error aggregation, safe state, diagnosis | FW | BLK-safety-island | D-Active, D-Idle, D-Standby, D-Safe | Independent of the ASIL B path (REQ-SAF-009); runs in every powered state |
| PMIC watchdog service, CAN wake and power requests in standby | HW | BLK-aon-bus | D-Active, D-Idle, D-Standby, D-Safe | The island's register path to the PMIC SPI, CAN and the power controller never crosses a switchable domain |
| Power-state control, clock and supply monitoring | HW | BLK-sys-ctrl | D-Active, D-Idle, D-Standby, D-Safe | Always on; owns the transitions |
| Secure boot and update verification | FW | BLK-security | D-Active | Boot ROM plus firmware-updatable signature code (REQ-SEC-006) |
| List CRC and frame counter | SW | BLK-cpu | D-Active | End-to-end protection checked by the receiving ECU (REQ-SAF-014) |
| Object and lane lists on CAN-FD | HW | BLK-can | D-Active | Vehicle network output |
| Quantisation and network compilation | SW | — | — | Offline toolchain on the Tier-1's computers (REQ-SW-001, REQ-SW-002) |
| Pilot weight, input and result streaming | Host | — | — | The Tiny Tapeout devkit's microcontroller drives the pilot pins (WL-12) |

## 7. Interconnect and interfaces

- Memory path: LPDDR4X-3200 x32 gives 3200 MT/s x 4 bytes = 12.8 GB/s [S2]; the DDR controller's AXI port is 256 bits at 800 MHz = 25.6 GB/s [A5], twice the DRAM peak, so the fabric does not lower the roofline's memory roof.
- Topology: one AXI crossbar with QoS classes (image pipeline real-time, CNN DMA bulk, CPU low latency), as the S3 DRAM budget assumes; a NoC is not needed for six managers [A5]. The CNN DMA is the only CNN manager, so the array never stalls on CPU traffic directly.
- Always-on path: the safety island reaches the PMIC SPI, the error pin, the CAN controllers and the power controller through BLK-aon-bus, never through the switchable crossbar, so the D-Standby watchdog service and CAN wake work while BLK-noc is off. While the main domain is on, the crossbar is the bus's second manager, for the CPUs' CAN traffic and the sensor's I2C and GPIOs.
- Host and vehicle links: CAN-FD at 5 Mbit/s and 1 Gbit/s Ethernet carry the object list, about a kilobyte per frame [A6], far below either link's rate; they never carry weights.
- Cross-check with the model: the engine moves 106.5 MB per frame (RUN-91badfb362), 3.19 GB/s at 30 frames/s, and the image pipeline and CPUs 1.65 GB/s, 4.84 GB/s together, 38% of the 12.8 GB/s peak, inside REQ-MEM-003's 6.4 GB/s.

## 8. Review

Reviewed on 2026-12-17 by the chief-architect: the selection (CAND-02 at DP-06, ADASVISIONSOC-AP-ARCHITECTURE-SELECTION), this specification, the design space and the KPIs of RUN-374668d5ca. Accepted as the architecture for S5: the array size, the accumulator, the safety mechanisms of section 4 and the always-on bus. ADR-0006 stays `Proposed` until the user accepts it at G3, with ADR-0007 and ADR-0008. The thinnest points the user should weigh: KPI-07 at 12.48% margin rests on the utilisation derate (RISK-018), and the die estimate is 6.4% under REQ-AREA-001 (RISK-021).

## Sources

- [S1] Project file `docs/architecture-and-plan/architecture/design-space.md` (ADASVISIONSOC-AP-DESIGN-SPACE) and its sweep run RUN-41d1f7d2ba: DP-06, 8192 MACs in lockstep, 1000 MHz, 1952 KB of shared SRAM, 7.31 GB/s for the engine.
- [S2] Project files `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS: REQ-MEM-001 LPDDR4X 3200 MT/s x32, 12.8 GB/s; REQ-MEM-002 2 MB with SECDED; REQ-MEM-004 2 GB; REQ-IF-004 about 21 MB of firmware and networks; REQ-REL-001 2000 V HBM; REQ-REL-002 500 V CDM and 750 V on corner pins; REQ-SAF-003 ASIL allocation; REQ-SAF-004 to REQ-SAF-006 SPFM 90%, LFM 60%, 10 FIT) and `ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET: SRAM tree 960, 512, 128, 96 and 96 KiB of 2048 KiB; 5 ms post-processing leaf).

## Assumptions

- [A1] Array operand bandwidth: 64 activation bytes in and 64 requantised bytes out per cycle at 1.0 GHz = 128 GB/s per copy; INT32 partial sums move between the array and the accumulator buffer, 64 reads and 64 writes of 4 bytes per cycle.
- [A2] SRAM organisation for S5: 16 banks of 16-byte words plus SECDED, one access per bank per cycle at 1.0 GHz.
- [A3] Vector DSP with 64 KiB of data memory, 32 KiB of program memory and a 64-byte load path per cycle, the class of the TDA4VM's C71 vector DSP (REF-ti-tda4vm).
- [A4] 32 MB octal-SPI NOR flash: two image slots of up to 16 MB for authenticated updates (REQ-SEC-003); octal SPI at 200 MHz moves about 200 MB/s.
- [A5] AXI data width 256 bits at an 800 MHz fabric clock; six managers on one crossbar; confirmed in S5 clock planning.
- [A6] Object and lane list of at most 100 objects at about 10 bytes each plus lane points, about 1 KB per frame, 30 KB/s at 30 frames/s.
- [A7] Diagnostic-coverage targets follow the ISO 26262-5 Annex D ratings the mechanisms are usually credited with (high, 99%, for lockstep, ECC, CRC and end-to-end protection; medium to high, 90%, for software test libraries with redundant execution, signature tests of a datapath and bus parity with timeouts); targets to be confirmed by the FMEDA (VP-033), Low confidence until then.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First draft for DP-03: 19 blocks, memory hierarchy, partition, interconnect arithmetic |
| 0.2 | 2026-12-16 | chief-architect | Added BLK-io-ring: the S5 area split found the pad ring and ESD protection (S3 leaf "IO, clocking and test") without a block |
| 0.3 | 2026-12-17 | chief-architect | Rework after the G3 pre-review: DP-06 (64 x 64 array); 128 KiB accumulator buffer; write-back activation; vector-DSP program memory; safety mechanisms with DC targets for the camera input, image pipeline, interconnect, CPUs and outputs; REQ-SAF-001 to REQ-SAF-003 allocated; new BLK-aon-bus and the island's own TCM for D-Standby; Partition `States`; chief-architect review |
| 0.4 | 2026-12-17 | chief-architect | Re-recorded RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the mapping script; results unchanged |
