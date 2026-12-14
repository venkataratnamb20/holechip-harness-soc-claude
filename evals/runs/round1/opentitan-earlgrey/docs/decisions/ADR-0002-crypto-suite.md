# ADR-0002: Crypto suite: SHA-256/HMAC, AES, RSA-3072 verify, ECDSA P-256

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect
- Stage: S3
- Related: REQ-SEC-005, REQ-NUM-001, REQ-PERF-003, REQ-PERF-005, COMP-infineon-optiga-tpm-slb-9670

## Context

The RoT verifies long-lived firmware signatures, derives keys, attests and protects storage. The commodity TPM in S2 tops out at RSA-2048 (BM-01). Hashing must keep pace with a 25 [A1] MB/s flash read.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Dedicated SHA-256/HMAC and AES engines plus a big-number accelerator for RSA-3072 and P-256 | Meets WL-01 to WL-07; one accelerator for both public-key families | Big-number area | WL-01, WL-03 |
| B | Software crypto on the core | Smallest area | Misses REQ-PERF-002 and REQ-PERF-003 | WL-02 sizing |
| C | RSA-2048 only, like the TPM | Smaller accelerator | Weaker long-lived signatures | BM-01 |

## Decision

Option A, because WL-02 needs hardware hashing at the flash rate and long-lived firmware keys justify RSA-3072.

## Consequences

- Positive: meets all crypto use cases; matches TPM-class coverage.
- Negative: big-number accelerator is the largest crypto block in the area budget.
- How to revisit: a certification lab requires an algorithm outside the set.

## Assumptions

- [A1] Quad-SPI read rate of REQ-IF-002.

## Sources

- None beyond the project files named above.
