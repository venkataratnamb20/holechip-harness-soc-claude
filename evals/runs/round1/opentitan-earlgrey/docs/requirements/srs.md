# System requirements specification: Kestrel open silicon root of trust

**Product:** Kestrel open root-of-trust chip and IP
**Revision:** 0.3
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md`, `docs/business/workload-catalogue.md`

## 1. Scope and profiles

- **Production** (`[Prod]`): the partner discrete chip, analysed in a 40 nm-class process with embedded flash [A25]; the IP form shares every `[Both]` row.
- **Pilot** (`[Pilot]`): the FPGA prototype (ADR-0001).
- Non-ML adaptation: NUM holds the public-key operand width; SEC carries most functional requirements.

## 2. Conventions

- One `shall` per row; numbers carry `[S#]` or `[A#]`; use-case conditions come from the `WL-` ID.
- Rows accepted by the chief-architect are frozen as the last edit before G2.

## 3. Requirements

### PERF

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] RoT boot time | The production device shall reach its first verified firmware instruction within 50 [A1] ms of reset release. | Own secure boot must not delay the platform (MR-001). | PR-001 | chief-architect | Must | <= 50 [A1] ms in gate-level simulation of WL-01 | Simulation | Frozen |
| REQ-PERF-002 | [Prod] Host release time | The production device shall release host reset within 2 [A2] s of power-good for a 32 [A3] MB host image. | First-instruction integrity without slowing platform boot (MR-002). | PR-002 | chief-architect | Must | <= 2 [A2] s measured on the platform board for WL-02 | Test | Frozen |
| REQ-PERF-003 | [Prod] Attestation signing | The production device shall produce an ECDSA P-256 signature within 10 [A4] ms. | Attestation latency (MR-004). | PR-004 | chief-architect | Must | <= 10 [A4] ms on WL-03 in simulation | Simulation | Frozen |
| REQ-PERF-004 | [Both] CPU performance | The device shall run control firmware at no less than 2.0 [A5] CoreMark/MHz. | Control firmware headroom (MR-014). | PR-014 | chief-architect | Must | >= 2.0 [A5] CoreMark/MHz, EEMBC rules | Test | Frozen |
| REQ-PERF-005 | [Prod] Hash throughput | The production device shall hash with SHA-256 at no less than 25 [A6] MB/s. | Hashing must keep pace with the host-flash read (MR-002). | PR-002, PR-005 | chief-architect | Must | >= 25 [A6] MB/s in simulation | Simulation | Frozen |
| REQ-PERF-006 | [Prod] AES throughput | The production device shall encrypt with AES-256 at no less than 10 [A7] MB/s. | Protected storage (MR-005). | PR-005 | chief-architect | Should | >= 10 [A7] MB/s on WL-07 in simulation | Simulation | Frozen |
| REQ-PERF-007 | [Pilot] FPGA boot flow | The pilot shall complete the WL-09 boot flow within 500 [A8] ms at its FPGA clock. | Proves the flow end to end (MR-001). | PR-015 | chief-architect | Should | <= 500 [A8] ms measured on the FPGA | Test | Frozen |

### NUM

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] Public-key operand width | The device shall accelerate modular arithmetic on operands of up to 3072 [A9] bits. | RSA-3072 firmware signatures (MR-005). | PR-005 | chief-architect | Must | pass: RSA-3072 and P-256 test vectors match the reference | Simulation | Frozen |
| REQ-NUM-002 | [Pilot] Bit-exact | The pilot shall produce digests and verdicts bit-exact with the golden model for every WL-09 vector. | Proof method of the pilot (MR-001, MR-002). | PR-015 | chief-architect | Must | pass: every vector matches | Demonstration | Frozen |

