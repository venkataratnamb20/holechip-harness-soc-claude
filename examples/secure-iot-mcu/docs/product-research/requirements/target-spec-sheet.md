# SIM-1 target specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-TARGET-SPEC-SHEET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** SIM-1 secure multiprotocol wireless MCU with an always-on INT8 NPU (consumer and industrial SKUs), and its 2x2-tile pilot on Sky130
**Revision:** 1.0
**Date:** 2026-12-14
**Status:** Target
**Derived from:** `docs/product-research/requirements/srs.md` (0.3), `ppa-budget.md` (0.1), `power-states.md` (0.1), `interfaces.md` (0.1), `docs/product-research/competition/scorecard.md` (1.0)
**Sign-off:** chief-architect, 2026-12-14: every number below is already in the SRS, budget, power-state or interface files; production rows are targets for a 40 nm node that has not been quoted.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. It becomes a preliminary datasheet only after silicon characterisation (S15). Production rows use SPEC-001 to SPEC-499; pilot rows SPEC-501 and up.

## 1. Key features

- Bluetooth LE 5.4 (1M, 2M, Coded) and IEEE 802.15.4 for Thread and Zigbee, up to +6 dBm, -95 dBm Bluetooth LE sensitivity (SPEC-026 to SPEC-030). [S1]
- Always-on INT8 NPU with 16 MACs per clock: MLPerf Tiny keyword spotting in at most 10 ms and 60 µJ, anomaly detection in at most 5 ms and 45 µJ, always-on listening at most 300 µA (SPEC-003 to SPEC-006, SPEC-020 to SPEC-022). [S1]
- Isolated RISC-V secure core with private memory; secure boot with ECDSA P-256; masked AES-128/256, SHA-256, P-256 engine, TRNG, glitch detectors; PSA Certified Level 2 target (SPEC-035 to SPEC-045). [S1]
- Battery life at parity with the volume parts: 1.0 µA sleep with 16 KB retained, 3.5 mA RX, 4.7 mA TX at 0 dBm (SPEC-015 to SPEC-017). [S1]
- 1 MB NVM, 128 KB SRAM, RV32IMC application core at 64 MHz, QFN40 5 × 5 mm, -40 to 85 °C consumer and -40 to 105 °C industrial (SPEC-001, SPEC-010, SPEC-011, SPEC-051 to SPEC-053). [S1]
- Pilot: a 4-lane slice of the NPU and an AES-128 core in fixed 2x2 Tiny Tapeout tiles on Sky130, proving both datapaths bit-exact (SPEC-501 to SPEC-514). [S1]


## 2. Block diagram

