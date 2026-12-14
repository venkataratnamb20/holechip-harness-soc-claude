# Benchmarks: Kestrel open silicon root of trust

Project: kestrel · Segment: data-centre platform root of trust · Revision: r1 · Date: 2026-12-14 (claims as of the concept year in the brief) · Owner: competitive-analyst

## Method

- Non-NPU adaptation (benchmark-normalization): the basis is the use-case catalogue's metrics (boot and release time, signing latency, CoreMark/MHz, AES throughput). Units outside the script vocabulary are defined in `## Assumptions`.
- No competitor page read in this run publishes any of those metrics, so competitor rows record the only numeric claims found (key size, flash size, I/O count) with Normalized `n/a`.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Host boot-firmware verification | SHA-256 plus RSA-3072 verify (WL-02) | 32 MB flash image in / pass or fail out | 32-bit | pass on every valid image, fail on every tampered one | SingleStream; time to host reset release | WL-02 |
| Attestation | ECDSA P-256 sign (WL-03) | 32-byte digest in / 64-byte signature out | 32-bit | signature verifies | SingleStream; signing latency | WL-03 |
| Control code | CoreMark (WL-08) | n/a | 32-bit | valid CoreMark run | CoreMark/MHz | WL-08 |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-infineon-optiga-tpm-slb-9670 | Product brief: largest RSA key | RSA | 32-bit | n/a | 2048 | bits | n/a | n/a | [S1] | Medium |
| BM-02 | COMP-lattice-machxo3d | Vendor claim: user flash | n/a | n/a | n/a | 2700 | kbit | n/a | n/a | [S2] | Medium |
| BM-03 | COMP-lattice-machxo3d | Vendor claim: I/O count | n/a | n/a | n/a | 383 | I/Os | n/a | n/a | [S2] | Medium |
| BM-04 | OURS | Target: host reset release (WL-02) | SHA-256 plus RSA-3072 | 32-bit | SingleStream | 2 | s | n/a | n/a | [S3] | Low |
| BM-05 | OURS | Target: attestation signing latency (WL-03) | ECDSA P-256 | 32-bit | SingleStream | 10 | ms | n/a | n/a | [S3] | Low |
| BM-06 | OURS | Target: CoreMark/MHz (WL-08) | CoreMark | 32-bit | SingleStream | 2.0 | CoreMark/MHz | n/a | n/a | [S3] | Low |

## Not comparable yet

- BM-01 to BM-03 are capability claims, not performance on the basis; no competitor publishes boot, release or signing times [S1][S2].
- The in-house and reference designs (Titan, Cerberus) publish no numbers at all (competitors.md).

## Sources

- [S1] Infineon OPTIGA TPM SLB 9670 product brief, 03/2019, https://www.mouser.com/datasheet/2/196/Infineon-product-brief-optiga-tpm9670-PB-v01_00-EN-1842731.pdf (accessed 2026-12-14)
- [S2] Lattice MachXO3D press release, 2019-05-20, https://ir.latticesemi.com/news-releases/news-release-details/lattices-new-machx03d-fpga-enhances-security-hardware-root-trust (accessed 2026-12-14)
- [S3] Project file `docs/business/workload-catalogue.md`, revision r1: WL-02, WL-03 and WL-08 targets.

## Assumptions

- [A1] Units outside the normalize.py vocabulary, defined here: bits = key length; kbit = 1,000 bits of storage; I/Os = user I/O pins; CoreMark/MHz = EEMBC CoreMark iterations per second per MHz.
