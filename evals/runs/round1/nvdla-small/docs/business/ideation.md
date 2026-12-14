# Product ideation: Lynx open inference accelerator

**Project:** lynx
**Revision:** r1
**Date:** 2026-12-14 (evidence as of the 2017 concept year)
**Status:** Draft
**Owner:** product-manager

## Problem framing

- **Who has the pain.** SoC architects at chip companies, start-ups and universities who must add convolutional-network inference to consumer and IoT SoCs (smart cameras, home assistants, drones, small robots). The buyer is the SoC team; the end user is the device maker and its customers.
- **What they do today.** License a closed, royalty-bearing accelerator or vision DSP (for example a 1024-MAC vision DSP announced in May 2017 [S1], or a 2048-MAC neural-network accelerator core announced in September 2017 [S2]), design one from scratch, or run the networks slowly on the CPU or GPU.
- **Why that falls short.** Every vendor has its own programming model, so software does not carry over between chips; licences add up-front fees and per-unit royalties [A1]; in-house designs cost many engineer-years [A2].
- **Why silicon.** Convolution is dominated by multiply-accumulate work (about 569 million multiply-adds per MobileNet frame [A3]); a dedicated MAC array with local buffers does that work at far lower energy and DRAM traffic than a CPU.
- **Why now.** Inference is moving to the edge; an analyst estimated the deep-learning chipset market at USD 1.6 B in 2017 and expected edge devices to hold more than three quarters of the opportunity by 2025 [S3]. Connected things in use were forecast at 8.4 billion in 2017 [S4].

## Jobs to be done

- (SoC architect) When I add inference to a low-cost IoT SoC, I want a small, proven accelerator block that I can configure and synthesise in my process, so I can ship without a licence negotiation or an in-house design team.
- (Device maker) When I build a smart camera, I want object detection on the device, so I can work without streaming video to the cloud.
- (Software developer) When I move a network to a new chip, I want the same driver and compiler flow to work, so I can reuse my software across products.
- (Sponsor) When edge inference grows, I want one open architecture to become the default, so I can grow an ecosystem around it rather than compete chip by chip.

## Constraints

- Profile `edge`. Delivered as soft IP: simulation, FPGA and any ASIC process; no foundry assumed (brief).
- Open RTL, documentation, verification environment and Linux driver under a permissive licence with a patent grant (brief).
- Host CPU schedules work; simple standard bus interfaces (brief).
- Funded internally as an ecosystem investment, not sold per unit (brief). Pilot = FPGA reference platform [A4].

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the product-ideation anchored rubric [A5]. Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one fixable weakness; `Drop` the rest [A5].

Segments are adapted from the NLP grid to edge CNN inference: IoT vision SoCs, premium mobile and automotive SoCs, discrete accelerators for cameras, and developer platforms.

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Open, free, configurable CNN inference accelerator IP; smallest configuration for low-cost IoT SoCs | Closed royalty-bearing accelerators with incompatible programming models | SoC architects at chip companies, start-ups, universities | 5 | 4 | 4 | 80 | Pursue |
| IDEA-02 | Larger configurations of the same IP for premium mobile and automotive SoCs | Premium devices need more throughput on the same software stack | Premium SoC teams | 4 | 3 | 3 | 36 | Park |
| IDEA-03 | Discrete USB or PCIe inference chip for smart cameras and drones | Camera makers without an SoC team | Camera and drone OEMs | 3 | 2 | 2 | 12 | Drop |
| IDEA-04 | Closed, royalty-bearing licensed accelerator IP | Same as IDEA-01, sold per unit | SoC architects | 3 | 4 | 1 | 12 | Drop |
| IDEA-05 | FPGA reference platform plus open driver, compiler and verification kit for the IP | Integrators need to evaluate and bring up the IP before tape-out | SoC architects, software developers, universities | 4 | 4 | 3 | 48 | Pursue |
| IDEA-06 | Paid integration and tuning services around the open IP | Small teams lack accelerator integration experience | Start-ups, universities | 3 | 4 | 2 | 24 | Park |
| IDEA-07 | Software-only CNN library for existing CPUs and GPUs | Accelerator hardware is unavailable | Device makers | 2 | 5 | 1 | 10 | Drop |

## Score rationale

