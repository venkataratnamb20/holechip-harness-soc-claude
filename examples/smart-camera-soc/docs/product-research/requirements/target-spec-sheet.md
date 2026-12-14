# SCS-1 target specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-TARGET-SPEC-SHEET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** SCS-1 smart-camera vision SoC (single-sensor 4MP AI camera SoC with in-package DRAM) [S5]
**Revision:** 1.0
**Date:** 2026-12-14
**Status:** Target
**Derived from:** `docs/product-research/requirements/srs.md`, `docs/product-research/requirements/ppa-budget.md`, `docs/product-research/requirements/power-states.md`, `docs/product-research/requirements/interfaces.md`, `docs/product-research/competition/scorecard.md`
**Sign-off:** numbers checked against the SRS, budget, power-state and interface files by chief-architect on 2026-12-14; approved at G2 on 2026-12-14.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. It becomes a preliminary datasheet only after silicon characterisation (S15). Production rows are SPEC-001 to SPEC-499; pilot-tile rows are SPEC-501 and up.

## 1. Key features

- Lowest-power single-package 4MP AI camera SoC of its class: at most 1.0 W for 4MP@30 HDR capture, H.265 recording, a sub-stream and 20 frames/s person and vehicle detection, DRAM included (SPEC-050, SPEC-003, SPEC-016) [S1].
- 1.0 TOPS INT8 NPU with on-NPU execution of every YOLO11n operator and ONNX import (SPEC-001, SPEC-111, SPEC-110) [S1].
- One 4MP sensor with two-exposure HDR and 3D noise reduction at 245 MPixel/s (SPEC-007, SPEC-008) [S1].
- H.265 Main and H.264 High at 2688 x 1520 at 30 frames/s, plus a sub-stream and JPEG snapshots (SPEC-009, SPEC-010, SPEC-011) [S1].
- 2 Gb DDR3L inside a QFN-class package of at most 12.3 x 12.3 mm: no DRAM on the camera board (SPEC-030, SPEC-080) [S1].
- CRA-ready security: ECDSA secure boot, AES and SHA-256, TRNG, 8 kbit OTP, anti-rollback and debug lock (SPEC-120 to SPEC-125) [S1].
- Supply chain free of FAR 52.204-25 covered entities for Section 889-sensitive buyers (SPEC-071) [S1].
- Doorbell-ready power states: 25 mW standby with a 500 ms wake to the first encoded frame, 28.4 mW average on a 10-event day (SPEC-052, SPEC-013, SPEC-054) [S1][S3].

## 2. Block diagram