### MEM

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] Boot ROM | The production device shall hold its first-stage boot code in 16 [A10] KB of mask ROM. | Immutable first instruction (MR-001). | PR-001 | chief-architect | Must | = 16 [A10] KB by design inspection | Inspection | Frozen |
| REQ-MEM-002 | [Prod] SRAM | The production device shall provide at least 128 [A11] KB of SRAM. | Firmware data and hashing buffers (MR-002, MR-014). | PR-002, PR-014 | chief-architect | Must | >= 128 [A11] KB by design inspection | Inspection | Frozen |
| REQ-MEM-003 | [Prod] Embedded flash | The production device shall provide at least 1 [A12] MB of embedded flash in two banks. | A/B firmware images (MR-007). | PR-007 | chief-architect | Must | >= 1 [A12] MB in 2 banks by design inspection | Inspection | Frozen |
| REQ-MEM-004 | [Prod] OTP | The production device shall provide at least 2 [A13] KB of one-time-programmable memory for life-cycle state and key seeds. | Life cycle and root secrets (MR-003, MR-010). | PR-003, PR-010 | chief-architect | Must | >= 2 [A13] KB by design inspection | Inspection | Frozen |
| REQ-MEM-005 | [Prod] Flash endurance | The production device shall retain embedded-flash data for 10 [A14] years after 10000 [A14] program-erase cycles. | Field updates over a product life (MR-007). | PR-007 | chief-architect | Should | >= 10 [A14] years retention after 10000 [A14] cycles, partner qualification | Test | Frozen |

### SEC

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Both] Verified boot | The device shall execute only firmware whose RSA-3072 signature verifies against a key anchored in ROM or OTP. | Root of trust (MR-001). | PR-001 | chief-architect | Must | pass: signed image boots; unsigned or modified image does not | Simulation | Frozen |
| REQ-SEC-002 | [Prod] Host reset gate | The production device shall keep the host reset asserted until the host flash image verifies. | First-instruction integrity (MR-002). | PR-002 | chief-architect | Must | pass: tampered host image never releases reset | Test | Frozen |
| REQ-SEC-003 | [Both] Key derivation | The device shall derive keys with HMAC-SHA256 from an OTP root secret and the measured firmware identity. | Keys bound to firmware (MR-003). | PR-003 | chief-architect | Must | pass: derived key changes with firmware identity and is stable otherwise | Simulation | Frozen |
| REQ-SEC-004 | [Both] Attestation | The device shall sign attestation reports with an ECDSA P-256 identity key. | Remote attestation (MR-004). | PR-004 | chief-architect | Must | pass: reports verify with the device certificate | Simulation | Frozen |
| REQ-SEC-005 | [Both] Crypto engines | The device shall implement SHA-256 and HMAC, AES-128 and AES-256, and RSA and ECC acceleration in hardware. | Hardware cryptography (MR-005). | PR-005 | chief-architect | Must | pass: NIST test vectors pass on every engine | Simulation | Frozen |
| REQ-SEC-006 | [Both] Entropy | The device shall include an entropy source with continuous health tests feeding a SP 800-90A-style DRBG. | Random numbers (MR-006). | PR-006 | chief-architect | Must | pass: health-test failure stops DRBG output | Simulation | Frozen |
| REQ-SEC-007 | [Both] Anti-rollback | The device shall reject firmware whose version is below the version counter in OTP or flash. | Safe update (MR-007). | PR-007 | chief-architect | Must | pass: older signed image rejected | Simulation | Frozen |
| REQ-SEC-008 | [Both] Life cycle | The device shall implement test, development, production, RMA and scrap life-cycle states with one-way transitions recorded in OTP. | Defined life cycle (MR-010). | PR-010 | chief-architect | Must | pass: every allowed transition works and forbidden ones fail | Simulation | Frozen |
| REQ-SEC-009 | [Prod] Certification target | The production device shall meet the requirements of FIPS 140-3 Level 2 for its cryptographic boundary. | Third-party certification (MR-011). | PR-011 | chief-architect | Must | pass: lab pre-assessment finds no blocking gap | Inspection | Frozen |
| REQ-SEC-010 | [Prod] Fault detection | The production device shall raise an alert on clock or supply glitches outside the operating range. | Basic physical-attack resistance (MR-013). | PR-013 | chief-architect | Could | pass: injected glitches raise an alert in characterisation | Test | Frozen |

