# Market requirements document: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-MRD | 0.1 | Draft | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.

## Product vision

SIM-1 lets IoT device makers build battery-powered smart-home and industrial nodes that understand voice commands and spot sensor anomalies on the device, talk over Bluetooth LE and 802.15.4, and stay secure through their life, with one chip instead of a radio MCU plus an ML or secure-element companion (IDEA-01, IDEA-05). It is a minimum viable, scaled-down member of the class of the nRF54L15 [S1], EFR32MG24 [S2] and STM32WBA55 [S3].

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Smart-home and consumer IoT nodes | IDEA-01 | Hardware lead at a smart-home device maker (voice remotes, switches, sensors) | Battery life, on-device voice response, BOM cost, radio range, security certification, SDK quality |
| Industrial condition monitoring | IDEA-05 | Embedded architect at an industrial sensor-node OEM | Years between battery changes, local anomaly detection, Thread support, temperature range, long supply |

## Use cases

- Voice command on a battery device: always-on keyword spotting, then a Bluetooth LE or Thread message (WL-01, WL-02, WL-03, WL-07).
- Motor or pump health: local anomaly detection with alerts only (WL-04, WL-05, WL-06, WL-12).
- Secure life cycle: verified boot, protected keys, encrypted links, signed updates (WL-08, WL-09, WL-10).
- Sensor beacon on a coin cell (WL-11).
- Firmware and model held on chip (WL-13, WL-14).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Recognise a small set of spoken commands on the device, always listening, without draining a small battery | Smart-home and consumer IoT nodes | Must | IDEA-01, WL-01, WL-03, WL-07 |
| MR-002 | Detect abnormal vibration or sensor patterns on the node and send only alerts | Industrial condition monitoring | Must | IDEA-05, WL-04, WL-05, WL-12 |
| MR-003 | Keep model quality close to the reference model after quantisation | All | Must | WL-02, WL-06 |
| MR-004 | Connect to phones and gateways over Bluetooth LE, including the long-range Coded PHY | All | Must | IDEA-01, [S1], [S2] |
| MR-005 | Join Thread and Zigbee (802.15.4) networks, with a path to Matter | All | Should | IDEA-01, IDEA-05, [S1], [S3] |
| MR-006 | Run only authenticated firmware from power-up and accept only signed updates | All | Must | WL-08, [S6] |
| MR-007 | Keep keys and security services isolated from faults and attacks in the application software | All | Must | IDEA-01, [S2], [S8] |
| MR-008 | Encrypt radio links and stored data without slowing the radio, and pair quickly | All | Must | WL-09, WL-10 |
| MR-009 | Reach a recognised security certification level that buyers ask for (PSA Certified Level 2 or above) | All | Should | [S7], [S8] |
| MR-010 | Help the device maker meet EU Cyber Resilience Act obligations over the product's support period (secure updates, vulnerability fixes in the field) | All | Must | IDEA-01, [S6] |
| MR-011 | Run for years on a coin cell or small battery in beacon and sensor duty cycles | All | Must | WL-11, WL-12, [S1] |
| MR-012 | Hold the radio stacks, the application and the model in on-chip memory | All | Must | WL-13, WL-14 |
| MR-013 | Cost less than the current reference parts for the same job | Smart-home and consumer IoT nodes | Must | IDEA-01, [S9] |
| MR-014 | Fit compact devices: a small package with few external parts | Smart-home and consumer IoT nodes | Should | [S1], [S2] |
| MR-015 | Work across the industrial temperature range | Industrial condition monitoring | Should | IDEA-05, [S2] |
| MR-016 | Connect a digital microphone and analog or digital sensors directly | All | Should | WL-07, WL-04, [S1] |
| MR-017 | Develop with a mainstream RTOS and a standard path from trained model to device | All | Should | IDEA-01, [S4] |
| MR-018 | Reach across a home or a plant floor with radio range close to the reference parts | All | Should | [S1], [S2] |

## Differentiators

- **Energy per always-on inference (hypothesis, ML-efficiency axis; S2 confirms against `COMP-` rows).** Keyword spotting at no more than 60 µJ per inference and always-on listening at no more than 300 µA (WL-03, WL-07), in a radio MCU rather than a dedicated audio chip. Evidence to test: the EFR32MG24 accelerator [S2], the nRF54LM20B Axon NPU [S4] and the Balletto B1 Ethos-U55 [S5] publish few or no energy-per-inference figures.
- **Certified security above the volume Bluetooth LE parts (hypothesis, security axis).** An isolated secure core with masked crypto, targeting PSA Certified Level 2 (MR-007, MR-009), above the nRF54L15's Level 1 [S7], at a price below the parts certified at Level 3 such as the STM32U585 [S8] (IDEA-01).
- **NPU and security at a lower price (hypothesis, price axis).** A consumer-SKU price below the nRF54L15's distributor price of about USD 2.96 [S9] (MR-013), for a part that also carries an NPU, by scaling memory, radio features and CPU instead of the security functions (`## MVP scope`).