```mermaid
flowchart LR
  SENSOR["4MP image sensor"] --> CSI["MIPI CSI-2 RX, 4 lanes"]
  CSI --> ISP["ISP: HDR merge, 3DNR, tone mapping, scaler"]
  ISP --> NOC["AXI interconnect"]
  NOC --> ENC["Video encoder: H.265, H.264, JPEG"]
  NOC --> NPU["NPU: 1,024 INT8 MACs, 512 KiB SRAM"]
  CPU["RV64GC application core, 1.0 GHz"] --> NOC
  NOC --> DDR["DDR3L controller and PHY"]
  DDR --> DRAM["2 Gb DDR3L x16, in package"]
  SEC["Security: secure boot ROM, AES, SHA-256, TRNG, OTP"] --> NOC
  AON["Always-on domain: RTC, wake GPIO, 32 KiB SRAM"] --> NOC
  NOC --> IO["Ethernet RMII, SDIO 3.0, USB 2.0, SD, QSPI, I2S, PDM, I2C, UART, SPI, PWM, GPIO"]
  DBG["JTAG, UART console"] --> CPU
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | NPU peak compute, INT8 dense | 1.0 [A1] | 1.024 [A1] | — | TOPS | 500 MHz NPU clock, 2 operations per MAC; MVP-scaled | REQ-PERF-005 | [A1] | Medium |
| SPEC-002 | Compute | NPU MAC array | — | 1024 [A1] | — | INT8 MACs | Array shape decided in S4 | REQ-PERF-005 | [A1] | Low |
| SPEC-003 | Compute | Detection rate, YOLO11n 640 x 640 (WL-01) | 20 [S5] | — | — | frames/s | INT8, batch 1, NPU inference only; MVP-scaled | REQ-PERF-001 | WL-01 | Low |
| SPEC-004 | Compute | Detection rate, SSDLite320 MobileNetV3 (WL-03) | 30 [S5] | — | — | frames/s | INT8, batch 1, NPU inference only | REQ-PERF-002 | WL-03 | Low |
| SPEC-005 | Compute | Classification rate, ResNet50-v1.5 (WL-05) | 25 [S5] | — | — | frames/s | INT8, SingleStream, 90th-percentile latency | REQ-PERF-003 | WL-05 | Low |
| SPEC-006 | Compute | Person pre-filter latency, visual wake words (WL-07) | — | — | 2 [S5] | ms | INT8, single stream | REQ-PERF-004 | WL-07 | Low |
| SPEC-007 | Compute | ISP input pixel rate (WL-09) | 245 [S5] | — | — | MPixel/s | Two-exposure HDR, 3DNR and tone mapping enabled; MVP-scaled | REQ-PERF-006 | WL-09 | Medium |
| SPEC-008 | Compute | Sensor input | — | 2688 x 1520 at 30 frames/s, two-exposure line-interleaved HDR | — | — | One sensor; MVP-scaled | REQ-PERF-007 | [S5] | High |
| SPEC-009 | Compute | H.265 main-stream encode (WL-10) | 30 [S5] | — | — | frames/s | 2688 x 1520, H.265 Main profile, Level 5.0 [S9]; MVP-scaled | REQ-PERF-008 | WL-10 | Medium |
| SPEC-010 | Compute | H.264 main-stream encode | 30 [S5] | — | — | frames/s | 2688 x 1520, H.264 High profile | REQ-PERF-009 | WL-10 | Medium |
| SPEC-011 | Compute | Concurrent streams (WL-11) | — | Main stream, 640 x 360 at 30 frames/s H.264 sub-stream and 1 JPEG/s at 2688 x 1520 | — | — | Concurrent with SPEC-009; MVP-scaled | REQ-PERF-010 | WL-11 | Medium |
| SPEC-012 | Compute | Main-stream bitrate | 16 [A2] | — | — | Mbit/s | CBR and VBR; CBR rate error at most 5% [A2] over 60 s | REQ-PERF-011 | [A2] | Medium |
| SPEC-013 | Compute | Wake to first encoded frame (WL-13) | — | 439 [S2] | 500 [S5] | ms | From the Standby state | REQ-PERF-013 | WL-13 | Low |
| SPEC-014 | Compute | Detection metadata latency | — | — | 33 [A3] | ms | NPU completion to boxes in CPU memory | REQ-PERF-014 | [A3] | Medium |
| SPEC-015 | Compute | Application core | — | One RISC-V RV64GC core with MMU, Linux | — | — | MVP-scaled | REQ-PERF-015 | [A4] | High |
| SPEC-016 | Compute | Concurrent camera pipeline (WL-12) | — | WL-01 at 20 frames/s with WL-09, WL-10 and WL-11 | — | — | 60 s run, no dropped frame | REQ-PERF-012 | WL-12 | Low |
| SPEC-020 | Numerics | NPU number formats | — | INT8 weights and activations; INT16 activations per layer; no INT4 | — | — | ADR-0004 | REQ-NUM-001, REQ-NUM-002 | [A5] | High |
| SPEC-021 | Numerics | Accumulator width | 24 [A5] | — | — | bits | Per-channel requantisation to INT8 | REQ-NUM-001 | [A5] | High |
| SPEC-022 | Numerics | Detection accuracy retention (WL-02, WL-04) | 97 [S5] | — | — | % of FP32 mAP | COCO val2017 | REQ-NUM-003 | WL-02 | Low |
| SPEC-023 | Numerics | Classification accuracy (WL-06) | 99 [S5] | — | — | % of FP32 top-1 | ImageNet 224 x 224 | REQ-NUM-004 | WL-06 | Low |
| SPEC-030 | Memory | In-package DRAM | — | 2 Gb DDR3L, 16-bit | — | — | Inside the package; MVP-scaled | REQ-MEM-001 | [S9] | High |
| SPEC-031 | Memory | DRAM peak bandwidth | 3732 [A6] | — | — | MB/s | DDR3L-1866, 16 bits | REQ-MEM-002 | [A6] | Medium |
| SPEC-032 | Memory | DRAM traffic on WL-12 | — | 2294 [S2] | 2612 [A6] | MB/s | 70% of peak at most | REQ-MEM-003 | [S2] | Low |
| SPEC-033 | Memory | On-chip SRAM, total | 1024 [A7] | — | — | KiB | 896 KiB allocated [S2] | REQ-MEM-004 | [A7] | Medium |
| SPEC-034 | Memory | NPU buffer SRAM | 512 [A7] | — | — | KiB | Part of SPEC-033 | REQ-MEM-004 | [A7] | Medium |
| SPEC-035 | Memory | Always-on SRAM retained | 32 [A7] | — | — | KiB | Retained in Standby and Off | REQ-MEM-005 | [A7] | Medium |
| SPEC-040 | Interfaces | Camera input | — | MIPI CSI-2 on D-PHY v1.2, 4 lanes | 1.5 [S4] | Gbit/s per lane | One sensor | REQ-IF-001 | [S9] | High |
| SPEC-041 | Interfaces | Ethernet | — | 10/100 Mbit/s MAC, RMII to an external PHY | — | — | MVP-scaled: no embedded PHY | REQ-IF-002 | [S4] | High |
| SPEC-042 | Interfaces | Wi-Fi module link | — | SDIO 3.0, 4-bit, SDR50 | — | — | — | REQ-IF-003 | [S4] | High |
| SPEC-043 | Interfaces | USB | — | USB 2.0 high-speed dual-role, 1 port | 480 [S4] | Mbit/s | — | REQ-IF-004 | [S4] | High |
| SPEC-044 | Interfaces | SD card | — | SD 3.0 host, 4-bit | — | — | Local recording | REQ-IF-005 | [S4] | High |
| SPEC-045 | Interfaces | Boot flash | — | Quad SPI, SPI NOR and SPI NAND | 100 [S4] | MHz | Secure boot source | REQ-IF-006 | [S4] | High |
| SPEC-046 | Interfaces | Audio | — | 1 I2S port, 2 PDM microphone channels | — | — | 8 to 48 kHz; 16 kHz voice | REQ-IF-007 | [S4] | High |
| SPEC-047 | Interfaces | Low-speed IO | — | 3 I2C, 3 UART, 2 SPI, 8 PWM; 40 or more GPIO, 6 always-on | — | — | — | REQ-IF-008 | [S4] | High |
| SPEC-048 | Interfaces | NPU DMA port (internal) | — | AXI4, 128-bit data, 32-bit address | — | — | 500 MHz | REQ-PERF-001, REQ-MEM-003 | [S4] | Medium |
| SPEC-050 | Power | Active pipeline power (WL-12) | — | 885 [S2] | 1000 [S5] | mW | 25 °C, typical silicon, DRAM included | REQ-PWR-001 | WL-12 | Low |
| SPEC-051 | Power | Idle power | — | 130 [S2] | 150 [S3] | mW | 25 °C; network connected, media gated | REQ-PWR-002 | [S3] | Low |
| SPEC-052 | Power | Standby power | — | 20 [S2] | 25 [S3] | mW | 25 °C; DRAM self-refresh | REQ-PWR-003 | [S3] | Low |
| SPEC-053 | Power | Off power | — | 0.9 [S2] | 1 [S3] | mW | 25 °C; always-on domain only | REQ-PWR-004 | [S3] | Low |
| SPEC-054 | Power | Doorbell average power | — | 28.4 [S3] | 30 [A8] | mW | 10 events a day of 30 s, rest in Standby | REQ-PWR-005 | [S3] | Low |
| SPEC-055 | Power | Standby entry latency | — | 36 [S2] | 100 [S3] | ms | — | REQ-PWR-003 | [S3] | Low |
| SPEC-056 | Power | Cold boot to first encoded frame | — | 2500 [S2] | 3000 [S3] | ms | From Off | REQ-PWR-004 | [S3] | Low |
| SPEC-060 | Thermal | Ambient temperature, consumer bin | -20 [S9] | — | 85 [S9] | °C | — | REQ-REL-001 | [S9] | High |
| SPEC-061 | Thermal | Ambient temperature, industrial bin | -40 [A9] | — | 85 [A9] | °C | — | REQ-REL-002 | [A9] | Medium |
| SPEC-062 | Thermal | Junction temperature | — | — | 125 [S9] | °C | — | REQ-REL-003 | [S9] | High |
| SPEC-070 | Process | Production node | — | 22 nm planar commercial | — | — | ADR-0003 | REQ-PROC-001 | [A10] | Medium |
| SPEC-071 | Process | Supply chain | — | No design IP, foundry, assembly or test from an entity covered by FAR 52.204-25 | — | — | Supplier declarations | REQ-PROC-002 | [S6] | High |
| SPEC-080 | Package | Package body | — | QFN-class system-in-package | 12.3 x 12.3 [S9] | mm | — | REQ-PKG-001 | [S9] | Medium |
| SPEC-081 | Package | Pin count | 128 [S9] | — | — | pins | — | REQ-PKG-001 | [S9] | Medium |
| SPEC-090 | Area | Logic size | — | 5750 [S2] | 6500 [A11] | kGE | SRAM and PHYs excluded | REQ-AREA-001 | [A11] | Low |
| SPEC-100 | Clock | Application core clock | 1.0 [A4] | — | — | GHz | Typical corner | REQ-CLK-001 | [A4] | Medium |
| SPEC-101 | Clock | NPU clock | 500 [A1] | — | — | MHz | Typical corner | REQ-CLK-002 | [A1] | Medium |
| SPEC-102 | Clock | Reference clocks | — | 24 MHz crystal; 32.768 kHz RTC crystal | — | — | — | REQ-CLK-003 | [S4] | High |
| SPEC-110 | Software | NPU compiler input | — | ONNX, opset 13 or later | — | — | Compiles WL-01, WL-03, WL-05, WL-07 without hand-written kernels | REQ-SW-001 | [A12] | Medium |
| SPEC-111 | Software | CPU-fallback operators on WL-01 | — | — | 0 [A12] | operators | Includes the YOLO11 attention block | REQ-SW-002 | [A12] | Low |
| SPEC-112 | Software | Model zoo at launch | — | Frame rate, accuracy and power for WL-01, WL-03 and WL-05 | — | — | — | REQ-SW-003 | [A12] | Medium |
| SPEC-113 | Software | Reference camera software | — | Linux BSP, RTSP server, ONVIF Profile T reference application | — | — | H.265, metadata, two-way audio | REQ-SW-004 | [S6] | Medium |
| SPEC-120 | Security | Secure boot | — | ECDSA P-256 over SHA-256, key hash in OTP, every boot stage | — | — | — | REQ-SEC-001 | [A13] | High |
| SPEC-121 | Security | Crypto acceleration | — | AES-128, AES-256, SHA-256 | — | — | — | REQ-SEC-002 | [A13] | High |
| SPEC-122 | Security | Random numbers | — | Hardware TRNG | — | — | NIST SP 800-22 statistical tests | REQ-SEC-003 | [A13] | High |
| SPEC-123 | Security | OTP key storage | 8 [S9] | — | — | kbit | Secure access only | REQ-SEC-004 | [S9] | High |
| SPEC-124 | Security | Anti-rollback | — | OTP monotonic version counter | — | — | — | REQ-SEC-005 | [A13] | High |
| SPEC-125 | Security | Debug lock | — | JTAG locked after provisioning; authenticated unlock | — | — | — | REQ-SEC-006 | [A13] | High |
| SPEC-130 | Reliability | ESD, human-body model | 2 [A14] | — | — | kV | Every pin | REQ-REL-004 | [A14] | Medium |
| SPEC-131 | Reliability | ESD, charged-device model | 500 [A14] | — | — | V | Every pin | REQ-REL-004 | [A14] | Medium |
| SPEC-132 | Reliability | High-temperature operating life | 1000 [A14] | — | — | h | 0 failures | REQ-REL-005 | [A14] | Medium |
| SPEC-140 | Debug | Debug access | — | IEEE 1149.1 JTAG and UART console | — | — | Locked by SPEC-125 after provisioning | REQ-DBG-001 | [S4] | High |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | Pilot PDK and shuttle | — | IHP SG13G2 (130 nm BiCMOS) via Tiny Tapeout TTIHP27a | — | — | ADR-0001 | REQ-PROC-501 | [S7] | High |
| SPEC-502 | Area | Tile footprint | — | 4x4 tiles, 1 slot | 500960 [S8] | µm² | Estimate mode tile fit | REQ-AREA-501 | [S8] | High |
| SPEC-503 | Area | Cell area | — | 224826 [S2] | 250480 [S2] | µm² | 50% utilisation of the outline | REQ-AREA-501 | [S2] | Medium |
| SPEC-504 | Compute | MAC count | — | 16 [S2] | — | INT8 MACs | — | REQ-PERF-501 | [S2] | High |
| SPEC-505 | Compute | Cycles per WL-14 layer | — | 18752 [S2] | 20000 [S1] | cycles | RTL simulation, serial transfers excluded | REQ-PERF-501 | WL-14 | Medium |
| SPEC-506 | Clock | Pilot clock | — | 50 [S1] | — | MHz | Tiny Tapeout clock input | REQ-CLK-501 | [S1] | Medium |
| SPEC-507 | Numerics | Datapath | — | INT8 x INT8, 24-bit accumulators, per-channel requantisation | — | — | Same arithmetic as production | REQ-NUM-001 | [A5] | High |
| SPEC-508 | Numerics | Bit-exact agreement (WL-14) | 100 [S5] | — | — | % of output bytes | Against the Python golden model | REQ-NUM-501 | WL-14 | High |
| SPEC-509 | Memory | Slice SRAM | — | 2 [S2] | — | KiB | One IHP 1024 x 16 single-port macro | REQ-MEM-501 | [S2] | High |
| SPEC-510 | Interfaces | Slice host link | — | SPI mode 0 slave on tile pins | 10 [S4] | MHz | — | REQ-IF-501 | [S4] | High |
| SPEC-511 | Power | Active power | — | 21 [S2] | 25 [S3] | mW | 1.2 V [S7], 50 MHz, WL-14 | REQ-PWR-501 | [S2] | Low |
| SPEC-512 | Debug | Accumulator read-out | — | Every accumulator bank readable over SPI | — | — | Debug-select pins | REQ-DBG-501 | [S4] | High |
| SPEC-513 | Package | Pilot carrier | — | Tiny Tapeout dev kit | — | — | Chips loaned, not for sale | REQ-PKG-501 | [S8] | High |
| SPEC-514 | Software | Golden model | — | Python model, bit-exact on WL-14 and one WL-01 layer | — | — | — | REQ-SW-005 | [S1] | Medium |
| SPEC-515 | Process | Flow and licence | — | Open-source flow; RTL, scripts and vectors published | — | — | — | REQ-PROC-502 | [S1] | High |

## 5. Categories not covered

- **Production:** Safety `n/a` (automotive profile off). Area is covered by logic size (SPEC-090); die area in mm² is `deferred` to S4, because no public 22 nm cell or SRAM density was read in this run (RISK-015) [A10].
- **Pilot:** Thermal, Reliability and Security `n/a` (an engineering slice on a dev kit, loaned chips, no product claims); Safety `n/a` (automotive off).

## 6. MVP scale

| SPEC | MVP target | Market reference | Scale |
| --- | --- | --- | --- |
| SPEC-001 | 1.0 TOPS INT8 [A1] | RV1106G3 1.0 TOPS; AM62A3 1 TOPS [S9][S10] | Kept |
| SPEC-003 | 20 frames/s on YOLO11n [S5] | Hailo-15L 146 frames/s at 7 TOPS [S10] | A seventh, at a seventh of the TOPS |
| SPEC-007 | 245 MPixel/s [S5] | CV25S up to 504 MPixel/s [S10] | About half |
| SPEC-008 | One sensor at 2688 x 1520 [S5] | CV25S up to three sensors [S10] | One sensor |
| SPEC-009 | 2688 x 1520 at 30 frames/s [S5] | CV25S 4KP30+ [S10] | About 49% of the 4K pixels |
| SPEC-011 | Two streams plus JPEG [S5] | CV25S up to eight streams [S10] | A quarter |
| SPEC-015 | One RV64GC core [A4] | CV25S quad Cortex-A53 [S10] | A quarter of the cores |
| SPEC-030 | 2 Gb DDR3L x16 in package [S9] | RV1106G3 same; CV25S 32-bit LPDDR4 external [S9][S10] | Kept at RV1106G3; half the CV25S width |
| SPEC-041 | 10/100 MAC without PHY [S4] | RV1106 10/100 with embedded PHY [S9] | PHY removed |

## 7. Comparison with top competitors

Top three by adjusted weighted total in the scorecard: COMP-rockchip-rv1126b (5.30), COMP-hailo-15l (5.10), COMP-ambarella-cv72s (4.97); COMP-texas-instruments-am62a3 added as the price and power reference [S11]. See `docs/product-research/competition/scorecard.md`.

| Parameter | OURS (target) | COMP-rockchip-rv1126b | COMP-hailo-15l | COMP-ambarella-cv72s | COMP-texas-instruments-am62a3 | Basis |
| --- | --- | --- | --- | --- | --- | --- |
| NPU peak | 1.0 TOPS INT8 (SPEC-001) [A1] | 3.0 TOPS INT8 with sparsity [S10] | 7 TOPS, precision not stated [S10] | not stated [S10] | 1 TOPS [S10] | competitors.md, not normalised |
| YOLO11n frames/s, batch 1 | 20 (SPEC-003) [S5] | 73.7 [S10] | 146 [S10] | not published [S10] | not published [S10] | benchmarks.md BM-01, BM-05, BM-10 |
| Encode | 2688 x 1520 at 30 frames/s (SPEC-009) [S5] | 12M at 30 frames/s [S10] | 4K30 ISP; encoder not stated [S10] | 4KP60 [S10] | up to 4K [S10] | competitors.md |
| Whole-SoC power | at most 1.0 W on WL-12 (SPEC-050) [S5] | not published [S10] | under 3 W [S10] | under 3 W [S10] | 2 W typical [S10] | bounds, not same workload |
| DRAM | 2 Gb DDR3L x16 in package (SPEC-030) [S9] | external 32-bit [S10] | external, at least 1 GB [S10] | external 32-bit LPDDR4x/5/5x [S10] | external 32-bit LPDDR4 [S10] | competitors.md |
| Price | blended ASP target USD 9.24 [S12] | not published | not published | not published | USD 12 at 1,000 units [S10] | nre-cost-model.md, competitors.md |

## 8. Open items

| ID | Question | Owner | Due gate | Risk |
| --- | --- | --- | --- | --- |
| OI-01 | Does the S4 power model confirm SPEC-050 at 1.0 W and SPEC-003 at 20 frames/s together? | chief-architect | G3 | RISK-014 |
| OI-02 | Does a DRAM traffic model confirm SPEC-032 under 70% of peak with HDR and 3DNR? | chief-architect | G3 | RISK-010 |
| OI-03 | Production die area in mm² with a 22 nm library | chief-architect | G3 | RISK-015 |
| OI-04 | DDR3L die self-refresh current behind SPEC-052 | chief-architect | G3 | RISK-011 |
| OI-05 | Supplier declarations behind SPEC-071 for the PHY, codec and ISP IP | program-manager | G3 | RISK-009 |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved at G2): every `REQ-` cited above; pilot clock 50 MHz; 20,000-cycle cap.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md`, version 1.0 (approved at G2): allocated sums (885 mW active, 130 mW idle, 20 mW standby, 0.9 mW off, 439 ms wake, 36 ms standby entry, 2,500 ms cold boot, 2,294 MB/s DRAM traffic, 5,750 kGE, 896 KiB SRAM); pilot cell area 224,826 µm² of 250,480 µm² usable, 16 MACs, 18,752 cycles, 21 mW, 2 KiB SRAM.
- [S3] Project file `docs/product-research/requirements/power-states.md`, version 1.0 (approved at G2): state powers and latencies; doorbell average 28.4 mW.
- [S4] Project file `docs/product-research/requirements/interfaces.md`, version 1.0 (approved at G2): interface standards, widths and rates; internal AXI ports; pilot SPI at 10 MHz.
- [S5] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 to WL-14 targets.
- [S6] Acquisition.gov, FAR 52.204-25 (Nov 2021), read 2026-12-14; ONVIF Profile T page, read 2026-12-14. https://www.acquisition.gov/far/52.204-25 and https://www.onvif.org/profiles/profile-t/
- [S7] IHP, IHP-Open-PDK README, read 2026-12-14: SG13G2 130 nm BiCMOS, 1.2 V digital core. https://github.com/IHP-GmbH/IHP-Open-PDK
- [S8] Tiny Tapeout, ttihp-verilog-template `info.yaml` and customer FAQ, read 2026-12-14: tile about 202 x 155 µm; IHP chips loaned on a dev kit. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S9] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, read 2026-12-14: 2 Gb DDR3L x16 in package (G3); H.265 Main Level 5.0; MIPI D-PHY 1.5 Gbit/s per lane; 10/100 with embedded PHY; 8 kbit secure OTP; QFN128 12.3 x 12.3 mm; -20 to 85 °C ambient; 125 °C maximum junction. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S10] Project files `docs/product-research/competition/competitors.md` and `benchmarks.md`, version 1.0: competitor rows and BM-01 to BM-12.
- [S11] Project file `docs/product-research/competition/scorecard.md`, version 1.0: adjusted weighted totals.
- [S12] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: blended ASP USD 9.24.

