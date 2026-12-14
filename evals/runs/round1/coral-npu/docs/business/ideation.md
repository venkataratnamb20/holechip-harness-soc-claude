# Product ideation: Wren open NPU

**Project:** coral-npu
**Revision:** r1
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2025)
**Status:** Draft
**Owner:** product-manager

## Problem framing

- **Who has the pain.** End users of earbuds, smartwatches, AR glasses and small IoT sensors want ambient features (wake words, scene and person detection, health sensing, small assistants) that run all day on device. The buyer is the SoC vendor that builds the device processor; the second customer is the ML developer who must deploy models onto that SoC.
- **What they do today.** Each device family ships a proprietary NPU with its own compiler and operator set, so models are re-optimised per chip, or they fall back to a microcontroller core or the phone or cloud.
- **Why that falls short.** Energy per inference is the binding constraint: the wearable market is large, 538 million units shipped in 2024 [S1], but its batteries are small, so always-on work must fit a budget of a few milliwatts [A1]. Fragmented NPUs multiply porting cost, and sending personal sensor data off-device weakens user trust.
- **Why silicon.** A microcontroller core alone cannot run vision and transformer models within the always-on budget; a dedicated matrix and vector datapath next to the core cuts energy per operation [A2]. An open, standards-based IP block removes the per-chip compiler fork.
- **Why us, why now.** The RISC-V vector extension is ratified [S2], open MLIR-based compilers import the main frameworks [S3], and small transformer models now target on-device use [S4]. The sponsor is the research arm of a large company that can fund a royalty-free release.

## Jobs to be done

- (end user) When I wear my earbuds all day, I want them to recognise my voice commands and sounds instantly, so I can control them hands-free without draining the battery.
- (end user) When I wear smart glasses, I want them to notice relevant scenes and people privately on the device, so I can get help without streaming video to the cloud.
- (SoC vendor, buyer) When I plan my next wearable SoC, I want a proven, royalty-free NPU block on a standard ISA and bus, so I can add ML features without licence fees or a custom compiler.
- (ML developer) When I train a model in a mainstream framework, I want it to compile for every partner chip without hand-tuning, so I can ship once across device families.

## Constraints

- Profile `edge`; product form is synthesizable IP released under a royalty-free open-source licence (brief). Production silicon comes through partners at modern nodes; the harness pilot is an open-PDK test die on IHP SG13G2 [A3].
- Programmable in plain C on standard RISC-V with run-to-completion execution (brief); compiler path through open compiler infrastructure (brief).
- Always-on energy budget for ML in a wearable: a few milliwatts average [A1].

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the anchored rubric of the product-ideation skill [A4]. Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one fixable weakness; `Drop` the rest [A4].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Royalty-free open RISC-V NPU IP for wearable, hearable and IoT SoCs covering audio, vision, sensing and small transformers | Proprietary NPUs fragment compilers and always-on ML exceeds wearable energy budgets | Wearable and IoT SoC vendors | 5 | 4 | 4 | 80 | Pursue |
| IDEA-02 | Always-on visual wake and person-detection NPU IP for AR glasses | Camera sensing drains glasses batteries when done on the application processor | AR glasses SoC vendors | 4 | 4 | 3 | 48 | Drop |
| IDEA-03 | Hearable speech recognition and translation NPU running a Whisper-class model | Speech and translation need a phone or cloud link today | Hearable SoC vendors | 4 | 2 | 3 | 24 | Park |
| IDEA-04 | On-device small language model assistant engine for smartwatches | Assistant queries leave the device and lag | Smartwatch SoC vendors | 4 | 2 | 3 | 24 | Park |
| IDEA-05 | Keyword plus intent embedded NLP engine for IoT sensors | Fixed keyword spotting cannot parse free-form commands | IoT sensor makers | 2 | 5 | 2 | 20 | Drop |
| IDEA-06 | Reference developer kit (FPGA image, open-PDK test die, compiler and model zoo) sold at cost with design services | Developers cannot evaluate a new NPU without hardware | ML developers and SoC evaluation teams | 3 | 5 | 3 | 45 | Pursue |
| IDEA-07 | Royalty-bearing proprietary NPU IP licence | Same as IDEA-01 | Wearable SoC vendors | 3 | 4 | 1 | 12 | Drop |

