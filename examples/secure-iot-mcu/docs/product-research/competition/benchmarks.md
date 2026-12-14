# Benchmarks: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-BENCHMARKS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: secure-iot-mcu · Segment: secure multiprotocol wireless MCUs for smart-home and industrial IoT nodes, profile `embedded` · As of: 2026-12-14

## Method

- Each row keeps the raw Result and Unit as the source gives them; Normalized puts the result on the basis below, or stays `n/a` when the source does not give enough to do so honestly.
- "Up to" claims are written as bounds (`<=N`); they are claims, not measurements.
- MLPerf Tiny is the suite for this class (always-on tiny ML, `embedded` profile) [S10]. Its results table is published only as an embedded dashboard and linked sheets, which could not be read as text on 2026-12-14 [S10]; the MLPerf Tiny figures below come from press articles that quote submissions, so they are at most `Medium`, and `Low` where the article is undated.
- Radio and power figures are datasheet-style specs from product pages without full test conditions (`Medium`); they are normalised to milliwatts at 3.0 V [A1] so the vendors sit on one basis.
- Reference points that are not competitors in the segment (a dedicated keyword-spotting chip, a Cortex-M7 MCU) are `BASELINE-<slug>` rows.
- `OURS` rows are targets from the workload catalogue, not measurements [A5].

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| MLPerf Tiny keyword spotting, v1.3 | DS-CNN, Speech Commands | 49 x 10 features of a 1 s clip / one label | INT8 for OURS; as submitted for others | 90% top-1 | SingleStream; latency per inference (ms) and optional energy per inference (uJ) | [S10], WL-01, WL-02, WL-03 |
| MLPerf Tiny anomaly detection, v1.3 | Dense autoencoder, ToyADMOS toy car | 640 features / 640 features | INT8 for OURS; as submitted for others | 0.85 AUC | SingleStream; latency per inference (ms) and energy per inference (uJ) | [S10], WL-04, WL-05, WL-06 |
| Radio power spec | Bluetooth LE 1 Mbit/s receive; transmit at 0 dBm | n/a | n/a | n/a | Supply current (mA) as stated, normalised to mW at 3.0 V | [A1], WL-11 |
| CPU benchmark | CoreMark | n/a | n/a | n/a | CoreMark/MHz, lowest rank in the use-case catalogue | WL-13 |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-silicon-labs-efr32mg24 | MLPerf Tiny anomaly detection, vendor-reported, round not stated | Dense autoencoder (ToyADMOS) | n/a | SingleStream | 5 | ms | 5 [A2] | ms | [S1] | Low |
| BM-02 | COMP-silicon-labs-efr32mg24 | MLPerf Tiny anomaly detection energy, vendor-reported, round not stated | Dense autoencoder (ToyADMOS) | n/a | SingleStream | 45 | uJ/inference | 45 [A2] | uJ/inference | [S1] | Low |
| BM-03 | COMP-silicon-labs-efr32mg24 | MLPerf Tiny image classification, vendor-reported | ResNet (CIFAR-10) | n/a | SingleStream | 186 | ms | n/a | n/a | [S1] | Low |
| BM-04 | COMP-silicon-labs-efr32mg24 | MLPerf Tiny image classification energy, vendor-reported | ResNet (CIFAR-10) | n/a | SingleStream | 1721 | uJ/inference | n/a | n/a | [S1] | Low |
| BM-05 | BASELINE-syntiant-ndp120 | MLPerf Tiny keyword spotting, as reported by the press | DS-CNN (Speech Commands) | n/a | SingleStream | 1.80 | ms | 1.80 [A3] | ms | [S2] | Medium |
| BM-06 | BASELINE-syntiant-ndp120 | MLPerf Tiny keyword spotting energy, 1.1 V and 100 MHz | DS-CNN (Speech Commands) | n/a | SingleStream | 49.59 | uJ/inference | 49.59 [A3] | uJ/inference | [S2] | Medium |
| BM-07 | BASELINE-cortex-m7-mcu | MLPerf Tiny keyword spotting, next-nearest result after the NDP120 | DS-CNN (Speech Commands) | n/a | SingleStream | 19.50 | ms | 19.50 [A3] | ms | [S2] | Medium |
| BM-08 | COMP-nordic-semiconductor-nrf54lm20b | Vendor claim: NPU inference speed against its own CPU | not named | n/a | n/a | <=15 | x | n/a | n/a | [S3] | Low |
| BM-09 | COMP-nordic-semiconductor-nrf54lm20b | Vendor claim: energy efficiency against competing solutions | not named | n/a | n/a | <=8 | x | n/a | n/a | [S4] | Low |
| BM-10 | COMP-alif-semiconductor-balletto-b1 | Vendor claim: ML performance against MCUs without an NPU | not named | n/a | n/a | 50 | x | n/a | n/a | [S5] | Low |
| BM-11 | COMP-silicon-labs-efr32mg24 | Partner claim: ML speed with the accelerator, baseline not stated | not named | n/a | n/a | <=4 | x | n/a | n/a | [S1] | Low |
| BM-12 | COMP-silicon-labs-efr32mg24 | Partner claim: lower ML power with the accelerator, baseline not stated | not named | n/a | n/a | <=6 | x | n/a | n/a | [S1] | Low |
| BM-13 | COMP-nordic-semiconductor-nrf54l15 | Spec: RX current, Bluetooth LE 1M, 3 V | n/a | n/a | n/a | 3.4 | mA | 10.2 [A1] | mW | [S6] | Medium |
| BM-14 | COMP-nordic-semiconductor-nrf54lm20b | Spec: RX current, Bluetooth LE 1M, 3 V | n/a | n/a | n/a | 3.3 | mA | 9.9 [A1] | mW | [S3] | Medium |
| BM-15 | COMP-silicon-labs-efr32mg24 | Spec: RX current, 1 Mbit/s GFSK | n/a | n/a | n/a | 4.4 | mA | 13.2 [A1] | mW | [S7] | Medium |
| BM-16 | COMP-stmicroelectronics-stm32wba55 | Spec: RX current, Bluetooth LE | n/a | n/a | n/a | 4.4 | mA | 13.2 [A1] | mW | [S8] | Medium |
| BM-17 | COMP-alif-semiconductor-balletto-b1 | Spec: RF RX current, Bluetooth LE 1 Mbps | n/a | n/a | n/a | 1.5 | mA | 4.5 [A1] | mW | [S5] | Medium |
| BM-18 | COMP-texas-instruments-cc2340r5 | Spec: RX current, Bluetooth LE | n/a | n/a | n/a | 5.3 | mA | 15.9 [A1] | mW | [S9] | Medium |
| BM-19 | COMP-nordic-semiconductor-nrf54l15 | Spec: TX current at 0 dBm, 3 V | n/a | n/a | n/a | 4.8 | mA | 14.4 [A1] | mW | [S6] | Medium |
| BM-20 | COMP-nordic-semiconductor-nrf54lm20b | Spec: TX current at 0 dBm, 3 V | n/a | n/a | n/a | 5.0 | mA | 15.0 [A1] | mW | [S3] | Medium |
| BM-21 | COMP-silicon-labs-efr32mg24 | Spec: TX current at 0 dBm | n/a | n/a | n/a | 5 | mA | 15.0 [A1] | mW | [S7] | Medium |
| BM-22 | COMP-stmicroelectronics-stm32wba55 | Spec: TX current at 0 dBm | n/a | n/a | n/a | 5.2 | mA | 15.6 [A1] | mW | [S8] | Medium |
| BM-23 | COMP-alif-semiconductor-balletto-b1 | Spec: RF TX current at 0 dBm | n/a | n/a | n/a | 2.0 | mA | 6.0 [A1] | mW | [S5] | Medium |
| BM-24 | COMP-texas-instruments-cc2340r5 | Spec: TX current at 0 dBm | n/a | n/a | n/a | 5.1 | mA | 15.3 [A1] | mW | [S9] | Medium |
| BM-25 | COMP-nordic-semiconductor-nrf54l15 | Spec: lowest sleep current stated (range 0.7 to 2.9 uA), 3 V | n/a | n/a | n/a | 0.7 | uA | n/a | n/a | [S6] | Medium |
| BM-26 | COMP-silicon-labs-efr32mg24 | Spec: EM2 deep sleep, 16 kB RAM retention, RTC on | n/a | n/a | n/a | 1.3 | uA | n/a | n/a | [S7] | Medium |
| BM-27 | COMP-stmicroelectronics-stm32wba55 | Spec: standby with 64 KB SRAM retention | n/a | n/a | n/a | 0.9 | uA | n/a | n/a | [S8] | Medium |
| BM-28 | COMP-alif-semiconductor-balletto-b1 | Spec: stop mode | n/a | n/a | n/a | 0.7 | uA | n/a | n/a | [S5] | Medium |
| BM-29 | COMP-texas-instruments-cc2340r5 | Spec: standby with RTC and full RAM retention | n/a | n/a | n/a | <0.71 | uA | n/a | n/a | [S9] | Medium |
| BM-30 | COMP-nordic-semiconductor-nrf54l15 | CoreMark, vendor-stated, Cortex-M33 at 128 MHz | CoreMark | n/a | n/a | 503 | CoreMark | 3.93 [A4] | CoreMark/MHz | [S6] | Medium |
| BM-31 | OURS | Target: MLPerf Tiny keyword spotting latency at 64 MHz | DS-CNN (Speech Commands) | INT8 | SingleStream | <=10 | ms | <=10 [A5] | ms | [S11], WL-01 | Low |
| BM-32 | OURS | Target: MLPerf Tiny keyword spotting energy, chip boundary | DS-CNN (Speech Commands) | INT8 | SingleStream | <=60 | uJ/inference | <=60 [A5] | uJ/inference | [S11], WL-03 | Low |
| BM-33 | OURS | Target: MLPerf Tiny anomaly detection latency | Dense autoencoder (ToyADMOS) | INT8 | SingleStream | <=5 | ms | <=5 [A5] | ms | [S11], WL-04 | Low |
| BM-34 | OURS | Target: MLPerf Tiny anomaly detection energy | Dense autoencoder (ToyADMOS) | INT8 | SingleStream | <=45 | uJ/inference | <=45 [A5] | uJ/inference | [S11], WL-05 | Low |
| BM-35 | OURS | Target: sleep with RTC and 16 KB retention | n/a | n/a | n/a | <=2.0 | uA | n/a | n/a | [S12], MR-011 | Low |
| BM-36 | OURS | Target: Bluetooth LE beacon average current, 1 s interval, 0 dBm | n/a | n/a | n/a | <=15 | uA | n/a | n/a | [S11], WL-11 | Low |

