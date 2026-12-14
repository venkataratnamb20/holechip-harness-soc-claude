# Product requirements document: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-PRD | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** SIM-1, a secure multiprotocol wireless MCU with an always-on INT8 NPU, sold as chips in a consumer and an industrial SKU.
**Accountable:** chief-architect (S3); author: requirements-engineer.
**Inputs:** `docs/product-research/concept/mrd.md` (version 1.0, frozen at G1), `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/concept/business-case.md`, `docs/product-research/competition/competitive-brief.md`, ADR-0001, ADR-0002.

## 1. Product overview and scope

Device makers need one radio MCU that runs keyword spotting and anomaly detection inside a battery budget and keeps its keys safe through its life (MR-001, MR-002, MR-007, MR-010). SIM-1 is one die with two SKUs: consumer (smart-home voice and sensor nodes, IDEA-01) and industrial (condition monitoring, IDEA-05). The MRD declares SIM-1 a minimum viable, scaled-down member of the class of the nRF54L15, EFR32MG24 and STM32WBA55 [S6]; rows that carry the declared scale say so in the SRS (`## 3. MVP scale`).

| Scope | What it is | Where it is built | Evidence |
| --- | --- | --- | --- |
| Pilot | A 4-lane INT8 MAC slice of the NPU and an AES-128 core, on fixed 2x2 Tiny Tapeout tiles; proves the datapaths bit-exact, not product speed or power | Sky130, Tiny Tapeout TTSKY27a (submission deadline May 2027, shipping estimated November 2027) [S2]; one tile is about 167 × 108 µm [S1] | ADR-0001, ADR-0002 |
| FPGA prototype | The full digital SoC (RISC-V cores, full NPU, secure core and crypto, radio digital, NVM controller) on two FPGA boards with a radio module | Open FPGA flow | NRE model [S6] |
| Production | The SIM-1 die in QFN40, consumer and industrial SKUs | 40 nm [S6] ultra-low-power node with RF and embedded NVM, deferred commercial track (Cadence preference) | NRE model [S6] |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome | MR |
| --- | --- | --- | --- | --- | --- |
| Voice command on a battery device | End user of a smart-home node | WL-01, WL-02, WL-03, WL-07 | Spoken keyword | Command recognised on the device and sent over Bluetooth LE or Thread | MR-001, MR-003, MR-011 |
| Motor or pump health alert | Industrial OEM's node | WL-04, WL-05, WL-06, WL-12 | Vibration frame every second | Anomaly flagged locally; only the alert is sent | MR-002, MR-003, MR-011 |
| Secure boot and update | Device maker, field service | WL-08, WL-09, WL-10 | Power-up; update campaign | Only signed, newer firmware runs; links are encrypted | MR-006, MR-007, MR-008, MR-010 |
| Coin-cell beacon | Device maker | WL-11 | Advertising interval | Years of battery life at parity with the incumbent part | MR-011, MR-019 |
| Firmware and model on chip | Device maker | WL-13, WL-14 | Build and flash | Image fits the on-chip NVM with margin | MR-012 |
| Pilot bring-up | Program team | WL-15, WL-16 | Pilot chips arrive | NPU slice and AES core agree bit-exact with the golden model | MR-001, MR-008 |

## 3. Non-goals

