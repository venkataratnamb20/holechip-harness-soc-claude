# Market requirements document: Wren open NPU

**Project:** coral-npu
**Revision:** r2
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2025)
**Status:** Draft
**Owner:** product-manager

## Product vision

An open, royalty-free NPU on the RISC-V standard that lets wearable, hearable and IoT SoC vendors run always-on audio, vision and sensing models and small transformers within a small battery's budget, with one compiler path from the main ML frameworks (IDEA-01), and a developer kit that lets anyone try it (IDEA-06).

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Wearable SoCs with open NPU IP | IDEA-01 | SoC architect at a wearable or hearable chip vendor | Energy per inference, area, licence terms, standard ISA and bus, compiler maturity, security |
| Developer kits | IDEA-06 | ML developer deploying models across devices | Framework import without hand-tuning, model zoo, board cost |

## Use cases

- Always-on keyword and sound spotting in earbuds (WL-01, WL-02).
- Always-on visual wake words and person detection in glasses and watches (WL-03 to WL-05).
- Sensor anomaly detection for health and IoT sensing (WL-06, WL-07).
- Short on-device assistant replies on a watch (WL-08 to WL-11).
- Live captions on hearables (WL-12, WL-13).
- Pilot bring-up of the engine (WL-14).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Detect keywords and sounds continuously within the energy budget of an earbud | Wearable SoCs with open NPU IP | Must | WL-01, WL-02, IDEA-01, COMP-syntiant-ndp120 |
| MR-002 | Detect people and scenes continuously within the energy budget of glasses and watches | Wearable SoCs with open NPU IP | Must | WL-03, WL-04, WL-05 |
| MR-003 | Run small transformer models on the device without falling back to the host or the cloud | Wearable SoCs with open NPU IP | Must | WL-08, WL-12, [S2], COMP-arm-ethos-u85 |
| MR-004 | Reply to short assistant prompts on a watch at a readable speed | Wearable SoCs with open NPU IP | Should | WL-08, WL-09, WL-10 |
| MR-005 | Keep model quality close to the full-precision model after quantisation | All | Must | WL-02, WL-05, WL-07, WL-11 |
| MR-006 | Program the NPU in plain C on a standard instruction set with a simple run-to-completion model | All | Must | IDEA-01, [S3] |
| MR-007 | Compile models from the mainstream training frameworks without hand-tuning per chip | All | Must | IDEA-01, [S4] |
| MR-008 | Use the NPU design without royalties under an open-source licence | Wearable SoCs with open NPU IP | Must | IDEA-01, COMP-arm-ethos-u85, COMP-ceva-neupro-nano-npn64 |
| MR-009 | Integrate the NPU into a partner SoC at a modern process node as synthesizable IP on a standard on-chip bus | Wearable SoCs with open NPU IP | Must | IDEA-01 |
| MR-010 | Keep personal data and the NPU's software isolated and memory-safe on the device | All | Should | IDEA-01 |
| MR-011 | Scale the NPU to larger configurations without changing the programming model | Wearable SoCs with open NPU IP | Should | IDEA-01 |
| MR-012 | Transcribe speech on hearables faster than real time | Wearable SoCs with open NPU IP | Should | WL-12, WL-13 |
| MR-013 | Detect anomalies in sensor streams for health and IoT sensing | Wearable SoCs with open NPU IP | Could | WL-06, WL-07 |
| MR-014 | Report results on a public benchmark that buyers of this device class already use | All | Should | WL-01, WL-03, [S1], COMP-syntiant-ndp120 |
| MR-015 | Evaluate the NPU on real hardware before committing an SoC design | Developer kits | Should | IDEA-06, WL-14 |
| MR-016 | Process camera frames fast enough for glasses vision features, not only wake-up detection | Wearable SoCs with open NPU IP | Should | WL-03, COMP-stmicroelectronics-stm32n6-neural-art |
| MR-017 | Store models compactly with sub-8-bit weights so larger models fit local memory | Wearable SoCs with open NPU IP | Could | WL-08, COMP-ceva-neupro-nano-npn64 |

## Differentiators

- Openness and licence terms: the only royalty-free, open design in the scorecard; leads COMP-arm-ethos-u85 and COMP-ceva-neupro-nano-npn64 (licensed IP) by 9 points [S6] (scorecard, Openness criterion; MR-008).
- Standard RISC-V ISA programmed in plain C with one open compiler path: leads COMP-arm-ethos-u85 by 1 point [S6] on the Software criterion; marginal, holds only if MR-007 importer coverage is met (scorecard; MR-006, MR-007).
- Security and memory safety as a requirement: leads every competitor by 4 points [S6], none of which states it at this class (scorecard, Security criterion; MR-010).
- Always-on energy per inference: leads by 4 points [S6] on targets only (WL-01 target against COMP-syntiant-ndp120's audited result BM-02); conditional on the S4 energy model, not an external claim until then (scorecard, Energy criterion).

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- The pilot test die on IHP SG13G2 proves the engine bit-exact on WL-14; it does not meet the production energy needs above (ADR-0001).
- Production silicon is built by partners at modern nodes; the sponsor ships IP, compiler and kits.

## Out of scope

- Training; datacenter and client-PC inference; models far beyond the 270-million-parameter class [S2]; text and speech translation in this generation (IDEA-03 parked).

## Questions for S2

- Open or royalty-free competitors: none found among the products read; all are licensed IP or proprietary devices (answered, competitors.md).
- Published energy on MLPerf Tiny: one audited keyword-spotting result, 35.29 uJ to 49.59 uJ system level (answered, benchmarks.md BM-01, BM-02) [S5].
- Transformer support at this class: stated by COMP-arm-ethos-u85 and COMP-ceva-neupro-nano-npn64 without results (carried into S3 as an open item).

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the workload catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed with scorecard evidence; COMP- evidence added; MR-016 and MR-017 added |

## Sources

- [S1] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597v4, 2021-08-24: keyword spotting, visual wake words, image classification and anomaly detection tasks with energy per inference. https://arxiv.org/pdf/2106.07597
- [S2] Google Developers Blog, "Introducing Gemma 3 270M", 2025-08-14 (stored copy retrieved 2026-12-12): 270 million parameters, INT4 checkpoints. https://developers.googleblog.com/en/introducing-gemma-3-270m/
- [S3] HPCwire (RISC-V International release), "RISC-V International Ratifies 15 New Specifications", December 2021: the vector extension among them. https://www.hpcwire.com/off-the-wire/risc-v-international-ratifies-15-new-specifications/
- [S4] IREE project documentation index (opensecura mirror revision), read 2026-12-14: MLIR-based compiler importing TensorFlow, TensorFlow Lite and JAX. https://opensecura.googlesource.com/3p/openxla/iree/+/ec9d9f133a98c894258c085bfffcd724abd7234b/docs/website/docs/index.md

- [S5] Project file `docs/competition/benchmarks.md`, revision r1: BM-01 and BM-02.
- [S6] Project file `docs/competition/scorecard.md`, revision r1: gap table from scorecard.py gaps.

## Assumptions

None in this revision.
