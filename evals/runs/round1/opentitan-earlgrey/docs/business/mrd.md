# Market requirements document: Kestrel open silicon root of trust

**Project:** kestrel
**Revision:** r2
**Date:** 2026-12-14 (evidence as of the 2019 concept year)
**Status:** Draft
**Owner:** product-manager

## Product vision

An open, inspectable silicon root of trust that several manufacturers build: a discrete chip for data-centre and client platforms (IDEA-01) and IP for other SoCs (IDEA-02), with the hardware, firmware and verification collateral open for anyone to evaluate.

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Data-centre platforms | IDEA-01 | Cloud platform security architect, server OEM | Boot integrity, attestation, inspectability, multi-vendor supply |
| Client and network devices | IDEA-02 | SoC architect at a client or NIC vendor | Area, bus integration, certification support, licence terms |

## Use cases

- Secure boot of the RoT itself (WL-01) and of the host platform (WL-02).
- Attestation and key derivation (WL-03, WL-04).
- Random numbers and protected storage (WL-05, WL-07).
- Protected firmware update (WL-06); general control firmware (WL-08).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Boot the root of trust only from verified firmware, starting in immutable ROM | All | Must | WL-01, [S1] |
| MR-002 | Verify the host's boot firmware in SPI flash and hold the host in reset until it is verified | Data-centre platforms | Must | WL-02, [S1], [S2] |
| MR-003 | Create, store and derive device-unique keys bound to the running firmware's identity | All | Must | WL-04, [S1] |
| MR-004 | Attest the device identity and firmware to a remote verifier | All | Must | WL-03, [S1] |
| MR-005 | Provide hardware cryptography for hashing, symmetric encryption and public-key operations | All | Must | WL-01, WL-03, WL-07 |
| MR-006 | Generate random numbers from a hardware entropy source with health tests | All | Must | WL-05 |
| MR-007 | Update firmware safely with a fallback image and protection against rollback | All | Must | WL-06 |
| MR-008 | Talk to the host platform and to flash through standard microcontroller I/O | All | Must | IDEA-01, [S2], COMP-lattice-machxo3d |
| MR-009 | Publish hardware, firmware and verification collateral under a permissive, vendor-agnostic licence | All | Must | IDEA-01, IDEA-02 |
| MR-010 | Define a device life cycle from manufacturing to end of life, with debug access locked in production | All | Must | IDEA-01, [S1] |
| MR-011 | Be suitable for third-party security evaluation and certification | All | Must | [S3], IDEA-01, COMP-infineon-optiga-tpm-slb-9670 |
| MR-012 | Integrate into other SoCs through a standard on-chip bus | Client and network devices | Should | IDEA-02 |
| MR-013 | Resist basic physical attacks on key operations (fault injection, side channels) | All | Could | IDEA-01 |
| MR-014 | Run general control firmware on an open RISC-V microcontroller-class core | All | Must | WL-08, IDEA-01 |

## Differentiators

- Open and inspectable: OURS leads every competitor on openness, by 5 points over COMP-microsoft-cerberus and 9 over the closed parts COMP-google-titan, COMP-infineon-optiga-tpm-slb-9670, COMP-lattice-machxo3d and COMP-microchip-atecc608a (MR-009) [S4].
- First-instruction integrity in a part buyers can obtain: OURS leads COMP-lattice-machxo3d by 1 point and COMP-infineon-optiga-tpm-slb-9670 by 6 on boot integrity; only the unsold COMP-google-titan matches it (MR-001, MR-002) [S4]. Target-based, to be proven by the FPGA prototype.
- Boot, crypto and attestation in one design: OURS scores at least 8 on all three criteria where every competitor falls below on at least one (MR-002, MR-004, MR-005) [S4]. Target-based.

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- The pilot is an FPGA prototype (ADR-0001); it proves the logical flow, not embedded-flash, OTP or entropy-source silicon.
- Logical security first; the physical hardening level is decided in S3 (MR-013 is Could).

## Out of scope

- Trusted Platform Module command-set compatibility; payment-grade physical certification; a process node choice (partners decide).

## Questions for S2

- Answered: competitors publish crypto sets and certification levels but no boot or signing times (benchmarks.md).
- Answered: no competitor offers an open design; one publishes an open specification (COMP-microsoft-cerberus).
- Answered: in-house and FPGA designs interpose on host flash; TPMs and secure elements do not (scorecard).

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the use-case catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed from the scorecard; multi-vendor hypothesis dropped (availability is a gap, -7); MR-011 raised to Must because certification is the largest addressable gap; COMP- evidence added |

## Sources

- [S1] Google Cloud blog, "Titan in depth: Security in plaintext", 2017-08-24. https://cloud.google.com/blog/products/identity-security/titan-in-depth-security-in-plaintext
- [S2] Microsoft Azure blog, 2018-03-20 (Cerberus intercepts host SPI flash accesses). https://azure.microsoft.com/en-us/blog/microsoft-creates-industry-standards-for-datacenter-hardware-storage-and-security/
- [S3] Infineon OPTIGA TPM SLB 9670 product brief, 03/2019 (CC EAL4+, FIPS 140-2). https://www.mouser.com/datasheet/2/196/Infineon-product-brief-optiga-tpm9670-PB-v01_00-EN-1842731.pdf

- [S4] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1.

## Assumptions

None in this revision.
