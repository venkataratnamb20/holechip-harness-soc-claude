# Product ideation: Kestrel open silicon root of trust

**Project:** kestrel
**Revision:** r1
**Date:** 2026-12-14 (evidence as of the 2019 concept year)
**Status:** Draft
**Owner:** product-manager

## Problem framing

- **Who has the pain.** Platform owners (cloud operators, server, client and network-card makers) who must trust the first firmware their machines run. Buyers: platform OEMs and silicon vendors; end users: the operators and their customers.
- **What they do today.** Proprietary root-of-trust chips: an in-house chip that holds the host in reset while it verifies boot firmware over SPI [S1]; a security co-processor that intercepts host accesses to SPI flash [S2]; commodity TPM 2.0 parts with certified crypto [S3]; or security FPGAs [S4].
- **Why that falls short.** The designs are closed, so customers cannot inspect them and must take security claims on trust (brief); each vendor reimplements the same functions; in-house chips are not available to others [S1].
- **Why silicon.** Keys, the boot ROM and the reset gate must sit in hardware the host cannot rewrite; software on the host CPU cannot be its own root of trust [S1].
- **Why now.** Hyperscalers published root-of-trust architectures in 2017 and 2018 [S1][S2]; secure embedded hardware shipments were forecast to double by 2023 [S5]; an open RISC-V ecosystem makes an open core possible (brief).

## Jobs to be done

- (Cloud operator) When a server powers on, I want to know that every byte of boot firmware is authorised before the host runs it, so I can trust the fleet after a supply-chain or insider attack.
- (Platform OEM) When I design a board, I want a root-of-trust chip from more than one supplier with an inspectable design, so I can avoid lock-in and pass customer security reviews.
- (SoC vendor) When I build a NIC or client SoC, I want proven root-of-trust IP I can integrate, so I can add secure boot and attestation without designing them.
- (Evaluator) When I certify a product, I want the full design and verification collateral, so I can assess it without NDAs.

## Constraints

- Profile `datacenter` for the first product (data-centre platforms first, brief); client and IoT follow.
- Open hardware, firmware and verification under a permissive licence; built around an open RISC-V microcontroller-class core (brief).
- Process node not fixed; commercial partners manufacture (brief). Pilot = FPGA prototype [A1].

## Scoring

Score = Value × Feasibility × Differentiation, each 1–5 on the product-ideation rubric [A2]. `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas with one fixable weakness; `Drop` the rest [A2]. Segments follow the rubric's secure-microcontroller adaptation: data-centre platforms, client devices, network and storage cards, IoT.

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Open discrete root-of-trust chip for data-centre platforms, built by several commercial manufacturers | Closed RoT chips cannot be inspected; in-house designs are not shared | Cloud operators, server OEMs | 5 | 3 | 5 | 75 | Pursue |
| IDEA-02 | The same root of trust as integrable IP for client, NIC and storage SoCs | SoC vendors reimplement secure boot and key storage | SoC vendors | 4 | 3 | 4 | 48 | Pursue |
| IDEA-03 | Open TPM 2.0-compatible chip | TPMs are closed | PC OEMs | 3 | 3 | 2 | 18 | Drop |
| IDEA-04 | Physically hardened open secure element for payments | Payment chips need high attack-resistance certification | Payment terminal makers | 3 | 2 | 2 | 12 | Drop |
| IDEA-05 | Low-power open secure microcontroller for routers and IoT devices | IoT devices lack a root of trust | Consumer and IoT OEMs | 3 | 4 | 3 | 36 | Park |
| IDEA-06 | Paid evaluation and integration services around the open design | Integrators lack security-evaluation experience | OEMs, SoC vendors | 3 | 4 | 2 | 24 | Park |

## Score rationale

- IDEA-01: Value 5 because every server needs firmware integrity and two hyperscalers built their own [S1][S2]; Feasibility 3 because commercial-grade quality and certification need a large, multi-company effort (brief); Differentiation 5 because the RoT products seen are closed [S1][S3][S4].
- IDEA-02: same design as IP; Feasibility 3 [A2] because integration needs a standard bus and clean partitioning; Differentiation 4 because IP is less visible to the final customer.
- IDEA-05 (Park): revisit once IDEA-01 silicon exists; the low-power profile differs.
- IDEA-06 (Park): revisit when third parties adopt.
- IDEA-03, IDEA-04 (Drop): TPMs already ship certified at low cost [S3]; payments demand physical hardening the brief leaves open.

## Decision

Pursue IDEA-01 (discrete chip) and IDEA-02 (IP form). Next: `market-sizing` sizes server and client segments; `nlp-workload-catalogue` (as a use-case catalogue) lists secure-boot, attestation, key-derivation and crypto use cases; `mrd-writer` cites IDEA-01 and IDEA-02; `business-case` uses this framing.

## Sources

- [S1] Google Cloud blog, "Titan in depth: Security in plaintext", 2017-08-24, retrieved 2026-12-14. https://cloud.google.com/blog/products/identity-security/titan-in-depth-security-in-plaintext
- [S2] Microsoft Azure blog, "Microsoft creates industry standards for datacenter hardware storage and security", 2018-03-20, retrieved 2026-12-14. https://azure.microsoft.com/en-us/blog/microsoft-creates-industry-standards-for-datacenter-hardware-storage-and-security/
- [S3] Infineon, OPTIGA TPM SLB 9670 product brief, 03/2019, retrieved 2026-12-14. https://www.mouser.com/datasheet/2/196/Infineon-product-brief-optiga-tpm9670-PB-v01_00-EN-1842731.pdf
- [S4] Lattice Semiconductor, "Lattice's New MachXO3D FPGA Enhances Security with Hardware Root-of-Trust Capabilities", 2019-05-20, retrieved 2026-12-14. https://ir.latticesemi.com/news-releases/news-release-details/lattices-new-machx03d-fpga-enhances-security-hardware-root-trust
- [S5] ABI Research, "Embedded Security Semiconductor Shipments To Exceed 4 Billion By 2023", 2019-08-15, retrieved 2026-12-14. https://www.abiresearch.com/press//embedded-security-semiconductor-shipments-exceed-4-billion-2023

## Assumptions

- [A1] No open-PDK shuttle existed in 2019 (shuttle-selection reference dates them to the 2020s); the pilot is an FPGA prototype.
- [A2] Scoring method of this file: product of three 1–5 ratings and the decision rule under Scoring.
