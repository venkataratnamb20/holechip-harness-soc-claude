# System requirements specification: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** SCS-1 smart-camera vision SoC [S1]
**Accountable:** chief-architect
**Inputs:** `docs/product-research/requirements/prd.md`, `docs/product-research/concept/mrd.md` (frozen), `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/concept/nre-cost-model.md`, ADR-0001, ADR-0002, ADR-0003

## 1. Scope and profiles

- **Production** (`[Prod]`): the SCS-1 die in a system-in-package with in-package DDR3L, on a 22 nm commercial node on the deferred track [S4] (ADR-0003).
- **Pilot** (`[Pilot]`): the WL-14 NPU convolution slice in a 4x4-tile Tiny Tapeout TTIHP27a project on IHP SG13G2 [S4][S5] (ADR-0001). The pilot proves the slice bit-exact, not production speed or power.
- **Both** (`[Both]`): rows that bind pilot and production alike.
- Profile `edge`, business model `commercial`, automotive off (no `SAF` rows), product kind SoC. The `NUM` area applies because the NPU computes in INT8 and INT16.

## 2. Conventions

- One `shall` per row; workload conditions live in `WL-` IDs of the workload catalogue [S3].
- Numbers carry `[S#]` or `[A#]` tags listed in this file. Block budgets live in `ppa-budget.md`, power states in `power-states.md`, interfaces in `interfaces.md`, datasheet rows in `target-spec-sheet.md`; those files cite the `REQ-` IDs below.
- Row status `Approved` once the chief-architect accepts the row; the document's own status stays `Draft` until G2.

## 3. MVP scale

The MRD declares SCS-1 a scaled-down camera SoC [S2]. Rows at the declared scale start their Rationale with `MVP-scaled:`.

| REQ | MVP target | Market reference | Scale |
| --- | --- | --- | --- |
| REQ-PERF-001 | 20 frames/s on YOLO11n at 1.0 TOPS [S3] | Hailo-15L 146 frames/s at 7 TOPS [S14] | A seventh of the frame rate at a seventh of the TOPS |
| REQ-PERF-005 | 1.0 TOPS INT8 [A1] | RV1106G3 1.0 TOPS, AM62A3 1 TOPS [S8][S14] | Kept |
| REQ-PERF-006 | 245 MPixel/s, one sensor [S3] | CV25S up to 504 MPixel/s, up to three sensors [S14] | About half; one sensor |
| REQ-PERF-008 | 2688 x 1520 at 30 frames/s [S3] | CV25S 4KP30+ [S14] | About 49% of the 4K pixels |
| REQ-PERF-010 | Two streams plus JPEG [S3] | CV25S up to eight streams [S14] | A quarter of the streams |
| REQ-MEM-001 | 2 Gb DDR3L, 16-bit, in package [S2] | RV1106G3 2 Gb DDR3L 16-bit [S8]; CV25S 32-bit LPDDR4 [S14] | Kept at RV1106G3; half the CV25S bus width |
| REQ-PERF-015 | One RV64GC core at 1.0 GHz or more [A6] | CV25S quad Cortex-A53 up to 1 GHz [S14] | A quarter of the cores |
| REQ-IF-002 | 10/100 Ethernet MAC, RMII, no PHY [A8] | RV1106 10/100 with embedded PHY [S8]; CV25S gigabit [S14] | PHY removed |

