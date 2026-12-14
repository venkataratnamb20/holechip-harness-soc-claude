# AVS-1 target specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-TARGET-SPEC-SHEET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** AVS-1 automotive front-camera vision SoC for L2 and single-camera L2+ (minimum viable product)
**Revision:** 1.0
**Date:** 2026-12-14
**Status:** Target
**Derived from:** `docs/product-research/requirements/srs.md` (0.2), `docs/product-research/requirements/ppa-budget.md` (0.1), `docs/product-research/requirements/power-states.md` (0.1), `docs/product-research/requirements/interfaces.md` (0.1), `docs/product-research/competition/scorecard.md` (1.0)
**Sign-off:** chief-architect reviewed the PPA budget and this target specification on 2026-12-14 and accepts them for G2; open items in section 8 stay with their owners.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. It becomes a preliminary datasheet only after silicon characterization. Production rows are SPEC-001 to SPEC-499; pilot-tile rows are SPEC-501 and up.

## 1. Key features

- Single-camera front-camera SoC for AEB, lane keeping and speed assistance: object detection and lane detection at 30 frames/s each on one 2.6 MP HDR camera, with a 50 ms 99.9th-percentile frame-to-object-list latency (SPEC-002, SPEC-003, SPEC-005, SPEC-025).
- ISO 26262 ASIL B safety element out of context with a lockstep-protected CNN datapath and an ASIL D-capable dual-core lockstep safety island; SPFM at least 90%, LFM at least 60% (SPEC-054 to SPEC-060, SPEC-065).
- AEC-Q100 Grade 2, -40 °C to +105 °C ambient (SPEC-059).
- 4 TOPS INT8 CNN engine with an open ONNX compiler and INT8 quantisation toolkit for the Tier-1's own networks (SPEC-001, SPEC-043).
- At most 2.0 W typical and 2.5 W worst case on the full pipeline, in an FCBGA of at most 15 mm × 15 mm (SPEC-031, SPEC-032, SPEC-041).
- Vehicle outputs on 1 Gbit/s Ethernet and two CAN-FD; secure boot, signed anti-rollback updates and a locked debug port, developed to ISO/SAE 21434 (SPEC-026, SPEC-027, SPEC-045 to SPEC-049).
- GF180MCU pilot tile on Tiny Tapeout TTGF27a proving the safety datapath bit-exact with fault injection (SPEC-501 to SPEC-517).

## 2. Block diagram

