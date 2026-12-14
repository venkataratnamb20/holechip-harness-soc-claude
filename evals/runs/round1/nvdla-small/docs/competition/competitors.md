# Competitors: Lynx open inference accelerator

Project: lynx · Segment: edge CNN inference IP for low-cost IoT SoCs (MRD) · Revision: r1 · Date: 2026-12-14 (products as of the concept year in the brief) · Owner: competitive-analyst

## Method

- One row per product (one IP configuration or one silicon SKU) that sold into edge CNN inference in the concept year; later announcements are excluded.
- Numbers are copied as the source states them, in normalised units: TOPS (dense, at the precision named first in Precision), W, MB. Unknown values are `n/a`.
- MAC-per-second claims are converted to TOPS at 2 operations per MAC [A1]; the conversion carries an `[A#]` tag.
- Confidence: `High` = datasheet with conditions; `Medium` = vendor press release without full conditions; `Low` = third-party report, bound, or a row whose key cells are mostly missing.
- The brief's product is IP; a discrete chip is kept as a substitute that bounds the opportunity.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-cadence-vision-c5 | Cadence | Vision C5 | Edge IP (neural-network DSP) | n/a | 2.0 [A1] | INT8; INT16 (512 MACs/cycle) | n/a | n/a | n/a | n/a | Mapper for Caffe and TensorFlow networks | [S1] | Medium |
| COMP-synopsys-ev6x-cnn-engine | Synopsys | EV6x CNN engine | Edge IP (vision processor with CNN engine; figures are for the largest configuration) | 16 nm FinFET (stated for the throughput claim) | 9.0 [A2] | 12-bit CNN engine; 8-bit networks supported | n/a | 4.0 [A3] | n/a; coefficient and feature-map compression | n/a | MetaWare EV toolkit; CNN mapping from Caffe and TensorFlow | [S2] | Medium |
| COMP-imagination-powervr-series2nx | Imagination | PowerVR Series2NX | Edge IP (neural-network accelerator) | n/a | n/a | 16-bit down to 4-bit; 2048 MACs/cycle per core | n/a | n/a | n/a | n/a | n/a | [S3] | Low |
| COMP-intel-myriad-x | Intel | Myriad X | Edge vision chip | n/a | 1 [S4] | floating point, width not stated in the source | n/a | n/a | 2.5 MB on-chip; 4 Gbit LPDDR4 in package (MA2485) | PCIe Gen 3; USB 3.1; 16 MIPI lanes | n/a | [S4] | Low |

## Gaps and conflicts

- COMP-cadence-vision-c5: the release gives 1024 8-bit MACs, 1 TMAC/s and "less than 1 mm²" but no process, clock or power [S1]; Peak TOPS is derived [A1]. Area has no column here; it is used in the scorecard.
- COMP-synopsys-ev6x-cnn-engine: "up to 4.5 TeraMACs per second" on 16 nm typical conditions and "up to 2,000 GMACs/sec/W" on 16 nm worst-case conditions [S2]; the two figures are not measured together, and the MAC count per configuration is not stated.
- COMP-imagination-powervr-series2nx: the page gives 2048 MACs per cycle and claims of "twice the performance and half the bandwidth of nearest competitor" with no clock, TOPS or power, so Peak TOPS stays `n/a` [S3]. Third-party report, so Low.
- COMP-intel-myriad-x: "over 1 trillion operations per second" of DNN inference is a lower bound based on peak floating-point throughput [S4]; recorded as 1 TOPS with Low confidence. Power and process not stated in the source.
- Not included: Arm's machine-learning IP and CEVA's neural-network IP were not announced with figures before the end of 2017 as far as this run found [A4]; Huawei and Apple phone NPUs of 2017 are not sold as IP or chips to third parties [A4].

## Sources

- [S1] Cadence, "Cadence Unveils Industry's First Neural Network DSP IP for Automotive, Surveillance, Drone and Mobile Markets", press release via Edge AI and Vision Alliance, 2017-05-01, https://www.edge-ai-vision.com/2017/05/cadence-unveils-industrys-first-neural-network-dsp-ip-for-automotive-surveillance-drone-and-mobile-markets/ (accessed 2026-12-14)
- [S2] Synopsys, "Synopsys Embedded Vision Processor IP Quadruples Neural Network Performance for Machine Learning Applications", press release, 2017-06-26, https://news.synopsys.com/2017-06-26-Synopsys-Embedded-Vision-Processor-IP-Quadruples-Neural-Network-Performance-for-Machine-Learning-Applications (accessed 2026-12-14)
- [S3] CNX Software, "Imagination Announces PowerVR Series2NX Neural Network Accelerator (NNA) and PowerVR Series9XE and 9XM GPUs", 2017-09-21, https://www.cnx-software.com/2017/09/21/imagination-announces-powervr-series2nx-neural-network-accelerator-nna-and-powervr-series9xe-and-9xm-gpus/ (accessed 2026-12-14)
- [S4] CNX Software, "Intel Introduces Movidius Myriad X Vision Processing Unit with Dedicated Neural Compute Engine", 2017-08-29, https://www.cnx-software.com/2017/08/29/intel-introduces-movidius-myriad-x-vision-processing-unit-with-dedicated-neural-compute-engine/ (accessed 2026-12-14)

## Assumptions

- [A1] Peak TOPS = 1 TMAC/s [S1] × 2 operations per MAC = 2.0 TOPS at INT8.
- [A2] Peak TOPS = 4.5 TMAC/s [S2] × 2 operations per MAC = 9.0 TOPS, largest configuration, 16 nm typical conditions.
- [A3] TOPS/W = 2,000 GMAC/s/W [S2] × 2 operations per MAC = 4.0 TOPS/W, 16 nm worst-case conditions; not measured with the A2 throughput.
- [A4] Scope judgement of this run: product announcements were checked only inside the web budget; later IP (2018 onwards) is excluded by the concept-year rule.
