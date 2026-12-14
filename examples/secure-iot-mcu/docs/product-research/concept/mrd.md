# Market requirements document: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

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
| MR-001 | Recognise a small set of spoken commands on the device, always listening, without draining a small battery | Smart-home and consumer IoT nodes | Must | IDEA-01, WL-01, WL-03, WL-07, COMP-nordic-semiconductor-nrf54lm20b |
| MR-002 | Detect abnormal vibration or sensor patterns on the node and send only alerts | Industrial condition monitoring | Must | IDEA-05, WL-04, WL-05, WL-12, COMP-silicon-labs-efr32mg24 |
| MR-003 | Keep model quality close to the reference model after quantisation | All | Must | WL-02, WL-06 |
| MR-004 | Connect to phones and gateways over Bluetooth LE, including the long-range Coded PHY | All | Must | IDEA-01, [S1], [S2] |
| MR-005 | Join Thread and Zigbee (802.15.4) networks, with a path to Matter | All | Should | IDEA-01, IDEA-05, [S1], [S3] |
| MR-006 | Run only authenticated firmware from power-up and accept only signed updates | All | Must | WL-08, [S6] |
| MR-007 | Keep keys and security services isolated from faults and attacks in the application software | All | Must | IDEA-01, [S2], [S8], COMP-alif-semiconductor-balletto-b1 |
| MR-008 | Encrypt radio links and stored data without slowing the radio, and pair quickly | All | Must | WL-09, WL-10 |
| MR-009 | Reach a recognised security certification level that buyers ask for (PSA Certified Level 2 or above) | All | Should | [S7], [S8], COMP-silicon-labs-efr32mg24, COMP-nordic-semiconductor-nrf54l15 |
| MR-010 | Help the device maker meet EU Cyber Resilience Act obligations over the product's support period (secure updates, vulnerability fixes in the field) | All | Must | IDEA-01, [S6] |
| MR-011 | Run for years on a coin cell or small battery in beacon and sensor duty cycles | All | Must | WL-11, WL-12, [S1] |
| MR-012 | Hold the radio stacks, the application and the model in on-chip memory | All | Must | WL-13, WL-14 |
| MR-013 | Cost less than the current reference parts for the same job | Smart-home and consumer IoT nodes | Must | IDEA-01, [S9], COMP-nordic-semiconductor-nrf54l15, COMP-texas-instruments-cc2340r5 |
| MR-014 | Fit compact devices: a small package with few external parts | Smart-home and consumer IoT nodes | Should | [S1], [S2] |
| MR-015 | Work across the industrial temperature range | Industrial condition monitoring | Should | IDEA-05, [S2] |
| MR-016 | Connect a digital microphone and analog or digital sensors directly | All | Should | WL-07, WL-04, [S1] |
| MR-017 | Develop with a mainstream RTOS and a standard path from trained model to device | All | Should | IDEA-01, [S4], COMP-nordic-semiconductor-nrf54lm20b |
| MR-018 | Reach across a home or a plant floor with radio range close to the reference parts | All | Should | [S1], [S2] |
| MR-019 | Battery life no worse than the incumbent part the device maker would otherwise choose: sleep and radio currents at least at the level of the volume Bluetooth LE parts | All | Must | COMP-nordic-semiconductor-nrf54l15, COMP-alif-semiconductor-balletto-b1, WL-11 |
| MR-020 | Publish energy per inference and always-on current on public benchmarks, so device makers can compare parts before design-in | All | Should | WL-03, WL-05, WL-07, COMP-nordic-semiconductor-nrf54lm20b, COMP-alif-semiconductor-balletto-b1 |

## Differentiators

Agreed in S2 from the competitive brief. The scorecard shows no criterion where SIM-1 leads the best competitor by a full point (the EFR32MG24 leads the adjusted totals), so each bullet rests on a lead over a named subset of competitors or on an axis outside the scorecard, as stated.