### IF

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] Host SPI | The production device shall expose an SPI device port of up to 4 [A15] data lines at up to 50 [A15] MHz to the host. | Host commands and flash interposition (MR-002, MR-008). | PR-002, PR-008 | requirements-engineer | Must | pass: host reads and writes at 50 [A15] MHz quad | Test | Frozen |
| REQ-IF-002 | [Prod] Flash SPI | The production device shall drive an SPI host port of up to 4 [A15] data lines at up to 50 [A15] MHz to the boot flash. | Reads the host flash for WL-02 (MR-002, MR-008). | PR-002, PR-008 | requirements-engineer | Must | pass: reads 32 [A3] MB at 25 [A6] MB/s | Test | Frozen |
| REQ-IF-003 | [Prod] Low-speed I/O | The production device shall provide one I2C port, one UART and 16 [A16] GPIO including the host reset and power-good lines. | Platform control (MR-008). | PR-008 | requirements-engineer | Must | pass: each port demonstrated on the platform board | Test | Frozen |
| REQ-IF-004 | [Prod] IP bus | The IP form shall expose a host mailbox through an AMBA AXI4-Lite slave port. | SoC integration (MR-012). | PR-012 | requirements-engineer | Should | pass: integrates in a reference SoC without glue logic | Simulation | Frozen |

### DBG

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] Debug port | The device shall provide an IEEE 1149.1 JTAG port to a RISC-V debug module that is disabled in the production and scrap states. | Bring-up access with production lock (MR-010). | PR-010 | requirements-engineer | Must | pass: debug works in development and is unreachable in production | Simulation | Frozen |

### CLK

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Core clock | The production device shall run its core at 100 [A17] MHz from an internal oscillator. | Meets REQ-PERF-001 to REQ-PERF-005 without an external clock (MR-001). | PR-001, PR-002 | chief-architect | Must | >= 100 [A17] MHz, setup slack >= 0 at the slow corner | Analysis | Frozen |
| REQ-CLK-002 | [Pilot] FPGA clock | The pilot shall run at 50 [A18] MHz on the FPGA. | Keeps the WL-09 run short (MR-001). | PR-015 | chief-architect | Should | >= 50 [A18] MHz timing met | Test | Frozen |

### PWR

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Active power | The production device shall draw no more than 150 [A19] mW while running WL-02. | Platform standby rails (MR-008). | PR-002 | chief-architect | Should | <= 150 [A19] mW, typical corner | Analysis | Frozen |
| REQ-PWR-002 | [Prod] Power states | The production device shall implement the states in docs/requirements/power-states.md. | Client and idle server operation (MR-014). | PR-014 | chief-architect | Should | pass: each state and transition measured within power-states.md | Test | Frozen |

### AREA

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Die area | The production die shall not exceed 10 [A20] mm² in the 40 nm-class reference process. | Partner unit cost (MR-008). | PR-008 | chief-architect | Should | <= 10 [A20] mm² by floorplan analysis | Analysis | Frozen |
| REQ-AREA-002 | [Pilot] FPGA resources | The pilot shall use no more than 200000 [A21] LUTs. | Fits a single prototype FPGA (MR-001). | PR-015 | chief-architect | Should | <= 200000 [A21] LUTs | Inspection | Frozen |

### PKG

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] Package | The production device shall fit a package of no more than 64 [A22] pins. | Small board footprint (MR-008). | PR-008 | requirements-engineer | Should | <= 64 [A22] pins in the package drawing | Inspection | Frozen |