## Assumptions

- [A1] NPU sizing (SRS [A1]): 1,024 INT8 MACs at 500 MHz, 1,024 x 2 x 0.5 GHz = 1.024 TOPS; array shape decided in S4.
- [A2] Encoder bitrate cap 16 Mbit/s and 5% CBR rate error (SRS [A7]).
- [A3] One frame time at 30 frames/s is 33 ms (SRS [A19]).
- [A4] Application core RV64GC with MMU at 1.0 GHz (SRS [A6], ADR-0005).
- [A5] Numerics (ADR-0004): INT8 operands, 24-bit or wider accumulators, INT16 activations per layer.
- [A6] DDR3L-1866 on 16 bits gives 3,732 MB/s; plan at most 70%, 2,612 MB/s (SRS [A2]).
- [A7] On-chip SRAM: 1,024 KiB cap with a 512 KiB NPU buffer and 32 KiB always-on SRAM (SRS [A3]).
- [A8] Doorbell average cap 30 mW (SRS [A5]).
- [A9] Industrial bin -40 to +85 °C (PRD [A2], SRS REQ-REL-002).
- [A10] 22 nm planar node chosen for mask and IP cost (ADR-0003); no foundry named yet.
- [A11] Logic-size cap 6,500 kGE (SRS [A11]).
- [A12] ONNX opset 13 or later; 0 CPU-fallback operators on WL-01; model zoo scope from MR-021 (SRS [A16]).
- [A13] Security algorithms and mechanisms chosen by the chief architect (SRS [A17]).
- [A14] ESD and HTOL targets (SRS [A9]).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: 67 production rows across 14 categories, 15 pilot rows, MVP scale, comparison with the top three competitors and AM62A3, open items |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G2 (auto) |
