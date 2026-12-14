# Benchmarks: Wren open NPU

Project: coral-npu · Segment: wearable, hearable and IoT SoC NPUs · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Method

- Each row keeps the raw Result and Unit as the source gives them; Normalized puts the result on the basis below, or stays `n/a` when the source does not give enough to do so honestly.
- The segment's audited benchmark is MLPerf Tiny, which reports latency and energy per inference [S1]. The LLM-centred MLPerf Edge and Client suites in the benchmark-normalization skill do not fit an always-on wearable NPU, so they are not used.
- Scenario: MLPerf Tiny does not use the MLPerf Inference scenario names [S1]; its runs issue one inference at a time, so its rows are written `SingleStream` [A5] (the lint requires a scenario for MLPerf rows). Vendor claims carry `n/a`.
- Confidence: High = MLPerf-audited with the conditions stated; Medium = an audited result read through a press report, or a vendor claim with some conditions; Low = vendor claim without conditions or a third-party report; lowered one level when Normalized combines figures measured under different conditions.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| MLPerf Tiny keyword spotting | DS-CNN | 49x10 MFCC input / class scores | as submitted | 90% top-1 | Energy per inference (uJ) and latency | [S1] |
| MLPerf Tiny visual wake words | MobileNetV1 alpha 0.25 | 96x96 image / two classes | as submitted | 80% top-1 | Energy per inference (uJ) and latency | [S1] |
| This project's basis | WL-01 and WL-04 models | from those WL rows | INT8 | from WL-02 and WL-05 | Energy per inference at the NPU core, batch one | WL-01, WL-04 |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-syntiant-ndp120 | MLPerf Tiny keyword spotting, system energy at 1.1 V and 100 MHz | Keyword-spotting reference task | n/a | SingleStream | 49.59 | uJ | 49.59 [A1] | uJ | [S2] | Medium |
| BM-02 | COMP-syntiant-ndp120 | MLPerf Tiny keyword spotting, system energy at 0.9 V and 30 MHz | Keyword-spotting reference task | n/a | SingleStream | 35.29 | uJ | 35.29 [A1] | uJ | [S2] | Medium |
| BM-03 | COMP-syntiant-ndp120 | MLPerf Tiny keyword spotting, latency at 1.1 V and 100 MHz | Keyword-spotting reference task | n/a | SingleStream | 1.80 | ms | 1.80 [A2] | ms | [S2] | Medium |
| BM-04 | COMP-stmicroelectronics-stm32n6-neural-art | Vendor claim: NPU efficiency | not named | n/a | n/a | 3 | TOPS/W | 3 [A3] | TOPS/W | [S3] | Low |
| BM-05 | COMP-stmicroelectronics-stm32n6-neural-art | Vendor claim: NPU peak compute | not named | n/a | n/a | 600 | GOPS | 0.6 [A3] | TOPS | [S3] | Low |
| BM-06 | COMP-arm-ethos-u85 | Vendor claim via press: peak compute, 128-MAC configuration at 1 GHz | not named | INT8 | n/a | 256 | GOPS | 0.256 [A3] | TOPS | [S4] | Low |
| BM-07 | OURS | Target: keyword-spotting energy, WL-01 | DS-CNN | INT8 | n/a | 10 | uJ | 10 [A4] | uJ | [S5] | Low |
| BM-08 | OURS | Target: visual wake-word energy, WL-04 | MobileNetV1 alpha 0.25 | INT8 | n/a | 100 | uJ | 100 [A4] | uJ | [S5] | Low |

## Not comparable yet

- BM-01 to BM-03 are system-level results (accelerator, DSP and Cortex-M0 [S2]) while WL-01 is NPU-core energy; the Normalized value treats system energy as an upper bound on core energy [A1]. The report does not name the model or precision used [S2].
- BM-04 to BM-06 are peak or efficiency claims with no model, precision or workload; they cannot be compared with energy per inference and feed only the qualitative performance score.
- COMP-ceva-neupro-nano-npn64 publishes no energy or throughput figure [S6]; it has no benchmark row.
- No competitor in the table publishes a small-transformer result at this power class in the sources read.

## Sources

- [S1] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597v4, 2021-08-24: tasks, quality targets and the micro-joules-per-inference energy method, https://arxiv.org/pdf/2106.07597 (accessed 2026-12-14)
- [S2] EE Times Asia, "Syntiant Leads TinyML Benchmark Results", 2022-04-18: NDP120 keyword spotting 1.80 ms and 49.59 uJ at 1.1 V and 100 MHz; 4.30 ms and 35.29 uJ at 0.9 V and 30 MHz, https://www.eetasia.com/syntiant-leads-tinyml-benchmark-results/ (accessed 2026-12-14)
- [S3] Hackster.io, STM32N6 Neural-ART report, December 2024: 600 GOPS and 3 TOPS/W claimed, https://www.hackster.io/news/stmicroelectronics-stm32n6-brings-its-in-house-neural-art-npu-to-bear-on-tinyml-computer-vision-0be055f0bdc5 (accessed 2026-12-14)
- [S4] CNX Software, Ethos-U85 launch report, 2024-04-09: 128 to 2048 MACs, 256 GOPS to 4 TOPS at 1 GHz, https://www.cnx-software.com/2024/04/09/arm-ethos-u85-npu-delivers-up-to-4-tops-for-edge-ai-applications-in-cortex-m7-to-cortex-a520-socs/ (accessed 2026-12-14)
- [S5] Project file `docs/business/workload-catalogue.md`, revision r1: WL-01 and WL-04 targets.
- [S6] Ceva press release via Edge AI and Vision Alliance, 2024-06-24, https://www.edge-ai-vision.com/2024/06/ceva-extends-its-smart-edge-ip-leadership-adding-new-tinyml-optimized-npus-for-aiot-devices-to-enable-edge-ai-everywhere/ (accessed 2026-12-14)

## Assumptions

- [A1] Normalized = the published system energy per inference [S2], used as an upper bound on NPU-core energy on the WL-01 basis; the boundary differs, so the comparison favours the competitor's core.
- [A2] Normalized = the published latency [S2], same unit.
- [A3] Normalized = the claimed figure [S3][S4] converted to TOPS or kept in TOPS/W; no workload stated, so it is a ceiling, not a result.
- [A4] Normalized = our S1 target [S5], not a measurement; Confidence Low until an S4 model backs it.
- [A5] MLPerf Tiny latency and energy runs process one input at a time, which is the SingleStream query pattern; the mapping is ours, not MLPerf Tiny's wording.
