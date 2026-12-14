# Business case: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-BUSINESS-CASE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.
**Decision requested at:** G1 Concept approval.

## Problem

IoT device makers that build smart-home nodes and industrial sensors need on-device keyword spotting and anomaly detection inside a battery budget, and silicon-level security that will pass the EU Cyber Resilience Act, whose product rules apply from December 2027 [S5]. Today they run the models on the wireless MCU's CPU, add a second ML or secure-element chip, or stream data to the cloud (IDEA-01, IDEA-05) [S1]. Bluetooth alone ships in more than 5.3 billion devices in 2025, approaching 8 billion by 2029 [S7].

## Solution

SIM-1 is one die sold as two SKUs: a consumer SKU for smart-home and consumer nodes (IDEA-01) and an industrial SKU for condition-monitoring nodes (IDEA-05) [S1]. It combines a Bluetooth LE and 802.15.4 radio, a RISC-V application core, a 16-MAC INT8 NPU for always-on keyword spotting and anomaly detection (WL-01 to WL-07), and a security subsystem with a dedicated secure core, secure boot, masked crypto and a TRNG (WL-08 to WL-10) [S2]. The plan is a 2x2-tile pilot on Tiny Tapeout TTSKY27a that proves the NPU datapath and an AES core bit-exact (WL-15, WL-16), an FPGA prototype of the full SoC, then a production die on a 40 nm ultra-low-power node on the deferred commercial track [S4].

## MVP scope

SIM-1 is declared a minimum viable, scaled-down member of the class set by the nRF54L15, EFR32MG24 and STM32WBA55 (declaration in the ideation [S1], carried into the MRD). What each scaled aspect buys and what it gives up:

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Application CPU | nRF54L15: Cortex-M33 at 128 MHz [S8] | RISC-V RV32IMC class at 64 MHz [S1] | Half the clock [S1] | No CPU royalty and a smaller die, lowering unit cost [S4]; gives up Cortex-M software familiarity (RISK-011) |
| NPU | Balletto B1: Ethos-U55, 128 MACs per clock [S9] | 16 INT8 MACs per clock [S1] | One eighth [S1] | Enough for MLPerf Tiny keyword spotting and anomaly detection (WL-01, WL-04) [S2]; gives up vision workloads |
| Memory | nRF54L15: 1.5 MB NVM and 256 KB RAM [S8] | 1 MB NVM and 128 KB SRAM [S1] | Two thirds and one half [S1] | Smaller die and test time [S4]; one radio stack set and one model per SKU (WL-13, WL-14) [S2] |
| Radio | nRF54L15: Bluetooth LE with Channel Sounding, 802.15.4, up to +8 dBm [S8] | Bluetooth LE 1M, 2M, Coded and 802.15.4, up to +6 dBm [S1] | Channel Sounding and LE Audio removed [S1] | Lower radio-IP cost and schedule risk [S4]; gives up ranging and audio sockets |
| Security certification | STM32U585: PSA Certified Level 3 [S12]; nRF54L15: Level 1 [S13] | PSA Certified Level 2 target [S1] | One level below Level 3 [S1] | Level 3 lab work waits for a hardening round; Level 2 is still above the nRF54L15's Level 1 [S13] |
| Package and temperature | nRF54L15: four packages, -40 to 105 °C [S8] | QFN40 only; 85 °C consumer and 105 °C industrial SKUs [S1] | One package [S1] | Lower qualification and test NRE [S4] |
| Pilot | — | NPU slice and AES core in fixed 2x2 tiles (ADR-0001) | Function only [S4] | Owner-fixed tile size; pilot costs USD 305.21 K [S4] |

## Why now

- **Regulation.** The EU CRA entered into force on 10 December 2024, reporting obligations started on 11 September 2026 and product rules apply from December 2027 [S5]: device makers must choose secure silicon for products launched from 2027.
- **NPUs reach wireless MCUs.** Nordic launched the nRF54LM20B with the Axon NPU in January 2026, claiming up to 7x faster and 8x more energy-efficient inference than competing solutions [S6], and Alif's Balletto B1 pairs Bluetooth LE with an Ethos-U55 [S9]; buyers now expect ML in the radio MCU, which validates the category and sets the bar.
- **Growing chipset market.** Bluetooth IoT chipsets grow from USD 7.2 B in 2024 to a forecast USD 14.24 B in 2030 [S11].
- **Cheap pilot route.** An open-shuttle pilot of the critical block costs about USD 0.3 M, almost all of it people [S4].

## Market

Copied from market sizing [S3] (model year 2029, revenue mode, confidence Low):

| Segment | TAM | SAM | SOM by year 3 |
| --- | --- | --- | --- |
| A, smart-home and consumer (IDEA-01) | USD 704.00 M [S3] | USD 246.40 M [S3] | USD 2.46 M to USD 9.86 M, base USD 4.93 M [S3] |
| B, industrial condition monitoring (IDEA-05) | USD 96.00 M [S3] | USD 28.80 M [S3] | USD 0.86 M [S3] |
| Total | USD 800.00 M [S3] | USD 275.20 M [S3] | base USD 5.79 M, about 2.53 million chips a year [S3] |