- Wi-Fi, cellular, sub-GHz, Bluetooth Channel Sounding and LE Audio in the first product (MRD out of scope).
- Vision, speech recognition and language models.
- PSA Certified Level 3 and functional safety (ISO 26262) for the first product; automotive is off.
- Production speed, power or radio performance from the pilot: the pilot proves datapaths only.
- Secure boot, side-channel resistance and the radio on the pilot (FPGA prototype and simulation instead).

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The product shall classify one MLPerf Tiny keyword-spotting clip in at most 10 ms [S3][A1] at its maximum CPU and NPU clock (WL-01). | MR-001 | Must | Latency per inference <= 10 ms on WL-01, single stream [S3][A1] |
| PR-002 | The product shall spend at most 60 µJ [A1] of chip energy per keyword-spotting inference (WL-03). | MR-001 | Must | Energy per inference <= 60 µJ at the chip boundary on WL-03 [A1] |
| PR-003 | The product shall keep always-on keyword listening at 10 inferences per second at or below 300 µA [A1] average from a 3.0 V supply (WL-07). | MR-001, MR-011 | Must | Average current <= 300 µA over 60 s of listening at 3.0 V [A1] |
| PR-004 | The product shall run one MLPerf Tiny anomaly-detection inference in at most 5 ms [A1] (WL-04). | MR-002 | Must | Latency per inference <= 5 ms on WL-04 [A1] |
| PR-005 | The product shall spend at most 45 µJ [A1] of chip energy per anomaly-detection inference (WL-05). | MR-002 | Must | Energy per inference <= 45 µJ on WL-05 [A1] |
| PR-006 | The product shall reach at least 90% top-1 accuracy [S3] on the MLPerf Tiny keyword-spotting set with its INT8 model (WL-02). | MR-003 | Must | Top-1 >= 90% on the Speech Commands test set [S3] |
| PR-007 | The product shall reach an AUC of at least 0.85 [S3] on the MLPerf Tiny anomaly-detection set with its INT8 model (WL-06). | MR-003 | Must | AUC >= 0.85 on ToyADMOS toy car [S3] |
| PR-008 | The product shall communicate over Bluetooth LE on the 1M, 2M and Coded PHYs [S5] as a qualified Bluetooth LE 5.4 device [A2]. | MR-004 | Must | pass: Bluetooth SIG qualification listing for the 1M, 2M and Coded PHYs |
| PR-009 | The product shall join Thread and Zigbee networks over IEEE 802.15.4 at 250 kbit/s [S5] in the 2.4 GHz band. | MR-005 | Should | pass: Thread and Zigbee interoperability tests with a reference border router and coordinator |
| PR-010 | The product shall execute only firmware whose signature verifies against an immutable root key, within 50 ms [A1] of reset for a 512 KB image (WL-08). | MR-006 | Must | pass: unsigned and tampered images refused in 100% of trials; boot verification <= 50 ms [A1] |
| PR-011 | The product shall refuse any firmware update that is unsigned or older than the installed version. | MR-006, MR-010 | Must | pass: unsigned, tampered and rolled-back images refused in 100% of trials [A10] |
| PR-012 | The product shall keep device keys and security services in an isolated secure domain that application software can neither read nor modify. | MR-007 | Must | pass: application-domain reads and writes to secure-domain memory and key registers fault in 100% of trials [A10] |
| PR-013 | The product shall encrypt and authenticate radio link traffic with AES-128-CCM in hardware at at least 16 Mbit/s [A1] (WL-09). | MR-008 | Must | Throughput >= 16 Mbit/s on 251-byte packets [A1] |
| PR-014 | The product shall complete one ECDH P-256 scalar multiplication in at most 20 ms [A1] (WL-10). | MR-008 | Must | Time per scalar multiplication <= 20 ms [A1] |
| PR-015 | The product shall obtain PSA Certified Level 2 [S4] for its root of trust. | MR-009 | Should | pass: PSA Certified Level 2 certificate issued [S4] |
| PR-016 | The product shall accept signed security and firmware updates in the field for at least 8 years [A3] after launch. | MR-010 | Must | pass: field update over Bluetooth LE and over Thread demonstrated; support period >= 8 years stated in the product longevity statement [A3] |
| PR-017 | The product shall draw at most 1.0 µA [A4] at 3.0 V and 25 °C in sleep with the RTC running and 16 KB of SRAM retained. | MR-011, MR-019 | Must | Sleep current <= 1.0 µA at 3.0 V, 25 °C [A4] |
| PR-018 | The product shall draw at most 3.5 mA [A4] at 3.0 V while receiving Bluetooth LE 1M. | MR-019 | Must | RX current <= 3.5 mA at 3.0 V [A4] |
| PR-019 | The product shall draw at most 4.7 mA [A4] at 3.0 V while transmitting at 0 dBm. | MR-019 | Must | TX current <= 4.7 mA at 3.0 V and 0 dBm [A4] |
| PR-020 | The product shall average at most 15 µA [A1] at 3.0 V as a Bluetooth LE beacon advertising every 1 s at 0 dBm (WL-11). | MR-011 | Must | Average current <= 15 µA over 10 min [A1] |
| PR-021 | The product shall average at most 30 µA [A1] at 3.0 V in the industrial duty cycle of WL-12. | MR-002, MR-011 | Must | Average current <= 30 µA over 10 min [A1] |
| PR-022 | The product shall hold each SKU's firmware image (radio stacks, application, security firmware and model) in on-chip memory with at least 10% [A5] of the NVM and SRAM free (WL-13, WL-14). | MR-012 | Must | NVM used <= 90% and SRAM used <= 90% from the linker maps of both SKUs [A5] |
| PR-023 | The production device shall cost at most USD 1.05 [S6] per unit at volume, die, package and test included. | MR-013 | Must | Unit-cost model <= USD 1.05 at 1 million units a year [S6] |
| PR-024 | The product shall come in a QFN40 package of 5 × 5 mm [A6]. | MR-014 | Should | pass: package outline drawing at 5 × 5 mm [A6] |
| PR-025 | The industrial SKU shall meet its specifications from -40 °C to 105 °C [A6] ambient, and the consumer SKU from -40 °C to 85 °C [A6]. | MR-015 | Should | pass: characterisation over both ranges |
| PR-026 | The product shall connect a PDM digital microphone and analog sensors through an on-chip 12-bit ADC [A7] without external converters. | MR-016 | Should | pass: microphone capture at 16 kHz and 8-channel ADC sampling demonstrated [A7] |
| PR-027 | The product shall be supported by a Zephyr board port and a path from INT8 TensorFlow Lite Micro models to the NPU. | MR-017 | Should | pass: WL-01 and WL-04 built and run from the public SDK |
| PR-028 | The product shall transmit at up to +6 dBm [A8]. | MR-018 | Should | Output power >= +6 dBm at the antenna pin [A8] |
| PR-029 | The product shall receive Bluetooth LE 1M packets at -95 dBm [A8] or below with at most 30.8% packet error rate [A8]. | MR-018 | Should | Sensitivity <= -95 dBm at 30.8% PER [A8] |
| PR-030 | The product shall publish its MLPerf Tiny keyword-spotting and anomaly-detection latency and energy results [S3]. | MR-020 | Should | pass: results submitted to an MLPerf Tiny round or published with the full setup |
| PR-031 | The product shall draw at most 30 µA per MHz [A9] at 3.0 V running code from NVM. | MR-011, MR-019 | Should | Run current <= 30 µA/MHz on CoreMark from NVM [A9] |
| PR-032 | A pilot tile shall compute one DS-CNN pointwise layer bit-exact with the golden model (WL-15). | MR-001, MR-003 | Must | pass: 100% of output words equal the golden model [A10] |
| PR-033 | A pilot tile shall encrypt AES-128 known-answer vectors bit-exact (WL-16). | MR-008 | Should | pass: 100% of vectors equal the published ciphertexts [A10] |
| PR-034 | A pilot tile shall fit the fixed 2x2 Tiny Tapeout tile outline on Sky130 [S1] (ADR-0001). | MR-001, MR-008 | Must | pass: hardened GDS within the 2x2 outline and the shuttle precheck clean |