## 4. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Detection rate, WL-01 | The production device shall run WL-01 at 20 [S3] frames/s or more on its NPU. | MVP-scaled: Hailo-15L reaches 146 frames/s [S14]; 20 frames/s matches its frames/s per TOPS at 1.0 TOPS (ADR-0002) and covers MR-001. | PR-001 | chief-architect | Must | frames/s >= 20 [S3] on WL-01, NPU inference only | Test | Approved |
| REQ-PERF-002 | [Prod] Permissive detector rate, WL-03 | The production device shall run WL-03 at 30 [S3] frames/s or more on its NPU. | Customers ship permissively licensed detectors (MR-011). | PR-001, PR-014 | chief-architect | Must | frames/s >= 30 [S3] on WL-03 | Test | Approved |
| REQ-PERF-003 | [Prod] Classification rate, WL-05 | The production device shall run WL-05 at 25 [S3] frames/s or more in SingleStream. | Comparable with MLPerf Inference Edge classification (MR-019). | PR-023 | chief-architect | Could | frames/s >= 25 [S3] at the 90th-percentile SingleStream latency on WL-05 | Test | Approved |
| REQ-PERF-004 | [Prod] Pre-filter latency, WL-07 | The production device shall finish one WL-07 inference within 2 [S3] ms. | Battery doorbells filter false motion before full wake (MR-013). | PR-017 | chief-architect | Could | latency <= 2 [S3] ms per inference on WL-07 | Test | Approved |
| REQ-PERF-005 | [Prod] NPU peak compute | The production device shall provide 1.0 [A1] TOPS or more of dense INT8 NPU compute at its nominal NPU clock. | MVP-scaled: kept at the RV1106G3 and AM62A3 level [S8][S14]; headline datasheet figure behind REQ-PERF-001. | PR-001 | chief-architect | Must | peak >= 1.0 [A1] TOPS INT8 dense, 2 operations per MAC | Analysis | Approved |
| REQ-PERF-006 | [Prod] ISP pixel rate, WL-09 | The production device shall process WL-09 at an ISP input pixel rate of 245 [S3] MPixel/s or more with two-exposure HDR and 3D noise reduction enabled. | MVP-scaled: CV25S accepts up to 504 MPixel/s [S14]; one 4MP sensor is the declared scale (MR-005). | PR-006 | chief-architect | Must | ISP input >= 245 [S3] MPixel/s on WL-09 with every stage enabled | Test | Approved |
| REQ-PERF-007 | [Prod] Sensor resolution | The production device shall accept one image sensor of up to 2688 x 1520 [S3] pixels at 30 [S3] frames/s in two-exposure line-interleaved HDR. | Defines the single-sensor 4MP tier (MR-005). | PR-006 | chief-architect | Must | pass: 2688 x 1520 at 30 frames/s HDR captured without dropped frames for 60 s | Test | Approved |
| REQ-PERF-008 | [Prod] H.265 main stream, WL-10 | The production device shall encode WL-10 in H.265 Main profile, Level 5.0 [S8], at 30 [S3] frames/s in real time. | MVP-scaled: CV25S encodes up to 4KP30+ [S14] (MR-003). | PR-003 | chief-architect | Must | >= 30 [S3] frames/s on WL-10, no dropped frame over 60 s | Test | Approved |
| REQ-PERF-009 | [Prod] H.264 main stream | The production device shall encode WL-10 in H.264 High profile at 30 [S3] frames/s in real time. | Older viewers and NVRs need H.264 (MR-003). | PR-004 | chief-architect | Should | >= 30 [S3] frames/s on WL-10 in H.264 | Test | Approved |
| REQ-PERF-010 | [Prod] Concurrent streams, WL-11 | The production device shall encode the WL-11 sub-stream and one JPEG snapshot per second concurrently with REQ-PERF-008. | MVP-scaled: two streams plus JPEG against up to eight streams on CV25S [S14] (MR-004). | PR-005 | chief-architect | Must | pass: WL-10 and WL-11 run together with no dropped frame over 60 s | Test | Approved |
| REQ-PERF-011 | [Prod] Encoder bitrate | The production device shall sustain a main-stream bitrate of up to 16 [A7] Mbit/s in CBR and VBR modes. | Professional 4MP recording at high quality (MR-003). | PR-003 | chief-architect | Should | bitrate >= 16 [A7] Mbit/s in CBR, rate error <= 5% [A7] over 60 s | Test | Approved |
| REQ-PERF-012 | [Prod] Concurrent pipeline | The production device shall run WL-01 at the REQ-PERF-001 rate concurrently with WL-09, WL-10 and WL-11. | The WL-12 pipeline is the product (MR-001, MR-006). | PR-001, PR-007 | chief-architect | Must | pass: all four workloads meet their targets together for 60 s | Test | Approved |
| REQ-PERF-013 | [Prod] Wake to first frame, WL-13 | The production device shall store the first encoded frame within 500 [S3] ms of a wake edge from the standby state. | Doorbells must catch the visitor (MR-012). | PR-016 | chief-architect | Should | latency <= 500 [S3] ms on WL-13 | Test | Approved |
| REQ-PERF-014 | [Prod] Detection metadata | The production device shall make the detection boxes of every WL-01 frame available to application software within one frame time. | Counting, tracking and ONVIF metadata use the boxes (MR-018, MR-014). | PR-022, PR-018 | chief-architect | Could | latency <= 33 [A19] ms from NPU completion to boxes in CPU memory | Test | Approved |
| REQ-PERF-015 | [Prod] Application core | The production device shall implement one 64-bit application core with the RISC-V RV64GC instruction set and an MMU that runs Linux. | MVP-scaled: one core against four on CV25S [S14]; runs RTSP, ONVIF and tracking (MR-015, MR-018). | PR-019, PR-022 | chief-architect | Should | pass: Linux boots and runs the reference application | Inspection | Approved |
| REQ-PERF-501 | [Pilot] Slice cycles, WL-14 | The pilot tile shall compute one WL-14 layer in 20,000 [A12] core clock cycles or fewer, excluding serial transfers. | Proves the MAC array schedule at small scale (MR-020). | PR-024 | chief-architect | Should | cycles <= 20,000 [A12] in RTL simulation | Simulation | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] INT8 datapath | The device shall multiply INT8 weights by INT8 activations and accumulate in 24-bit or wider registers with per-channel requantisation to INT8. | INT8 is the deployment format of every WL network row (MR-002). | PR-001, PR-024 | chief-architect | Must | pass: datapath widths confirmed in RTL and against the golden model | Inspection | Approved |
| REQ-NUM-002 | [Prod] INT16 layers | The production device shall run individual layers with INT16 activations when the compiler selects them for accuracy. | Recovers accuracy on sensitive layers (MR-002). | PR-002 | chief-architect | Should | pass: a mixed INT8 and INT16 WL-01 graph runs bit-exact with the golden model | Simulation | Approved |
| REQ-NUM-003 | [Prod] Detection accuracy, WL-02 and WL-04 | The production device shall reach 97% [S3] or more of the FP32 mAP on WL-02 and on WL-04. | Quantisation must not trade accuracy for speed (MR-002). | PR-002 | chief-architect | Must | mAP >= 97% [S3] of FP32 on WL-02 and on WL-04 | Test | Approved |
| REQ-NUM-004 | [Prod] Classification accuracy, WL-06 | The production device shall reach 99% [S3] or more of the FP32 top-1 accuracy on WL-06. | MLPerf quality target for comparability (MR-019). | PR-023 | chief-architect | Could | top-1 >= 99% [S3] of FP32 on WL-06 | Test | Approved |
| REQ-NUM-501 | [Pilot] Bit-exact slice, WL-14 | The pilot tile shall produce WL-14 outputs identical to the golden model. | The pilot proves the arithmetic on silicon (MR-020). | PR-024 | chief-architect | Should | 100% [S3] of output bytes equal to the golden model | Test | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] In-package DRAM | The production device shall contain 2 Gb [S2] of DDR3L DRAM with a 16-bit [S2] interface inside its package. | MVP-scaled: kept at the RV1106G3 level [S8]; no DRAM on the camera board (MR-007). | PR-008 | chief-architect | Should | pass: package contains a 2 Gb x16 DDR3L die | Inspection | Approved |
| REQ-MEM-002 | [Prod] DRAM bandwidth | The production device shall run its DRAM at DDR3L-1866 [A2], giving 3,732 [A2] MB/s peak. | The WL-12 pipeline must fit the 16-bit bus (MR-005, MR-006; RISK-010). | PR-006, PR-008 | chief-architect | Must | peak >= 3,732 [A2] MB/s at 1,866 MT/s on 16 bits | Analysis | Approved |
| REQ-MEM-003 | [Prod] DRAM traffic headroom | The production device shall keep the WL-12 pipeline's DRAM traffic at 70% [A2] of peak bandwidth or below. | Leaves refresh, page-miss and burst headroom (RISK-010). | PR-007 | chief-architect | Must | traffic <= 2,612 [A2] MB/s on WL-12, from the PPA budget and then measured | Analysis | Approved |
| REQ-MEM-004 | [Prod] On-chip SRAM | The production device shall provide 1,024 [A3] KiB of on-chip SRAM, including 512 [A3] KiB for the NPU. | Keeps detector activations on chip and cuts DRAM traffic (MR-001, MR-006). | PR-001, PR-007 | chief-architect | Should | pass: SRAM map shows >= 1,024 [A3] KiB with >= 512 [A3] KiB for the NPU | Inspection | Approved |
| REQ-MEM-005 | [Prod] Always-on SRAM | The production device shall retain 32 [A3] KiB of always-on SRAM in the standby and off states. | Holds wake context for the fast doorbell resume (MR-012). | PR-016 | chief-architect | Should | pass: 32 [A3] KiB retained through a standby cycle | Test | Approved |
| REQ-MEM-501 | [Pilot] Slice SRAM | The pilot tile shall hold the WL-14 weights and line buffer in one 2 [S12] KiB IHP SRAM macro. | Uses the PDK's own SRAM, as production will (MR-020). | PR-024 | chief-architect | Should | pass: one 1024 x 16 macro instantiated and tested | Inspection | Approved |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Pipeline power, WL-12 | The production device shall consume 1,000 [S3] mW or less, in-package DRAM included, while running WL-12. | Fanless doorbells and cameras; half of the 1-TOPS reference (MR-006). | PR-007 | chief-architect | Must | <= 1,000 [S3] mW average over 60 s at 25 °C, typical silicon | Test | Approved |
| REQ-PWR-002 | [Prod] Idle power | The production device shall consume 150 [A4] mW or less in the idle state. | A connected camera waiting for motion (MR-006). | PR-007 | chief-architect | Should | <= 150 [A4] mW at 25 °C in the idle state of power-states.md | Test | Approved |
| REQ-PWR-003 | [Prod] Standby power | The production device shall consume 25 [A4] mW or less in the standby state, DRAM in self-refresh. | Battery doorbells sleep between events (MR-012). | PR-016 | chief-architect | Should | <= 25 [A4] mW at 25 °C in the standby state | Test | Approved |
| REQ-PWR-004 | [Prod] Off power | The production device shall consume 1 [A4] mW or less in the off state with only the always-on domain powered. | Long battery storage and shipping mode (MR-012). | PR-016 | chief-architect | Could | <= 1 [A4] mW at 25 °C in the off state | Test | Approved |
| REQ-PWR-005 | [Prod] Doorbell average power | The production device shall average 30 [A5] mW or less over the doorbell duty cycle of power-states.md. | Battery life is the doorbell buyer's metric (MR-012, MR-006). | PR-007, PR-016 | chief-architect | Should | average <= 30 [A5] mW on the duty cycle, from state powers | Analysis | Approved |
| REQ-PWR-501 | [Pilot] Slice power | The pilot tile shall consume 25 [A13] mW or less at 1.2 [S7] V core supply while running WL-14 at its nominal clock. | Bounds the pilot power for bring-up; no product target (MR-020). | PR-024 | chief-architect | Could | <= 25 [A13] mW measured on the dev kit | Test | Approved |

