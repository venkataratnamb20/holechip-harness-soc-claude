# Competitor scorecard: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-SCORECARD | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: secure-iot-mcu · Segment: secure multiprotocol wireless MCUs for smart-home and industrial IoT nodes · Profile: embedded

## Method

- Products: every `COMP-` ID from `competitors.md` that sells into the segment (seven wireless MCUs), plus `OURS` (targets from the MRD and the workload catalogue). The STM32U585 (no radio) stays out; it is the certification reference in the brief.
- Scores: 0–10 per criterion. Quantitative criteria use `scorecard.py score`, `10 × best ÷ value` for lower-is-better values on the Normalized column of `benchmarks.md` (radio power, sleep current, price) and `10 × value ÷ best` for memory; qualitative criteria use the rubric anchors in `## Assumptions` [A1].
- Weights: the `Embedded weight` column of a combined set built from the skill's MCU/root-of-trust and always-on tiny ML sets, because SIM-1 is both [A2]; they sum to 1.00.
- Evidence confidence: each product's weighted total is multiplied by the multiplier for its confidence [A3]. `OURS` is `Low` until an S4 model or silicon backs the targets.

## Criteria set

Combined MCU/root-of-trust and always-on tiny ML set for the `embedded` profile [A2]: security functions and certification from the MCU/root-of-trust set; energy and latency per inference from the tiny ML set; power split into radio and sleep; radio features, memory, CPU, software and price.

## Scorecard

| Criterion | Weight | COMP-nordic-semiconductor-nrf54l15 | COMP-nordic-semiconductor-nrf54lm20b | COMP-silicon-labs-efr32mg24 | COMP-stmicroelectronics-stm32wba55 | COMP-alif-semiconductor-balletto-b1 | COMP-espressif-esp32-h2 | COMP-texas-instruments-cc2340r5 | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Security functions (secure boot, key isolation, side-channel-resistant crypto, tamper) | 0.15 | 7 | 7 | 9 | 7 | 8 | 5 | 3 | 8 |
| Security certification (achieved level) | 0.10 | 4 | 2 | 8 | 8 | 2 | 2 | 2 | 5 |
| ML energy per inference (MLPerf Tiny basis) | 0.15 | 1 | 4 | 10 | 1 | 4 | 1 | 1 | 10 |
| ML latency or NPU capability (MLPerf Tiny basis) | 0.10 | 3 | 7 | 10 | 3 | 8 | 2 | 1 | 10 |
| Radio power (RX plus TX at 0 dBm) | 0.10 | 4.27 | 4.22 | 3.72 | 3.65 | 10 | 3 | 3.37 | 3.5 |
| Sleep current | 0.05 | 10 | 10 | 5.38 | 7.78 | 10 | 3 | 9.86 | 3.5 |
| Radio features and link budget | 0.05 | 9 | 9 | 10 | 8 | 7 | 6 | 7 | 6 |
| On-chip memory (NVM plus SRAM) | 0.05 | 4.06 | 5.8 | 4.06 | 2.61 | 8.81 | 10 | 1.3 | 2.61 |
| CPU performance | 0.05 | 8 | 8 | 6 | 7 | 10 | 5 | 3 | 4 |
| Software and ecosystem | 0.10 | 8 | 9 | 8 | 8 | 7 | 8 | 7 | 4 |
| Price | 0.10 | 2.67 | 3 | 3 | 3 | 3 | 3 | 10 | 3.59 |

## Score basis