## 5. Release criteria

- **Pilot (TTSKY27a):** G8 tapeout readiness with PR-034 met in the shuttle precheck; G10 with PR-032 and PR-033 met on returned silicon (bit-exact). FPGA prototype: PR-001 to PR-014 demonstrated functionally before G3 (latency in cycles, not energy).
- **Production (deferred track):** G10 validated samples meeting PR-001 to PR-031 on silicon; G11 qualification (PR-025); PSA Certified Level 2 (PR-015) and Bluetooth SIG qualification (PR-008) before G12.

## 6. Requirement quality review

All 34 rows were checked against the nine ISO/IEC/IEEE 29148 characteristics (necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming) by the requirements engineer on 2026-12-14:

- Split rows: sleep, RX and TX currents (PR-017 to PR-019) and the two ML accuracy rows (PR-006, PR-007) are separate so each is singular.
- Design choices kept out: NPU size, core ISA, node and radio IP are SRS or ADR decisions, not PRD rows.
- Feasibility flags: PR-017 to PR-019 are tighter than the MRD's S1 targets (2.0 µA sleep, 4.5 mA RX, 5.5 mA TX) because MR-019 asks for parity with the incumbent parts; their feasibility on a licensed radio IP at 40 nm is unproven (ADR-0004, RISK-015).
- Every `Must` MR is covered: MR-001, MR-002, MR-003, MR-004, MR-006, MR-007, MR-008, MR-010, MR-011, MR-012, MR-013 and MR-019 each have at least one PR row.

## 7. Open issues