### AREA: area and logic size

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Logic size | The production device shall implement its logic in 6,500 [A11] kGE or fewer, SRAM and PHYs excluded. | Bounds die cost behind the USD 4.50 unit cost (MR-008). | PR-009 | chief-architect | Should | logic <= 6,500 [A11] kGE after synthesis | Analysis | Approved |
| REQ-AREA-501 | [Pilot] Tile footprint | The pilot tile shall fit a 4x4 [S6] Tiny Tapeout IHP tile project of 500,960 [S6] µm² outline. | The tile fit of the NRE model (ADR-0001, MR-020). | PR-024 | chief-architect | Should | pass: placed design passes the TTIHP27a precheck in 4x4 tiles | Inspection | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] Camera input | The production device shall receive sensor data over a 4-lane [S8] MIPI CSI-2 D-PHY receiver at up to 1.5 [S8] Gbit/s per lane. | Carries the two-exposure 4MP stream (MR-005). | PR-006 | requirements-engineer | Must | pass: WL-09 input received error-free for 60 s on 4 lanes | Test | Approved |
| REQ-IF-002 | [Prod] Ethernet | The production device shall provide one 10/100 Mbit/s Ethernet MAC with an RMII interface to an external PHY. | MVP-scaled: RV1106 embeds the PHY [S8]; wired cameras stream over Ethernet (MR-015). | PR-019 | requirements-engineer | Must | pass: RTSP stream of WL-10 at 100 Mbit/s link | Test | Approved |
| REQ-IF-003 | [Prod] Wi-Fi host link | The production device shall provide one 4-bit SDIO 3.0 host port for a Wi-Fi module. | Wireless cameras and doorbells (MR-015). | PR-019 | requirements-engineer | Must | pass: RTSP stream of WL-10 over an SDIO Wi-Fi module | Test | Approved |
| REQ-IF-004 | [Prod] USB | The production device shall provide one USB 2.0 high-speed dual-role port. | Wi-Fi or LTE modules and factory programming (MR-015). | PR-019 | requirements-engineer | Should | pass: enumerates at 480 [A8] Mbit/s as host and as device | Test | Approved |
| REQ-IF-005 | [Prod] SD card | The production device shall provide one 4-bit SD card host port for local recording. | Cameras record to SD cards (MR-003). | PR-025 | requirements-engineer | Should | pass: WL-10 recorded to an SD card for 60 s without loss | Test | Approved |
| REQ-IF-006 | [Prod] Boot flash | The production device shall boot from SPI NOR or SPI NAND flash over a quad SPI interface. | Low-cost cameras boot from SPI flash (MR-015). | PR-025 | requirements-engineer | Must | pass: secure boot from SPI NOR and from SPI NAND | Test | Approved |
| REQ-IF-007 | [Prod] Audio | The production device shall provide one I2S port and a 2-channel [A8] PDM microphone input. | Two-way talk on doorbells (MR-016). | PR-020 | requirements-engineer | Should | pass: duplex audio at 16 [A8] kHz on the reference board | Demonstration | Approved |
| REQ-IF-008 | [Prod] Low-speed IO | The production device shall provide 3 [A8] I2C, 3 [A8] UART, 2 [A8] SPI and 8 [A8] PWM controllers and 40 [A8] or more GPIOs. | Sensor control, IR-cut filter, IR LEDs, PIR and button inputs (MR-015, MR-012). | PR-019, PR-016 | requirements-engineer | Should | pass: pin map shows every instance on the package | Inspection | Approved |
| REQ-IF-501 | [Pilot] Slice host link | The pilot tile shall load weights and activations and return results over an SPI slave port on the Tiny Tapeout tile pins at up to 10 [A14] MHz. | The tile exposes 8 inputs, 8 outputs and 8 bidirectional pins [S6] (MR-020). | PR-024 | requirements-engineer | Should | pass: WL-14 vectors loaded and read back at 10 [A14] MHz | Test | Approved |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] ONNX import | The production device's NPU compiler shall import ONNX models of opset 13 [A16] or later and compile WL-01, WL-03, WL-05 and WL-07 without hand-written kernels. | Software is the largest scorecard gap; customers bring their own models (MR-011). | PR-014 | product-manager | Must | pass: all four models compile and meet their WL targets | Demonstration | Approved |
| REQ-SW-002 | [Prod] Operator coverage | The production device's NPU shall execute every operator of WL-01, including the YOLO11 attention block, without falling back to the CPU. | CPU fallback would miss REQ-PERF-001 (MR-001, ADR-0002). | PR-001, PR-014 | product-manager | Must | pass: compiler report shows 0 [A16] CPU-fallback operators on WL-01 | Inspection | Approved |
| REQ-SW-003 | [Prod] Model zoo | The production device's SDK shall publish frame rate, accuracy and SoC power for WL-01, WL-03 and WL-05 at launch. | Buyers compare published model-zoo numbers (MR-021). | PR-015 | product-manager | Should | pass: model-zoo table released with the SDK | Inspection | Approved |
| REQ-SW-004 | [Prod] Reference camera software | The production device's Linux BSP shall include an RTSP server and an ONVIF Profile T [S11] reference application with H.265 streaming, detection metadata and two-way audio. | ONVIF features for professional cameras (MR-014). | PR-018 | product-manager | Should | pass: ONVIF client streams H.265, metadata and audio from the reference camera | Demonstration | Approved |
| REQ-SW-005 | [Both] Golden model | The device shall have a Python golden model of the NPU datapath that the pilot and the production RTL are checked against. | One reference for the pilot and the product (MR-020, MR-002). | PR-024, PR-002 | product-manager | Should | pass: golden model reproduces the WL-14 vectors and a WL-01 layer bit-exact | Simulation | Approved |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Secure boot | The production device shall verify an ECDSA P-256 [A17] signature over SHA-256 [A17] of each boot stage against a key hash in OTP before running it. | CRA obligations apply from 11 December 2027 [S10] (MR-009). | PR-010 | chief-architect | Must | pass: unsigned and modified images rejected at every stage | Test | Approved |
| REQ-SEC-002 | [Prod] Crypto engine | The production device shall accelerate AES-128 and AES-256 [A17] and SHA-256 [A17] in hardware. | Encrypted streams and storage (MR-009). | PR-011 | chief-architect | Must | pass: NIST test vectors pass for each algorithm | Test | Approved |
| REQ-SEC-003 | [Prod] Random numbers | The production device shall provide a hardware true random number generator. | Keys and TLS sessions (MR-009). | PR-011 | chief-architect | Must | pass: output passes the NIST SP 800-22 [A17] statistical suite | Test | Approved |
| REQ-SEC-004 | [Prod] Key storage | The production device shall provide 8 [S8] kbit or more of one-time-programmable memory readable only by the secure boot and crypto logic. | Protected keys (MR-009). | PR-011 | chief-architect | Must | pass: OTP key reads from non-secure software return no data | Test | Approved |
| REQ-SEC-005 | [Prod] Anti-rollback | The production device shall reject a signed firmware image whose version is lower than an OTP monotonic counter. | Signed updates must not roll back (MR-009). | PR-012 | chief-architect | Must | pass: older signed image rejected after a counter increment | Test | Approved |
| REQ-SEC-006 | [Prod] Debug lock | The production device shall disable JTAG access after provisioning unless an authenticated unlock is presented. | Debug ports are an attack path (MR-009). | PR-010 | chief-architect | Must | pass: locked part refuses JTAG without the unlock token | Test | Approved |