| Criterion | COMP-nordic-semiconductor-nrf54l15 | COMP-nordic-semiconductor-nrf54lm20b | COMP-silicon-labs-efr32mg24 | COMP-stmicroelectronics-stm32wba55 | COMP-alif-semiconductor-balletto-b1 | COMP-espressif-esp32-h2 | COMP-texas-instruments-cc2340r5 | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Security functions | competitors.md row: TrustZone, tamper detection, side-channel-protected crypto [S1] | competitors.md row, same as nRF54L15 [S1] | competitors.md row: Secure Vault High, DPA countermeasures, PUF, anti-tamper [S1] | competitors.md row: DPA-resistant AES and PKA, RHUK, TRNG [S1] | competitors.md row: secure enclave with a Cortex-M0+ security CPU [S1] | competitors.md row: secure boot, flash encryption, ECDSA, HMAC [S1] | competitors.md row: AES-128 and RNG only [S1] | MR-007, MRD MVP scope: isolated secure core, masked AES and ECC, secure boot, TRNG, glitch detectors; no active tamper mesh |
| Security certification | PSA Certified Level 1 [S1] | not stated [S1] | Secure Vault certified PSA Level 3 on the MG21B and FG23B, MG24 not listed [S3] | SESIP3 and PSA L3 capability target [S1] | not stated [S1] | not stated [S1] | not stated [S1] | MR-009: PSA Certified Level 2 target, not yet certified |
| ML energy per inference | no NPU [S1] | vendor claim only, BM-09 | BM-02 (45 uJ, anomaly detection) | no NPU [S1] | vendor claim only, BM-10 | no NPU [S1] | no NPU [S1] | BM-34 (WL-05: at most 45 uJ), BM-32 (WL-03: at most 60 uJ) |
| ML latency or NPU capability | Cortex-M33 at 128 MHz, no NPU [S1] | Axon NPU, BM-08, no latency published | BM-01 (5 ms, anomaly detection) | Cortex-M33 at 100 MHz, no NPU [S1] | Ethos-U55, 46 GOPS [S1], no latency published | RISC-V, no NPU [S1] | Cortex-M0+ at 48 MHz [S1] | BM-33 (WL-04: at most 5 ms), BM-31 (WL-01: at most 10 ms) |
| Radio power | BM-13 + BM-19 = 24.6 mW [S2] | BM-14 + BM-20 = 24.9 mW [S2] | BM-15 + BM-21 = 28.2 mW [S2] | BM-16 + BM-22 = 28.8 mW [S2] | BM-17 + BM-23 = 10.5 mW [S2] | not published; unknown anchor [A1] | BM-18 + BM-24 = 31.2 mW [S2] | MRD MVP scope: RX at most 4.5 mA and TX at most 5.5 mA at 0 dBm, 30.0 mW at 3 V |
| Sleep current | BM-25, 0.7 uA [S2] | 0.7 uA lowest of the stated range [S1] | BM-26, 1.3 uA [S2] | BM-27, 0.9 uA [S2] | BM-28, 0.7 uA [S2] | not published; unknown anchor [A1] | BM-29, under 0.71 uA [S2] | BM-35 (MR-011: at most 2.0 uA) |
| Radio features and link budget | Channel Sounding, 802.15.4, +8 dBm, -96 dBm [S1] | as nRF54L15 [S1] | Bluetooth LE 6.0, up to +19.5 dBm, -97.6 dBm [S1] | +10 dBm, -96 dBm, Bluetooth LE 5.4 [S1] | LE Audio, 802.15.4, TX power not stated [S1] | Bluetooth 5 LE and 802.15.4, no RF figures [S1] | +8 dBm, -96.5 dBm [S1] | MR-004, MR-005, MR-018: 1M, 2M and Coded PHYs, 802.15.4, +6 dBm, -95 dBm |
| On-chip memory | 1.5 MB + 256 KB [S1] | 2 MB + 512 KB [S1] | 1536 kB + 256 kB [S1] | 1 MB + 128 KB [S1] | 1.8 MB NVM + 2 MB SRAM (kit) [S1] | 4 MB in-package flash + 320 KB SRAM [S1] | 512 KB + 64 KB [S1] | MRD MVP scope: 1 MB + 128 KB |
| CPU performance | Cortex-M33 at 128 MHz; BM-30 (3.93 CoreMark/MHz) | Cortex-M33 at 128 MHz [S1] | Cortex-M33 at 78 MHz [S1] | Cortex-M33 at 100 MHz [S1] | Cortex-M55 at 160 MHz with Helium [S1] | RISC-V, clock not stated [S1] | Cortex-M0+ at 48 MHz [S1] | MRD MVP scope: RV32IMC class at 64 MHz |
| Software and ecosystem | nRF Connect SDK [S1] | nRF Connect SDK and Edge AI Lab [S1] | TensorFlow Lite Micro support [S1] | STM32Cube [S1] | Alif SDK, newer vendor [S1] | ESP-IDF [S1] | TI SDK [S1] | MR-017: Zephyr port planned; new vendor, RISC-V core |
| Price | from USD 2.96 at a distributor [S1] | not found; unknown anchor [A1] | not found; unknown anchor [A1] | not found; unknown anchor [A1] | chip price not found (kit only) [A1] | not found; unknown anchor [A1] | family from USD 0.79 at 1,000 units [S1] | MRD MR-013 and market sizing: ASP USD 2.20 [S4] |

