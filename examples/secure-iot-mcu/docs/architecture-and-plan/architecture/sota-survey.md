# SIM-1 state-of-the-art architecture survey

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-SOTA-SURVEY | 0.2 | Draft | 2026-12-16 | architecture-researcher |

SIM-1 is a secure wireless microcontroller, not a stand-alone NPU, so this survey follows the skill's rule for other SoCs: it surveys the SoC class (open RISC-V microcontroller platforms, roots of trust, crypto engines and microcontroller-class ML engines) with the contract's tables. Dataflow is `scalar` for CPU and crypto datapaths, `vector` for SIMD, `other` where the source does not name a dataflow; Peak TOPS is `n/a` wherever a source states none.

## 1. Scope and method

- **Question.** Which published and open designs can carry the frozen SIM-1 specification: a 16-MAC INT8 NPU at 64 MHz (REQ-PERF-003), keyword spotting within 10 ms and 60 µJ (REQ-PERF-001, REQ-PWR-001), anomaly detection within 5 ms and 45 µJ with weights from NVM (REQ-PERF-002, REQ-PWR-002, REQ-MEM-003), secure boot of a 512 KB image within 50 ms (REQ-PERF-004), AES-128-CCM at 16 Mbit/s (REQ-PERF-005), ECDH P-256 within 20 ms (REQ-PERF-006), masked AES (REQ-SEC-004), a programmable big-number engine (REQ-SEC-006), a separate secure core (REQ-PERF-010, ADR-0005), all on a die of at most 5.0 mm² (REQ-AREA-002) and a pilot slice in a fixed 2x2 Tiny Tapeout tile (REQ-AREA-001).
- **As of.** 2026-12-14 (state `as_of`). Every design below was published before that date. The pinned repository documents are the current revisions, fetched on 2026-12-16; values were checked against the 2026-12-14 reading where the web copy carries a date (see Assumptions [A1]).
- **Where we looked.** Open-source root-of-trust and microcontroller repositories (OpenTitan, Caliptra, Croc, X-HEEP, Ibex, CV32E40P, Coral NPU), the papers behind them, the XpulpNN journal paper, the Arm Ethos-U product brief and the compact-AES literature already used in S1.
- **Pinning.** Every repository document is pinned in `docs/research/sources/` with `npu-source fetch`. arXiv and opentitan.org were refused by this environment's network proxy; the OpenTitan pages were pinned from their repository sources instead, and the arXiv papers, the Coral datasheet page, the Arm brief and the XpulpNN paper are cited by URL (read on the web on 2026-12-16) and are listed for the user to save and add with `npu-source add`.

## 2. Reference architectures

| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-opentitan-earlgrey | OpenTitan secure subsystem (AES, HMAC, OTBN) | lowRISC and OpenTitan partners | 2024 | open-source | scalar | Iterative 128-bit AES, 12 cycles per block unmasked and 56 masked (AES-128); SHA-2 engine, 80 cycles per 512-bit block; OTBN 256-bit big-number coprocessor | 32-bit control, 256-bit wide data registers | n/a | AES ECB, CBC, CFB, OFB, CTR and GCM with first-order masking; HMAC SHA-2; P-256, P-384, RSA and X25519 programs on OTBN | n/a | n/a | n/a | [S1] [S2] [S3] | High |
| REF-ibex-small | Ibex, small configuration | lowRISC | 2019 | open-source | scalar | RV32IMC, 3-cycle multiplier, 2.47 CoreMark/MHz, 26.60 kGE (Yosys) | 32-bit integer | n/a | none | n/a | n/a | n/a | [S4] | High |
| REF-croc | Croc SoC (MLEM tape-out) | ETH Zurich (PULP) | 2025 | open-source | scalar | CVE2 core (minimal Ibex fork), OBI crossbar, two SRAM banks, 350 kGE, 80 MHz | 32-bit integer | Two SRAM banks, size not stated | none | n/a | n/a | IHP 130 nm | [S5] [S6] | High |
| REF-caliptra | Caliptra root of trust | CHIPS Alliance | 2024 | open-source | scalar | VeeR EL2 core with fixed-function SHA-256 (1163 cycles per 1 KiB), HMAC, ECC secp384r1 (verify 960,404 cycles) and the OpenTitan AES | 32-bit core, 384-bit ECC datapath | 128 KiB ICCM and 128 KiB DCCM (1.x configuration) | Fixed-function hash, HMAC, ECC and AES engines; key vault | n/a | n/a | n/a | [S7] | Medium |
| REF-coral-npu | Coral NPU | Google Research | 2025 | open-source | other | Matrix engine of 256 MACs per cycle (outer product of 8-bit multiplies into 32-bit accumulators), 128-bit RISC-V vector unit, RV32IMF scalar core | int8, int16, FP16, BF16, FP32 | 8 KB ITCM and 32 KB DTCM | Vector unit for element-wise and nonlinear operations | n/a | n/a | n/a | [S8] [S9] | Medium |
| REF-ethos-u55 | Arm Ethos-U55 microNPU | Arm | 2020 | IP | other | 32, 64, 128 or 256 8x8 MACs per cycle | 8x8 MACs | 18 to 50 KB internal SRAM | Convolution, pooling, activations and element-wise operators; the rest on the Cortex-M host | 0.512 | n/a | n/a | [S10] | Medium |
| REF-xpulpnn | XpulpNN (RI5CY with nibble and crumb SIMD) | University of Bologna and ETH Zurich | 2021 | research | vector | Eight-core cluster; one dot-product instruction performs 4, 8 or 16 MACs at 8, 4 or 2 bits | INT8, INT4, INT2 | 128 kB TCDM in 16 banks | Kernels in software on the cores | n/a | 2.22 | GF 22 nm FDX | [S11] | High |
| REF-x-heep | X-HEEP (HEEPocrates chip) | EPFL | 2024 | open-source | scalar | CV32E20, CV32E40P or CV32E40X host; accelerators on OBI ports (XAIF) | 32-bit integer | Eight 32 KiB banks in HEEPocrates, each with a retention state | CGRA and in-memory-computing accelerators, each in its own power domain | n/a | n/a | TSMC 65 nm | [S12] [S13] | High |
| REF-atomic-aes | Atomic-AES, 8-bit serial | Banik, Bogdanov and Regazzoni | 2016 | research | scalar | 8-bit serial AES-128 encryption and decryption, about 2645 GE, 226 cycles per block | 8-bit | n/a | AES only | n/a | n/a | n/a | [S14] | High |

Row notes: the Ethos-U55 peak of 0.512 TOPS is the brief's 512 GOP/s for the 256-MAC configuration at 1 GHz [S10]; the brief does not name a dataflow. Coral NPU's datasheet gives no peak, clock or process [S9]. The Caliptra memories are those of the 1.x configuration read on the web [S7]; the pinned main-branch specification adds ML-DSA and ML-KEM engines.

## 3. Techniques

| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
| --- | --- | --- | --- | --- | --- | --- |
| TECH-01 | Fixed-function INT8 MAC array beside the host core, driven by commands | dataflow | Highest MACs per area and per joule on convolutions; the host can sleep during an inference | New operators need a host fallback; a compiler or command stream is needed | [S9] [S10] | REF-ethos-u55, REF-coral-npu |
| TECH-02 | SIMD dot-product instructions in the CPU (4 INT8 MACs per instruction) | dataflow | No separate accelerator; one software stack | Only 4 MACs per cycle per core; the core stays awake for every MAC | [S11] | REF-xpulpnn |
| TECH-03 | Programmable vector unit beside the matrix engine | non-gemm | Pooling, activations and requantisation without a host round trip | Larger register file and decoder than a fixed engine | [S8] [S9] | REF-coral-npu |
| TECH-04 | First-order masked iterative AES with domain-oriented S-boxes | other | Side-channel resistance by construction; ECB to GCM in one engine | Masked latency 56 instead of 12 cycles per AES-128 block; about 136 kGE with masking | [S1] | REF-opentitan-earlgrey, REF-caliptra |
| TECH-05 | Programmable big-number coprocessor with a 256-bit datapath | other | P-256, P-384, RSA and X25519 in firmware; algorithms change after tape-out | Cycle counts depend on firmware (P-256 scalar multiplication 670,089 cycles) | [S3] | REF-opentitan-earlgrey |
| TECH-06 | Fixed-function elliptic-curve engine | other | Fewer firmware risks for one curve | One curve only (secp384r1 in Caliptra); no new algorithms | [S7] | REF-caliptra |
| TECH-07 | Dedicated SHA-2 engine fed by a message FIFO | other | Boot hashing at about 0.8 byte per cycle without the CPU | Area of the engine and FIFO | [S2] [S7] | REF-opentitan-earlgrey, REF-caliptra |
| TECH-08 | OBI crossbar with loosely coupled accelerator ports | interconnect | Small, single-cycle fabric; accelerators added as bus masters | Shared bandwidth unless a port is dedicated | [S5] [S12] | REF-croc, REF-x-heep |
| TECH-09 | Per-domain power gating and SRAM-bank retention | power | Leakage cut in sleep; banks keep state at reduced leakage | Isolation, retention cells and power-switch area | [S12] [S13] | REF-x-heep |
| TECH-10 | Tightly coupled data memory for the ML engine | memory | Single-cycle operand access, no cache | Memory dedicated to one engine | [S8] | REF-coral-npu |
| TECH-11 | Byte-serial compact AES for area-limited silicon | other | About 2645 GE; fits a Tiny Tapeout tile | 226 cycles per block; no masking | [S14] | REF-atomic-aes |
| TECH-12 | Physically separate security core with private memory and its own crypto engines | other | Isolation by construction for keys and boot (REQ-SEC-003) | A second core, bus and mailbox to verify | [S1] [S7] | REF-opentitan-earlgrey, REF-caliptra |

## 4. Gap to the specification

| Requirement | Closest reference | What the reference shows | Gap |
| --- | --- | --- | --- |
| REQ-PERF-003 16 INT8 MACs per clock | REF-ethos-u55 | The smallest Ethos-U55 has 32 MACs per cycle [S10]; Coral NPU has 256 [S9] | No surveyed microcontroller NPU is as small as 16 MACs; SIM-1's engine is a scaled-down array (MVP scale, SRS section 3), so its utilisation comes from our own model, not from a reference |
| REQ-PERF-001 and REQ-PWR-001 keyword spotting | REF-xpulpnn | SIMD kernels reach 2.22 TOPS/W peak in 22 nm [S11] | No reference publishes a DS-CNN latency or energy at a 40 nm microcontroller node; the S4 energy model stays an estimate (RISK-017) |
| REQ-PERF-004 secure boot | REF-opentitan-earlgrey | SHA-2 at 80 cycles per 64 bytes [S2] and ECDSA-P256 verify in 420,220 cycles [S3] | At 32 MHz [A2] that is about 20.5 ms of hashing for 512 KB plus 13.1 ms of verify, inside 50 ms with the ROM checks; at 64 MHz [A2] about half |
| REQ-PERF-006 ECDH P-256 | REF-opentitan-earlgrey | P-256 scalar multiplication in 670,089 cycles [S3] | At the secure core's 32 MHz [A2] that is about 20.9 ms, above the 20 ms target; the engine needs its own faster clock or a faster method |
| REQ-PERF-005 AES-128-CCM | REF-opentitan-earlgrey | 56 cycles per masked AES-128 block; CCM is not a native mode (ECB, CBC, CFB, OFB, CTR, GCM) [S1] | CCM must be built from CBC-MAC and CTR passes in firmware or added as a mode; about 35 block operations per 251-byte packet [A3] |
| REQ-SEC-006 programmable big-number engine | REF-opentitan-earlgrey | OTBN runs P-256, P-384, RSA and X25519 as programs [S3] | Matches; the fixed-function ECC of REF-caliptra does not meet "programmable" [S7] |
| REQ-AREA-002 die of 5.0 mm² | REF-croc, REF-x-heep | A 350 kGE MCU in 130 nm takes 5 mm² [S6]; HEEPocrates takes 6 mm² in 65 nm [S13] | Neither includes a radio or embedded NVM; SIM-1's area rests on the S3 leaf estimates (RISK-013) |
| REQ-PWR-004 sleep with 16 KB retained | REF-x-heep | Bank retention cuts leakage by about 42.5 % against an idle active bank [S13] | Retention is a known technique; the 1.0 µA target depends on the 40 nm node's leakage, not on the architecture |
| REQ-AREA-001 pilot in a 2x2 tile | REF-atomic-aes | A byte-serial AES-128 of about 2645 GE [S14] | Matches the ADR-0001 fit plan; no masked AES fits the tile (TECH-04 costs about 136 kGE [S1]) |

