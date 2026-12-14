# Product ideation: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-IDEATION | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (`as_of` from `npu-state show --json`); every source is dated on or before it.
**Product kind:** SoC (secure wireless microcontroller with a small NPU); profile `embedded`, business model `commercial` (chips sold to IoT device makers).

## Problem framing

- **Who has the pain.** IoT device makers (smart-home sensors and voice remotes, wearables, industrial condition-monitoring nodes) are the buyers; their end users want devices that react locally, run for years on a battery and cannot be hijacked. Bluetooth alone ships in more than 5.3 billion devices in 2025, rising towards about 8 billion by 2029 [S8], and Bluetooth is 24% of the 21.1 billion connected IoT devices of 2025 [S17].
- **What they do today.** They pick a wireless MCU and either run keyword spotting and anomaly detection on its CPU, add a separate always-on audio or ML chip, or stream raw data to a gateway or the cloud. Security comes from the MCU's crypto block plus a separate secure element, or is left at a basic level: the best-selling new Bluetooth LE part of 2024–2025, Nordic's nRF54L15, holds PSA Certified Level 1 [S10], while a general-purpose MCU such as the STM32U585 reached PSA Certified Level 3 and SESIP3 [S16].
- **Why that falls short.** A CPU-only inference burns the battery budget: a dedicated keyword-spotting part such as Syntiant's NDP120 ran the MLPerf Tiny keyword-spotting task in 1.80 ms and 49.59 µJ, while the next result, an Arm Cortex-M7 device, needed 19.50 ms [S15]. A second chip adds BOM cost and board area. From 11 December 2027 the EU Cyber Resilience Act's product rules apply to every connected product sold in the EU, with reporting obligations since 11 September 2026 [S9], so "basic" security becomes a market-access problem.
- **Why silicon.** Energy per inference and isolation of keys are hardware properties: an always-on NPU next to the radio and a secure core with its own memory cannot be added in firmware. Recent parts show the direction: Silicon Labs' EFR32MG24 adds an AI/ML accelerator [S2] with claims of up to 4x faster and 6x lower-power inference [S14], Nordic's nRF54LM20B adds the Axon NPU, up to 15x faster than its CPU [S4], and Alif's Balletto B1 pairs Bluetooth LE and 802.15.4 with an Arm Ethos-U55 of 128 MACs per clock [S6].
- **Why now.** CRA dates [S9], the arrival of NPUs in wireless MCUs during 2026 [S4][S5], and Bluetooth IoT chipset revenue of USD 7.2 B in 2024, forecast at USD 14.24 B in 2030 [S7].

## Jobs to be done

- **End user (smart-home owner):** When I speak to a light switch or remote, I want it to recognise the command instantly and without sending audio to the cloud, so I can trust it and still have it work when the network is down.
- **Device maker (smart-home and wearables OEM):** When I design the next sensor or voice remote, I want one wireless MCU that runs wake-word and sensor models within a coin-cell or small-battery budget, so I can drop the second chip and keep the BOM and board small.
- **Device maker (compliance owner):** When I ship into the EU after December 2027 [S9], I want secure boot, protected keys and signed updates in the silicon with a recognised certification, so I can meet the CRA and buyers' security questionnaires without a separate secure element.
- **Industrial OEM (condition-monitoring nodes):** When a motor or pump starts to fail, I want the sensor node to flag the anomaly locally and send only the alert over Thread or Bluetooth LE, so I can save radio energy and run for years between battery changes.

## Constraints