## Evidence confidence

| Product | Confidence | Basis |
| --- | --- | --- |
| COMP-nordic-semiconductor-nrf54l15 | Medium | competitors.md row: vendor page, PSA certificate and distributor page without full test conditions |
| COMP-nordic-semiconductor-nrf54lm20b | Medium | competitors.md row: vendor page and news; NPU claims are Low (BM-08, BM-09) |
| COMP-silicon-labs-efr32mg24 | Medium | competitors.md row: vendor pages; its ML rows BM-01 and BM-02 are Low |
| COMP-stmicroelectronics-stm32wba55 | Medium | competitors.md row: vendor pages |
| COMP-alif-semiconductor-balletto-b1 | Medium | competitors.md row: vendor page and a kit article |
| COMP-espressif-esp32-h2 | Medium | competitors.md row: vendor page with no RF or power figures |
| COMP-texas-instruments-cc2340r5 | Medium | competitors.md row: vendor page and a 2022 press release |
| OURS | Low | targets from MR-004 to MR-018, WL-01 to WL-11 and the MRD MVP scope; no performance model or silicon yet |

## Confidence multipliers

Default multipliers of the competitor-scorecard skill [A3].

| Confidence | Multiplier |
| --- | --- |
| High | 1.00 |
| Medium | 0.85 |
| Low | 0.70 |

## Segment weight profiles

Combined set [A2]; only the project profile's column is used.

| Criterion | Embedded weight |
| --- | --- |
| Security functions (secure boot, key isolation, side-channel-resistant crypto, tamper) | 0.15 |
| Security certification (achieved level) | 0.10 |
| ML energy per inference (MLPerf Tiny basis) | 0.15 |
| ML latency or NPU capability (MLPerf Tiny basis) | 0.10 |
| Radio power (RX plus TX at 0 dBm) | 0.10 |
| Sleep current | 0.05 |
| Radio features and link budget | 0.05 |
| On-chip memory (NVM plus SRAM) | 0.05 |
| CPU performance | 0.05 |
| Software and ecosystem | 0.10 |
| Price | 0.10 |

## MVP comparison

The MRD declares SIM-1 a scaled-down member of its class (`docs/product-research/concept/mrd.md`, `## MVP scope`). These criteria are scaled on purpose:

| Criterion | MVP scaled | Normalised basis |
| --- | --- | --- |
| On-chip memory (NVM plus SRAM) | yes | per use-case footprint (WL-13, WL-14: at most 900 KB used of 1 MB) |
| CPU performance | yes | n/a (the NPU carries the ML load; CoreMark ranks last in the use-case catalogue) |
| Radio features and link budget | yes | n/a (Channel Sounding and LE Audio removed; +6 dBm) |
| Security certification (achieved level) | yes | absolute (Level 2 target against Level 3 references) |
| ML latency or NPU capability (MLPerf Tiny basis) | no | absolute, MLPerf Tiny anomaly detection |
| Price | no | absolute |

| KPI | Basis | OURS MVP absolute | OURS MVP normalised | Best competitor | Competitor normalised | Source |
| --- | --- | --- | --- | --- | --- | --- |
| On-chip memory | Fit of the per-SKU footprint | 1 MB + 128 KB | footprint at most 900 KB of 1 MB fits (WL-13, WL-14) | COMP-espressif-esp32-h2 | 4 MB in-package flash + 320 KB SRAM | [S1], WL-13, WL-14 |
| MLPerf Tiny anomaly detection | Latency and energy per inference | at most 5 ms and 45 uJ (BM-33, BM-34) | same basis | COMP-silicon-labs-efr32mg24 | 5 ms and 45 uJ (BM-01, BM-02) | [S2] |

## Weighted totals

Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. Raw total is the sum of weight times score; adjusted total is the raw total times the evidence-confidence multiplier of the product's confidence level [A3]; rank follows the adjusted total.