```mermaid
flowchart LR
  ANT["Antenna port"] --- RADIO["Bluetooth LE + 802.15.4 radio"]
  RADIO --- BUS["32-bit bus and DMA"]
  CPU["RV32IMC application core, 64 MHz"] --- BUS
  NPU["INT8 NPU, 16 MACs/clock"] --- BUS
  NVM["NVM 1 MB"] --- BUS
  NVM -->|"weight port 128 MB/s"| NPU
  SRAM["SRAM 128 KB (16 KB retained)"] --- BUS
  BUS --- MBX["Secure mailbox"]
  MBX --- SEC["Secure core RV32IMC + 16 KB SRAM + OTP + crypto + TRNG"]
  PERIPH["PDM, ADC 12-bit, SPI x2, I2C x2, UART x2, 24 GPIO"] --- BUS
  PMU["PMU, RTC, 32 MHz and 32.768 kHz clocks"] --- BUS
  DBG["cJTAG debug, locked by secure core"] --- BUS
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Application core | — | RV32IMC_Zicsr | — | — | Up to 64 MHz [S1] | REQ-PERF-009 | [S1] | High |
| SPEC-002 | Compute | Secure core | — | RV32IMC with private memory | — | — | Up to 32 MHz [S1] | REQ-PERF-010 | [S1] | High |
| SPEC-003 | Compute | NPU multiply-accumulates per clock | — | 16 [S1] | — | MAC/clock | INT8 | REQ-PERF-003 | [S1] | High |
| SPEC-004 | Compute | NPU peak throughput | — | 2.048 [S1] | — | GOPS | 64 MHz, 2 operations per MAC [S1] | REQ-PERF-003 | [S1] | High |
| SPEC-005 | Compute | Keyword-spotting latency, WL-01 | — | — | 10 [S1] | ms | MLPerf Tiny DS-CNN, single stream, 64 MHz [S1] | REQ-PERF-001 | WL-01 | Medium |
| SPEC-006 | Compute | Anomaly-detection latency, WL-04 | — | — | 5 [S1] | ms | MLPerf Tiny autoencoder, weights from NVM | REQ-PERF-002 | WL-04 | Medium |
| SPEC-007 | Numerics | NPU data types | — | INT8 × INT8, 32-bit accumulate, per-channel requantise [S1] | — | — | — | REQ-NUM-001 | [S1] | High |
| SPEC-008 | Numerics | Keyword-spotting accuracy, WL-02 | 90 [S5] | — | — | % top-1 [S5] | INT8 model, Speech Commands | REQ-NUM-002 | [S5] | Medium |
| SPEC-009 | Numerics | Anomaly-detection quality, WL-06 | 0.85 [S5] | — | — | AUC | INT8 model, ToyADMOS toy car | REQ-NUM-003 | [S5] | Medium |
| SPEC-010 | Memory | Embedded NVM | — | 1 [S1] | — | MB | — | REQ-MEM-001 | [S1] | High |
| SPEC-011 | Memory | Application SRAM | — | 128 [S1] | — | KB | — | REQ-MEM-002 | [S1] | High |
| SPEC-012 | Memory | SRAM retained in sleep | 16 [S1] | — | — | KB | Sleep state | REQ-MEM-004 | [S1] | High |
| SPEC-013 | Memory | Secure-core private SRAM | 16 [S1] | — | — | KB | Not mapped in the application domain | REQ-MEM-005 | [S1] | High |
| SPEC-014 | Memory | NPU weight bandwidth from NVM | 128 [S2] | — | — | MB/s | 32-bit port at 32 MHz [S2] | REQ-MEM-003 | [S2] | Medium |
| SPEC-015 | Power | Sleep current | — | — | 1.0 [S3] | µA | RTC on, 16 KB retained, 3.0 V, 25 °C [S3] | REQ-PWR-004 | [S3] | Low |
| SPEC-016 | Power | RX current, Bluetooth LE 1M | — | — | 3.5 [S3] | mA | 3.0 V, 25 °C [S3] | REQ-PWR-005 | [S3] | Low |
| SPEC-017 | Power | TX current at 0 dBm [S3] | — | — | 4.7 [S3] | mA | 3.0 V, 25 °C [S3] | REQ-PWR-006 | [S3] | Low |
| SPEC-018 | Power | Run current | — | — | 30 [S1] | µA/MHz | CoreMark from NVM, 64 MHz, 3.0 V [S1] | REQ-PWR-009 | [S1] | Low |
| SPEC-019 | Power | Off current | — | — | 0.2 [S1] | µA | No retention, pin wake-up, 3.0 V [S1] | REQ-PWR-010 | [S1] | Low |
| SPEC-020 | Power | Keyword-spotting energy, WL-03 | — | — | 60 [S2] | µJ/inference | Chip boundary, 3.0 V [S2] | REQ-PWR-001 | WL-03 | Low |
| SPEC-021 | Power | Anomaly-detection energy, WL-05 | — | — | 45 [S2] | µJ/inference | Chip boundary, 3.0 V [S2] | REQ-PWR-002 | WL-05 | Low |
| SPEC-022 | Power | Always-on listening current, WL-07 | — | — | 300 [S1] | µA | 10 inferences per second, 3.0 V [S1] | REQ-PWR-003 | WL-07 | Low |
| SPEC-023 | Power | Beacon average current, WL-11 | — | 8.6 [S3] | 15 [S1] | µA | 1 s advertising, 0 dBm, 3.0 V [S3][S1] | REQ-PWR-007 | WL-11 | Medium |
| SPEC-024 | Power | Industrial duty-cycle current, WL-12 | — | — | 30 [S1] | µA | 1 inference per second, Thread report per minute [S1] | REQ-PWR-008 | WL-12 | Low |
| SPEC-025 | Power | Sleep wake-up time | — | — | 40 [S3] | µs | Sleep to first instruction | REQ-PWR-004 | [S3] | Low |
| SPEC-026 | Interfaces | Bluetooth LE | — | Bluetooth LE 5.4: 1M, 2M, Coded PHYs | — | — | SIG qualification | REQ-IF-001 | [S4] | Medium |
| SPEC-027 | Interfaces | IEEE 802.15.4 | — | 250 kbit/s O-QPSK, 2.4 GHz [S4] | — | — | Thread and Zigbee | REQ-IF-002 | [S4] | Medium |
| SPEC-028 | Interfaces | Maximum TX power | 6 [S1] | — | — | dBm | At the antenna pin | REQ-IF-003 | [S1] | Medium |
| SPEC-029 | Interfaces | Bluetooth LE 1M sensitivity | — | — | -95 [S1] | dBm | 30.8% PER [S1] | REQ-IF-004 | [S1] | Low |
| SPEC-030 | Interfaces | IEEE 802.15.4 sensitivity | — | — | -99 [S1] | dBm | 1% PER [S1] | REQ-IF-005 | [S1] | Low |
| SPEC-031 | Interfaces | Digital microphone | — | 1 PDM microphone, 16 kHz output [S4] | — | — | — | REQ-IF-006 | [S4] | High |
| SPEC-032 | Interfaces | ADC | — | 8 channels, 12 bits, 200 ksps [S4] | — | — | — | REQ-IF-007 | [S4] | Medium |
| SPEC-033 | Interfaces | Serial peripherals | — | 2 × SPI (16 MHz), 2 × I2C (400 kHz), 2 × UART (1 Mbit/s) [S4] | — | — | — | REQ-IF-008 | [S4] | High |
| SPEC-034 | Interfaces | GPIO | 24 [S4] | — | — | pins | QFN40 | REQ-IF-009 | [S4] | High |
| SPEC-035 | Security | Secure boot | — | ECDSA P-256 against a root-key hash in OTP | — | — | Every boot | REQ-SEC-001 | [S1] | High |
| SPEC-036 | Security | Secure-boot time | — | 32 [S1] | 50 [S1] | ms | 512 KB image, from reset release [S1] | REQ-PERF-004 | WL-08 | Medium |
| SPEC-037 | Security | Crypto engines | — | AES-128/256 (ECB, CBC, CTR, CCM, GCM, masked); SHA-256; HMAC; P-256 ECDSA and ECDH; TRNG with health tests | — | — | — | REQ-SEC-004, REQ-SEC-005, REQ-SEC-006, REQ-SEC-007 | [S1] | High |
| SPEC-038 | Security | AES-128-CCM throughput | 16 [S1] | — | — | Mbit/s | 251-byte packets [S1] | REQ-PERF-005 | WL-09 | Medium |
| SPEC-039 | Security | ECDH P-256 scalar multiplication | — | — | 20 [S1] | ms | — | REQ-PERF-006 | WL-10 | Medium |
| SPEC-040 | Security | Isolation and debug lock | — | Separate secure core and memory; debug closed after lifecycle lock | — | — | — | REQ-SEC-003, REQ-SEC-008 | [S1] | High |
| SPEC-041 | Security | Anti-rollback counter | 64 [S1] | — | — | steps | — | REQ-SEC-002 | [S1] | High |
| SPEC-042 | Security | First-order AES leakage | — | — | 4.5 [S1] | abs(t) | TVLA fixed versus random, 1,000,000 traces [S1] | REQ-SEC-011 | [S1] | Low |
| SPEC-043 | Security | Certification target | — | PSA Certified Level 2 [S6] | — | — | Lab vulnerability assessment against software attacks | REQ-SEC-010 | [S6] | Low |
| SPEC-044 | Security | Fault detection | — | Supply-voltage and clock glitch detectors, reset on trigger | — | — | — | REQ-SEC-009 | [S1] | Medium |
| SPEC-045 | Security | Crypto-agility | — | Post-quantum signature check (FIPS 204 or 205 [S9]) by secure-core firmware update | — | — | — | REQ-SEC-012 | [S9] | Low |
| SPEC-046 | Clock | Maximum core and NPU clock | — | — | 64 [S1] | MHz | — | REQ-PERF-009, REQ-PERF-003 | [S1] | High |
| SPEC-047 | Clock | Radio reference crystal | — | 32 [S4] | — | MHz | ±40 ppm [S4] | REQ-CLK-001 | [S4] | Medium |
| SPEC-048 | Clock | RTC clock | — | 32.768 [S4] | — | kHz | Crystal or internal RC | REQ-CLK-002 | [S4] | High |
| SPEC-049 | Process | Production node | — | 40 nm ultra-low-power CMOS with RF and embedded NVM [S1] | — | — | Deferred commercial track; decided at G3 [S1] | REQ-PROC-002 | [S1] | Low |
| SPEC-050 | Area | Die area | — | 4.23 [S2] | 5.0 [S2] | mm² | Estimate without foundry data | REQ-AREA-002 | [S2] | Low |
| SPEC-051 | Package | Package | — | QFN40, 5 × 5 mm [S1] | — | — | — | REQ-PKG-001 | [S1] | Medium |
| SPEC-052 | Reliability | Operating temperature, consumer SKU | -40 [S1] | — | 85 [S1] | °C | Ambient | REQ-REL-001 | [S1] | Medium |
| SPEC-053 | Reliability | Operating temperature, industrial SKU | -40 [S1] | — | 105 [S1] | °C | Ambient | REQ-REL-002 | [S1] | Medium |
| SPEC-054 | Reliability | ESD, human-body model | 2 [S1] | — | — | kV | Every pin | REQ-REL-003 | [S1] | Low |
| SPEC-055 | Reliability | NVM endurance | 10000 [S1] | — | — | cycles | Program-erase | REQ-REL-004 | [S1] | Low |
| SPEC-056 | Software | RTOS and stacks | — | Zephyr port with Bluetooth LE host and OpenThread | — | — | — | REQ-SW-001 | [S1] | Medium |
| SPEC-057 | Software | ML toolflow | — | INT8 TensorFlow Lite Micro models compiled to the NPU | — | — | WL-01, WL-04 | REQ-SW-002 | [S1] | Medium |
| SPEC-058 | Software | Secure firmware update | — | Signed update over Bluetooth LE and Thread | — | — | — | REQ-SW-003 | [S1] | Medium |
| SPEC-059 | Software | Security-update support period | 8 [S1] | — | — | years | From launch | REQ-SW-004 | [S1] | Medium |
| SPEC-060 | Debug | Debug port | — | 2-wire cJTAG, RISC-V external debug, lockable [S4] | — | — | — | REQ-DBG-001 | [S4] | High |
| SPEC-061 | Power | Supply voltage | 1.7 [S1] | 3.0 [S1] | 3.6 [S1] | V | Single supply | REQ-PWR-012 | [S1] | Medium |
| SPEC-062 | Memory | Free NVM and SRAM with the reference images | 10 [S1] | — | — | % | WL-13 and WL-14 linker maps | REQ-MEM-007 | WL-13 | Medium |
| SPEC-063 | Reliability | ESD, charged-device model | 500 [S1] | — | — | V | Every pin | REQ-REL-003 | [S1] | Low |
| SPEC-064 | Reliability | NVM data retention | 10 [S1] | — | — | years | 85 °C [S1] | REQ-REL-004 | [S1] | Low |
| SPEC-065 | Process | Unit cost target | — | — | 1.05 [S1] | USD | Die, package and test at 1 million units a year [S1] | REQ-PROC-003 | [S1] | Low |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Area | Tile configuration and slots | — | 2x2 tiles, 1 slot [S7] | — | — | Fixed by the product owner (ADR-0001) | REQ-AREA-001 | [S7] | High |
| SPEC-502 | Area | Outline area | — | 72144 [S7][A1] | — | µm² | 4 × 167 × 108 µm [S7][A1] | REQ-AREA-001 | [S7] | High |
| SPEC-503 | Area | Standard-cell area | — | 34563 [S2] | 43286 [S2] | µm² | 60% placement utilisation [S2] | REQ-AREA-001 | [S2] | Medium |
| SPEC-504 | Process | Process, shuttle and flow | — | SkyWater Sky130, Tiny Tapeout TTSKY27a, open-source flow | — | — | — | REQ-PROC-001 | [S7] | High |
| SPEC-505 | Compute | NPU slice | — | 4 INT8 MAC lanes, 32-bit accumulators [S1] | — | — | Host-driven sequencing | REQ-PERF-007, REQ-NUM-001 | [S1] | High |
| SPEC-506 | Memory | On-tile buffer | — | 32 [S1] | — | bytes | Flip-flops | REQ-MEM-006 | [S1] | High |
| SPEC-507 | Security | AES core | — | AES-128 encryption, 8-bit serial [S1] | — | — | Known-answer vectors | REQ-PERF-008 | [S1] | High |
| SPEC-508 | Clock | Pilot clock | — | 25 [S1] | 66 [S8] | MHz | 66 MHz is the pad limit, not the target [S1][S8] | REQ-CLK-003 | [S8] | Medium |
| SPEC-509 | Interfaces | Tile pins | — | 8 inputs, 8 outputs, 8 bidirectional, clock, reset [S7] | — | — | Tiny Tapeout pinout | REQ-IF-010 | [S7] | High |
| SPEC-510 | Power | Pilot power | — | — | 5 [S2] | mW | 25 MHz, 1.8 V core [S2] | REQ-PWR-011 | [S2] | Low |
| SPEC-511 | Compute | WL-15 layer time | — | 6.92 [S2] | 10 [S2] | ms | 25 MHz, including pin streaming [S2] | REQ-PERF-011 | WL-15 | Medium |
| SPEC-512 | Compute | WL-15 bit-exact agreement | 100 [S1] | — | — | % of outputs | Against the golden model | REQ-PERF-007 | WL-15 | High |
| SPEC-513 | Debug | Test-mode readout | — | Accumulators and AES state on `uo_out` | — | — | Mode 10 on `uio[5:4]` [S4] | REQ-DBG-002 | [S4] | High |
| SPEC-514 | Package | Pilot package | — | Tiny Tapeout chip on the TTSKY27a demo board | — | — | — | REQ-PKG-002 | [S7] | High |

## 5. Categories not covered

- **Thermal:** SIM-1's highest state draws about 14.1 mW (Radio TX [S3]); no package thermal limit binds a QFN40 at that power, so no thermal row is set [A2].
- **Safety:** automotive is off; no ASIL or AEC-Q100 rows.

## 6. MVP scale

SIM-1 is a declared minimum viable, scaled-down member of its class (MRD `## MVP scope`; SRS `## 3. MVP scale`). Scaled rows:

| SPEC | Parameter | Market reference | SIM-1 target | Scale |
| --- | --- | --- | --- | --- |
| SPEC-003 | NPU MACs per clock | Balletto B1: 128 [S10] | 16 [S10] | One eighth |
| SPEC-046 | Core clock | nRF54L15: 128 MHz [S10] | 64 MHz [S10] | Half |
| SPEC-010 | NVM | nRF54L15: 1.5 MB [S10] | 1 MB [S10] | Two thirds |
| SPEC-011 | SRAM | nRF54L15: 256 KB [S10] | 128 KB [S10] | Half |
| SPEC-028 | Maximum TX power | nRF54L15: +8 dBm [S10] | +6 dBm [S10] | About 2 dB lower [S10] |
| SPEC-029 | Bluetooth LE sensitivity | nRF54L15: -96 dBm [S10] | -95 dBm [S10] | 1 dB worse [S10] |
| SPEC-043 | Certification | Secure Vault: PSA Level 3 on sibling parts [S10] | Level 2 target [S10] | One level lower |
| SPEC-051 | Packages | nRF54L15: four [S10] | QFN40 only | One package |
| SPEC-052 | Consumer temperature | nRF54L15: -40 to 105 °C [S10] | -40 to 85 °C [S10] | Industrial SKU keeps 105 °C [S10] |