## Competition summary

From the S2 competitive brief [S15] and scorecard [S14]. Seven wireless MCUs were scored; three carry ML hardware (EFR32MG24, nRF54LM20B, Balletto B1). The EFR32MG24 leads the adjusted totals with 6.28; SIM-1, scored on its S1 targets and discounted as `Low` evidence, is fourth with 4.28, and third on raw totals with 6.11 [S14]. SIM-1 shows no criterion lead of a full point over the best competitor: it is at parity with the EFR32MG24 on MLPerf Tiny anomaly detection, and behind on security certification, radio power, sleep current, software and price [S14]. Its leads are over named subsets: documented ML energy against the nRF54LM20B and Balletto B1 (10 against 4), and certification against the same two (5 against 2) [S14]. The main threats are the EFR32MG24 (ML plus Secure Vault, PSA Level 3 on sibling parts), the Balletto B1's radio power (10.5 mW against SIM-1's 30.0 mW for RX plus TX) and the CC2340's price floor (USD 0.79 at 1,000 units) [S15].

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, TTSKY27a fixed 2x2 | USD 305.21 K, range USD 230.21 K to USD 455.21 K [S4] | NRE model, pilot scenario and sensitivity |
| Alternative pilot, ChipFoundry CI2705 | USD 398.31 K [S4] | NRE model, fallback scenario |
| Production NRE, 40 nm ULP (deferred track) | USD 15.73 M, range USD 14.17 M to USD 17.29 M [S4] | NRE model; estimates, not quotes |
| Unit economics, production | ASP USD 2.20, unit cost USD 1.05, margin USD 1.15 [S4] | NRE model, economics block |
| Break-even | 13,676,000 units [S4] | NRE model |

## Value scenarios

Arithmetic: units a year = SOM ÷ blended price (from the market-model unit counts [S3]); gross profit a year = units × USD 1.15 unit margin [S4]; years to recover the base production NRE of USD 15.73 M [S4] = NRE ÷ gross profit. The scenarios ignore the cost of capital, price erosion and the ramp before year 3 [A1].

| Scenario | SOM in year 3 | Units a year | Gross profit a year | Years to recover production NRE |
| --- | --- | --- | --- | --- |
| Low (segment-A attach 2% [S3]) | USD 3.33 M [S3] | 1.41 M [S3] | USD 1.62 M [S3][S4] | 9.7 [S3][S4][A1] |
| Base (attach 4% [S3]) | USD 5.79 M [S3] | 2.53 M [S3] | USD 2.91 M [S3][S4] | 5.4 [S3][S4][A1] |
| High (attach 8% [S3]) | USD 10.72 M [S3] | 4.77 M [S3] | USD 5.48 M [S3][S4] | 2.9 [S3][S4][A1] |

With the year-1 and year-2 ramp the base case recovers in about year 7 after launch [S4], inside the eight-year product life the NRE model assumes [S4][A2]; the low case does not recover within it [S3][S4][A2].

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-007: the fixed 2x2 pilot proves only the NPU and AES datapaths; the rest of the SoC is unproven in silicon before production.
- RISK-008: missing or failed security certification, or a side-channel weakness, blocks design wins.
- RISK-009: the licensed Bluetooth LE and 802.15.4 radio IP costs more or arrives later than assumed.
- RISK-010: incumbents with NPU-equipped wireless MCUs cut prices, closing the price gap SIM-1 relies on.
- RISK-011: device makers reject a RISC-V application core in favour of Cortex-M33 parts.
- RISK-013: the production NRE rests on estimates, not foundry, IP or EDA quotes.
- RISK-014: the segment-A attach rate is below the 4% base case [S3], so the SOM stays at the low case.
- RISK-015: the S1 radio-current and sleep targets trail the volume Bluetooth LE parts, so battery life is worse than the incumbent's.
- RISK-016: the scorecard shows no criterion lead over the best competitor, so design wins depend on price and on subset leads.

## S2 refresh

- **Refreshed** on 2026-12-14 from `docs/product-research/competition/competitive-brief.md` [S15] and `docs/product-research/competition/scorecard.md` [S14].
- **Weighted totals (embedded profile, adjusted):** COMP-silicon-labs-efr32mg24 6.28, COMP-alif-semiconductor-balletto-b1 5.60, COMP-nordic-semiconductor-nrf54lm20b 4.94, OURS 4.28, COMP-stmicroelectronics-stm32wba55 4.28 [S14]. Raw: EFR32MG24 7.39, Balletto B1 6.59, OURS 6.11 [S14].
- **Positioning:** a lower-price secure ML wireless MCU that documents its always-on ML energy and isolates its keys in a dedicated secure core, for smart-home voice and industrial anomaly nodes; it does not lead on "has an NPU", and it is not yet better than the EFR32MG24 on any scored criterion [S15].
- **What changed:** the competition summary now rests on `COMP-` evidence; the MRD gained MR-019 (battery life no worse than the incumbent: sleep and radio currents) and MR-020 (published energy per inference); the differentiators are subset and off-scorecard leads, stated as such; RISK-010 (incumbent price cuts) is raised and RISK-015 (radio-power and sleep gap) and RISK-016 (no scorecard lead) are added. The pilot recommendation is unchanged; the production recommendation gains two conditions (below).

