# ADR-0003: INT8 numerics with 32-bit accumulators (production) and 24-bit accumulators (pilot)

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect; accepted by the example's product owner
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-005, REQ-NUM-006, WL-01 to WL-12

## Context

Every production workload is specified at INT8 weights and activations with an accuracy target of at least 99% of FP32 (workload catalogue, A1 and A4) [A1]. The front-camera references quote INT8 compute: EyeQ6 Lite 5 DL TOPS (int8) [S1], TDA4VM 8 TOPS (8b) [S2]. The pilot layer has 27-term dot products (3 × 3 × 3) [A2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 x INT8, 32-bit accumulators; optional INT16 activations | Matches the class; enough headroom for 3 × 3 × 512 dot products [A3] | INT4 density gains not taken | [S1][S2] |
| B | INT4 weights, INT8 activations | Smaller weights and bandwidth | Accuracy risk for AEB detection; no reference quotes INT4 | [S1][S2] |
| C | FP16 | Simplest accuracy story | About twice the MAC area and power of INT8 | [A3] |

## Decision

We choose option A for production (INT8 with per-channel quantisation, 32-bit accumulators, optional INT16 activations as a Could) and the same INT8 datapath with 24-bit accumulators for the pilot, whose dot products are short [A2]. The pilot proves the requantisation and rounding rules bit-exact against the golden model.

## Consequences

- Positive: one quantisation flow (REQ-SW-002) for all networks; comparable with competitor INT8 figures.
- Negative: no INT4 bandwidth saving; revisit if DRAM bandwidth (REQ-MEM-003) binds in S4.
- How to revisit: S4 numerics shows a WL- network below 99% of FP32 at INT8, or bandwidth above 6.4 GB/s.

## Assumptions

- [A1] Workload catalogue (1.0), assumptions A1 and A4.
- [A2] Pilot layer from WL-12: 3 × 3 kernels on 3 input channels; 27 products of two INT8 values fit in 8 + 8 + 5 = 21 bits, so 24 bits leave headroom.
- [A3] Production: 3 × 3 × 512 = 4,608 products need 16 + 13 = 29 bits; 32 bits leave headroom. FP16 MAC cost relative to INT8 is the chief architect's estimate.

## Sources

- [S1] Mobileye, EyeQ chip page, read 2026-12-14: 5 DL TOPS (int8). https://www.mobileye.com/technology/eyeq-chip/
- [S2] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: up to 8 TOPS (8b). https://www.ti.com/product/TDA4VM-Q1
