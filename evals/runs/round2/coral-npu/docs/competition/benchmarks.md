# Benchmarks: Wren open NPU IP

Project: wren · Segment: always-on edge NPU IP for wearable, hearable and IoT SoCs (MRD) · Revision: r1 · Date: 2026-12-14 · As of: 2025-01-01 · Owner: competitive-analyst

## Method

- Each row keeps the raw Result and Unit as the source gives them; Normalized puts the result on the basis below, or stays `n/a`.
- Basis for compute: dense INT8 peak at a 256-MAC [A1] configuration, the always-on size the MRD targets (MR-001, MR-009).
- Basis for energy: MLPerf Tiny energy per inference on keyword spotting and visual wake words (WL-01, WL-03) [S4]. No competitor energy value on that basis was read in this run (web budget), so energy rows are `OURS` targets only.
- Confidence: Low for third-party reports; Medium for vendor releases without conditions; `OURS` rows are targets, Low.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| MLPerf Tiny v1.2 (round current at the as-of date) | DS-CNN keyword spotting; MobileNet visual wake words | 1 s audio; 96 x 96 image | INT8 as submitted | suite quality targets (not re-read) | SingleStream latency and energy per inference | [S4], [S5] |
| Peak compute at the always-on size | n/a | n/a | INT8 dense | n/a | Peak TOPS at 256 MACs | [S1], [S3] |
| This project's basis | WL-01 DS-CNN; WL-03 MobileNet | 1 s audio; 96 x 96 image | INT8 | at least 90% and 80% top-1 (WL-02, WL-05) | SingleStream, batch 1; energy per inference and average power (WL-15) | WL-01, WL-03, WL-15 |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-arm-ethos-u85 | Vendor peak claim (2048 MACs at 1 GHz) | n/a | INT8 | n/a | 4 | TOPS | 0.512 [A1] | TOPS at 256 MACs | [S1] | Low |
| BM-02 | COMP-arm-ethos-u85 | Vendor efficiency claim versus Ethos-U65 | n/a | INT8 | n/a | 20 | % better | n/a | n/a | [S1] | Low |
| BM-03 | COMP-cadence-neo-npu | Vendor peak claim (32K MACs) | n/a | INT8 | n/a | 80 | TOPS | 0.64 [A2] | TOPS at 256 MACs | [S3] | Low |
| BM-04 | COMP-cadence-neo-npu | Vendor efficiency claim versus first-generation Cadence AI IP | n/a | n/a | n/a | >5 | x inferences/s/W | n/a | n/a | [S3] | Low |
| BM-05 | COMP-ceva-neupro-nano-npn64 | Vendor model-memory claim with its compression | n/a | n/a | n/a | 80 | % memory reduction (up to) | n/a | n/a | [S2] | Medium |
| BM-06 | OURS | WL-01 target | DS-CNN | INT8 | SingleStream | <=10 | µJ/inference | 10 [A3] | µJ/inference | [S7] | Low |
| BM-07 | OURS | WL-15 target | DS-CNN plus autoencoder duty cycle | INT8 | n/a | <=1 | mW | 1 [A3] | mW | [S7] | Low |
| BM-08 | OURS | Peak at the always-on size (256 MACs at 1 GHz) | n/a | INT8 | n/a | 0.512 | TOPS | 0.512 [A4] | TOPS at 256 MACs | [S7] | Low |

## Not comparable yet

- COMP-syntiant-ndp120 submitted energy results to MLPerf Tiny v1.2 [S5], but the values were not read in this run; it is the obvious energy comparison for WL-01 and should be read before G2.
- BM-04 records the low end of a 5 to 10x claim [S3]. BM-02, BM-04 and BM-05 are relative claims with no absolute basis [S1] [S2] [S3].
- COMP-sifive-intelligence-x390 and COMP-nvidia-nvdla have no numeric result in the sources read [S6].

## Sources

- [S1] CNX Software, "Arm Ethos-U85 NPU delivers up to 4 TOPS for edge AI applications in Cortex-M7 to Cortex-A520 SoCs", 2024-04-09, https://www.cnx-software.com/2024/04/09/arm-ethos-u85-npu-delivers-up-to-4-tops-for-edge-ai-applications-in-cortex-m7-to-cortex-a520-socs/ (accessed 2026-12-14)
- [S2] Ceva press release via Edge AI and Vision Alliance, NeuPro-Nano, 2024-06-24, https://www.edge-ai-vision.com/2024/06/ceva-extends-its-smart-edge-ip-leadership-adding-new-tinyml-optimized-npus-for-aiot-devices-to-enable-edge-ai-everywhere/ (accessed 2026-12-14)
- [S3] CNX Software, "Cadence Neo NPU IP scales from 8 GOPS to 80 TOPS", 2023-09-15, https://www.cnx-software.com/2023/09/15/cadence-neo-npu-ip-scales-from-8-gops-to-80-tops/ (accessed 2026-12-14)
- [S4] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597, 2021-06-14, https://arxiv.org/abs/2106.07597 (accessed 2026-12-14)
- [S5] Hackster.io, "MLCommons Releases Latest MLPerf Tiny Benchmark Results for On-Device TinyML" (v1.2, 2024), https://hackster.io/news/mlcommons-releases-latest-mlperf-tiny-benchmark-results-for-on-device-tinyml-3f820ae12aae (accessed 2026-12-14)
- [S6] Project file `docs/competition/competitors.md`, revision r1 (2026-12-14).
- [S7] Project file `docs/business/workload-catalogue.md`, revision r1 (2026-12-14): WL-01, WL-13 and WL-15 targets.

## Assumptions

- [A1] Normalized = 256 MACs × 2 ops per MAC × 1 GHz, the clock S1 quotes; same derivation as competitors.md.
- [A2] Normalized = 256 MACs × 2 ops per MAC × 1.25 GHz, the 7 nm clock S3 quotes; optimistic.
- [A3] Targets from the workload catalogue, not measurements.
- [A5] Units outside the vocabulary: "TOPS at 256 MACs" is dense INT8 peak scaled to a 256-MAC configuration; "% better" and "% memory reduction (up to)" are the vendor's relative claims; "x inferences/s/W" is a ratio to the vendor's previous generation.
- [A4] Our 256-MAC matrix engine at 1 GHz in the partner's node, sized in S1 for the 10 tokens/s decode target of WL-13 and the always-on budget; a target, not a measurement.