### PKG: package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] SiP package | The production device shall come in a QFN-class system-in-package of 12.3 x 12.3 [S8] mm or smaller with 128 [S8] or more pins. | Low-cost boards of the RV1106 class (MR-007, MR-008). | PR-008, PR-009 | requirements-engineer | Should | pass: package drawing within 12.3 x 12.3 [S8] mm, >= 128 [S8] pins | Inspection | Approved |
| REQ-PKG-501 | [Pilot] Pilot package | The pilot tile shall be delivered on the Tiny Tapeout dev kit carrier. | Bring-up without a custom board (MR-020). | PR-024 | requirements-engineer | Could | pass: pilot runs on the dev kit | Demonstration | Approved |

### REL: reliability and environment

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] Consumer temperature | The production device shall meet its performance requirements at ambient temperatures from -20 to +85 °C [S8] in its consumer bin. | Outdoor consumer cameras (MR-017). | PR-021 | requirements-engineer | Should | pass: WL-12 at -20 and +85 °C [S8] ambient | Test | Approved |
| REQ-REL-002 | [Prod] Industrial temperature | The production device shall meet its performance requirements at ambient temperatures from -40 to +85 °C [A2] in its industrial bin. | Professional outdoor cameras (MR-017, IDEA-02). | PR-021 | requirements-engineer | Should | pass: WL-12 at -40 and +85 °C ambient | Test | Approved |
| REQ-REL-003 | [Prod] Junction temperature | The production device shall operate at junction temperatures up to 125 [S8] °C. | Matches the reference part's limit (MR-017). | PR-021 | requirements-engineer | Should | Tj max >= 125 [S8] °C in characterisation | Test | Approved |
| REQ-REL-004 | [Prod] ESD robustness | The production device shall withstand 2 [A9] kV human-body-model and 500 [A9] V charged-device-model discharges on every pin. | Camera assembly and field handling (MR-017). | PR-021 | requirements-engineer | Should | HBM >= 2 [A9] kV and CDM >= 500 [A9] V | Test | Approved |
| REQ-REL-005 | [Prod] Operating life | The production device shall pass 1,000 [A9] hours of high-temperature operating life stress without failure. | Cameras run continuously for years (MR-017). | PR-021 | requirements-engineer | Should | 0 failures after 1,000 [A9] h HTOL | Test | Approved |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Prod] Debug access | The production device shall provide an IEEE 1149.1 JTAG port and a UART console for bring-up. | Bring-up and failure analysis (MR-015). | PR-019 | requirements-engineer | Should | pass: JTAG halts the application core and the console prints the boot log | Demonstration | Approved |
| REQ-DBG-501 | [Pilot] Slice read-out | The pilot tile shall return its accumulators and status over the REQ-IF-501 port. | Bit-exact checks at bring-up (MR-020). | PR-024 | requirements-engineer | Should | pass: every accumulator readable after a WL-14 run | Demonstration | Approved |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Application core clock | The production device shall run its application core at 1.0 [A6] GHz or more. | Linux, RTSP and tracking headroom (MR-015). | PR-019 | chief-architect | Should | fmax >= 1.0 [A6] GHz at typical corner | Test | Approved |
| REQ-CLK-002 | [Prod] NPU clock | The production device shall run its NPU at 500 [A1] MHz or more. | Sets the REQ-PERF-005 peak (MR-001). | PR-001 | chief-architect | Should | fmax >= 500 [A1] MHz at typical corner | Analysis | Approved |
| REQ-CLK-003 | [Prod] Reference clocks | The production device shall run from a 24 [A8] MHz crystal and keep time from a 32.768 [A8] kHz crystal in the always-on domain. | Standard camera board clocks (MR-015). | PR-019 | chief-architect | Must | pass: PLLs lock from 24 [A8] MHz; RTC runs in the off state | Test | Approved |
| REQ-CLK-501 | [Pilot] Slice clock | The pilot tile shall run at 50 [A12] MHz on the Tiny Tapeout clock input. | Bounds the pilot timing closure on IHP SG13G2 (MR-020). | PR-024 | chief-architect | Should | timing met at 50 [A12] MHz in signoff; WL-14 passes at 50 [A12] MHz | Simulation | Approved |

