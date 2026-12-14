# Benchmarks: Finch teaching SoC

Project: finch · Segment: open teaching and research microcontroller SoC platforms (as of the concept year) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Method

- Non-ML adaptation of benchmark-normalization: the basis is CoreMark/MHz for the core and power per MHz for silicon, at the stated clock and supply; two new units are declared in `## Assumptions`.
- Raw Result and Unit as published; Normalized only when the source gives both inputs.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Core efficiency | EEMBC CoreMark (WL-02) | n/a | 32-bit | valid CoreMark run | single core; CoreMark/MHz | WL-02 |
| Silicon power per clock | running workload at a stated clock and supply | n/a | 32-bit | n/a | µW per MHz at that point | [S2] |
| Area for student designs | user area or die area | n/a | n/a | n/a | mm2 | [S3] |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-openhw-cv32e20 | Vendor README, small configuration | CoreMark | RV32IMC | n/a | 2.47 | CoreMark/MHz | 2.47 [A1] | CoreMark/MHz | [S1] | Medium |
| BM-02 | COMP-openhw-cv32e20 | Vendor README, micro configuration | CoreMark | RV32EC | n/a | 0.904 | CoreMark/MHz | 0.904 [A1] | CoreMark/MHz | [S1] | Medium |
| BM-03 | COMP-epfl-x-heep | Measured silicon, HEEPocrates | not named | 32-bit | n/a | 48 | mW | 102 [A2] | uW/MHz | [S2] | Medium |
| BM-04 | COMP-epfl-x-heep | Measured silicon, HEEPocrates | not named | 32-bit | n/a | 470 | MHz | n/a | n/a | [S2] | Medium |
| BM-05 | COMP-efabless-caravel | Harness specification | n/a | n/a | n/a | 10.28 | mm2 | n/a | n/a | [S3] | Medium |
| BM-06 | OURS | Target from WL-02 | CoreMark | RV32 | n/a | 2.0 | CoreMark/MHz | 2.0 [A1] | CoreMark/MHz | [S4] | Low |

## Not comparable yet

- BM-03 and BM-04 come from a 65 nm commercial node at 1.2 V [S2]; Finch's 130 nm open-PDK figures will differ, so they bound the order of magnitude only.
- BM-05 is the user area inside the harness (2.92 mm by 3.52 mm [S3]), not a die of the student's own.
- COMP-eth-pulpissimo and COMP-tiny-tapeout-ihp have no benchmark in the sources read.

## Sources

- [S1] OpenHW Group, "CVE2 (CV32E20)" README, https://github.com/openhwgroup/cve2 (accessed 2026-12-14).
- [S2] EPFL, X-HEEP preprint arXiv:2401.05548v1, https://arxiv.org/html/2401.05548v1 (accessed 2026-12-14): 48 mW at 470 MHz and 1.2 V on HEEPocrates.
- [S3] Efabless, Caravel README, https://foss-eda-tools.googlesource.com/third_party/shuttle/sky130/mpw-002/slot-011/+/de4a4d45d3ccc4305667eadc5fcd92a52ec65a52/caravel/README.rst (accessed 2026-12-14): user area 2.92 mm by 3.52 mm.
- [S4] Project file `docs/business/workload-catalogue.md`, revision r1: WL-02 target of at least 2.0 CoreMark/MHz.

## Assumptions

- [A1] New unit CoreMark/MHz (iterations per second per MHz, CoreMark 1.0 rules); Normalized equals Result.
- [A2] New unit uW/MHz: 48 mW ÷ 470 MHz = 102 µW per MHz at 1.2 V [S2]; power and clock come from the same measurement point.