## 5. Findings for the candidates

- Build every candidate's security side on the separate-core pattern of REF-opentitan-earlgrey and REF-caliptra (TECH-12): it is the only pattern that both references and ADR-0005 and ADR-0006 already require. The open question is the public-key engine: OTBN-style programmability (TECH-05) meets REQ-SEC-006 and REQ-SEC-012, a fixed ECC engine (TECH-06) does not.
- OTBN's published P-256 scalar multiplication misses REQ-PERF-006 at the 32 MHz secure-core clock [S3][A2]; a candidate that uses it must clock the engine at 64 MHz or more, or use a faster method.
- For ML, three organisations are documented: a command-driven MAC array (TECH-01), CPU SIMD instructions (TECH-02) and a vector unit beside a matrix engine (TECH-03). REQ-PERF-003 fixes 16 MACs per clock; TECH-02 delivers 4 per core [S11], so a SIMD candidate needs four cores or misses the requirement.
- Weight streaming from NVM (REQ-MEM-003) is a SIM-1 specific need none of the references documents; the anomaly-detection workload is bandwidth-bound and a dedicated NVM port (ADR-0006) is the lever, not more MACs.
- For the pilot, reuse the compact byte-serial AES (TECH-11) and the INT8 MAC slice; masking (TECH-04) and the big-number engine (TECH-05) do not fit the 2x2 tile.

## Competitor coverage

Every product of the S2 Competitor table [S16] is accounted for here. One is surveyed through its NPU IP; the other seven describe their engines only by name and function in the sources read in S2 and S4, so their organisation is a gap and they inform the targets, not the candidates:

- COMP-alif-semiconductor-balletto-b1 (Balletto B1): an Arm Ethos-U55 with 128 MACs per clock beside a Cortex-M55, and a Cortex-M0+ security CPU with a secure enclave [S16]. Surveyed as REF-ethos-u55 (the NPU IP, TECH-01 class); its security CPU is the separate-core pattern of TECH-12.
- COMP-silicon-labs-efr32mg24 (EFR32MG24): an AI/ML accelerator described as a matrix vector unit with no precision or MAC count, a crypto set from AES to Ed25519, and Secure Vault with DPA countermeasures and PUF key management [S16]. Gap: the accelerator's size, dataflow and memory are not disclosed; it is closest to TECH-01, and the DPA countermeasures to the masking of TECH-04.
- COMP-nordic-semiconductor-nrf54lm20b (nRF54LM20B): the Axon NPU at 128 MHz, precision not stated, "up to 15x faster than the CPU", and a crypto engine with side-channel leakage protection [S16]. Gap: Axon's organisation is not disclosed in the sources read.
- COMP-nordic-semiconductor-nrf54l15 (nRF54L15): no NPU; a crypto engine with side-channel leakage protection and a RISC-V coprocessor beside the Cortex-M33 [S16]. Gap: the crypto engine's structure is not disclosed; the coprocessor is a general core, not a security core.
- COMP-stmicroelectronics-stm32wba55 (STM32WBA55): no NPU; two AES coprocessors, one of them DPA-resistant, a DPA-resistant PKA, HASH and TRNG [S16]. Gap: whether the PKA is programmable (TECH-05) or fixed-function (TECH-06) is not stated.
- COMP-espressif-esp32-h2 (ESP32-H2): no NPU; ECC secure boot, AES-XTS flash encryption, ECDSA and HMAC beside a single RISC-V core [S16]. Gap: engine structure not disclosed.
- COMP-texas-instruments-cc2340r5 (CC2340R5): no NPU; an AES-128 accelerator and an RNG beside a Cortex-M0+ [S16], the low-cost reference without public-key hardware. Gap: engine structure not disclosed.
- COMP-stmicroelectronics-stm32u585 (STM32U585): a security reference without a radio; hardened AES and PKA against side-channel analysis, a hardware unique key and active tamper detection [S16]. Gap: the countermeasures are certified (PSA Level 3, SESIP3) but not described.

