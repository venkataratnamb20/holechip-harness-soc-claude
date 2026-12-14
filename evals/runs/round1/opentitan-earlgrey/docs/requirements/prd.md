# Product requirements document: Kestrel open silicon root of trust

**Product:** Kestrel open root-of-trust chip and IP
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md` (r2, frozen), `docs/business/workload-catalogue.md`, `docs/competition/competitive-brief.md`

## 1. Product overview and scope

**Problem.** Platform owners cannot inspect the closed root-of-trust chips they depend on (MRD).

**Product.** Kestrel is an open root of trust: a discrete chip built by commercial partners for data-centre and client platforms (IDEA-01) and the same design as IP (IDEA-02). It verifies its own firmware from ROM, verifies the host's boot flash before releasing host reset, derives and stores keys, attests, and runs control firmware on an open RISC-V core. The pilot is an FPGA prototype (ADR-0001).

| Scope | In | Out |
| --- | --- | --- |
| Production (partner chip and IP) | RoT functions, life cycle, debug lock, MCU I/O, certification readiness | TPM command set, payment-grade physical certification, process choice |
| Pilot (FPGA prototype) | Boot ROM, crypto engines and host-flash flow on FPGA (WL-09) | Embedded flash, OTP and entropy-source silicon, power, physical attacks |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 RoT boot | RoT chip | WL-01 | Reset release | Only signed RoT firmware runs |
| UC-02 Platform boot | Server platform | WL-02 | Power-good | Host released from reset only after its flash verifies |
| UC-03 Attestation | Remote verifier | WL-03, WL-04 | Challenge | Signed report of identity and firmware |
| UC-04 Update | Platform operator | WL-06 | New firmware | New image active, old image kept, rollback blocked |
| UC-05 Evaluation | Certification lab | all | Evaluation start | Design, firmware and verification collateral available |

## 3. Non-goals

- TPM command-set compatibility.
- Payment-grade physical-attack certification.
- Choosing the production process node (partners decide).
- Silicon power, flash or entropy evidence from the pilot.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The device shall run its first instruction from immutable ROM and execute only firmware whose signature verifies, within 50 [A1] ms of reset release. | MR-001 | Must | pass on signed images and fail on tampered ones; boot <= 50 [A1] ms |
| PR-002 | The device shall hold the host in reset until the host boot flash verifies, releasing it within 2 [A2] s of power-good for a 32 [A3] MB image. | MR-002 | Must | release <= 2 [A2] s on WL-02; no release on a tampered image |
| PR-003 | The device shall derive device-unique keys bound to the verified firmware identity. | MR-003 | Must | pass: keys change when firmware identity changes and stay stable otherwise |
| PR-004 | The device shall sign attestation reports of its identity and firmware within 10 [A4] ms. | MR-004 | Must | signing latency <= 10 [A4] ms on WL-03 |
| PR-005 | The device shall provide hardware hashing, symmetric encryption and public-key acceleration for the WL-01 to WL-07 algorithms. | MR-005 | Must | pass: each WL algorithm runs on hardware engines |
| PR-006 | The device shall generate random numbers from a hardware entropy source with continuous health tests. | MR-006 | Must | pass: health tests run continuously and stop output on failure |
| PR-007 | The device shall update its firmware with a fallback image and reject rollback to older versions. | MR-007 | Must | pass: interrupted update boots the old image; older version rejected |
| PR-008 | The device shall connect to the host and to flash through standard SPI, I2C, UART and GPIO interfaces. | MR-008 | Must | pass: each interface demonstrated on the platform board |
| PR-009 | The release shall publish RTL, firmware and verification collateral under a permissive licence. | MR-009 | Must | pass: release audit finds each item and the licence |
| PR-010 | The device shall enforce a life cycle from manufacturing to end of life and lock debug access in production. | MR-010 | Must | pass: debug unreachable in the production state |
| PR-011 | The product shall ship the documentation and verification evidence a security evaluation lab needs. | MR-011 | Must | pass: lab accepts the evaluation scope |
| PR-012 | The IP form shall attach to a host SoC through a standard on-chip bus. | MR-012 | Should | pass: integrates in a reference SoC without glue logic |
| PR-013 | The device shall detect basic fault-injection attempts on key operations. | MR-013 | Could | pass: injected clock and voltage glitches raise an alert |
| PR-014 | The device shall run control firmware on an open RISC-V microcontroller-class core at no less than 2.0 [A5] CoreMark/MHz. | MR-014 | Must | >= 2.0 [A5] CoreMark/MHz |
| PR-015 | The FPGA prototype shall run WL-09 bit-exact with the golden model. | MR-001, MR-002 | Must | pass: every WL-09 vector matches |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Pilot validated | PR-015 met on FPGA | FPGA run logs |
| Open release | Every `Must` PR verified in simulation or on FPGA; PR-009 audit | Gate records, traceability matrix |
| Partner silicon | Every `Must` PR verified on silicon; PR-011 lab scope accepted | Partner gate records |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| One `shall` and a measurable criterion per row | pass |
| Every `Must` MR covered | pass |
| No design choices in the PRD | pass |
| Every number tagged | pass |

## 7. Open issues

- OI-01: the physical-hardening level (PR-013) is decided by ADR in S3; owner chief-architect; RISK-010.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1.

## Assumptions

- [A1] RoT boot target of WL-01 [S1].
- [A2] Host release target of WL-02 [S1].
- [A3] Host flash size of WL-02 [S1].
- [A4] Signing latency of WL-03 [S1].
- [A5] CoreMark/MHz floor of WL-08 [S1].
