# Workload catalogue: Kestrel open silicon root of trust

**Project:** kestrel
**Revision:** r1
**Date:** 2026-12-14 (use cases as of the 2019 concept year)
**Status:** Draft
**Owner:** product-manager

## Scope

- Covers IDEA-01 (discrete data-centre RoT chip) and IDEA-02 (RoT IP). This is a use-case catalogue (the nlp-workload-catalogue non-ML adaptation): Workload = use case, Model = algorithm or firmware kernel, Params = key or data size, Precision = word width, Seq in and Seq out = message sizes, Batch = concurrent sessions.
- NLP classes (decoder LLM, encoder, speech, translation) do not apply to a root of trust.
- Use cases come from the brief's required functions: secure boot, attestation, key storage and derivation, random numbers, protected storage, host and flash I/O; the host-flash flow follows the published data-centre RoT designs [S1][S2].

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Secure boot of the RoT's own firmware from boot ROM (IDEA-01, IDEA-02) | RSA-3072 signature verify over a SHA-256 digest | 3072-bit key [A1] | 32-bit | 512 KB image [A2] | pass or fail | 1 | Time from reset release to first firmware instruction | <= 50 ms [A3] | [S1][A1][A2][A3] |
| WL-02 | Host boot-firmware verification before releasing host reset (IDEA-01) | SHA-256 over the host flash image, RSA-3072 verify | 3072-bit key [A1] | 32-bit | 32 MB host flash image [A4] | pass or fail | 1 | Time from power-good to host reset release | <= 2 s [A5] | [S1][S2][A1][A4][A5] |
| WL-03 | Device and firmware attestation (IDEA-01, IDEA-02) | ECDSA P-256 sign | 256-bit key [A6] | 32-bit | 32-byte challenge digest [A6] | 64-byte signature [A6] | 1 | Signing latency | <= 10 ms [A7] | [S1][A6][A7] |
| WL-04 | Key derivation bound to firmware identity (IDEA-01, IDEA-02) | HMAC-SHA256 key derivation | 256-bit key [A6] | 32-bit | 64-byte context [A8] | 32-byte key [A8] | 1 | Derivation latency | <= 1 ms [A8] | [S1][A6][A8] |
| WL-05 | Random number generation for keys and nonces (IDEA-01, IDEA-02) | Entropy source plus DRBG | 256-bit seed [A6] | 32-bit | n/a | 32-byte output [A9] | 1 | Entropy source health tests | pass NIST SP 800-90B-style tests [A9] | [A6][A9] |
| WL-06 | Protected firmware update with A/B images (IDEA-01, IDEA-02) | Flash erase and program plus WL-01 verify | 512 KB image [A2] | 32-bit | 512 KB image [A2] | pass or fail | 1 | Update time including verification | <= 10 s [A10] | [A2][A10] |
| WL-07 | Bulk encryption of protected storage (IDEA-01) | AES-256 | 256-bit key [A6] | 32-bit | 4 KB block [A11] | 4 KB block [A11] | 1 | AES throughput | >= 10 MB/s [A11] | [A6][A11] |
| WL-08 | General control firmware (IDEA-01, IDEA-02) | CoreMark | n/a | 32-bit | n/a | n/a | 1 | CoreMark/MHz | >= 2.0 CoreMark/MHz [A12] | [A12] |
| WL-09 | Pilot: FPGA prototype runs WL-01 and WL-02 bit-exact with the golden model | Boot ROM flow with SHA-256 and RSA verify | 3072-bit key [A1] | 32-bit | 512 KB image [A2] | pass or fail | 1 | Bit-exact agreement of digests and verdicts | 100% of test vectors [A13] | [A1][A2][A13] |

## Metric definitions

- **Time to first firmware instruction:** from reset release to the first instruction of verified RoT firmware, measured on the RoT pins.
- **Time to host reset release:** from platform power-good to the RoT releasing the host reset, including host flash read and verification.
- **Signing and derivation latency:** from command to result in firmware-visible memory.
- **Entropy source health tests:** continuous tests of the raw source in the style of NIST SP 800-90B [A9].
- **CoreMark/MHz:** reported per the EEMBC CoreMark rules with compiler and flags stated.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-08 | EEMBC CoreMark | n/a | Standard MCU benchmark [A12] |
| WL-05 | NIST SP 800-90B entropy assessment | n/a | Certification-oriented test, not a speed benchmark [A9] |
| WL-01 to WL-04, WL-07 | none | n/a | No public benchmark; targets are product-manager assumptions |

## Sizing check

WL-02: reading 32 MB [A4] over quad SPI at 50 MHz moves 25 MB/s [A14], so the read alone takes about 1.3 s [A4][A14] and the SHA-256 engine must hash at least 25 MB/s [A14] to stay hidden behind it; that leaves about 0.7 s [A4][A5][A14] of the 2 s budget for signature checks and margin.

## Pilot workload

WL-09 is the pilot workload: the FPGA prototype runs the boot ROM flow and the host-flash check bit-exact against a software golden model. It proves the crypto data paths and the boot flow, not silicon timing or physical security.

## Sources

- [S1] Google Cloud blog, "Titan in depth: Security in plaintext", 2017-08-24: boot ROM verifies firmware with public-key cryptography; RoT interposes on SPI boot flash and holds the machine in reset until verified. https://cloud.google.com/blog/products/identity-security/titan-in-depth-security-in-plaintext
- [S2] Microsoft Azure blog, 2018-03-20: Cerberus intercepts host accesses to SPI flash. https://azure.microsoft.com/en-us/blog/microsoft-creates-industry-standards-for-datacenter-hardware-storage-and-security/

## Assumptions

- [A1] RSA-3072 for firmware signatures (long-lived signing keys); product-manager choice.
- [A2] RoT firmware image up to 512 KB.
- [A3] RoT boot budget so the host waits mainly on WL-02.
- [A4] Host boot flash of 32 MB, typical server BIOS/BMC SPI flash.
- [A5] Host reset release budget acceptable to platform owners.
- [A6] Key sizes: ECDSA P-256 and 256-bit symmetric keys.
- [A7] Attestation latency target.
- [A8] Key-derivation context and latency target.
- [A9] Entropy health tests in the NIST SP 800-90B style; the standard was recalled, not fetched.
- [A10] Update time target including erase and program.
- [A11] Protected-storage block size and AES throughput target.
- [A12] CoreMark/MHz floor for a small in-order 32-bit RISC-V core; recalled class figure, not fetched.
- [A13] Method: the pilot passes only on exact agreement with the golden model.
- [A14] Quad SPI at 50 MHz: 4 bits × 50 MHz ÷ 8 = 25 MB/s.