## Sources

- [S1] lowRISC, OpenTitan AES theory of operation (repository source of the OpenTitan book page), https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes`, p. 1 (128-bit datapath, 12/14/16 cycles unmasked, 56/66/72 masked, modes, about 136 kGE with masking), accessed 2026-12-16.
- [S2] lowRISC, OpenTitan HMAC theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/hmac/doc/theory_of_operation.md, source pack `opentitan-hmac`, p. 1 ("it takes 80 cycles to complete a block"), accessed 2026-12-16.
- [S3] lowRISC, OpenTitan OTBN introduction and benchmark table, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn`, p. 1 (P256 scalar mult 670089, ECDSA-P256 sign 704126, P-256 verify 420220 cycles), accessed 2026-12-16.
- [S4] lowRISC, Ibex README, configuration table, https://raw.githubusercontent.com/lowRISC/ibex/master/README.md, source pack `ibex-readme`, p. 1 (small: RV32IMC, 2.47 CoreMark/MHz, 26.60 kGE Yosys), accessed 2026-12-16.
- [S5] PULP platform, Croc README, https://raw.githubusercontent.com/pulp-platform/croc/main/README.md, source pack `croc-readme`, p. 1 (CVE2 core, OBI crossbar, IHP 130 nm flow), accessed 2026-12-16.
- [S6] P. Sauter et al., "Croc: an end-to-end open-source extensible RISC-V MCU platform to democratize silicon", arXiv 2502.05090, February 2025, https://arxiv.org/abs/2502.05090 (MLEM: 5 mm², 350 kGE, 80 MHz at 1.2 V, IHP 130 nm, taped out November 2024), read on the web 2026-12-16; not pinned (arxiv.org refused by the proxy).
- [S7] CHIPS Alliance, Caliptra hardware specification, https://raw.githubusercontent.com/chipsalliance/caliptra-rtl/main/docs/CaliptraHardwareSpecification.md, source pack `caliptra-hw-spec`, p. 1 (VeeR EL2; SHA256 1 KiB message 1163 cycles; ECC verifying 960,404 cycles at 400 MHz; AES reused from OpenTitan), accessed 2026-12-16; the 1.x memory sizes from https://chipsalliance.github.io/caliptra-web/docs/1.2/hardware/hardware_spec.html, read on the web 2026-12-16.
- [S8] Google Research, Coral NPU README, https://raw.githubusercontent.com/google-coral/coralnpu/main/README.md, source pack `coralnpu-readme`, p. 1 (matrix, vector and scalar components; 128-bit SIMD; 8 KB ITCM; 32 KB DTCM), accessed 2026-12-16.
- [S9] Google, Coral NPU datasheet, https://developers.google.com/coral/guides/hardware/datasheet (last updated 2026-11-10; 256 MACs per cycle matrix engine; int8, int16, FP32, FP16, BF16), read on the web 2026-12-16; not pinned.
- [S10] Arm, Ethos-U processor series product brief, https://armkeil.blob.core.windows.net/developer/Files/pdf/datasheets/arm-ethos-u-processor-series-product-brief.pdf (Ethos-U55: 32, 64, 128 or 256 8x8 MACs; 64 to 512 GOP/s at 1 GHz; 18 to 50 KB internal SRAM), read on the web 2026-12-16; not pinned. Launch year from https://www.cnx-software.com/2020/02/11/arm-introduces-cortex-m55-mcu-core-arm-ethos-u55-micronpu-for-cortex-m-microcontrollers/.
- [S11] A. Garofalo, G. Tagliavini, F. Conti, L. Benini and D. Rossi, "XpulpNN: enabling energy efficient and flexible inference of quantized neural networks on RISC-V based IoT end nodes", IEEE TETC 9(3), 2021, https://cris.unibo.it/bitstream/11585/847003/1/XpulpNN_journal_redux.pdf (4, 8 or 16 MACs per dot-product; 2.22 TOPS/W peak; GF 22 nm FDX; 128 kB TCDM), read on the web 2026-12-16; not pinned.
- [S12] EPFL ESL, X-HEEP README, https://raw.githubusercontent.com/esl-epfl/x-heep/main/README.md, source pack `x-heep-readme`, p. 1 (CV32E2, CV32E40P, CV32E40PX and CV32E40X hosts; accelerators on CV-X-IF or the bus; power domains for CPU, memory banks, peripherals and always-on), accessed 2026-12-16.
- [S13] S. Machetti et al., "X-HEEP: an open-source, configurable and extendible RISC-V microcontroller for the exploration of ultra-low-power edge accelerators", arXiv 2401.05548, 2024, https://arxiv.org/abs/2401.05548 (HEEPocrates 6 mm² in TSMC 65 nm; eight 32 KiB banks; retention about 42.5 % lower leakage; 11 power domains), read on the web 2026-12-16; not pinned.
- [S14] S. Banik, A. Bogdanov and F. Regazzoni, "Atomic-AES: a compact implementation of the AES encryption/decryption core", IACR ePrint 2016/927, https://eprint.iacr.org/2016/927 (about 2645 GE, 226 cycles), as cited in `docs/product-research/concept/workload-catalogue.md` [S7] of that file.
- [S15] OpenHW Group, CV32E40P user manual, introduction, https://raw.githubusercontent.com/openhwgroup/cv32e40p/master/docs/source/intro.rst, source pack `cv32e40p-intro`, p. 1 (4-stage core with Xpulp SIMD; about 50 kGE with a latch register file, as read on https://cv32e40p.readthedocs.io/en/latest/intro.html), accessed 2026-12-16.

