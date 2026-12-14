# ADR-0002: INT8-only numerics for the smallest configuration

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-PERF-004, REQ-CLK-001, COMP-imagination-powervr-series2nx

## Context

The smallest configuration must fit 0.6 mm² [A1] and keep 8-bit accuracy within the WL-02, WL-04 and WL-06 rows. Competitors offer 8 to 16-bit (COMP-cadence-vision-c5), 12-bit (COMP-synopsys-ev6x-cnn-engine) and 4 to 16-bit (COMP-imagination-powervr-series2nx).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 weights and activations, 32-bit accumulation | Smallest MAC and buffer; enough for CNN classification at the accuracy rows | No fallback for accuracy-sensitive layers | WL-02, WL-04 |
| B | INT8 plus INT16 | Accuracy fallback | Roughly doubles multiplier area [A2] | COMP-cadence-vision-c5 |
| C | 4-bit to 16-bit flexible | Lowest traffic at 4-bit | Larger control and data path; accuracy at 4-bit unproven for WL-05 | COMP-imagination-powervr-series2nx |

## Decision

Option A for the smallest configuration, because area is the binding `Must` (REQ-AREA-001) and INT8 meets the accuracy rows; wider formats are left to larger configurations.

## Consequences

- Positive: smallest array and buffer; one quantisation path in the compiler.
- Negative: networks that lose accuracy at INT8 need retraining; scorecard numerics gap of 2 points stays.
- Follow-ups: REQ-NUM-001, REQ-NUM-002.
- How to revisit: WL-04 or WL-06 accuracy misses its row in S4 golden-model runs.

## Assumptions

- [A1] Area cap of REQ-AREA-001.
- [A2] Multiplier area grows about with the product of operand widths; estimate.

## Sources

- None beyond the project files named above.