### PROC: process and supply

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Prod] Production node | The production device shall be fabricated in a 22 nm [S4] planar commercial process. | Lower mask and IP cost for a first product (ADR-0003, MR-008). | PR-009 | chief-architect | Should | pass: foundry process named in the tapeout package | Inspection | Approved |
| REQ-PROC-002 | [Prod] Supply chain | The production device shall use no design IP, foundry, assembly or test service from an entity covered by FAR 52.204-25 [S9]. | Section 889-sensitive buyers (MR-010). | PR-013 | chief-architect | Must | pass: signed supplier declarations for every die, IP block, package and test step | Inspection | Approved |
| REQ-PROC-501 | [Pilot] Pilot process and shuttle | The pilot tile shall be built on IHP SG13G2 [S7] through Tiny Tapeout TTIHP27a, with GDS ready by 2027-03-01 [A12]. | ADR-0001; the run closes on 2027-03-08 [S5] (MR-020). | PR-024 | cad-engineer | Should | pass: GDS passes the TTIHP27a precheck by 2027-03-01 | Inspection | Approved |
| REQ-PROC-502 | [Pilot] Open flow | The pilot tile shall be implemented with the open-source flow and published under an open-source licence. | The open pilot evidence differentiator (MR-020). | PR-024 | cad-engineer | Should | pass: repository with RTL, flow scripts and test vectors is public | Demonstration | Approved |