### REL

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] Temperature range | The production device shall meet all specifications at ambient temperatures from -40 [A23] °C to 105 [A23] °C. | Server and industrial boards (MR-008). | PR-008 | requirements-engineer | Should | pass at -40 [A23] °C and 105 [A23] °C | Test | Frozen |

### SW

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Both] Open release | The release shall publish RTL, boot ROM, reference firmware and verification environment under a permissive licence. | Openness (MR-009). | PR-009 | product-manager | Must | pass: release audit | Inspection | Frozen |
| REQ-SW-002 | [Both] Evaluation collateral | The release shall include a security target, verification plans and coverage reports a lab can use. | Certification readiness (MR-011). | PR-011 | product-manager | Must | pass: functional coverage >= 95 [A24] % for every security block | Inspection | Frozen |
| REQ-SW-003 | [Both] Firmware update | The reference firmware shall update the inactive flash bank and switch banks only after verification. | Safe update (MR-007). | PR-007 | product-manager | Must | pass: power loss during update boots the old image | Demonstration | Frozen |

### PROC

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Prod] Process | The production design shall be portable to any partner process that offers embedded flash, OTP and a standard-cell library. | Several manufacturers (MR-009). | PR-009 | chief-architect | Must | pass: technology-dependent cells isolated in wrappers | Inspection | Frozen |
| REQ-PROC-002 | [Pilot] FPGA target | The pilot shall build for the reference FPGA board with the vendor's standard flow. | Pilot form (ADR-0001) (MR-001). | PR-015 | cad-engineer | Must | pass: bitstream builds and runs WL-09 | Demonstration | Frozen |

## 4. Sizing used by REQ-PERF-002 and REQ-PERF-005

Host flash read: 4 lines × 50 MHz ÷ 8 = 25 MB/s [A15]; 32 MB [A3] takes about 1.34 s [A3][A15]. SHA-256 at 25 MB/s [A6] hides behind the read, leaving about 0.66 s [A2][A3][A15] for RoT boot, signature checks and margin inside 2 s [A2].

## 5. Change control

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD 0.1 | none |
| 0.2 | 2026-12-14 | Rows accepted by the chief-architect | none |
| 0.3 | 2026-12-14 | Rows frozen before the G2 record | none |

## 6. Withdrawn requirements

None yet.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1.

## Assumptions

- [A1] RoT boot target of WL-01 [S1].
- [A2] Host release target of WL-02 [S1].
- [A3] Host flash size of WL-02 [S1].
- [A4] Signing latency of WL-03 [S1].
- [A5] CoreMark/MHz floor of WL-08 [S1].
- [A6] Hash rate equal to the quad-SPI read rate (section 4).
- [A7] AES rate of WL-07 [S1].
- [A8] Pilot boot-flow time at the FPGA clock; chief-architect estimate.
- [A9] Largest key of WL-01 (RSA-3072).
- [A10] Boot ROM size for the RSA verify, SHA driver and boot policy; estimate.
- [A11] SRAM for firmware data, RSA working memory and hash buffers; estimate.
- [A12] Two 512 KB banks for the WL-06 A/B images.
- [A13] OTP for life-cycle state, root secrets, version counters and manufacturing data; estimate.
- [A14] Typical embedded-flash qualification targets; partner to confirm.
- [A15] Quad SPI at 50 MHz on both SPI ports.
- [A16] GPIO count for host reset, power-good, straps and status; estimate.
- [A17] Core clock that meets the boot and hashing rows at 40 nm-class with flash wait states; estimate.
- [A18] Pilot FPGA clock.
- [A19] Active power estimate at 100 MHz with crypto engines running.
- [A20] Die-area cap for the partner's unit cost (NRE model unit cost).
- [A21] Pilot LUT cap.
- [A22] Pin count for the listed interfaces plus power.
- [A23] Industrial ambient range, as commodity TPMs offer.
- [A24] Coverage goal set by the requirements engineer for evaluation readiness.
- [A25] 40 nm-class reference for analysis; partners choose the node.