Not scaled: ML latency and energy (SPEC-005, SPEC-006, SPEC-020, SPEC-021), security functions (SPEC-035 to SPEC-044), sleep and radio currents (SPEC-015 to SPEC-017, raised to parity by ADR-0004).

## 7. Comparison with top competitors

From `competitors.md` and `benchmarks.md` [S10]; SIM-1 values are targets.

| Parameter | SIM-1 target | nRF54L15 | EFR32MG24 | nRF54LM20B | Balletto B1 |
| --- | --- | --- | --- | --- | --- |
| ML hardware | 16-MAC INT8 NPU | none | AI/ML accelerator | Axon NPU | Ethos-U55, 128 MACs |
| MLPerf Tiny anomaly detection | <= 5 ms, <= 45 µJ | n/a | 5 ms, 45 µJ (undated article) | n/a | n/a |
| NVM + SRAM | 1 MB + 128 KB | 1.5 MB + 256 KB | up to 1536 kB + 256 kB | 2 MB + 512 KB | 1.8 MB NVM + 2 MB SRAM (kit) |
| RX / TX current at 0 dBm | <= 3.5 mA / <= 4.7 mA | 3.4 mA / 4.8 mA | 4.4 mA / 5 mA | 3.3 mA / 5.0 mA | 1.5 mA / 2.0 mA |
| Lowest sleep current stated | <= 1.0 µA (16 KB retained) | 0.7 µA | 1.3 µA (EM2) | 0.7 µA | 0.7 µA (stop) |
| Maximum TX power | +6 dBm | +8 dBm | +19.5 dBm | +8 dBm | not stated |
| Security certification | PSA Level 2 target | PSA Level 1 | Secure Vault, PSA Level 3 on sibling parts | not stated | not stated |
| Isolated security processor | yes (secure core) | no (TrustZone) | Secure Vault | no (TrustZone) | yes (Cortex-M0+) |