## Recommendation

**Go** for the pilot and **Go with conditions** for the production track. S2 did not move the pilot decision; it tightened the production conditions, because SIM-1 as targeted in S1 trails the EFR32MG24 [S14].

- Pilot (TTSKY27a, fixed 2x2, USD 305.21 K [S4]): Go; it retires the NPU-datapath and AES-datapath risk at low cost whatever the competitive outcome.
- Production: Go with conditions, each checked at the gate named:
  1. G2 (spec freeze): the target spec sheet sets sleep current at or below 1.0 µA [S14][A3] and RX plus TX current at 0 dBm at or below the nRF54L15's 8.2 mA (3.4 mA plus 4.8 mA [S14]), so MR-019 is met; otherwise SIM-1 trails every volume part on battery life.
  2. G3 (architecture review): quotes for the radio IP, the mask set and the Cadence licences bring the production NRE to at most USD 16 M (the base case is USD 15.73 M [S4]).
  3. G3: interviews with at least three smart-home OEMs support a segment-A attach rate of at least 4% [S3], and at least one names SIM-1's price and security combination as a reason to choose it over the EFR32MG24; otherwise the production track is re-scoped (fewer SKUs or a cheaper node) or stopped.

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.1: IDEA-01 and IDEA-05 pursued on one die; MVP scope declaration; EFR32MG24 AI/ML accelerator cited there.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: workloads WL-01 to WL-16.
- [S3] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: TAM, SAM and SOM by segment, sensitivity, unit counts.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.2: pilot and production scenarios, economics, break-even, sensitivity, product-life assumption.
- [S5] National Cyber Security Centre Ireland, EU Cyber Resilience Act page, read 2026-12-14: in force 10 December 2024; reporting from 11 September 2026; product rules from December 2027. https://ncsc.gov.ie/cra/
- [S6] Nordic Semiconductor news, 2026-01-06, read 2026-12-14: nRF54LM20B with the Axon NPU; "up to 7 times faster" and "up to 8 times higher energy efficiency" than competing solutions. https://www.nordicsemi.com/Nordic-news/2026/01/nRF54L-Series-SoC-with-NPU-and-Nordic-Edge-AI-Lab-make-on-device-intelligence-easily-accessible
- [S7] Bluetooth SIG, 2025 Market Update, device forecast (ABI Research data), read 2026-12-14: more than 5.3 billion Bluetooth device shipments in 2025, approaching 8 billion by 2029. https://www.bluetooth.com/2025-market-update/trends/
- [S8] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14: Cortex-M33 at 128 MHz, 1.5 MB NVM, 256 KB RAM, up to +8 dBm, packages CSP47 to QFN52, -40 to 105 °C. https://www.nordicsemi.com/Products/nRF54L15
- [S9] Alif Semiconductor, Balletto product page, read 2026-12-14: Ethos-U55 with 128 MACs per clock, 46 GOPS, BLE 5.3 and 802.15.4. https://alifsemi.com/products/balletto
- [S10] LCSC, NRF54L15-QFAA-R product page, read 2026-12-14: "From $2.9623". https://www.lcsc.com/product-detail/C42458750.html
- [S11] IoT Analytics, Bluetooth IoT chipset market, 2025-11-06, read 2026-12-14: USD 7.2 B in 2024, USD 14.24 B forecast for 2030. https://iot-analytics.com/bluetooth-iot-chipset-market/
- [S12] EE Journal (ST press release), STM32U5 achieves PSA Certified Level 3 and SESIP3, 2021-08-04, read 2026-12-14. https://www.eejournal.com/industry_news/stmicroelectronics-stm32u5-general-purpose-microcontrollers-achieve-psa-certified-level-3-and-sesip3-security-certifications/
- [S13] PSA Certified product database, nRF54L15 and nRF54L10, read 2026-12-14: PSA Certified Level 1, issued 2026-01-15. https://products.psacertified.org/products/nrf54l15-nrf54l10
- [S14] Project file `docs/product-research/competition/scorecard.md`, version 0.1, with `benchmarks.md` version 0.1: weighted totals, gaps, subset leads, radio and sleep currents.
- [S15] Project file `docs/product-research/competition/competitive-brief.md`, version 0.1: landscape, threats, positioning and differentiators.

## Assumptions

- [A1] Method: simple payback on gross profit at the year-3 run rate, ignoring cost of capital, price erosion and the ramp; rounded to two significant digits.
- [A2] Product life of eight years from launch, as stated in the NRE model [S4].
- [A3] Product-manager threshold: 1.0 µA sits inside the 0.7 µA to 1.3 µA range the volume parts state for their lowest sleep modes [S14], so SIM-1 would be at parity, not ahead.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: problem, MVP scope justification, market and cost copied from S1 files, value scenarios, risks and recommendation |
| 0.2 | 2026-12-14 | product-manager | S2 refresh: competition summary from the brief and scorecard, weighted totals, positioning, two new production conditions, RISK-015 and RISK-016 |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