## Not comparable yet

- **NPU speed and energy claims (BM-08 to BM-12):** each vendor compares with its own CPU or with unnamed "competing solutions", on unnamed models; none states a model, precision or energy per inference that sits on the MLPerf Tiny basis [S1][S3][S4][S5]. No MLPerf Tiny result for the nRF54LM20B, Balletto B1, STM32WBA55, ESP32-H2 or CC2340R5 was found in this round.
- **EFR32MG24 MLPerf Tiny rows (BM-01 to BM-04):** quoted by an undated article without the round or the precision; the Silicon Labs blog on its v1.0 submission shows the results only as an image [S1]; kept `Low` until the MLCommons results sheet is read.
- **Sleep currents (BM-25 to BM-29):** each vendor names a different mode and retention; they are kept as stated and compared only qualitatively.
- **Keyword spotting on a wireless MCU:** no wireless MCU in the competitor table has a keyword-spotting latency or energy figure on the MLPerf Tiny basis in the sources read; the only anchors are a dedicated chip (BM-05, BM-06) and a Cortex-M7 MCU (BM-07).

## Sources

- [S1] eeNews Europe, "Silicon Labs details hardware ML on wireless chip", undated, https://www.eenewseurope.com/en/silicon-labs-details-hardware-ml-on-wireless-chip (accessed 2026-12-14)
- [S2] EE Times Asia, "Syntiant Leads TinyML Benchmark Results", 2022-04-17, https://www.eetasia.com/syntiant-leads-tinyml-benchmark-results/ (accessed 2026-12-14)
- [S3] Nordic Semiconductor, "nRF54LM20B" product page, undated, https://www.nordicsemi.com/Products/nRF54LM20B (accessed 2026-12-14)
- [S4] Nordic Semiconductor, "Nordic Semiconductor simplifies edge AI for billions of IoT devices", 2026-01-06, https://www.nordicsemi.com/Nordic-news/2026/01/nRF54L-Series-SoC-with-NPU-and-Nordic-Edge-AI-Lab-make-on-device-intelligence-easily-accessible (accessed 2026-12-14)
- [S5] Alif Semiconductor, "Balletto" product page, undated, https://alifsemi.com/products/balletto (accessed 2026-12-14)
- [S6] Nordic Semiconductor, "nRF54L15" product page, undated, https://www.nordicsemi.com/Products/nRF54L15 (accessed 2026-12-14)
- [S7] Silicon Labs, "EFR32MG24 Series 2 SoCs" product page, undated, https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs (accessed 2026-12-14)
- [S8] STMicroelectronics, "STM32WBA55CG" product page, undated, https://www.st.com/en/microcontrollers-microprocessors/stm32wba55cg.html (accessed 2026-12-14)
- [S9] Texas Instruments, "CC2340R5" product page, undated, https://www.ti.com/product/CC2340R5 (accessed 2026-12-14)
- [S10] MLCommons, "MLPerf Tiny" benchmark page, undated (stored copy of 2026-12-14), https://mlcommons.org/benchmarks/inference-tiny/ (accessed 2026-12-14)
- [S11] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: targets WL-01, WL-03, WL-04, WL-05 and WL-11.
- [S12] Project file `docs/product-research/concept/mrd.md`, version 0.1: MR-011 and the MVP scope's sleep-current target.

## Assumptions

- [A1] Normalized radio power = stated current × 3.0 V, in mW (`normalize.py convert` is not needed for this product). Nordic states 3 V; the other vendors' pages do not state the supply voltage of the figure, so 3.0 V is assumed for a common basis.
- [A2] The EFR32MG24 anomaly-detection figures are taken as the MLPerf Tiny anomaly-detection task on the project basis (WL-04, WL-05); the round and precision are not stated, so the rows are `Low`.
- [A3] The NDP120 and Cortex-M7 keyword-spotting figures are taken as MLPerf Tiny keyword spotting on the project basis (WL-01, WL-03); they date from 2022 and are reference points, not competitors.
- [A4] CoreMark/MHz = 503 CoreMark ÷ 128 MHz from [S6].
- [A5] `OURS` values are the S1 targets of the workload catalogue and MRD (`docs/product-research/concept/workload-catalogue.md`, version 0.1), not measurements; they are `Low` until an S4 model or silicon backs them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: MLPerf Tiny and radio-power basis; 30 competitor and baseline rows; six OURS target rows |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
