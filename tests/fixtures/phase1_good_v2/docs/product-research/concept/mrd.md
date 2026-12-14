# Market requirements document (MRD)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-MRD | 1.0 | Approved | 2026-12-10 | product-manager |

Segment: edge devices that run an assistant locally. Evidence points to sources, competitors (`COMP-`), workloads (`WL-`) or ideas (`IDEA-`).

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Run a small language model chat at interactive speed without a network | Edge devices | Must | WL-01, IDEA-01 |
| MR-002 | Fit the power budget of a fanless edge device | Edge devices | Must | COMP-hailo-10h |
| MR-003 | Attach to a host processor through a standard high-speed link | Edge devices | Must | COMP-nxp-ara240 |
| MR-004 | Import models from common frameworks without hand tuning | Edge devices | Should | [S1] |
| MR-005 | Keep model weights confidential on the device | Edge devices | Could | IDEA-01 |

## Differentiators

- Open, documented hardware and software stack, so OEMs can audit and adapt it.
- Native support for the non-GEMM operators of transformers (softmax, normalisation, rotary embedding), so no work falls back to the host.
- Tokens per joule measured at realistic utilisation, published with the setup, rather than peak TOPS.

## Sources

- [S1] MLPerf Client benchmark, model list: https://mlcommons.org/benchmarks/client/

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | product-manager | First draft |
| 1.0 | 2026-12-10 | product-manager | Approved for G1 |