All competitor values are those recorded with their sources in [S10].

## 8. Open items

| Item | Owner | Due | Risk |
| --- | --- | --- | --- |
| Radio IP and node choice must reach SPEC-015 to SPEC-017 | chief-architect | G3 | RISK-015, RISK-009 |
| Production area and unit cost (SPEC-050, SPEC-065) need foundry data | program-manager | G3 | RISK-013 |
| Pilot fit is tight by the Tiny Tapeout flip-flop rule (SPEC-503) | chief-architect | S6 synthesis | RISK-007 |
| PSA Certified Level 2 lab and side-channel plan (SPEC-042, SPEC-043) | chief-architect | G3 | RISK-008 |
| MLPerf Tiny energy measurement setup for SPEC-020 and SPEC-021 | product-manager | G10 | RISK-016 |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md`, version 0.3: requirement values and their assumptions (with `prd.md`, version 0.2).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: budget roots and allocations (pilot area 72,144 µm² root, 34,563 µm² allocated, 43,286 µm² available; die 5.0 mm² root, 4.23 mm² allocated; energy roots; weight bandwidth; pilot layer time 6.92 ms allocated of 10 ms).
- [S3] Project file `docs/product-research/requirements/power-states.md`, version 0.1: state powers, wake latencies, duty-cycle averages (beacon about 8.6 µA).
- [S4] Project file `docs/product-research/requirements/interfaces.md`, version 0.1: interface set, rates, pin budget and pilot pin map.
- [S5] MLCommons, MLPerf Tiny benchmark page, read 2026-12-14: keyword spotting 90% top-1; anomaly detection 0.85 AUC. https://mlcommons.org/benchmarks/inference-tiny/
- [S6] PSA Certified, "What are the PSA Certified Levels?", read 2026-12-14: Level 2 is a lab vulnerability assessment against software attacks. https://psacertified.org/getting-certified/
- [S7] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a tile is about 167 × 108 µm; 8 inputs, 8 outputs, 8 bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S8] Tiny Tapeout, clock specification page, read 2026-12-14: maximum project clock about 66 MHz. https://www.tinytapeout.com/specs/clock/
- [S9] NIST CSRC, "Post-quantum cryptography FIPS approved", 2024-08-13, read 2026-12-14: FIPS 204 and FIPS 205 digital signatures. https://csrc.nist.gov/news/2024/postquantum-cryptography-fips-approved
- [S10] Project files `docs/product-research/competition/competitors.md` and `benchmarks.md`, version 1.0, and `docs/product-research/concept/mrd.md`, version 1.0: competitor values with their vendor sources.

## Assumptions

- [A1] Outline area = 4 × 167 µm × 108 µm = 72,144 µm² from [S7].
- [A2] Chief-architect judgement: at about 14 mW in a 5 × 5 mm QFN the junction temperature rise is negligible; S4 confirms with the package data.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: 65 production and 14 pilot target rows from the SRS, budget, power-state and interface files; MVP scale; comparison with four competitors; signed off by the chief architect |
| 0.2 | 2026-12-14 | chief-architect | Evidence tags carried into the Conditions cells and key features; SRS reference moved to version 0.3 |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