## Score rationale

- IDEA-01 (Pursue): Value 5 because the wearable base is large [S1] and every SoC vendor in it needs an NPU path; Feasibility 4 because a RISC-V core, vector unit and matrix datapath are buildable with open IP and the pilot can prove the core engine [A3]; Differentiation 4 because no incumbent ships an open, royalty-free NPU on a standard ISA with one compiler path [A5]. S2 confirms Differentiation with `COMP-` evidence.
- IDEA-06 (Pursue): the developer kit is the adoption vehicle for IDEA-01, not a revenue engine; Feasibility 5 because it reuses IDEA-01 RTL on an FPGA and the pilot die [A3].
- IDEA-03 and IDEA-04 (Park): Feasibility 2 because Whisper-class and 270M-class models need external memory bandwidth and energy beyond the always-on budget [A1][S4]. Revisit when S2 shows a wearable NPU running them within budget; IDEA-01 keeps them as `Should` workloads.
- IDEA-02 (Drop): dominated by IDEA-01, which covers the same vision workloads.
- IDEA-05 (Drop): crowded segment of fixed-function keyword engines [A5].
- IDEA-07 (Drop): contradicts the brief's royalty-free constraint.

## Decision

Pursue IDEA-01 (the open NPU IP) and IDEA-06 (its developer kit and test die). Next: `market-sizing` sizes wearable SoC adoption and the kit; `nlp-workload-catalogue` becomes a use-case catalogue for audio, vision, sensing and small-transformer workloads; `mrd-writer` cites IDEA-01 and IDEA-06; `business-case` uses this problem framing.

## Sources

- [S1] IDC, "Wearables to Face Continued Growth While Giving Way to New Form Factors", press release, 2024-12-16, retrieved 2026-12-13 (stored copy): 538 million wearables shipped worldwide in 2024; 3.9% growth forecast for 2025; hearables up 10.3% in 2024. https://www.idc.com/resource-center/press-releases/wearables-to-face-continued-growth-while-giving-way-to-new-form-factors-according-to-idc/
- [S2] HPCwire (RISC-V International release), "RISC-V International Ratifies 15 New Specifications", December 2021; the vector extension is among them (headline and listing read 2026-12-14). https://www.hpcwire.com/off-the-wire/risc-v-international-ratifies-15-new-specifications/
- [S3] IREE project documentation (index page, revision in the opensecura mirror), read 2026-12-14: MLIR-based end-to-end compiler and runtime; imports TensorFlow, TensorFlow Lite and JAX; runtime on bare metal; CPU targets include RISC-V. https://opensecura.googlesource.com/3p/openxla/iree/+/ec9d9f133a98c894258c085bfffcd724abd7234b/docs/website/docs/index.md
- [S4] Google Developers Blog, "Introducing Gemma 3 270M", 2025-08-14, retrieved 2026-12-12 (stored copy): 270 million parameters (170 million embedding, 100 million in transformer blocks); INT4 QAT checkpoints. https://developers.googleblog.com/en/introducing-gemma-3-270m/

## Assumptions

- [A1] Always-on ML budget of a few milliwatts (taken as 1 to 5 mW average) for earbuds and watches: a small wearable battery has to last a day or more, and ML is one of several always-on loads. Team judgement; S3 sets the binding number.
- [A2] Engineering judgement that a dedicated MAC datapath is several times more energy-efficient per operation than a scalar microcontroller core; S2 checks it against competitor figures.
- [A3] The harness two-track rule: an open-PDK pilot test die on IHP SG13G2 proves the engine; partners build production silicon at modern nodes.
- [A4] Scoring method of this file: product of three 1–5 ratings; decision rule as stated under Scoring.
- [A5] Judgement from the brief and the S1 landscape scan; S2 replaces it with `COMP-` evidence.