| Issue | Owner | Due gate | Risk |
| --- | --- | --- | --- |
| Radio-current and sleep targets (PR-017 to PR-019) need a radio-IP quote and a node choice to confirm feasibility | chief-architect | G3 | RISK-015 |
| Unit cost (PR-023) rests on an estimate, not a foundry quote | program-manager | G3 | RISK-013 |
| PSA Certified Level 2 (PR-015) needs a lab engagement and a side-channel hardening plan | chief-architect | G3 | RISK-008 |
| The 8-year support period (PR-016) is a product-owner choice, not a regulatory minimum read in a source | product-manager | G3 | RISK-008 |

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a tile is about 167 × 108 µm; sizes 1x1 to 8x2; 8 inputs, 8 outputs and 8 bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] Tiny Tapeout, runs page, read 2026-12-14: TTSKY27a submission deadline May 2027, shipping estimated November 2027. https://www.tinytapeout.com/runs
- [S3] MLCommons, MLPerf Tiny benchmark page, read 2026-12-14: keyword spotting quality target 90% top-1; anomaly detection 0.85 AUC; single stream; optional energy. https://mlcommons.org/benchmarks/inference-tiny/
- [S4] PSA Certified, "What are the PSA Certified Levels?", read 2026-12-14: Level 2 requires a lab vulnerability assessment showing the PSA Root of Trust resists software attacks. https://psacertified.org/getting-certified/
- [S5] Silicon Labs, EFR32MG24 product page, read 2026-12-14: Bluetooth LE GFSK at 125 kbit/s, 1 Mbit/s and 2 Mbit/s; 802.15.4 at 250 kbit/s O-QPSK DSSS (used here for the PHY rates); 33.4 µA/MHz active current in EM0. https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs
- [S6] Project files `docs/product-research/concept/mrd.md` (version 1.0), `workload-catalogue.md`, `nre-cost-model.md` and `business-case.md` (version 1.0): MVP scope, WL targets, unit cost USD 1.05, production conditions.
- [S7] Project files `docs/product-research/competition/competitors.md` and `benchmarks.md`, version 1.0: competitor currents (nRF54L15 3.4 mA RX, 4.8 mA TX; sleep 0.7 µA to 1.3 µA), ADC resolution, Bluetooth versions.
- [S8] Alif Semiconductor, Balletto product page, read 2026-12-14: 22 µA/MHz run current. https://alifsemi.com/products/balletto

## Assumptions

- [A1] Targets carried from the workload catalogue (WL-01 to WL-12) as set in S1; see that file for their reasoning.
- [A2] Bluetooth Core 5.4 chosen as the qualification baseline: the STM32WBA55 and CC2340R5 references are 5.4 parts [S7]; later core versions are optional.
- [A3] Support period of 8 years, equal to the product life in the NRE model; a product-owner choice, not a regulatory minimum.
- [A4] Parity targets from MR-019 and the business-case condition: sleep 1.0 µA inside the 0.7 µA to 1.3 µA range of the volume parts; RX 3.5 mA and TX 4.7 mA, summing to the nRF54L15's 8.2 mA (3.4 mA plus 4.8 mA) [S7]. ADR-0004 records the change from the S1 targets.
- [A5] 10% free NVM and SRAM, the margin of WL-13 and WL-14.
- [A6] Package and temperature grades from the MRD MVP scope (QFN40 5 × 5 mm; 85 °C consumer, 105 °C industrial).
- [A7] 12-bit ADC resolution matches the EFR32MG24 and STM32WBA55 class [S7]; the sample rate is set in the SRS.
- [A8] TX power and sensitivity from the MRD MVP scope (+6 dBm; -95 dBm); 30.8% PER is the Bluetooth LE receiver sensitivity test condition used by Bluetooth LE datasheets, stated here as an assumption because the core specification was not read in this round.
- [A9] Run-current target set by the chief architect between the EFR32MG24's 33.4 µA/MHz [S5] and the Balletto B1's 22 µA/MHz [S8].
- [A10] Pass thresholds of the test plan (100% of trials or vectors) set by the requirements engineer: a security or bit-exactness check passes only with no failures.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 34 product requirements covering every Must MR, release criteria, quality review and open issues |
| 0.2 | 2026-12-14 | requirements-engineer | Evidence tags carried into the acceptance criteria; A10 (test-plan pass thresholds) added |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
