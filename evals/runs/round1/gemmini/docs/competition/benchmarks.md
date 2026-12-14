# Benchmarks: Heron accelerator generator

Project: heron · Segment: open and research DNN accelerators for SoC research (as of the concept year) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Method

- Each row keeps the raw Result and Unit as the source gives them; Normalized puts the result on the basis below or stays `n/a`.
- Bounds keep their sign: "almost 400 frames/s" is written `<400` [S2].
- The project's buyer metric (end-to-end speedup over the host core, WL-01) has no competitor equivalent, because no competitor reports a host-relative speedup inside an SoC; efficiency is compared as frames/s per watt on ResNet-50 at INT8 where possible.
- Confidence: the source's confidence, lowered one level when Normalized combines figures measured under different conditions.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Project basis A: efficiency | ResNet-50 (WL-01 model) | 224x224 image in, 1000 scores out | INT8 | within 1.0 point of FP32 (WL-02) | single image at a time; inferences/s and inferences/s per watt | WL-01, WL-02 |
| Project basis B: system speedup | ResNet-50 under Linux on the SoC | as WL-01 | INT8 | as WL-02 | end-to-end speedup over the host core | WL-01, WL-08 |
| MLPerf Inference v0.5 (2019) | suite tasks not confirmed in this run | n/a | as submitted | per suite | SingleStream, MultiStream, Server, Offline | [S5] |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-nvidia-nvdla-2048-mac | Vendor estimate table | ResNet-50 | INT8 | n/a | 269 | inferences/s | 924 [A1] | inferences/s/W | [S1] | Medium |
| BM-02 | COMP-nvidia-nvdla-32-mac | Vendor estimate table | ResNet-50 | INT8 | n/a | 3.6 | inferences/s | 212 [A1] | inferences/s/W | [S1] | Medium |
| BM-03 | COMP-google-edge-tpu | Vendor claim | MobileNet v2 | INT8 | n/a | <400 | inferences/s | <200 [A2] | inferences/s/W | [S2] | Low |
| BM-04 | COMP-mit-eyeriss | Measured silicon, project page | AlexNet convolution layers | n/a | n/a | 35 | inferences/s | 126 [A3] | inferences/s/W | [S3] | Medium |
| BM-05 | OURS | Target from WL-01 | ResNet-50 | INT8 | n/a | 100 | x speedup over host | n/a | n/a | [S4] | Low |

## Not comparable yet

- BM-03 uses MobileNet v2, not ResNet-50, and divides a frame rate by a power figure of unstated basis [S2]; it sits outside basis A.
- BM-04 uses AlexNet convolution layers only, with precision not stated on the page read [S3]; outside basis A.
- BM-05 is our target on basis B; no competitor reports a host-relative end-to-end speedup inside an SoC with an OS, so basis B has a single row.
- COMP-apache-vta and COMP-arm-ethos-n77 have no benchmark result in the sources read.

## Sources

- [S1] NVIDIA, "NVDLA Primer", http://nvdla.org/primer.html (accessed 2026-12-14): ResNet-50 INT8 at 1 GHz; 2048 MACs 269 frames/s at 291 mW average (16 nm); 32 MACs 3.6 frames/s at 17 mW average.
- [S2] Google Coral, "USB Accelerator datasheet", version 1.4, August 2020, https://coral.ai/static/files/Coral-USB-Accelerator-datasheet.pdf (accessed 2026-12-14): almost 400 frames/s on MobileNet v2; 2 W.
- [S3] MIT, "Eyeriss project page", https://eyeriss.mit.edu/ (accessed 2026-12-14): AlexNet convolutions at 35 frames/s and 278 mW.
- [S4] Project file `docs/business/workload-catalogue.md`, revision r1: WL-01 target of at least 100x end-to-end speedup.
- [S5] V. J. Reddi et al., "MLPerf Inference Benchmark", arXiv:1911.02549, 2019-11-06, https://arxiv.org/abs/1911.02549 (accessed 2026-12-14).

## Assumptions

- [A1] Normalized = frames/s ÷ the primer's average power for the same configuration at 16 nm (269 ÷ 0.291 and 3.6 ÷ 0.017) [S1]; both are estimates from one table, so confidence stays Medium.
- [A2] Normalized = 400 ÷ 2 W as an upper bound; the power basis is not stated, so the row drops to Low [S2].
- [A4] Unit `x speedup over host` (BM-05) is the WL-01 metric: host-only runtime divided by accelerated runtime; one inference is one image (frame).
- [A3] Normalized = 35 ÷ 0.278 W, chip power during AlexNet convolutions [S3].
