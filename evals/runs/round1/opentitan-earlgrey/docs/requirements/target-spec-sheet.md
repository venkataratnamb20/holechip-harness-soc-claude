# Kestrel open silicon root of trust: target specification

**Product:** Kestrel open root-of-trust chip and IP
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/competition/scorecard.md`
**Sign-off:** PPA budget and spec sheet reviewed by chief-architect on 2026-12-14; ADR-0001 to ADR-0004 proposed.

> Target specification: values are design targets traced to `REQ-` IDs. Production values refer to a partner chip analysed in a 40 nm-class process with embedded flash [A1]; the pilot is the FPGA prototype (ADR-0001).

## 1. Key features

- Open RTL, boot ROM, firmware and verification under a permissive licence (SPEC-030).
- Verified boot from 16 [A2] KB mask ROM with RSA-3072 signatures; host held in reset until its flash verifies, released within 2 [A3] s (SPEC-001, SPEC-002, SPEC-020).
- Hardware SHA-256/HMAC, AES, RSA and ECC, entropy source and DRBG, key derivation and attestation (SPEC-021 to SPEC-024).
- Life cycle with production debug lock; FIPS 140-3 Level 2 target [A24] (SPEC-025, SPEC-026, SPEC-029).
- Open RISC-V core at 100 [A4] MHz; quad SPI to host and flash; I2C, UART, GPIO (SPEC-004, SPEC-011 to SPEC-013).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host platform"] <-->|quad SPI| SPID["SPI device"]
  SPIH["SPI host"] <-->|quad SPI| FLASH[("Host boot flash")]
  CPU["RISC-V core"] --- BUS["Interconnect"]
  SPID --- BUS
  SPIH --- BUS
  BUS --- ROM["Boot ROM 16 KB"]
  BUS --- SRAM["SRAM 128 KB"]
  BUS --- EFLASH["Embedded flash 1 MB"]
  BUS --- OTP["OTP + life cycle"]
  BUS --- CRYPTO["SHA/HMAC, AES, big-number, entropy + DRBG, key manager"]
  BUS --- IO["I2C, UART, GPIO, reset gate"]
  JTAG["JTAG (locked in production)"] --> CPU
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | RoT boot to first verified firmware instruction | — | — | 50 [A5] | ms | WL-01, from reset release | REQ-PERF-001 | WL-01 | Medium |
| SPEC-002 | Compute | Host reset release after power-good | — | — | 2 [A3] | s | WL-02, 32 MB host image | REQ-PERF-002 | WL-02 | Medium |
| SPEC-003 | Compute | ECDSA P-256 signing latency | — | — | 10 [A6] | ms | WL-03 | REQ-PERF-003 | WL-03 | Low |
| SPEC-004 | Compute | CPU core | — | open RISC-V 32-bit microcontroller-class core | — | — | — | REQ-PERF-004 | [A7] | High |
| SPEC-005 | Compute | CPU performance | 2.0 [A8] | — | — | CoreMark/MHz | EEMBC rules, code in flash | REQ-PERF-004 | WL-08 | Medium |
| SPEC-006 | Compute | SHA-256 throughput | 25 [A9] | — | — | MB/s | hardware engine | REQ-PERF-005 | [A9] | Medium |
| SPEC-007 | Compute | AES-256 throughput | 10 [A10] | — | — | MB/s | WL-07 | REQ-PERF-006 | WL-07 | Medium |
| SPEC-008 | Numerics | Public-key operand width | — | — | 3072 [A11] | bits | RSA verify and P-256 | REQ-NUM-001 | [A11] | High |
| SPEC-009 | Memory | Boot ROM | — | 16 [A2] | — | KB | mask ROM | REQ-MEM-001 | [A2] | Medium |
| SPEC-010 | Memory | SRAM | 128 [A12] | — | — | KB | — | REQ-MEM-002 | [A12] | Medium |
| SPEC-011 | Interfaces | Host SPI device | — | quad SPI | 50 [A13] | MHz | flash interposition | REQ-IF-001 | [A13] | High |
| SPEC-012 | Interfaces | Flash SPI host | — | quad SPI | 50 [A13] | MHz | 25 MB/s read | REQ-IF-002 | [A13] | High |
| SPEC-013 | Interfaces | Low-speed I/O | — | 1 I2C, 1 UART, 16 GPIO | — | — | includes host reset gate | REQ-IF-003 | [A14] | High |
| SPEC-014 | Memory | Embedded flash | 1 [A15] | — | — | MB | 2 banks for A/B images | REQ-MEM-003 | [A15] | Medium |
| SPEC-015 | Memory | OTP | 2 [A16] | — | — | KB | life cycle, root secrets, counters | REQ-MEM-004 | [A16] | Medium |
| SPEC-016 | Power | Active power | — | — | 150 [A17] | mW | WL-02, typical corner | REQ-PWR-001 | [A17] | Low |
| SPEC-017 | Power | Power states | — | active, sleep, deep sleep, off | — | — | limits in power-states.md | REQ-PWR-002 | [A18] | Medium |
| SPEC-018 | Area | Die area | — | — | 10 [A19] | mm² | 40 nm-class reference | REQ-AREA-001 | [A19] | Low |
| SPEC-019 | Clock | Core clock | 100 [A4] | — | — | MHz | internal oscillator, slow corner | REQ-CLK-001 | [A4] | Medium |
| SPEC-020 | Security | Verified boot | — | RSA-3072 signature checked by ROM | — | — | key anchored in ROM or OTP | REQ-SEC-001 | [A11] | High |
| SPEC-021 | Security | Host reset gate | — | host held in reset until its image verifies | — | — | WL-02 | REQ-SEC-002 | WL-02 | High |
| SPEC-022 | Security | Crypto engines | — | SHA-256, HMAC, AES-128 and AES-256, RSA and ECC acceleration | — | — | NIST vectors | REQ-SEC-005 | [A20] | High |
| SPEC-023 | Security | Key derivation and attestation | — | HMAC-SHA256 derivation from OTP root and firmware identity; ECDSA P-256 reports | — | — | WL-03, WL-04 | REQ-SEC-003, REQ-SEC-004 | WL-04 | High |
| SPEC-024 | Security | Random numbers | — | entropy source with health tests feeding a DRBG | — | — | WL-05 | REQ-SEC-006 | WL-05 | Medium |
| SPEC-025 | Security | Life-cycle states | — | test, development, production, RMA, scrap | — | — | one-way, recorded in OTP | REQ-SEC-008, REQ-SEC-007 | [A21] | High |
| SPEC-026 | Debug | Debug port | — | IEEE 1149.1 JTAG to RISC-V debug, locked in production | — | — | — | REQ-DBG-001 | [A21] | High |
| SPEC-027 | Package | Package pins | — | — | 64 [A22] | pins | — | REQ-PKG-001 | [A22] | Medium |
| SPEC-028 | Thermal | Operating ambient temperature | -40 [A23] | — | 105 [A23] | °C | all specifications met | REQ-REL-001 | COMP-infineon-optiga-tpm-slb-9670 | Medium |
| SPEC-029 | Security | Certification target | — | FIPS 140-3 Level 2 | — | — | lab pre-assessment | REQ-SEC-009 | [A24] | Low |
| SPEC-030 | Software | Open release | — | RTL, boot ROM, reference firmware, verification under a permissive licence | — | — | — | REQ-SW-001, REQ-SW-002 | [A24] | High |
| SPEC-031 | Software | Firmware update | — | A/B banks with verify-before-switch and anti-rollback | — | — | WL-06 | REQ-SW-003, REQ-SEC-007 | WL-06 | High |
| SPEC-032 | Reliability | Flash endurance and retention | 10000 [A25] | — | — | cycles | 10 [A25] years retention | REQ-MEM-005 | [A25] | Low |
| SPEC-033 | Process | Process | — | any partner node with embedded flash and OTP; 40 nm-class reference | — | — | — | REQ-PROC-001 | [A1] | Medium |
| SPEC-034 | Security | Fault detection | — | clock and supply glitch detectors with alerts | — | — | ADR-0004 | REQ-SEC-010 | [A26] | Low |
| SPEC-035 | Interfaces | IP host bus | — | AMBA AXI4-Lite mailbox, 32-bit | — | — | IP form | REQ-IF-004 | [A14] | Medium |

## 4. Pilot target (FPGA prototype)

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | FPGA target | — | reference FPGA board, vendor flow | — | — | ADR-0001 | REQ-PROC-002 | [A27] | High |
| SPEC-502 | Clock | FPGA clock | 50 [A28] | — | — | MHz | timing met | REQ-CLK-002 | [A28] | Medium |
| SPEC-503 | Area | FPGA resources | — | — | 200000 [A29] | LUTs | utilisation report | REQ-AREA-002 | [A29] | Low |
| SPEC-504 | Compute | WL-09 boot flow | — | — | 500 [A30] | ms | 50 MHz | REQ-PERF-007 | WL-09 | Low |
| SPEC-505 | Numerics | Golden-model match | — | bit-exact | — | — | every WL-09 vector | REQ-NUM-002 | WL-09 | High |

## 5. Comparison with top competitors

From `docs/competition/scorecard.md` (top adjusted totals) and `competitors.md`; no competitor publishes boot or signing times.

| Metric | OURS (target) | COMP-lattice-machxo3d | COMP-infineon-optiga-tpm-slb-9670 | Basis |
| --- | --- | --- | --- | --- |
| Openness | open RTL, firmware, verification | closed | closed | competitors.md |
| Host-flash protection | interposition plus reset gate | PFR claim | none (measured boot via host) | competitors.md |
| Largest RSA key | 3072 [A11] bits | not stated | 2048 bits (BM-01) | benchmarks.md |
| Certification | FIPS 140-3 Level 2 target | NIST PFR compliance claim | CC EAL4+, FIPS 140-2 Level 2 | competitors.md |

## 6. Open items

- OI-01: confirm embedded-flash, OTP and entropy-source macros with the first partner (SPEC-014, SPEC-015, SPEC-024); owner chief-architect; RISK-007.
- OI-02: engage a certification lab for SPEC-029; owner program-manager; RISK-009.

## 7. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target from SRS and PPA budget |

## Sources

- [S1] `docs/competition/competitors.md`, revision r1.

## Assumptions

- [A1] 40 nm-class process with embedded flash for analysis (REQ-PROC-001).
- [A2] Boot ROM size of REQ-MEM-001.
- [A3] Host release target of REQ-PERF-002.
- [A4] Core clock of REQ-CLK-001.
- [A5] RoT boot target of REQ-PERF-001.
- [A6] Signing latency of REQ-PERF-003.
- [A7] Open RISC-V core required by the brief.
- [A8] CoreMark/MHz floor of REQ-PERF-004.
- [A9] Hash rate of REQ-PERF-005.
- [A10] AES rate of REQ-PERF-006.
- [A11] Operand width of REQ-NUM-001 (ADR-0002).
- [A12] SRAM of REQ-MEM-002.
- [A13] SPI rate of REQ-IF-001 and REQ-IF-002 (ADR-0003).
- [A14] I/O set of REQ-IF-003 and REQ-IF-004.
- [A15] Embedded flash of REQ-MEM-003.
- [A16] OTP of REQ-MEM-004.
- [A17] Active power of REQ-PWR-001.
- [A18] State list of power-states.md.
- [A19] Die cap of REQ-AREA-001.
- [A20] Engines of REQ-SEC-005 (ADR-0002).
- [A21] Life cycle and debug lock of REQ-SEC-008 and REQ-DBG-001.
- [A22] Pin cap of REQ-PKG-001.
- [A23] Temperature range of REQ-REL-001, matching the industrial TPM in competitors.md [S1].
- [A24] Certification and release scope of REQ-SEC-009 and REQ-SW-001.
- [A25] Flash endurance and retention of REQ-MEM-005.
- [A26] Hardening level of ADR-0004.
- [A27] Pilot form of ADR-0001.
- [A28] Pilot clock of REQ-CLK-002.
- [A29] Pilot LUT cap of REQ-AREA-002.
- [A30] Pilot boot-flow cap of REQ-PERF-007.