- **Profile `embedded`,** chosen at `/npu:init`: microcontroller-class power, area and price; no external DRAM; a single small package. The market references sell in QFN40 (5 × 5 mm) to QFN48 (6 × 6 mm) packages [S1][S2].
- **Pilot:** Sky130 through Tiny Tapeout run TTSKY27a, planned for a May 2027 deadline with shipping estimated for November 2027 (dates are estimates) [S12]. The product owner fixed the pilot at 2x2 tiles; one tile is about 167 × 108 µm [S13], so the pilot holds about 0.072 mm² [S13][A1]. The pilot can carry only one critical block of the SoC (see `## MVP scope` and the NRE model's tile fit); the radio, NVM and analog blocks cannot be piloted on it.
- **Production:** a commercial ultra-low-power node with RF and embedded NVM on the deferred commercial track, with a commercial radio IP licence [A2]; the EDA preference for that track is Cadence (`CLAUDE.md`).
- **Segments derived from the brief** (all within `embedded`): smart-home and consumer IoT nodes (voice remotes, switches, sensors), industrial condition monitoring, wearables and health, and asset tracking and tags. Out of scope: phones, PCs and audio headsets (they carry their own application SoCs), and LLM or vision workloads, which need memory and power far outside the profile [A3].

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the anchored rubric of the product-ideation skill (commercial Value anchors) [A4]. A weak criterion sinks the total, which is the intent.

Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one criterion at 2 that new evidence could lift, with a trigger; `Drop` ideas with a criterion at 1, a profile or business-model mismatch, or dominated by another idea [A4].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Secure multiprotocol wireless MCU (Bluetooth LE plus 802.15.4) with an always-on INT8 NPU for keyword spotting and sensor anomaly detection, a dedicated secure core and masked crypto, sold as a chip | CPU-only inference drains batteries and a second ML or secure-element chip adds cost; CRA raises the security bar | Smart-home and consumer IoT device makers | 4 | 3 | 3 | 36 | Pursue |
| IDEA-02 | Secure AI sensor-hub MCU without a radio, as a companion to an existing radio chip | Sensor and voice models run on the radio MCU's CPU | Device makers keeping their current radio MCU | 3 | 4 | 2 | 24 | Park |
| IDEA-03 | Licensable always-on NPU plus crypto and secure-core subsystem IP for wireless MCU vendors | Wireless MCU vendors need NPU and security blocks quickly | Wireless MCU and SoC vendors | 3 | 4 | 2 | 24 | Park |
| IDEA-04 | Lowest-cost Bluetooth LE MCU for tags and asset tracking, without NPU | Tag makers need the cheapest radio MCU | Asset-tracking and tag makers | 2 | 4 | 1 | 8 | Drop |
| IDEA-05 | Industrial SKU of the IDEA-01 die: Thread and Bluetooth LE condition-monitoring MCU with on-chip anomaly detection and a 105 °C rating [A13] | Streaming raw vibration data over the radio wastes energy and bandwidth | Industrial sensor-node OEMs | 3 | 3 | 3 | 27 | Pursue |
| IDEA-06 | Stand-alone secure element (no radio, no NPU) for IoT device identity | Device makers need protected keys and attestation | IoT device makers | 3 | 4 | 1 | 12 | Drop |
| IDEA-07 | Open-source RISC-V secure wireless MCU released as open RTL | No open, auditable wireless MCU exists | Researchers, open-hardware makers | 2 | 3 | 3 | 18 | Drop |
| IDEA-08 | Wearable and health SKU: low-voltage BLE MCU with NPU for activity and biosignal classification | Continuous health classification drains small batteries | Wearable makers | 3 | 3 | 2 | 18 | Park |

## Score rationale

- **IDEA-01 (Pursue).** Value 4: the Bluetooth IoT chipset market is USD 7.2 B in 2024 and forecast at USD 14.24 B in 2030 [S7], buyers have budget now, and CRA product rules from December 2027 [S9] make security a purchase criterion; the leading reference part sells from about USD 2.96 at a distributor [S11], so a chip that removes a second ML or secure-element part has room on the BOM. Not 5 because the AI share of that market is not yet measured [A5]. Feasibility 3: the radio, embedded NVM and PMU need licensed IP on a commercial node (deferred track) [A2], while the pilot can prove only the NPU slice and a crypto core (2x2 tiles [S13]). Differentiation 3, not higher: NPUs reached wireless MCUs in 2026 (nRF54LM20B [S4], Balletto B1 [S6], EFR32MG24 accelerator [S2]); our edge is energy per always-on inference and security isolation at a lower price point, which S2 must confirm.
- **IDEA-05 (Pursue, same die as IDEA-01).** Same silicon with a different SKU and firmware: one architecture, two segments. Value 3: industrial automation held 33.1% of IoT MCU revenue in 2024 [S18], but condition monitoring is a slice of it [A5]. Feasibility 3 for the same reasons as IDEA-01, plus a 105 °C qualification [A13]. Differentiation 3: on-chip anomaly detection is shown by the EFR32MG24 (MLPerf Tiny anomaly detection in 5 ms and 45 µJ [S14]); our edge again rests on energy and security.
- **IDEA-02 (Park).** Easier to build (no radio IP), but it brings back the two-chip design the buyer wants to remove, and secure general-purpose MCUs such as the STM32U585 (PSA Certified Level 3 [S16]) already serve it. Trigger: S2 or S3 shows that the radio IP cost or schedule blocks IDEA-01.
- **IDEA-03 (Park).** The large wireless MCU vendors already build their own accelerators (Axon NPU [S4], the EFR32MG24 accelerator [S2]) or license Arm's Ethos-U55 [S6]. Trigger: S2 finds a wireless MCU vendor that licenses third-party NPU and security subsystems.
- **IDEA-08 (Park).** A natural third SKU of the same die, but its workloads (biosignals, activity) need evidence we do not yet have. Trigger: a wearable OEM interview names a workload the IDEA-01 NPU cannot run.
- **IDEA-04, IDEA-06, IDEA-07 (Drop).** IDEA-04 is a price fight with no differentiation; IDEA-06 competes with established secure elements on their own ground [A6]; IDEA-07 does not fit the `commercial` business model.

## Decision

Pursue **IDEA-01** (lead product, smart-home and consumer SKU) and **IDEA-05** (industrial SKU of the same die); park IDEA-02, IDEA-03 and IDEA-08. Next:

- `market-sizing` sizes the smart-home and consumer segment (IDEA-01) and the industrial condition-monitoring segment (IDEA-05).
- `nlp-workload-catalogue`, run as a use-case catalogue for this SoC, lists keyword spotting and anomaly detection (MLPerf Tiny aligned), the security use cases (secure boot, link encryption, pairing), the radio duty cycles and the program-size footprint.
- `mrd-writer` cites IDEA-01 and IDEA-05 as evidence.
- `business-case` uses the problem framing above.

## MVP scope

IDEA-01 and IDEA-05 are one die: a minimum viable, scaled-down member of the class set by the market references below. Market references: Nordic nRF54L15 [S1], Silicon Labs EFR32MG24 [S2] and ST STM32WBA55 [S3], with the NPU-equipped nRF54LM20B [S4] and Alif Balletto B1 [S6] as the upper bound; S2 adds them as `COMP-` rows.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Application CPU | nRF54L15: Arm Cortex-M33 at 128 MHz [S1]; EFR32MG24: Cortex-M33 at 78 MHz [S2] | One 32-bit RISC-V core (RV32IMC class) at 64 MHz [A7] | Half the nRF54L15 clock [S1][A7] | The NPU, not the CPU, carries the ML load; a royalty-free core lowers unit cost [A7] |
| NPU | Balletto B1: Ethos-U55 with 128 MACs per clock, 46 GOPS [S6]; nRF54LM20B: up to 15x CPU speed [S4] | 16 INT8 MACs per clock at 64 MHz, about 2 GOPS [A8] | One eighth of the Balletto B1 MAC count [S6][A8] | Sized for MLPerf Tiny keyword spotting and anomaly detection, not vision [A8] |
| Non-volatile memory | nRF54L15: 1.5 MB [S1]; EFR32MG24: up to 1536 kB [S2] | 1 MB [A9] | Two thirds of the references [S1][A9] | Holds one radio stack set, the application and one model per SKU (use-case catalogue footprint row) [A9] |
| SRAM | nRF54L15: 256 KB [S1]; STM32WBA55: 128 KB [S3] | 128 KB [A9] | Half the nRF54L15, equal to the STM32WBA55 [S1][S3][A9] | Model weights execute from NVM; SRAM holds stacks, buffers and activations [A9] |
| Radio | nRF54L15: Bluetooth LE with Channel Sounding, 802.15.4, up to +8 dBm [S1]; EFR32MG24: up to +19.5 dBm [S2] | Bluetooth LE 1M, 2M and Coded PHYs plus 802.15.4, up to +6 dBm [A10] | Channel Sounding and LE Audio removed; TX power about 2 dB below the nRF54L15 [S1][A10] | The radio is licensed IP; the first product needs the common PHYs only [A10] |
| Security | STM32U585: PSA Certified Level 3 and SESIP3 [S16]; nRF54L15: PSA Certified Level 1 [S10]; EFR32MG24: Secure Vault High [S2] | Secure boot, masked AES and ECC accelerators, TRNG, isolated secure core with private memory; PSA Certified Level 2 target [A11] | Certification level one below the STM32U585 [S16][A11]; functions kept | Level 3 needs a lab penetration test campaign beyond the first product's budget [A11] |
| Sleep current | nRF54L15: 0.7 µA to 2.9 µA [S1]; EFR32MG24: 1.3 µA EM2 [S2] | At most 2.0 µA with RTC and 16 KB retention [A12] | Within the reference range [S1][A12] | Battery life is a `Must` for every segment [A12] |
| Package and temperature | nRF54L15: QFN40 5 × 5 mm to QFN52 6 × 6 mm, -40 to 105 °C [S1] | QFN40 5 × 5 mm; -40 to 85 °C consumer SKU, -40 to 105 °C industrial SKU [A13] | One package instead of four [S1][A13] | One package keeps qualification and test cost down [A13] |
| Pilot | n/a for market parts | 2x2 Tiny Tapeout tiles on Sky130 holding a 4-lane slice of the NPU and an AES-128 core [S13][A14] | Pilot proves function bit-exact only, not product speed or power [A14] | Tile size fixed by the product owner; see ADR-0001 [A14] |

## Sources

- [S1] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14 (stored copy of 2026-12-13): Cortex-M33 at 128 MHz, 128 MHz RISC-V coprocessor, 1.5 MB NVM, 256 KB RAM, Bluetooth LE with Channel Sounding, 802.15.4, +8 dBm (CSP) / +7 dBm (QFN), -96 dBm (1M LE) and -101 dBm (802.15.4) sensitivity, 3.4 mA RX and 4.8 mA TX at 0 dBm, 0.7 µA to 2.9 µA sleep, 1.7 V to 3.6 V, packages CSP47 to QFN52, -40 °C to 105 °C. https://www.nordicsemi.com/Products/nRF54L15
- [S2] Silicon Labs, EFR32MG24 Series 2 product page, read 2026-12-14: Cortex-M33 at 78 MHz, up to 1536 kB flash and 256 kB RAM, AI/ML hardware accelerator, up to 19.5 dBm TX, -105.4 dBm 802.15.4 and -97.6 dBm 1 Mbit/s sensitivity, 1.3 µA EM2, Secure Vault High or Mid, QFN40 and QFN48, -40 °C to 125 °C. https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs
- [S3] STMicroelectronics, STM32WBA55CG product page, read 2026-12-14: Cortex-M33 at 100 MHz, 1 MB flash, 128 KB SRAM, -96 dBm BLE 1 Mbps, +10 dBm, SESIP level 3 target. https://www.st.com/en/microcontrollers-microprocessors/stm32wba55cg.html
- [S4] Nordic Semiconductor, nRF54LM20B product page, read 2026-12-14 (stored copy of 2026-12-14): Axon NPU at 128 MHz, inference up to 15x faster than the CPU, 2 MB NVM, 512 KB RAM. https://www.nordicsemi.com/Products/nRF54LM20B
- [S5] Nordic Semiconductor news, "Nordic Semiconductor simplifies edge AI for billions of IoT devices", 2026-01-06, read 2026-12-14: Axon NPU for sound classification, keyword spotting and image-based detection. https://www.nordicsemi.com/Nordic-news/2026/01/nRF54L-Series-SoC-with-NPU-and-Nordic-Edge-AI-Lab-make-on-device-intelligence-easily-accessible
- [S6] Alif Semiconductor, Balletto product page, read 2026-12-14: Cortex-M55 at 160 MHz, Ethos-U55 with 128 MACs per clock, 46 GOPS, BLE 5.3 and 802.15.4, 22 nm FD-SOI. https://alifsemi.com/products/balletto
- [S7] IoT Analytics, Bluetooth IoT chipset market, published 2025-11-06, read 2026-12-14: USD 7.2 B in 2024, USD 8.88 B in 2025, USD 14.24 B in 2030, 9.9% CAGR. https://iot-analytics.com/bluetooth-iot-chipset-market/
- [S8] Bluetooth SIG, 2025 Market Update, device forecast (ABI Research data, 2025), read 2026-12-14: more than 5.3 billion Bluetooth device shipments in 2025, approaching 8 billion by 2029; single-mode LE growing at 22% CAGR. https://www.bluetooth.com/2025-market-update/trends/
- [S9] National Cyber Security Centre Ireland, EU Cyber Resilience Act page, read 2026-12-14 (stored copy of 2026-12-13): in force 10 December 2024, reporting obligations from 11 September 2026, full product rules from December 2027 (11 December 2027 per the regulation's timeline). https://ncsc.gov.ie/cra/
- [S10] PSA Certified product database, nRF54L15 and nRF54L10, read 2026-12-14: PSA Certified Level 1, issued 2026-01-15, lab SERMA. https://products.psacertified.org/products/nrf54l15-nrf54l10
- [S11] LCSC, NRF54L15-QFAA-R product page, read 2026-12-14 (stored copy of 2026-12-13): "From $2.9623" (USD, lowest price shown; out of stock). https://www.lcsc.com/product-detail/C42458750.html
- [S12] Tiny Tapeout, runs page, read 2026-12-14: TTSKY27a planned with a May 2027 submission deadline and shipping estimated for November 2027; "the dates are estimates and may change". https://www.tinytapeout.com/runs
- [S13] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14 (stored copy of 2026-11-04): a single tile is about 167 × 108 µm; valid sizes 1x1 to 8x2; 8 inputs, 8 outputs, 8 bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S14] eeNews Europe, "Silicon Labs details hardware ML on wireless chip", undated (stored copy), read 2026-12-14: MG24/BG24 matrix vector unit; up to 4x faster and up to 6x lower power claimed by Edge Impulse; MLPerf Tiny anomaly detection 45 µJ and 5 ms, image classification 1721 µJ and 186 ms. Confidence lowered one step: the page is undated. https://www.eenewseurope.com/en/silicon-labs-details-hardware-ml-on-wireless-chip
- [S15] EE Times Asia, "Syntiant Leads TinyML Benchmark Results", 2022-04-17, read 2026-12-14: MLPerf Tiny keyword spotting, NDP120 1.80 ms and 49.59 µJ; next-nearest 19.50 ms on an Arm Cortex-M7 device. https://www.eetasia.com/syntiant-leads-tinyml-benchmark-results/
- [S16] EE Journal (ST press release), "STM32U5 general-purpose microcontrollers achieve PSA Certified Level 3 and SESIP3", 2021-08-04, read 2026-12-14. https://www.eejournal.com/industry_news/stmicroelectronics-stm32u5-general-purpose-microcontrollers-achieve-psa-certified-level-3-and-sesip3-security-certifications/
- [S17] IoT Business News (IoT Analytics data), "State of IoT 2025: Number of connected IoT devices growing 14% to 21.1 billion globally", 2025-10-30, read 2026-12-14: 18.5 billion in 2024, 21.1 billion in 2025, Bluetooth 24% of connections. https://iotbusinessnews.com/?p=44499
- [S18] Grand View Research, IoT microcontroller market press release, November 2024, read 2026-12-14: USD 12.94 B by 2030, 16.3% CAGR 2025–2030, industrial automation 33.1% of 2024 revenue. https://www.grandviewresearch.com/press-release/global-iot-microcontroller-market

## Assumptions

- [A1] Arithmetic, not a measurement: 4 tiles × 167 µm × 108 µm ≈ 0.072 mm² from [S13].
- [A2] The production die needs a commercial ultra-low-power node with RF and embedded NVM and a licensed Bluetooth LE and 802.15.4 radio IP; no open-PDK radio of product quality exists to our knowledge. Confirm in S3 and on the deferred track.
- [A3] Product-manager judgement: LLM and vision workloads need megabytes of weights and tens of milliwatts or more, outside an `embedded` MCU budget; the references target keyword spotting, sound and sensor models [S5][S6].
- [A4] Scoring method of this file: product of three 1–5 ratings with the anchored rubric of the product-ideation skill; decision rule as stated under Scoring.
- [A5] The share of wireless MCU revenue that needs on-chip ML is not published in the sources read; sized as an assumption in market-sizing.
- [A6] Judgement: dedicated secure elements are an established category; S2 does not cover it because IDEA-06 is dropped.
- [A7] Product-manager choice: a royalty-free RV32IMC-class core at 64 MHz (half the nRF54L15 clock [S1]); S3 confirms the clock against the use-case catalogue. The software-ecosystem risk of RISC-V versus Cortex-M33 is tracked in the risk register.
- [A8] 16 INT8 MACs per clock × 2 operations × 64 MHz ≈ 2.05 GOPS; 16 ÷ 128 = one eighth of the Ethos-U55 configuration in [S6]. Sized in the use-case catalogue from the keyword-spotting latency target.
- [A9] Memory sizes chosen from the program-size row of the use-case catalogue (one radio stack set, application and one model per SKU); S3 confirms them.
- [A10] Radio scope chosen for the first product: the common Bluetooth LE PHYs and 802.15.4 cover the target segments; Channel Sounding and LE Audio wait for a later product.
- [A11] Certification target chosen by the product owner: PSA Certified Level 2 for the first product; Level 3 follows after a side-channel hardening round.
- [A12] Sleep-current target for battery life; inside the nRF54L15 range [S1].
- [A13] One QFN40 package with two temperature grades to limit qualification cost; the industrial SKU (IDEA-05) needs 105 °C.
- [A14] Pilot content follows the fixed 2x2 tile-fit plan in `nre-cost-model.md` and ADR-0001.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: eight ideas scored; IDEA-01 and IDEA-05 pursued on one die; MVP scope declared against nRF54L15, EFR32MG24 and STM32WBA55 |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