```mermaid
flowchart LR
  CAM["Camera sensor (CSI-2, 4 lanes)"] --> CSI["CSI-2 receiver"]
  CSI --> ISP["HDR image pipeline"]
  ISP --> NOC["Interconnect with QoS"]
  NPU["CNN engine (INT8, lockstep datapath)"] --> NOC
  CPU["2 x application CPUs"] --> NOC
  SRAM["2 MB SRAM (SECDED)"] --> NOC
  NOC --> DDR["LPDDR4/4X x32 (inline ECC)"]
  SI["Safety island (lockstep R52 class)"] --> NOC
  SEC["Secure boot, crypto, OTP"] --> NOC
  NOC --> ETH["Ethernet MAC (RGMII)"]
  NOC --> CAN["2 x CAN-FD"]
  SI --> ERR["Error pin, PMIC watchdog"]
  DBG["JTAG and CoreSight (locked)"] --> NOC
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Peak CNN compute, dense INT8 | 4 [S12] | — | — | TOPS | 2 operations per MAC at the nominal clock; MVP-scaled | REQ-PERF-005 | [S12] | High |
| SPEC-002 | Compute | Object detection frame rate, WL-01 | 30 [S12] | — | — | frames/s | YOLOX-S at 640 × 640, INT8, 125 °C junction, worst-case silicon | REQ-PERF-001 | WL-01 | Medium |
| SPEC-003 | Compute | Lane detection frame rate, WL-04 | 30 [S12] | — | — | frames/s | Concurrent with WL-01 | REQ-PERF-002 | WL-04 | Medium |
| SPEC-004 | Compute | Traffic-sign classification rate, WL-06 | 300 [S12] | — | — | crops/s | Concurrent with WL-01 and WL-04 | REQ-PERF-003 | WL-06 | Medium |
| SPEC-005 | Compute | Frame-to-object-list latency, 99.9th percentile | — | — | 50 [S12] | ms | WL-03; from the frame's last line | REQ-PERF-004 | WL-03 | Medium |
| SPEC-006 | Compute | ResNet50-v1.5 throughput, WL-10 | 60 [S12] | — | — | frames/s | SingleStream, INT8 | REQ-PERF-006 | WL-10 | Low |
| SPEC-007 | Compute | CNN engine sustained utilisation, WL-01 | 40 [S12] | — | — | % | S4 performance model, then silicon | REQ-PERF-008 | [S12] | Low |
| SPEC-008 | Compute | Image pipeline throughput | 80 [S12] | — | — | MPixel/s | RAW in, up to 3 exposures merged; MVP-scaled | REQ-PERF-007 | WL-09 | Medium |
| SPEC-009 | Compute | Application CPU clock | 1.2 [S12] | — | — | GHz | Worst-case corner; MVP-scaled | REQ-PERF-010 | [S12] | Medium |
| SPEC-010 | Compute | Application CPU cores | — | 2 × Arm Cortex-A55-class | — | — | MVP-scaled | REQ-PERF-010 | [S12] | High |
| SPEC-011 | Numerics | Supported precisions | — | INT8 weights and activations, per-channel quantisation | — | — | All WL- networks | REQ-NUM-001 | [S12] | High |
| SPEC-012 | Numerics | Accumulator width | — | 32 [S12] | — | bits | CNN engine MAC | REQ-NUM-001 | [S12] | High |
| SPEC-013 | Numerics | INT8 accuracy, detection and lanes | 99 [S12] | — | — | % of FP32 | mAP on WL-02, F1 on WL-05 | REQ-NUM-002 | WL-02 | Medium |
| SPEC-014 | Numerics | INT8 accuracy, signs and classification | 99 [S12] | — | — | % of FP32 | Top-1 on WL-07 and WL-11 | REQ-NUM-003 | WL-07 | Medium |
| SPEC-015 | Numerics | INT8 pedestrian and cyclist recall in darkness | 99 [S12] | — | — | % of FP32 | Recall at IoU 0.5 [S12] on WL-08 | REQ-NUM-004 | WL-08 | Low |
| SPEC-016 | Numerics | INT16 activation mode | — | Optional per layer | — | — | For layers that miss SPEC-013 or SPEC-014 | REQ-NUM-006 | [S12] | Low |
| SPEC-017 | Memory | External memory type | — | LPDDR4/LPDDR4X, 32-bit, inline ECC | — | — | One channel | REQ-MEM-001 | [S14] | High |
| SPEC-018 | Memory | External memory data rate | — | — | 3200 [S12] | MT/s | MVP-scaled | REQ-MEM-001 | [S12] | High |
| SPEC-019 | Memory | Peak external memory bandwidth | — | — | 12.8 [S12] | GB/s | 32 bits × 3200 MT/s | REQ-MEM-001 | [S12] | High |
| SPEC-020 | Memory | External memory traffic on WL-03 | — | — | 6.4 [S12] | GB/s | Average at 30 frames/s | REQ-MEM-003 | [S13] | Low |
| SPEC-021 | Memory | External memory capacity addressed | 2 [S12] | — | — | GB | — | REQ-MEM-004 | [S12] | Medium |
| SPEC-022 | Memory | On-chip SRAM | 2 [S12] | — | — | MB | SECDED ECC; MVP-scaled | REQ-MEM-002 | [S13] | Medium |
| SPEC-023 | Interfaces | Camera input | — | MIPI CSI-2 on D-PHY, 4 lanes, one camera | — | — | MVP-scaled | REQ-IF-001 | [S14] | High |
| SPEC-024 | Interfaces | Camera lane rate | — | — | 2.5 [S8] | Gbps | Per lane | REQ-IF-001 | [S8] | High |
| SPEC-025 | Interfaces | Camera resolution at 30 frames/s | — | — | 2.6 [S7] | MP | 2048 × 1280 [S7] | REQ-IF-001, REQ-PERF-007 | [S7] | High |
| SPEC-026 | Interfaces | Vehicle Ethernet | — | 1 × 1 Gbit/s MAC, RGMII to an external PHY | — | — | 1000BASE-T1 PHY off chip | REQ-IF-003 | [S14] | Medium |
| SPEC-027 | Interfaces | CAN-FD data-phase rate | — | — | 5 [S12] | Mbit/s | 2 controllers | REQ-IF-002 | [S14] | Medium |
| SPEC-028 | Interfaces | Boot flash clock | — | — | 200 [S12] | MHz | Octal-SPI NOR | REQ-IF-004 | [S14] | Medium |
| SPEC-029 | Interfaces | Sensor control | — | 2 × I2C, 8 GPIO | — | — | Sensor reset and frame sync | REQ-IF-005 | [S14] | High |
| SPEC-030 | Interfaces | Safety PMIC link | — | SPI with question-and-answer watchdog | — | — | — | REQ-IF-006 | [S14] | High |
| SPEC-031 | Power | SoC power on WL-03, worst case | — | — | 2500 [S13] | mW | 125 °C junction, fast-leakage silicon | REQ-PWR-001 | [S13] | Low |
| SPEC-032 | Power | SoC power on WL-03, typical | — | — | 2000 [S13] | mW | 25 °C, typical silicon | REQ-PWR-002 | [S13] | Low |
| SPEC-033 | Power | Chip energy efficiency on WL-03 | 2 [S12] | — | — | TOPS/W | 4 TOPS at 2.0 W typical | REQ-PWR-002 | [S12] | Low |
| SPEC-034 | Power | D-Idle power | — | — | 800 [S15] | mW | Pipeline paused, 25 °C | REQ-PWR-003 | [S15] | Low |
| SPEC-035 | Power | D-Standby power | — | — | 100 [S15] | mW | LPDDR4X self-refresh, CAN wake armed, 25 °C | REQ-PWR-004 | [S15] | Low |
| SPEC-036 | Power | Standby exit to first valid list | — | — | 150 [S15] | ms | Self-test of woken domains included | REQ-PWR-007 | [S15] | Medium |
| SPEC-037 | Power | Cold boot to first valid list | — | — | 500 [S15] | ms | Secure boot and self-test included | REQ-PWR-008 | [S15] | Medium |
| SPEC-038 | Thermal | Junction temperature | -40 [S2] | — | 125 [S12] | °C | Operating, at up to 105 °C [S2] ambient | REQ-SAF-015 | [S2] | Medium |
| SPEC-039 | Process | Production node | — | 16 nm FinFET, automotive flow | — | — | ADR-0002 | REQ-PROC-001 | [S12] | High |
| SPEC-040 | Area | Die area | — | — | 25 [S13] | mm² | 16 nm | REQ-AREA-001 | [S13] | Low |
| SPEC-041 | Package | Package body | — | FCBGA | 15 [S12] | mm | Square body edge | REQ-PKG-001 | [S12] | Medium |
| SPEC-042 | Clock | Reference clock | — | 25 [S12] | — | MHz | External crystal | REQ-CLK-002 | [S14] | Medium |
| SPEC-043 | Software | Model import and quantisation | — | ONNX compiler with INT8 per-channel quantisation toolkit | — | — | WL-01, WL-04 and WL-06 networks | REQ-SW-001, REQ-SW-002 | [S12] | Medium |
| SPEC-044 | Software | Safety software | — | Safety-monitor firmware and software test library with safety manual | — | — | Safety island | REQ-SW-003 | [S12] | Medium |
| SPEC-045 | Security | Secure boot | — | Signature-verified boot from a ROM and OTP root of trust | — | — | Every boot stage | REQ-SEC-001 | [S12] | High |
| SPEC-046 | Security | Crypto engines | — | AES-256, SHA-256, TRNG | — | — | Hardware | REQ-SEC-002 | [S12] | High |
| SPEC-047 | Security | Update protection | — | Signed updates with anti-rollback counter; firmware-updatable signature scheme | — | — | Firmware and networks | REQ-SEC-003, REQ-SEC-006 | [S12] | High |
| SPEC-048 | Security | Debug access | — | Locked in production; signed-token unlock | — | — | IEEE 1149.1 and CoreSight | REQ-SEC-004, REQ-DBG-001 | [S12] | High |
| SPEC-049 | Security | Cybersecurity engineering | — | ISO/SAE 21434 TARA and cybersecurity case | — | — | Supports UN R155 type approval | REQ-SEC-005 | [S4] | High |
| SPEC-050 | Reliability | ESD, human-body model | 2000 [S3] | — | — | V | AEC-Q100-002, every pin | REQ-REL-001 | [S3] | High |
| SPEC-051 | Reliability | ESD, charged-device model | 500 [S3] | — | — | V | AEC-Q100-011; corner pins 750 V [S3] | REQ-REL-002 | [S3] | High |
| SPEC-052 | Reliability | Operating life | 10000 [S12] | — | — | hours | 15-year [S12] camera mission profile, Grade 2 | REQ-REL-003 | [S12] | Low |
| SPEC-053 | Reliability | Supply longevity | 10 [S12] | — | — | years | From SOP | REQ-REL-004 | [S12] | Medium |
| SPEC-054 | Safety | ASIL of the perception path (SG-01, SG-02) | — | ASIL B | — | — | Safety element out of context; sign classification QM | REQ-SAF-001, REQ-SAF-002, REQ-SAF-003 | [S12] | High |
| SPEC-055 | Safety | Single-point fault metric | 90 [S1] | — | — | % | FMEDA, ASIL B, SG-01 and SG-02 | REQ-SAF-004 | [S1] | High |
| SPEC-056 | Safety | Latent fault metric | 60 [S1] | — | — | % | FMEDA, ASIL B, SG-01 and SG-02 | REQ-SAF-005 | [S1] | High |
| SPEC-057 | Safety | PMHF contribution of the SoC | — | — | 10 [S12] | FIT | Share of the 100 FIT [S1] ASIL B item target | REQ-SAF-006 | [S12] | Medium |
| SPEC-058 | Safety | Fault-handling time to safe state | — | — | 10 [S13] | ms | Detection plus reaction; item FTTI assumed 100 ms [S12] | REQ-SAF-007, REQ-SAF-008 | [S13] | Medium |
| SPEC-059 | Safety | Operating temperature grade | -40 [S2] | — | 105 [S2] | °C | AEC-Q100 Grade 2, ambient [S2] | REQ-SAF-015 | [S2] | High |
| SPEC-060 | Safety | CNN datapath diagnostic coverage | 90 [S1] | — | — | % | Lockstep or redundant execution, single-point faults | REQ-SAF-010 | [S1] | Medium |
| SPEC-061 | Safety | Memory protection | — | SECDED on SRAM, inline ECC on LPDDR4X | — | — | — | REQ-SAF-011 | [S12] | High |
| SPEC-062 | Safety | Start-up self-test time | — | — | 50 [S12] | ms | Memory and logic BIST of the ASIL B path | REQ-SAF-012 | [S13] | Medium |
| SPEC-063 | Safety | Clock and supply monitors | — | Every functional clock and the core supply | — | — | Trigger the safe state | REQ-SAF-013 | [S12] | High |
| SPEC-064 | Safety | Output end-to-end protection | — | CRC and frame counter on every object and lane list | — | — | — | REQ-SAF-014 | [S12] | High |
| SPEC-065 | Safety | Safety island | — | Dual-core lockstep, Cortex-R52 class, ASIL D systematic capability | — | — | — | REQ-SAF-009 | [S12] | High |
| SPEC-066 | Safety | Safety work products | — | Safety manual, FMEDA, dependent-failure analysis, assumptions of use | — | — | ISO 26262-11 SEooC [S17] | REQ-SAF-016 | [S17] | High |
| SPEC-067 | Debug | Debug port | — | IEEE 1149.1 boundary scan and Arm CoreSight | — | — | Behind the debug lock | REQ-DBG-001 | [S14] | High |
| SPEC-068 | Process | Unit cost | — | — | 8 [S12] | USD | At 400000 [S12] units a year | REQ-PROC-002 | [S12] | Low |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | Pilot process and shuttle | — | GF180MCU, Tiny Tapeout TTGF27a; TTGF27b backup | — | — | ADR-0001 | REQ-PROC-003 | [S6] | High |
| SPEC-502 | Area | Tile footprint | — | — | 326400 [S13] | µm² | 3x2 tiles of 340 × 160 µm [S5], one slot | REQ-AREA-002 | [S5] | High |
| SPEC-503 | Clock | Pilot clock | 25 [S12] | — | — | MHz | GF180MCU slow corner | REQ-CLK-001 | [S12] | Medium |
| SPEC-504 | Compute | WL-12 layer cycle count | — | — | 16000 [S13] | cycles | One byte per cycle in and out, 4 [S13] MACs per cycle | REQ-PERF-009 | [S13] | Medium |
| SPEC-505 | Numerics | Pilot precision | — | INT8 weights and activations, 24-bit accumulators | — | — | ADR-0003 | REQ-NUM-005 | [S12] | High |
| SPEC-506 | Numerics | Bit-exact agreement on WL-12 | 100 [S12] | — | — | % of output words | Against the Python golden model | REQ-NUM-005, REQ-SW-004 | WL-12 | High |
| SPEC-507 | Memory | Pilot buffers | — | 96 [S12] | — | bytes | 12 SECDED (72,64) codewords [S12] in flip-flops | REQ-MEM-005 | [S13] | Medium |
| SPEC-508 | Interfaces | Pilot pins | — | 8 in, 8 out, 8 bidirectional, clock and reset | — | — | Tiny Tapeout GF180 template [S5] | REQ-IF-007 | [S5] | High |
| SPEC-509 | Power | Pilot active power | — | — | 20 [S13] | mW | WL-12 at 25 MHz, 25 °C | REQ-PWR-005 | [S13] | Low |
| SPEC-510 | Power | Pilot clock-stopped power | — | — | 1 [S13] | mW | 25 °C | REQ-PWR-006 | [S13] | Low |
| SPEC-511 | Safety | Lockstep fault detection | 100 [S12] | — | — | % of injected faults | Flagged within 2 [S12] cycles, WL-13 | REQ-SAF-017 | WL-13 | Medium |
| SPEC-512 | Safety | Buffer ECC | 100 [S12] | — | — | % of injected faults | Single-bit corrected, double-bit flagged, WL-13 | REQ-SAF-018 | WL-13 | Medium |
| SPEC-513 | Debug | Status read-out | — | Error flags and cycle counter in status mode | — | — | On `uo_out` | REQ-DBG-002 | [S14] | High |
| SPEC-514 | Package | Pilot package | — | Chip-on-board on the Tiny Tapeout GF180 devkit | — | — | — | REQ-PKG-002 | [S6] | Medium |
| SPEC-515 | Software | Golden model | — | Bit-exact Python model of the CNN datapath | — | — | Shared with production | REQ-SW-004 | [S12] | High |
| SPEC-516 | Process | Pilot hardening flow | — | Open-source flow; GDS by 2027-03-31 | — | — | Precheck of TTGF27a | REQ-PROC-004 | [S12] | Medium |

## 5. Categories not covered

- **Production:** every one of the fifteen categories has at least one row.
- **Pilot tile:** Thermal (n/a: bench pilot at room temperature, no thermal target), Security (n/a: the pilot carries no keys or boot), Reliability (n/a: engineering samples, not qualified).

## 6. MVP scale

The MRD declares AVS-1 a minimum viable, scaled-down front-camera SoC; rows marked `MVP-scaled` in Conditions:

| SPEC | MVP target | Market reference value | Scale |
| --- | --- | --- | --- |
| SPEC-001 | 4 TOPS INT8 [S12] | EyeQ6 Lite 5 TOPS [S11]; TDA4VM 8 TOPS [S8] | 80% and 50% |
| SPEC-008 | 80 MPixel/s [S12] | CV2FS 480 MPixel/s [S9] | about a sixth |
| SPEC-009, SPEC-010 | 2 cores at 1.2 GHz [S12] | TDA4VM 2 × Cortex-A72 at 2.0 GHz [S8]; CV2FS 4 × Cortex-A53 at 1 GHz [S9] | half the cores of CV2FS |
| SPEC-018 | 3200 MT/s [S12] | TDA4VM 4266 MT/s [S8] | 75% |
| SPEC-022 | 2 MB [S12] | TDA4VM 8 MB [S8] | a quarter |
| SPEC-023 | One 4-lane CSI-2 camera [S12] | TDA4VM two 4-lane inputs [S8]; CV2FS three ports [S9] | one camera |

Not scaled: ASIL B, the safety island, ECC, AEC-Q100 Grade 2, ESD levels and cybersecurity (SPEC-045 to SPEC-066).

## 7. Comparison with top competitors

Top three by adjusted weighted total in `docs/product-research/competition/scorecard.md` [S16]:

| Parameter | OURS (target) | COMP-renesas-r-car-v4m | COMP-ambarella-cv2fs | COMP-texas-instruments-tda4vm | Basis |
| --- | --- | --- | --- | --- | --- |
| Peak INT8 compute | 4 TOPS (SPEC-001) | 17 TOPS, precision not stated [S10] | not stated [S9] | 8 TOPS [S8] | Vendor figures, not normalized |
| Power | 2.0 W typical, 2.5 W worst case (SPEC-032, SPEC-031) | about 5 W in an 8 MP camera [S10] | not stated [S9] | not stated [S8] | Different measurement points |
| Efficiency | 2 TOPS/W chip (SPEC-033) | 9 TOPS/W vendor claim [S10] | not stated | not stated | Not normalized |
| ASIL | ASIL B SEooC (SPEC-054) | ASIL D real-time without external MCU [S10] | ASIL C [S9] | ASIL D MCU, ASIL B main [S8] | Vendor statements |
| AEC-Q100 grade | Grade 2 (SPEC-059) | not stated [S10] | Grade 2 [S9] | AEC-Q100, -40 to 125 °C [S8] | Vendor statements |
| Camera inputs | 1 × 4-lane CSI-2 (SPEC-023) | not stated [S10] | 3 CSI-2 ports [S9] | 2 × 4-lane CSI-2 [S8] | Vendor statements |
| Package | FCBGA at most 15 mm (SPEC-041) | not stated [S10] | 14 × 14 mm [S9] | 24 × 24 mm, 827 pins [S8] | Vendor statements |
| Process | 16 nm (SPEC-039) | 7 nm [S10] | 10 nm [S9] | 16 nm [S8] | Vendor statements |

## 8. Open items

| ID | Question | Owner | Due | Risk |
| --- | --- | --- | --- | --- |
| OI-01 | Item FTTI and final ASIL per safety goal from a Tier-1's hazard analysis (SPEC-054, SPEC-058) | chief-architect | G3 | RISK-007 |
| OI-02 | 16 nm standard-cell and SRAM anchors for the area budget (SPEC-040) | chief-architect | G3 | RISK-015 |
| OI-03 | CNN engine MAC-array geometry, clock and internal bus widths that reach SPEC-001 and SPEC-007 | chief-architect | G3 | RISK-013 |
| OI-04 | Power model confirming SPEC-031 to SPEC-033 at 16 nm | chief-architect | G3 | RISK-013 |
| OI-05 | Night pedestrian validation set for SPEC-015 | product-manager | S4 | RISK-011 |

## Sources

- [S1] Texas Instruments, SLOA294A, June 2020 – April 2024, read 2026-12-14: ISO 26262-5 ASIL B targets SPFM ≥ 90%, LFM ≥ 60%, PMHF ≤ 100 FIT. https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99
- [S2] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 2 is -40 °C to 105 °C ambient. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/
- [S3] Texas Instruments, AWR1843 datasheet, ESD ratings, read 2026-12-14: HBM ±2000 V (AEC Q100-002); CDM ±500 V, corner pins ±750 V (AEC Q100-011). https://ti.com/document-viewer/AWR1843/datasheet/GUID-FC5B03D8-768F-469D-AC52-98F5B69B02B9
- [S4] ISO, ISO/SAE 21434:2021 "Road vehicles — Cybersecurity engineering", published 2021-08-31, read 2026-12-14. https://www.iso.org/standard/70918.html
- [S5] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14: tile about 340 × 160 µm; 8 input, 8 output and 8 bidirectional pins. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S6] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTGF27a planned for April 2027, TTGF27b for July 2027. https://www.tinytapeout.com/runs
- [S7] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280, 2.6 MP. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S8] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: 8 TOPS (8b); two Cortex-A72 up to 2.0 GHz; two 4-lane CSI-2 RX at 2.5 Gbps per lane; LPDDR4 up to 4266 MT/s; up to 8 MB L3; ASIL D MCU, ASIL B main; AEC-Q100, -40 to 125 °C; 16 nm; 24 × 24 mm 827-pin FCBGA. https://www.ti.com/product/TDA4VM-Q1
- [S9] Ambarella, CV2FS product brief, November 2022, read 2026-12-14: 10 nm; four Cortex-A53 up to 1 GHz; ISP up to 480 MPixel/s; three CSI-2 ports; ASIL C; AEC-Q100 Grade 2; 14 × 14 mm. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S10] Renesas, 4th-generation R-Car press release, 2024-09-24, read 2026-12-14: R-Car V4M up to 17 TOPS, 9 TOPS/W, about 5 W in an 8 MP smart camera, 7 nm, ASIL D real-time operation. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S11] Mobileye, EyeQ chip page, read 2026-12-14: EyeQ 6 Lite 5 DL TOPS (int8). https://www.mobileye.com/technology/eyeq-chip/
- [S12] Project file `docs/product-research/requirements/srs.md`, version 0.2: the requirement rows cited in the Req column and their sources and assumptions (including the 100 ms assumed item FTTI, the 15-year mission profile and 400,000 units a year).
- [S13] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: budget roots for power, area, DRAM bandwidth, safe-state entry and the pilot trees (4 MACs per cycle in the pilot latency tree).
- [S14] Project file `docs/product-research/requirements/interfaces.md`, version 0.1.
- [S15] Project file `docs/product-research/requirements/power-states.md`, version 0.1.
- [S16] Project file `docs/product-research/competition/scorecard.md`, version 1.0: adjusted totals R-Car V4M 5.91, CV2FS 4.51, TDA4VM 4.45.
- [S17] ISO, ISO 26262-11:2018, guidelines on application of ISO 26262 to semiconductors, published 2018-12-17, read 2026-12-14. https://www.iso.org/standard/69604.html

## Assumptions

None of this file's own: every value comes from the SRS, the budget, the interface and power-state files or a cited source.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: 68 production and 16 pilot rows, Safety rows for ASIL B, SPFM, LFM, PMHF and AEC-Q100 Grade 2, MVP scale, competitor comparison, chief-architect sign-off |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