- **Documented always-on ML energy (ML-energy criterion; lead over a named subset).** SIM-1 commits to MLPerf Tiny keyword-spotting and anomaly-detection energy targets (WL-03, WL-05) and an always-on listening current (WL-07). It scores 10 against 4 [S11] for COMP-nordic-semiconductor-nrf54lm20b and COMP-alif-semiconductor-balletto-b1, which publish only unconditioned NPU claims; it is parity with COMP-silicon-labs-efr32mg24 on anomaly detection, and no wireless MCU in the table publishes a keyword-spotting energy figure.
- **Isolated secure core with a certification target among NPU-equipped Bluetooth LE MCUs (security criteria; lead over a named subset).** SIM-1 scores 5 against 2 [S11] on certification for COMP-nordic-semiconductor-nrf54lm20b and COMP-alif-semiconductor-balletto-b1, and 8 against 7 [S11] on security functions for COMP-nordic-semiconductor-nrf54lm20b; it trails COMP-silicon-labs-efr32mg24, whose Secure Vault is certified to PSA Level 3 on sibling parts (MR-007, MR-009).
- **ML and security below the market leader's volume price (value per dollar; axis outside the scorecard's top score).** The target ASP of USD 2.20 [A9] is about 26% [S9][A9] below the USD 2.96 distributor price of COMP-nordic-semiconductor-nrf54l15 [S9], a part with no NPU (MR-013). The scorecard edge on price over that part is under a point [S11] and no NPU-equipped competitor's chip price was found, so this rests on S3 holding the unit cost.

Agreed by product-manager on 2026-12-14 from docs/product-research/competition/competitive-brief.md.

## MVP scope`).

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
| Radio current | nRF54L15: 3.4 mA RX and 4.8 mA TX at 0 dBm, 3 V [S1]; Balletto B1: 1.5 mA RX and 2.0 mA TX at 0 dBm [S5] | At most 4.5 mA RX and 5.5 mA TX at 0 dBm, 3 V (S1 targets); S3 sets the final values to meet MR-019 [A4] | About 1.3 times the nRF54L15 at the S1 targets [S1][A4] | Licensed radio IP on a 40 nm class node; S2 showed this is a real gap, not a declared scale (MR-019) [A4] |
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

Answered in S2 (`docs/product-research/competition/competitive-brief.md`):

- Energy per inference: only the EFR32MG24 has a published MLPerf Tiny figure (anomaly detection, 45 µJ [S11], from an undated article); the nRF54LM20B and Balletto B1 publish unconditioned claims only (COMP-silicon-labs-efr32mg24, COMP-nordic-semiconductor-nrf54lm20b, COMP-alif-semiconductor-balletto-b1).
- Certification: Silicon Labs' Secure Vault holds PSA Certified Level 3 on sibling parts; no certificate was found for the nRF54LM20B or Balletto B1; the nRF54L15 holds Level 1 [S7].
- Prices: no chip price was found for the NPU-equipped parts; the nRF54L15 sells from USD 2.96 [S9] and TI's CC2340 family from USD 0.79 at 1,000 units [S11] (COMP-texas-instruments-cc2340r5).
- Dedicated secure core: the Balletto B1 has a Cortex-M0+ security CPU and secure enclave (COMP-alif-semiconductor-balletto-b1).
- Carried into S3: set sleep and radio-current targets that meet MR-019; measure energy per inference on the MLPerf Tiny basis (MR-020).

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
- [S11] Project files `docs/product-research/competition/scorecard.md` and `docs/product-research/competition/competitive-brief.md`, version 0.1, with `competitors.md` and `benchmarks.md`: scores, gaps, prices and benchmark rows quoted in the differentiators and the S2 answers.

## Assumptions

- [A1] Product-manager choice of a royalty-free RV32IMC-class core at 64 MHz; RISK-011 tracks the ecosystem risk.
- [A2] 16 MACs × 2 operations × 64 MHz ≈ 2.05 GOPS; 16 ÷ 128 = one eighth of [S5].
- [A3] Memory sizes from the footprint rows WL-13 and WL-14 of the workload catalogue.
- [A4] First-product radio scope, TX power, sensitivity and radio-current targets chosen by the product manager for a licensed radio IP on a 40 nm class node; the radio-current targets are revisited in S3 against MR-019.
- [A5] Security scope and the PSA Certified Level 2 target chosen by the product owner; Level 3 follows a hardening round.
- [A6] Sleep-current target inside the [S1] range.
- [A7] One QFN40 package with two temperature grades.
- [A8] Pilot content from ADR-0001.
- [A9] Consumer-SKU ASP of USD 2.20 from `docs/product-research/concept/market-sizing.md` (assumption A2 there).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 18 market requirements, three hypothesis differentiators for S2, MVP scope declaration, questions for S2 |
| 0.2 | 2026-12-14 | product-manager | S2 refinement: differentiators agreed from the competitive brief (subset and off-scorecard leads, stated as such); COMP- evidence added; MR-019 and MR-020 added; radio-current row added to the MVP scope; questions for S2 answered |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