## MVP scope

SIM-1's first product is a minimum viable, scaled-down member of the class of the market references; later quality reviews judge each "scaled" spec value against this table (copied from the ideation and completed here).

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Application CPU | nRF54L15: Cortex-M33 at 128 MHz [S1]; EFR32MG24: Cortex-M33 at 78 MHz [S2] | RISC-V RV32IMC class at 64 MHz [A1] | Half the nRF54L15 clock [S1][A1] | The NPU carries the ML load; no CPU royalty [A1] |
| NPU compute | Balletto B1: Ethos-U55, 128 MACs per clock, 46 GOPS [S5]; nRF54LM20B: Axon NPU up to 15x CPU speed [S4] | 16 INT8 MACs per clock at 64 MHz, about 2 GOPS [A2] | One eighth of the Balletto B1 MAC count [S5][A2] | Sized for MLPerf Tiny keyword spotting and anomaly detection (WL-01, WL-04), not vision [A2] |
| Non-volatile memory | nRF54L15: 1.5 MB [S1]; EFR32MG24: up to 1536 kB [S2] | 1 MB [A3] | Two thirds [S1][A3] | One radio stack set, the application and one model per SKU fit (WL-13, WL-14) [A3] |
| SRAM | nRF54L15: 256 KB [S1]; STM32WBA55: 128 KB [S3] | 128 KB [A3] | Half the nRF54L15; equal to the STM32WBA55 [S1][S3][A3] | Weights execute from NVM; SRAM holds stacks, buffers and activations [A3] |
| Radio features | nRF54L15: Bluetooth LE with Channel Sounding, 802.15.4 [S1] | Bluetooth LE 1M, 2M and Coded PHYs plus 802.15.4 [A4] | Channel Sounding and LE Audio removed [A4] | Common PHYs cover the segments; lower radio-IP cost [A4] |
| TX power | nRF54L15: up to +8 dBm [S1]; EFR32MG24: up to +19.5 dBm [S2]; STM32WBA55: +10 dBm [S3] | Up to +6 dBm [A4] | About 2 dB below the nRF54L15 [S1][A4] | No PA option in the first product; indoor range is the need (MR-018) [A4] |
| RX sensitivity, Bluetooth LE 1M | nRF54L15: -96 dBm [S1]; STM32WBA55: -96 dBm [S3] | -95 dBm [A4] | 1 dB below the references [S1][S3][A4] | Margin for a licensed radio IP on a new node [A4] |
| Security functions | EFR32MG24: Secure Vault with DPA countermeasures, anti-tamper [S2]; STM32U585: hardened AES and PKA, tamper detection [S8] | Secure boot, masked AES and ECC, SHA-2, TRNG, isolated secure core, glitch detectors [A5] | Functions kept; active tamper mesh removed [A5] | The brief's security pillar is kept whole [A5] |
| Security certification | STM32U585: PSA Certified Level 3 [S8]; nRF54L15: Level 1 [S7] | PSA Certified Level 2 target [A5] | One level below Level 3 [S8][A5] | Level 3 lab campaign waits for a hardening round [A5] |
| Sleep current | nRF54L15: 0.7 µA to 2.9 µA [S1]; EFR32MG24: 1.3 µA EM2 [S2] | At most 2.0 µA with RTC and 16 KB retention [A6] | Inside the reference range [S1][A6] | Battery life is a Must (MR-011) [A6] |
| Package and temperature | nRF54L15: CSP47 to QFN52, -40 to 105 °C [S1]; EFR32MG24: -40 to 125 °C [S2] | QFN40 5 × 5 mm; -40 to 85 °C consumer, -40 to 105 °C industrial [A7] | One package [S1][A7] | Lower qualification and test cost [A7] |
| Pilot | — | NPU 4-lane slice and AES-128 core in fixed 2x2 Tiny Tapeout tiles on Sky130 [S10][A8] | Function proven bit-exact only [A8] | Tile size fixed by the product owner; ADR-0001 [A8] |

## Constraints