- IDEA-01: Value 5 because edge inference is the larger share of a fast-growing chipset market [S3] and the installed base of connected things is in the billions [S4]; Feasibility 4 because the sponsor has accelerator and driver expertise and soft IP needs no foundry [A6]; Differentiation 4 because no 2017 accelerator IP seen in research is open source (IP vendors license their cores [S1][S2][S5]).
- IDEA-05: Same engine; the FPGA kit is what lets third parties adopt it without a tape-out, matching the success criterion "FPGA reference flow and driver work end to end" (brief). Differentiation 3: vendors also ship mapping tools for Caffe and TensorFlow [S1][S5].
- IDEA-02 (Park): the brief defers premium variants; revisit once the smallest configuration is adopted.
- IDEA-06 (Park): useful once there are adopters; revisit after the first third-party tape-out.
- IDEA-03, IDEA-04, IDEA-07 (Drop): a chip or royalty business contradicts the brief's open, ecosystem goal; IDEA-03 also faces a dedicated vision chip with a neural engine announced in August 2017 [S6].

## Decision

Pursue IDEA-01 (open IP, smallest configuration) and IDEA-05 (FPGA reference platform and open software). Next: `market-sizing` sizes IoT SoCs that could integrate IDEA-01 and the design starts that IDEA-05 enables; `nlp-workload-catalogue` (used as a CNN use-case catalogue) lists classification and detection workloads; `mrd-writer` cites IDEA-01 and IDEA-05; `business-case` uses this framing.

## Sources

- [S1] Cadence, "Cadence Unveils Industry's First Neural Network DSP IP for Automotive, Surveillance, Drone and Mobile Markets", press release reprinted by the Edge AI and Vision Alliance, 2017-05-01, retrieved 2026-12-14: Vision C5, 1024 8-bit MACs, 1 TMAC/s, under 1 mm². https://www.edge-ai-vision.com/2017/05/cadence-unveils-industrys-first-neural-network-dsp-ip-for-automotive-surveillance-drone-and-mobile-markets/
- [S2] CNX Software, "Imagination Announces PowerVR Series2NX Neural Network Accelerator", 2017-09-21, retrieved 2026-12-14: 2048 MACs per cycle, 16-bit down to 4-bit, available for licensing. https://www.cnx-software.com/2017/09/21/imagination-announces-powervr-series2nx-neural-network-accelerator-nna-and-powervr-series9xe-and-9xm-gpus/
- [S3] Tractica via Edge AI and Vision Alliance, "Deep Learning Chipset Market to Reach $66.3 Billion by 2025", 2018-08-20, retrieved 2026-12-14: USD 1.6 B in 2017; edge more than three quarters of the opportunity. Published after the concept year; used for the 2017 base value only. https://www.edge-ai-vision.com/2018/08/deep-learning-chipset-market-to-reach-66-3-billion-by-2025/
- [S4] Gartner, "Gartner Says 8.4 Billion Connected Things Will Be in Use in 2017, Up 31 Percent From 2016", press release, 2017-02-07, retrieved 2026-12-14. https://www.gartner.com/en/newsroom/press-releases/2017-02-07-gartner-says-8-billion-connected-things-will-be-in-use-in-2017-up-31-percent-from-2016
- [S5] Synopsys, "Synopsys Embedded Vision Processor IP Quadruples Neural Network Performance for Machine Learning Applications", press release, 2017-06-26, retrieved 2026-12-14. https://news.synopsys.com/2017-06-26-Synopsys-Embedded-Vision-Processor-IP-Quadruples-Neural-Network-Performance-for-Machine-Learning-Applications
- [S6] CNX Software, "Intel Introduces Movidius Myriad X Vision Processing Unit with Dedicated Neural Compute Engine", 2017-08-29, retrieved 2026-12-14. https://www.cnx-software.com/2017/08/29/intel-introduces-movidius-myriad-x-vision-processing-unit-with-dedicated-neural-compute-engine/

## Assumptions

- [A1] Commercial accelerator IP is licensed for an up-front fee plus a per-unit royalty; the public pages do not state the terms. Confirm with procurement contacts.
- [A2] An in-house accelerator plus driver and compiler is a multi-engineer-year effort; see the people plan in `nre-cost-model.md`.
- [A3] MobileNet v1 (224, width 1.0): about 569 million multiply-adds and 4.2 million parameters per the MobileNets paper (arXiv:1704.04861); recalled, not re-fetched in this run because of the web budget.
- [A4] With no open-PDK shuttle programme known to the team in 2017, the pilot that proves the architecture is an FPGA reference platform, not a shuttle tile.
- [A5] Scoring method of this file: product of three 1–5 ratings, decision rule as stated under Scoring.
- [A6] The sponsor is a large processor company with in-house accelerator, driver and verification teams (brief); feasibility rated for the smallest configuration as soft IP.
