# Competitors: Kestrel open silicon root of trust

Project: kestrel · Segment: data-centre platform root of trust (MRD) · Revision: r1 · Date: 2026-12-14 (products as of the concept year in the brief) · Owner: competitive-analyst

## Method

- One row per root-of-trust product or published reference design known at the concept date; later products excluded.
- Non-NPU adaptation (datasheet-mining): Peak TOPS and TOPS/W are `n/a`; Precision lists the crypto engines; Software adds the certification level.
- Confidence: `High` = datasheet with conditions; `Medium` = vendor page, brief or blog; `Low` = incomplete page or third-party report.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-google-titan | Google | Titan | Data-centre RoT chip, in-house, not sold | n/a | n/a | crypto co-processor, hardware RNG, key hierarchy; algorithms not stated | n/a | n/a | embedded SRAM, embedded flash, boot ROM | SPI to the host; interposes on the boot firmware flash | verified boot ROM; firmware identity mixed into keys; identity certificates from a Titan CA | [S1] | Medium |
| COMP-microsoft-cerberus | Microsoft | Cerberus | Data-centre RoT reference design | n/a | n/a | cryptographic microcontroller; algorithms not stated | n/a | n/a | n/a | intercepts host accesses to SPI flash | specification CPU- and I/O-agnostic; hardware implementation to be contributed | [S2] | Medium |
| COMP-infineon-optiga-tpm-slb-9670 | Infineon | OPTIGA TPM SLB 9670 | Discrete TPM 2.0 | n/a | n/a | RSA-1024 and RSA-2048; ECC NIST P256 and BN256; SHA-1, SHA-256; AES-128 in the block diagram | n/a | n/a | n/a | SPI; VQFN-32 package | TPM 2.0; CC EAL4+; FIPS 140-2 Level 2, physical Level 3 | [S3] | Medium |
| COMP-lattice-machxo3d | Lattice | MachXO3D | Security control FPGA for platform firmware resilience | n/a | n/a | ECC, AES, SHA, public-key crypto; unique secure ID | n/a | n/a | up to 2700 Kbits user flash; dual configuration memories | up to 383 I/Os, LVCMOS 3.3 V to 1.0 V | secure configuration engine; vendor claims NIST Platform Firmware Resilience compliance | [S4] | Medium |
| COMP-microchip-atecc608a | Microchip | ATECC608A | Secure element | n/a | n/a | ECDSA, ECDH; other engines not shown on the page read | n/a | n/a | n/a | n/a | n/a | [S5] | Low |

## Gaps and conflicts

- No product publishes power, process or performance (boot time, signing latency) on the pages read [S1][S2][S3][S4][S5].
- COMP-infineon-optiga-tpm-slb-9670: the brief lists "RSA-1028", read as RSA-1024; the SPI clock rate is not stated [S3].
- COMP-microchip-atecc608a: the page was truncated before the specification table and recommends a successor part; Low [S5].
- COMP-google-titan and COMP-microsoft-cerberus are not purchasable; they bound the design space, not the market.

## Sources

- [S1] Google Cloud blog, "Titan in depth: Security in plaintext", 2017-08-24, https://cloud.google.com/blog/products/identity-security/titan-in-depth-security-in-plaintext (accessed 2026-12-14)
- [S2] Microsoft Azure blog, "Microsoft creates industry standards for datacenter hardware storage and security", 2018-03-20, https://azure.microsoft.com/en-us/blog/microsoft-creates-industry-standards-for-datacenter-hardware-storage-and-security/ (accessed 2026-12-14)
- [S3] Infineon, OPTIGA TPM SLB 9670 product brief, 03/2019, https://www.mouser.com/datasheet/2/196/Infineon-product-brief-optiga-tpm9670-PB-v01_00-EN-1842731.pdf (accessed 2026-12-14)
- [S4] Lattice Semiconductor press release, 2019-05-20, https://ir.latticesemi.com/news-releases/news-release-details/lattices-new-machx03d-fpga-enhances-security-hardware-root-trust (accessed 2026-12-14)
- [S5] Microchip, ATECC608A product page (stored copy, truncated), https://www.microchip.com/en-us/product/ATECC608A (accessed 2026-12-14)

## Assumptions

None: no value in this file is derived.
