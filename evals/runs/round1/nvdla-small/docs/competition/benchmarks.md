# Benchmarks: Lynx open inference accelerator

Project: lynx · Segment: edge CNN inference IP for low-cost IoT SoCs · Revision: r1 · Date: 2026-12-14 (claims as of the concept year in the brief) · Owner: competitive-analyst

## Method

- Each row keeps the raw Result and Unit as the source gives them; Normalized puts the result on a peak-compute basis (TOPS, 2 operations per MAC [A2]) or stays `n/a`.
- No industry inference benchmark with run rules existed in 2017 [A1], so no competitor result sits on the project basis (frames per second on a named network at batch 1). Every competitor row is a vendor claim.
- Confidence: Medium = vendor claim without full conditions; Low = third party or a bound; lowered one level when Normalized combines figures measured under different conditions.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| This project's basis, classification | MobileNet v1 and ResNet-50 (WL-01, WL-03) | 224x224x3 image in, 1000-class vector out | INT8 | >= 99% of FP32 top-1 (WL-02, WL-04) | SingleStream, batch 1; frames/s | WL-01, WL-03 |
| This project's basis, detection | Tiny YOLOv2 (WL-05) | 416x416x3 image in, 13x13x125 grid out | INT8 | >= 98% of FP32 mAP (WL-06) | SingleStream, batch 1; frames/s | WL-05 |
| Peak-compute basis | none (vendor peak claims) | n/a | as claimed | none | peak TOPS at 2 operations per MAC | [A2] |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-cadence-vision-c5 | Vendor claim: peak MAC throughput | n/a | INT8 | n/a | 1 | TMAC/s | 2.0 [A2] | TOPS | [S1] | Medium |
| BM-02 | COMP-cadence-vision-c5 | Vendor claim: speed-up versus commercial GPUs | AlexNet | n/a | n/a | 6 | ratio | n/a | n/a | [S1] | Low |
| BM-03 | COMP-cadence-vision-c5 | Vendor claim: speed-up versus commercial GPUs | Inception V3 | n/a | n/a | 9 | ratio | n/a | n/a | [S1] | Low |
| BM-04 | COMP-synopsys-ev6x-cnn-engine | Vendor claim: peak MAC throughput, 16 nm typical | n/a | 12-bit | n/a | 4.5 | TMAC/s | 9.0 [A2] | TOPS | [S2] | Medium |
| BM-05 | COMP-synopsys-ev6x-cnn-engine | Vendor claim: MAC efficiency, 16 nm worst case | n/a | 12-bit | n/a | 2000 | GMAC/s/W | 4.0 [A3] | TOPS/W | [S2] | Medium |
| BM-06 | COMP-imagination-powervr-series2nx | Vendor claim: MACs per cycle per core | n/a | 8-bit | n/a | 2048 | MACs/cycle | n/a | n/a | [S3] | Low |
| BM-07 | COMP-intel-myriad-x | Vendor claim: DNN inference throughput | n/a | floating point | n/a | >1 | TOPS | n/a | n/a | [S4] | Low |
| BM-08 | OURS | Target: ResNet-50 frame rate (WL-03) | ResNet-50 | INT8 | SingleStream | 5 | inferences/s | n/a | n/a | [S5] | Low |
| BM-09 | OURS | Target: MobileNet v1 energy (WL-07) | MobileNet v1 | INT8 | SingleStream | 300 | samples/J | n/a | n/a | [S5] | Low |

## Not comparable yet

- BM-01 to BM-07 are peak or relative claims with no network, batch or frame rate on the project basis; none can be compared with BM-08 or BM-09 [S1][S2][S3][S4].
- BM-02 and BM-03 compare with unnamed GPUs, so they have no absolute value [S1].
- BM-04 and BM-05 come from different conditions (typical versus worst case) and cannot be divided into a single efficiency at one operating point [S2].
- BM-06 gives MACs per cycle without a clock, so no peak TOPS [S3]; BM-07 is a lower bound in floating point [S4].
- The smallest configuration targets about 19.3 GMAC/s sustained (workload catalogue sizing), two orders of magnitude below the largest competitor configurations; competitors' smallest configurations are not published [S5].

## Sources

- [S1] Cadence Vision C5 press release, 2017-05-01, https://www.edge-ai-vision.com/2017/05/cadence-unveils-industrys-first-neural-network-dsp-ip-for-automotive-surveillance-drone-and-mobile-markets/ (accessed 2026-12-14)
- [S2] Synopsys EV6x press release, 2017-06-26, https://news.synopsys.com/2017-06-26-Synopsys-Embedded-Vision-Processor-IP-Quadruples-Neural-Network-Performance-for-Machine-Learning-Applications (accessed 2026-12-14)
- [S3] CNX Software on PowerVR Series2NX, 2017-09-21, https://www.cnx-software.com/2017/09/21/imagination-announces-powervr-series2nx-neural-network-accelerator-nna-and-powervr-series9xe-and-9xm-gpus/ (accessed 2026-12-14)
- [S4] CNX Software on Myriad X, 2017-08-29, https://www.cnx-software.com/2017/08/29/intel-introduces-movidius-myriad-x-vision-processing-unit-with-dedicated-neural-compute-engine/ (accessed 2026-12-14)
- [S5] Project file `docs/business/workload-catalogue.md`, revision r1: WL-03 and WL-07 targets and the sizing check.

## Assumptions

- [A1] MLPerf Inference started after the concept year; recalled, not verified in this run.
- [A2] Normalized = TMAC/s × 2 operations per MAC; peak, not sustained.
- [A3] Normalized = 2,000 GMAC/s/W × 2 operations per MAC ÷ 1,000 = 4.0 TOPS/W at 16 nm worst case [S2].
- [A4] Units outside the normalize.py vocabulary, defined here: TMAC/s = 10^12 multiply-accumulates per second; GMAC/s/W = 10^9 multiply-accumulates per second per watt; MACs/cycle = multiply-accumulate units working each clock cycle.