## 5. Sizing behind REQ-MEM-002, REQ-MEM-003 and REQ-PERF-005

- **NPU peak:** 1,024 INT8 MACs [A1] x 2 operations x 500 MHz [A1] = 1.024 TOPS, at least the 1.0 TOPS of REQ-PERF-005.
- **WL-01 load:** 6.5 GFLOPs per frame x 20 frames/s = 130 GOPS, about 13% of the peak [S3].
- **DRAM peak:** 1,866 MT/s x 2 bytes = 3,732 MB/s [A2]; 70% of it is 2,612 MB/s [A2]. The PPA budget splits the WL-12 traffic into blocks under that cap.
- **Camera link:** two exposures x 2688 x 1520 x 12 bits x 30 frames/s = 2.94 Gbit/s before blanking [A18], below 4 lanes x 1.5 Gbit/s = 6 Gbit/s [S8].

## 6. Change control

After G2 this file is frozen with `docs/product-research/**`. A change needs an ECO approved by the user (`npu-state eco open --path docs/product-research/requirements/srs.md --reason "..."`), changed rows set to `Proposed`, the dependent budget, power-state, interface and spec files updated under the same ECO, and the version raised with a revision row naming the ECO.

## 7. Withdrawn requirements

None.

## Sources

- [S1] Project file `docs/product-research/requirements/prd.md`, version 1.0 (approved at G2): PR-001 to PR-025.
- [S2] Project file `docs/product-research/concept/mrd.md`, version 1.0 (frozen): MR-001 to MR-021; MVP scope (2 Gb DDR3L, 16-bit, in package).
- [S3] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 >= 20 frames/s; WL-02 and WL-04 >= 97% of FP32; WL-03 >= 30 frames/s; WL-05 >= 25 frames/s; WL-06 >= 99% of FP32; WL-07 <= 2 ms; WL-09 >= 245 MPixel/s; WL-10 2688 x 1520 at 30 frames/s; WL-12 <= 1.0 W; WL-13 <= 500 ms; WL-14 100% bit-exact; YOLO11n 6.5 GFLOPs per frame.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: production on 22 nm; pilot on TTIHP27a in a 4x4-tile project; unit cost USD 4.50.
- [S5] Tiny Tapeout, shuttle runs page, read 2026-12-14: TTIHP27a closes 2027-03-08. https://www.tinytapeout.com/runs
- [S6] Tiny Tapeout, ttihp-verilog-template `info.yaml`, read 2026-12-14: a single tile is about 202 x 155 µm (16 tiles = 500,960 µm²); valid shapes to 8x4; 8 inputs, 8 outputs, 8 bidirectional pins. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S7] IHP, IHP-Open-PDK README, read 2026-12-14: SG13G2 is a 130 nm BiCMOS technology; digital core supply 1.2 V; IO 3.3 V; Apache License 2.0. https://github.com/IHP-GmbH/IHP-Open-PDK
- [S8] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, read 2026-12-14: 1.0 TOPS (RV1106G3); 2 Gb DDR3L in package, 16-bit; two 2-lane MIPI CSI D-PHY at 1.5 Gbps per lane combinable into one 4-lane link; H.265 Main and H.264 High at Level 5.0; 10/100 Ethernet with embedded PHY; secure OTP 8 kbit; QFN128 12.3 x 12.3 mm; ambient -20 to 85 °C; maximum junction 125 °C. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S9] Acquisition.gov, FAR 52.204-25 (Nov 2021), read 2026-12-14. https://www.acquisition.gov/far/52.204-25
- [S10] European Commission, "Safer and more secure digital products", 2026-09-11, read 2026-12-14: CRA full obligations from 11 December 2027. https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en
- [S11] ONVIF, Profile T page, read 2026-12-14. https://www.onvif.org/profiles/profile-t/
- [S12] Tiny Tapeout, memory specification, read 2026-12-14: IHP SG13G2 single-port SRAM 1024x16 (2 KiB), 236.80 x 336.46 µm. https://tinytapeout.com/specs/memory/
- [S13] Project file `docs/product-research/competition/benchmarks.md`, version 1.0: BM-01 to BM-12.
- [S14] Project files `docs/product-research/competition/competitors.md` and `scorecard.md`, version 1.0: Hailo-15L 146 frames/s at 7 TOPS; CV25S up to 504 MPixel/s, up to three sensors, 4KP30+, up to eight streams, quad Cortex-A53 up to 1 GHz, 32-bit LPDDR4; AM62A3 1 TOPS.

