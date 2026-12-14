# ADR-0003: Number formats of the CN-4K core and the pilot

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect; accepted by the example's product owner
- Stage: S3
- Related: REQ-NUM-001 to REQ-NUM-009, REQ-PERF-001, REQ-PERF-002, MR-005, MR-006, WL-01, WL-04, COMP-intel-npu-4, COMP-amd-xdna-2, COMP-cadence-neo-npu

## Context

The MRD needs native 4-bit weights with 16-bit activations, the scheme Windows uses for Phi Silica [S1] (MR-006), and quantised accuracy close to full precision (MR-005). The client references support INT8 and FP16 (Intel NPU 4, 2,048 INT8 or 1,024 FP16 MACs per cycle per engine [S2]) or INT8 and a block floating-point format (AMD XDNA 2 [S3]); Cadence Neo offers INT4, INT8, INT16, FP16 and BF16 [S4]. Every format adds datapath area and verification effort to a core budgeted at 0.40 mm² for its MAC array [S5]. Without a decision, the RTL, compiler and accuracy rows cannot be specified.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 × INT8, INT4 × INT8 at twice the INT8 rate, INT4 × INT16, FP16 at half the INT8 rate; 32-bit accumulators in production, 24-bit in the pilot | Runs Phi Silica's scheme natively; FP16 for models that stay in floating point; INT4 doubles throughput for weight-heavy layers | Four modes to verify; no BF16 or FP8 | [S1][S2]; scorecard numerics 8 |
| B | INT8 only | Smallest MAC array; simplest compiler | Fails MR-006; 4-bit weight models need dequantisation on the host | [S1] |
| C | Option A plus BF16, FP8 and block floating point | Matches Cadence Neo's breadth and XDNA 2's block FP | More area and verification in a scaled-down MVP; no MRD need names these formats | [S3][S4] |
| D (do nothing) | Leave formats to S4 | — | The SRS and the pilot cannot be written | — |

## Decision

We choose option A, because it is the smallest set that meets MR-005 and MR-006 on the catalogue workloads, while the pilot keeps INT8 and the INT4-weight mode so the silicon proves the format the differentiator rests on.

## Consequences

- Positive: WL-01 runs with 4-bit weights and 16-bit activations without host fallback (REQ-NUM-003); peak INT4-weight throughput is 20.48 TOPS [A1].
- Negative and accepted trade-offs: no BF16, FP8 or block FP in the MVP (a PRD non-goal); Cadence Neo stays one point ahead on numerics in the scorecard.
- Follow-ups: REQ-NUM-001 to REQ-NUM-009; SPEC numerics rows; S4 sizes the 16-bit activation path.
- How to revisit: a licensee requires BF16 or FP8, or WL-04 misses 98% of BF16 with 4-bit weights.

## Assumptions

- [A1] 4,096 MACs × 2 × 2 (INT4 at twice the rate) × 1.25 GHz = 20.48 TOPS, from the reference configuration.

## Sources

- [S1] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 4-bit weights, 16-bit activations. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S2] TechPowerUp, "Intel Lunar Lake Technical Deep Dive", page 6, retrieved 2026-12-14: 2,048 INT8 or 1,024 FP16 MACs per cycle per engine. https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html
- [S3] Tom's Hardware, AMD XDNA 2 deep dive, 2024, retrieved 2026-12-14: INT8 and a block floating-point format. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
- [S4] Cadence, Neo NPU product page, 2024-03-06, retrieved 2026-12-14: INT4, INT8, INT16, FP16 and BF16 options. https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html
- [S5] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: MAC array area 0.40 mm².