- [S16] Project file `docs/product-research/competition/competitors.md`, document SECUREIOTMCU-PR-COMPETITORS (frozen at G2): the Competitor table.

## Assumptions

- [A1] The pinned repository files are the main-branch revisions of 2026-12-16; `npu-source` cannot fetch a revision as of 2026-12-14. Each value used here was also read on the web on or before 2026-12-16 and none was introduced after the as-of date according to the pages read; where a design's year is not printed in the pinned file it is the year of its first public release (Ibex 2019, Ethos-U55 2020, Caliptra 1.x 2024, OpenTitan Earl Grey 1.0.0 documentation 2024, Coral NPU 2025), Medium confidence for those years.
- [A2] Engine clocks used only for the gap arithmetic: 32 MHz is the secure core's maximum (REQ-PERF-010) and 64 MHz the application clock (REQ-PERF-009); time = cycles ÷ clock.
- [A3] AES-128-CCM on a 251-byte packet: 16 payload blocks, CBC-MAC over B0, one header block and the payload (18 blocks) plus CTR over the payload and the tag counter block (17 blocks), 35 block operations in all, after NIST SP 800-38C.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | architecture-researcher | First survey for S4: 9 references (scalar, vector and other dataflows), 12 techniques, gap to 9 requirements, findings for the candidates |
| 0.2 | 2026-12-16 | architecture-researcher | Competitor coverage: the eight S2 competitors mapped to REF-ethos-u55 and TECH-12 or named as gaps from the frozen Competitor table [S16] |