- The 2x2 pilot on TTSKY27a proves the NPU and AES datapaths bit-exact (WL-15, WL-16); it meets none of the production needs above on its own. The full SoC is prototyped on FPGA boards.
- Production needs a commercial ultra-low-power node with RF and embedded NVM and a licensed radio IP on the deferred commercial track [A4].
- Automotive is off: no AEC-Q100 or ISO 26262 needs.

## Out of scope

- Wi-Fi, cellular and sub-GHz radios; LE Audio and Channel Sounding in the first product.
- Vision, speech recognition and language models.
- Phones, PCs, audio headsets and electronic shelf labels as target devices.

## Questions for S2

- Which competitors publish energy per inference for keyword spotting or anomaly detection, and at what values?
- What PSA Certified or SESIP levels do the NPU-equipped wireless MCUs (nRF54LM20B, Balletto B1, EFR32MG24) hold?
- What do the NPU-equipped parts sell for at distributors, compared with the nRF54L15?
- Does any competitor ship a dedicated secure core with private memory in a Bluetooth LE MCU?

## Sources

- [S1] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14 (stored copy of 2026-12-13): Cortex-M33 at 128 MHz, 1.5 MB NVM, 256 KB RAM, Bluetooth LE with Channel Sounding, 802.15.4, up to +8 dBm, -96 dBm (1M LE), 0.7 µA to 2.9 µA sleep, packages CSP47 to QFN52, -40 to 105 °C, ADC and PDM interfaces. https://www.nordicsemi.com/Products/nRF54L15
- [S2] Silicon Labs, EFR32MG24 Series 2 product page, read 2026-12-14: Cortex-M33 at 78 MHz, up to 1536 kB flash, AI/ML accelerator, up to 19.5 dBm, 1.3 µA EM2, Secure Vault with DPA countermeasures and anti-tamper, -40 to 125 °C. https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs
- [S3] STMicroelectronics, STM32WBA55CG product page, read 2026-12-14: 128 KB SRAM, +10 dBm, -96 dBm BLE 1 Mbps, IEEE 802.15.4. https://www.st.com/en/microcontrollers-microprocessors/stm32wba55cg.html
- [S4] Nordic Semiconductor, nRF54LM20B product page, read 2026-12-14: Axon NPU, inference up to 15x faster than the CPU; the Nordic Edge AI Lab provides the model toolflow (news of 2026-01-06). https://www.nordicsemi.com/Products/nRF54LM20B
- [S5] Alif Semiconductor, Balletto product page, read 2026-12-14: Ethos-U55 with 128 MACs per clock, 46 GOPS, BLE 5.3 and 802.15.4. https://alifsemi.com/products/balletto
- [S6] National Cyber Security Centre Ireland, EU Cyber Resilience Act page, read 2026-12-14: secure-by-design, vulnerability management and lifecycle patching; product rules from December 2027. https://ncsc.gov.ie/cra/
- [S7] PSA Certified product database, nRF54L15 and nRF54L10, read 2026-12-14: PSA Certified Level 1, issued 2026-01-15. https://products.psacertified.org/products/nrf54l15-nrf54l10
- [S8] EE Journal (ST press release), 2021-08-04, read 2026-12-14: STM32U585 PSA Certified Level 3 and SESIP3; hardened AES and PKA; active tamper detection. https://www.eejournal.com/industry_news/stmicroelectronics-stm32u5-general-purpose-microcontrollers-achieve-psa-certified-level-3-and-sesip3-security-certifications/
- [S9] LCSC, NRF54L15-QFAA-R product page, read 2026-12-14: "From $2.9623". https://www.lcsc.com/product-detail/C42458750.html
- [S10] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a tile is about 167 × 108 µm; sizes 1x1 to 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml

## Assumptions

- [A1] Product-manager choice of a royalty-free RV32IMC-class core at 64 MHz; RISK-011 tracks the ecosystem risk.
- [A2] 16 MACs × 2 operations × 64 MHz ≈ 2.05 GOPS; 16 ÷ 128 = one eighth of [S5].
- [A3] Memory sizes from the footprint rows WL-13 and WL-14 of the workload catalogue.
- [A4] First-product radio scope, TX power and sensitivity targets chosen by the product manager for a licensed radio IP on a 40 nm class node.
- [A5] Security scope and the PSA Certified Level 2 target chosen by the product owner; Level 3 follows a hardening round.
- [A6] Sleep-current target inside the [S1] range.
- [A7] One QFN40 package with two temperature grades.
- [A8] Pilot content from ADR-0001.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 18 market requirements, three hypothesis differentiators for S2, MVP scope declaration, questions for S2 |
