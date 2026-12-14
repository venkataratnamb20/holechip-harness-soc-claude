# Benchmarks: Otter open accelerator

Project: vta · Segment: open and low-cost deep-learning accelerators for research and teaching · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Method

- Each row keeps the raw Result and Unit as published; Normalized puts it on the basis below or stays `n/a`.
- No MLPerf inference round existed at the concept date [A5], so the basis is ResNet-50 image classification at INT8 and batch one, scaled to a 100 MHz clock [A1], the clock class of the target board's FPGA fabric. Clock scaling assumes throughput proportional to clock at a fixed MAC count, which favours designs limited by memory less than ours.
- Confidence: as in competitors.md, lowered one level when Normalized scales a published figure.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Vendor configuration table | ResNet-50 | 224x224 image / 1000 classes | INT8 | not stated | frames/s at 1 GHz | [S1] |
| This project's basis | ResNet-50 (WL-06), ResNet-18 (WL-01) | 224x224x3 image / 1000 classes | INT8 | WL-04 | inferences/s at 100 MHz, batch one | WL-01, WL-06 |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-nvidia-nvdla | Vendor configuration table, 256 MACs at 1 GHz, 16 nm | ResNet-50 | INT8 | n/a | 46 | inferences/s | 4.6 [A1] | inferences/s | [S1] | Low |
| BM-02 | COMP-nvidia-nvdla | Vendor configuration table, 2048 MACs at 1 GHz, 16 nm | ResNet-50 | INT8 | n/a | 269 | inferences/s | 26.9 [A1] | inferences/s | [S1] | Low |
| BM-03 | COMP-nvidia-nvdla | Vendor configuration table, 256 MACs, efficiency at average power | ResNet-50 | INT8 | n/a | 46 | inferences/s | 958 [A2] | inferences/s/W | [S1] | Low |
| BM-04 | COMP-xilinx-research-finn | Paper result on ZC706 | Binarised CIFAR-10 network | binary | n/a | 21906 | inferences/s | n/a | n/a | [S2] | Medium |
| BM-05 | COMP-xilinx-zynq-7020-cortex-a9 | Estimate: CPU-only ResNet-50 on the board | ResNet-50 | INT8 | n/a | 0.47 | inferences/s | 0.47 [A3] | inferences/s | [S3] | Low |
| BM-06 | OURS | Target: ResNet-18 latency WL-03, scaled to ResNet-50 | ResNet-50 | INT8 | n/a | 0.95 | inferences/s | 0.95 [A4] | inferences/s | [S3] | Low |

## Not comparable yet

- BM-04 uses binarised networks on CIFAR-10 with a large board [S2]; it is outside the ResNet INT8 basis.
- COMP-intel-movidius-neural-compute-stick has no throughput figure in the source read; no row.
- BM-01 to BM-03 are vendor estimates for an ASIC at 16 nm [S1]; the FPGA sample platform is not meant for performance comparison [S1].

## Sources

- [S1] NVDLA project, "NVDLA Primer", undated, https://nvdla.org/primer.html (accessed 2026-12-14): ResNet-50 INT8 at 1 GHz, 256 MACs 46 frames/s with 135 mW peak and 48 mW average; 2048 MACs 269 frames/s.
- [S2] Y. Umuroglu et al., FINN, arXiv:1612.07119v1, 2016-12-01, https://arxiv.org/abs/1612.07119v1 (accessed 2026-12-14): 21,906 CIFAR-10 classifications/s, 283 µs latency, under 25 W.
- [S3] Project file `docs/business/workload-catalogue.md`, revision r1: WL-03 target, ResNet operation counts and the CPU sizing check.

## Assumptions

- [A1] Normalized = published frames/s × (100 MHz ÷ 1 GHz): linear clock scaling at a fixed MAC count.
- [A2] Normalized = 46 inferences/s ÷ 0.048 W average power [S1] (normalize.py derive); ASIC power, not comparable with an FPGA board.
- [A3] Estimate: ResNet-50 needs about 3.8 ÷ 1.8 times the operations of ResNet-18 [S3]; with CPU-only ResNet-18 at about 1 s [S3], ResNet-50 takes about 2.1 s, so 0.47 inferences/s.
- [A4] Our WL-03 target of 500 ms per ResNet-18 image [S3] scaled by the same operation ratio gives about 1.06 s per ResNet-50 image, so about 0.95 inferences/s.
- [A5] No MLPerf inference results existed at the concept date; to be confirmed.