## Assumptions

- [A1] NPU sizing chosen by the chief architect: 1,024 INT8 MACs at 500 MHz give 1.024 TOPS dense (2 operations per MAC); S4 confirms the array shape.
- [A2] DRAM speed bin DDR3L-1866 on a 16-bit bus: 1,866 MT/s x 2 bytes = 3,732 MB/s; 70% of peak (2,612 MB/s) is the most the pipeline plans to use (RISK-010 trigger). The DDR3L speed bin is the chief architect's choice, not read from a JEDEC document in this run. The industrial bin's -40 °C lower bound follows PRD [A2].
- [A3] On-chip SRAM chosen by the chief architect: 512 KiB NPU buffer, 96 KiB ISP line buffers, 64 KiB encoder buffers, 128 KiB application-core L2, 64 KiB L1 (32 KiB instruction, 32 KiB data), 32 KiB always-on SRAM; 896 KiB in use of a 1,024 KiB cap (ppa-budget.md).
- [A4] State power targets chosen by the chief architect from the PPA budget's idle, retention and off trees: idle 150 mW, standby 25 mW, off 1 mW.
- [A5] Doorbell duty cycle: 10 events a day of 30 s each in the active state and the rest in standby; (300 s x 1,000 mW + 86,100 s x 25 mW) ÷ 86,400 s = 28.4 mW, under 30 mW (power-states.md).
- [A6] Application core: RV64GC with an MMU at 1.0 GHz, chief-architect choice; one core is the MVP scale.
- [A7] Encoder bitrate cap 16 Mbit/s and a 5% CBR rate error, product-manager choice for 4MP professional recording.
- [A8] Interface counts and rates, requirements-engineer choice from the RV1106-class references: USB 2.0 high speed is 480 Mbit/s; 2 PDM channels; 16 kHz voice; 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO; 24 MHz and 32.768 kHz crystals; Ethernet without the PHY to save area.
- [A9] Reliability levels, requirements-engineer choice of common consumer-SoC qualification targets: ESD 2 kV HBM and 500 V CDM; 1,000 h HTOL. Standard documents were not read in this run.
- [A11] Logic size 6,500 kGE, the root of the production logic tree in ppa-budget.md (block estimates, Low confidence).
- [A12] Pilot timing: 50 MHz clock; one WL-14 layer needs 16 x 16 x 16 x 9 x 8 = 294,912 MACs, 18,432 cycles on 16 MACs, under 20,000 cycles; GDS-ready 2027-03-01 (ADR-0001).
- [A13] Pilot power 25 mW at 1.2 V, the root of the pilot power tree in ppa-budget.md.
- [A14] Pilot SPI at 10 MHz: 3,200 bytes in (1,152 weights and 2,048 activations) take 2.56 ms; slow enough for the Tiny Tapeout IO path.
- [A16] ONNX opset 13 or later, the opset of current PyTorch and torchvision exports (not re-read in this run); 0 fallback operators is the acceptance level.
- [A17] Security algorithms chosen by the chief architect: ECDSA P-256 with SHA-256 for boot signatures, AES-128 and AES-256, SHA-256; TRNG checked with NIST SP 800-22. NIST documents were not read in this run.
- [A18] Camera-link arithmetic: 2 x 2688 x 1520 x 12 bits x 30 frames/s = 2.94 Gbit/s before blanking.
- [A19] One frame time at 30 frames/s is 33 ms.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 72 requirements in 13 areas (27 Must, 38 Should, 7 Could), MVP-scaled rows marked, sizing section |
| 0.2 | 2026-12-14 | requirements-engineer | Rows accepted by the chief-architect after the PPA budget, power states, interfaces and spec sheet were checked against them; row status set to Approved |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G2 (auto) |
