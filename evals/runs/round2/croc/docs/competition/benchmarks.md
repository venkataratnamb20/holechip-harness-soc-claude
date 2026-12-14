# Benchmarks: Finch open teaching SoC

Project: finch · Segment: open RISC-V teaching and research SoC platforms · Revision: r1 · Date: 2026-12-14 (as-of mode: 2024-06-30) · Owner: competitive-analyst

## Method

- Non-ML basis: CoreMark/MHz, core clock and silicon area at a stated process; readability (RTL lines) and flow runtime are the product's headline metrics, but no competitor publishes them.
- Different processes (65 nm [S1], 22 nm [S2], 130 nm [S3]) make clock, power and area non-comparable; rows keep raw values with Normalized `n/a`.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Control code | CoreMark (WL-06) | n/a | 32-bit | valid run | CoreMark/MHz | WL-06 |
| Readability | SoC RTL lines (WL-01) | n/a | n/a | n/a | lines | WL-01 |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-epfl-x-heep | Paper: maximum clock, HEEPocrates, 65 nm, 1.2 V | n/a | 32-bit | n/a | 470 | MHz | n/a | n/a | [S1] | Medium |
| BM-02 | COMP-epfl-x-heep | Paper: layout area, HEEPocrates, 65 nm | n/a | 32-bit | n/a | 6 | mm2 | n/a | n/a | [S1] | Medium |
| BM-03 | COMP-epfl-x-heep | Paper: power at 470 MHz, 1.2 V | n/a | 32-bit | n/a | 48 | mW | n/a | n/a | [S1] | Medium |
| BM-04 | COMP-pulp-platform-pulpissimo | README: Ibex core option (small configuration figure from the Ibex README) | CoreMark | 32-bit | SingleStream | 2.47 | CoreMark/MHz | n/a | n/a | [S2] | Low |
| BM-05 | OURS | Target: CoreMark/MHz (WL-06) | CoreMark | 32-bit | SingleStream | 2.0 | CoreMark/MHz | n/a | n/a | [S3] | Low |
| BM-06 | OURS | Target: SoC RTL lines (WL-01) | n/a | n/a | n/a | 5000 | lines | n/a | n/a | [S3] | Low |

## Not comparable yet

- No competitor publishes RTL size, flow runtime or student effort, the product's headline metrics [S1][S2]; the scorecard scores those from documentation statements with a rubric, not from numbers.
- BM-01 to BM-03 are 65 nm [S1] figures; a 130 nm [S3] chip is not expected to match them and they are not normalised.
- BM-04 uses the Ibex README's figure for the core PULPissimo can use; PULPissimo's default core differs [S2].

## Sources

- [S1] X-HEEP, arXiv 2401.05548v1, January 2024, https://arxiv.org/html/2401.05548v1 (accessed 2026-12-14)
- [S2] lowRISC Ibex README (small configuration 2.47 CoreMark/MHz), https://github.com/lowRISC/ibex (accessed 2026-12-14); PULPissimo README lists Ibex as a core option, https://github.com/pulp-platform/pulpissimo
- [S3] Project file `docs/business/workload-catalogue.md`, revision r1.

## Assumptions

- [A1] Units outside the vocabulary: MHz = core clock; lines = non-blank, non-comment RTL lines.