| Rank | Product | Raw total | Confidence | Multiplier | Adjusted total |
| --- | --- | --- | --- | --- | --- |
| 1 | COMP-silicon-labs-efr32mg24 | 7.39 | Medium | 0.85 | 6.28 |
| 2 | COMP-alif-semiconductor-balletto-b1 | 6.59 | Medium | 0.85 | 5.60 |
| 3 | COMP-nordic-semiconductor-nrf54lm20b | 5.81 | Medium | 0.85 | 4.94 |
| 4 | OURS | 6.11 | Low | 0.70 | 4.28 |
| 5 | COMP-stmicroelectronics-stm32wba55 | 5.03 | Medium | 0.85 | 4.28 |
| 6 | COMP-nordic-semiconductor-nrf54l15 | 4.95 | Medium | 0.85 | 4.20 |
| 7 | COMP-texas-instruments-cc2340r5 | 4.00 | Medium | 0.85 | 3.40 |
| 8 | COMP-espressif-esp32-h2 | 3.90 | Medium | 0.85 | 3.32 |

### Adjusted totals by segment profile

| Product | Embedded |
| --- | --- |
| COMP-silicon-labs-efr32mg24 | 6.28 |
| COMP-alif-semiconductor-balletto-b1 | 5.60 |
| COMP-nordic-semiconductor-nrf54lm20b | 4.94 |
| OURS | 4.28 |
| COMP-stmicroelectronics-stm32wba55 | 4.28 |
| COMP-nordic-semiconductor-nrf54l15 | 4.20 |
| COMP-texas-instruments-cc2340r5 | 3.40 |
| COMP-espressif-esp32-h2 | 3.32 |

## Sources

- [S1] Project file `docs/product-research/competition/competitors.md`, version 0.1: Competitor table, confidence per product.
- [S2] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: Normalized results behind the ML, radio-power and sleep scores.
- [S3] PSA Certified, "Secure Vault" certified product entry, read 2026-12-14: PSA Certified Level 3 for EFR32MG21B (2021-02-25) and EFR32FG23B (2022-02-25); Level 2 for EFR32MG21B (2020-07-28); MG24 not named. https://products.psacertified.org/products/secure-vault
- [S4] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: consumer-SKU ASP USD 2.20.

## Assumptions

- [A1] Rubric anchors agreed before scoring. Security functions: 3 = AES and RNG only; 5 = secure boot plus crypto accelerators without stated side-channel protection; 7 = secure boot, TrustZone-class isolation and side-channel-resistant crypto; 8 = 7 plus a separate security core or enclave; 9 = 7 plus PUF key storage and anti-tamper; 10 = all of these with active tamper response. Certification: certified Level 3 = 10; Level 3 certified on sibling parts of the same security subsystem, or a Level 3 target = 8; certified Level 2 = 7; Level 2 target = 5; certified Level 1 = 4; nothing stated = 2. ML energy and latency: a published MLPerf Tiny value on the basis scores by formula; an NPU with only an unconditioned vendor claim = 4 (energy) or 7 to 8 (latency, by NPU size); no NPU = 1 to 3 by CPU class. Radio features: 10 = Channel Sounding, 802.15.4 and above +10 dBm; 9 = Channel Sounding and +8 dBm; 8 = Bluetooth LE 5.4, 802.15.4, +10 dBm; 7 = Bluetooth LE 5.3 or 5.4 with 802.15.4 and up to +8 dBm or unstated TX; 6 = no RF figures published or +6 dBm. CPU: by core and clock, Cortex-M55 at 160 MHz = 10 down to Cortex-M0+ at 48 MHz = 3. Software: 9 = SDK plus an ML model toolflow from the vendor; 8 = mature vendor SDK on a mainstream RTOS; 7 = vendor SDK, smaller ecosystem; 4 = new vendor with a planned Zephyr port. Unknown anchor: a value no source states scores 3, so a missing figure neither wins nor loses by much.
- [A2] Criteria set and Embedded weights: the competitor-scorecard skill's MCU/root-of-trust and always-on tiny ML sets combined by the competitive analyst, with weight moved to security (MR-006 to MR-010) and ML energy (MR-001, MR-002) because they carry the MRD's `Must` needs; a configurable default, not an industry standard.
- [A3] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the skill's configurable default, not an industry standard.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: seven wireless MCUs and OURS on a combined security and tiny-ML criteria set for the embedded profile |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
