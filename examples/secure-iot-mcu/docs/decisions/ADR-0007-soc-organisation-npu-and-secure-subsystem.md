# ADR-0007: SoC organisation: command-driven NPU with an NVM weight port, OpenTitan-class secure subsystem on a 64 MHz crypto clock

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect; to be accepted by the example's product owner at G3
- Stage: S4
- Related: CAND-01, CAND-02, CAND-03, CAND-04, DP-02, REQ-PERF-001, REQ-PERF-002, REQ-PERF-004, REQ-PERF-005, REQ-PERF-006, REQ-SEC-004, REQ-SEC-006, REQ-SEC-012, REQ-AREA-002, ADR-0005, ADR-0006, RISK-017

## Context

ADR-0005 and ADR-0006 fixed the cores (RV32IMC application core at 64 MHz, separate RV32IMC secure core at 32 MHz) and the buses (separate secure bus with a mailbox, dedicated NVM weight port, cJTAG). S4 had to choose the ML engine, its weight path and the secure subsystem's crypto engines. The survey (`sota-survey.md`) found three ML organisations (command-driven MAC engine, CPU SIMD, vector unit beside a matrix engine) and two public-key engine styles (programmable big-number engine, fixed-function ECC). The published P-256 scalar multiplication on the programmable engine takes 670,089 cycles [S1], which is 20.9 ms at the secure core's 32 MHz [A1] against the 20 ms of REQ-PERF-006; an unrecorded KPI run with the engines at 32 MHz confirmed a 7.2 % shortfall on ECDH [A2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01) | Command-driven 16-MAC INT8 engine with a dedicated 32-bit NVM weight port (DP-02); masked AES, SHA-2 and a programmable big-number engine clocked at 64 MHz in the secure subsystem | Every KPI passes with at least 15 % margin (RUN-82124d5b61); meets REQ-SEC-006 and REQ-SEC-012; the pilot slice is a cut of the same engine | A command set and a compiler back end to build; masked AES costs about 136 kGE [S1] | Total 8.25 in `architecture-selection.md` |
| B (CAND-02) | 16-lane INT8 vector unit with a 32 KB TCM in the application core (DP-03); same secure subsystem | Widest operator coverage, one compiler | 0.14 mm² more (RUN-92c7ddcbfb); core awake for every MAC; the pilot cannot prove its datapath | Total 7.70 |
| C (CAND-03) | Caliptra-class fixed-function ECC, SHA-2 and AES; 64-bit NVM weight port (DP-04) | Fastest WL-04 (1.032 ms, RUN-92c7ddcbfb) | Fixed P-384 ECC [S2]: misses REQ-SEC-006 and REQ-SEC-012 | Total 7.15 |
| D (CAND-04) | Minimal shared-bus MCU, unmasked compact AES, P-256 in software (DP-01) | Smallest die, 4.211 mm² (RUN-92c7ddcbfb) | Misses REQ-PERF-006 and REQ-SEC-004 | Total 5.20 |
| E (do nothing) | Leave the engines to S5 | — | S5 needs a frozen block list; the ECDH target would fail at the default 32 MHz | — |

## Decision

We choose A at design point DP-02: the highest weighted total, the only option with programmable public-key crypto and a pilot that proves its own datapath. The AES, SHA-2 and big-number engines run on a 64 MHz crypto clock derived from the same source as the application clock; the secure core and the secure bus stay at 32 MHz (REQ-PERF-010), with a synchronous 2:1 crossing. The wider 64-bit NVM port of DP-04 is not taken: WL-04 already has 58.7 % margin at DP-02 (RUN-82124d5b61) and the model does not price a wider NVM read path.

## Consequences

- Positive: every S4 KPI passes with margin (RUN-82124d5b61); REQ-SEC-006 and REQ-SEC-012 hold by programmability; the 2x2 pilot proves the production MAC and requantisation datapath (ADR-0001).
- Negative and accepted trade-offs: a second clock in the secure subsystem and its crossing; masked AES area; the NPU command set and its compiler back end (`isa.md`) are SIM-1 specific work.
- Follow-ups: S5 splits the blocks, adds the crypto clock to `clock-reset.md` and budgets the masked AES in `block-budget.md`; the FPGA prototype measures the engine's utilisation on DS-CNN layers and the energy per operation (RISK-017); the OTBN cycle counts are re-read when its P-256 code changes [S1].
- How to revisit: a measured DS-CNN utilisation below 0.3 (the sensitivity point in `design-space.md`), a buyer who rejects the masked-AES area, or an ECO that drops REQ-SEC-012 (then option C becomes competitive).

## Assumptions

- [A1] Time = cycles ÷ clock: 670,089 ÷ 32 MHz = 20.9 ms; at 64 MHz 10.5 ms.
- [A2] `npu-perf kpi --no-record` with the crypto workloads at 32 MHz on 2026-12-16 gave 21.44 ms for WL-10 (0.5 ms of firmware included), a margin of -7.2 %; the run was deliberately not recorded and has no run ID.

## Sources

- [S1] lowRISC, OpenTitan OTBN and AES documentation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md and https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-otbn` and `opentitan-aes` (P-256 scalar multiplication 670,089 cycles; masked AES about 136 kGE), accessed 2026-12-16.
- [S2] CHIPS Alliance, Caliptra hardware specification, https://raw.githubusercontent.com/chipsalliance/caliptra-rtl/main/docs/CaliptraHardwareSpecification.md, source pack `caliptra-hw-spec` (ECC secp384r1), accessed 2026-12-16.
