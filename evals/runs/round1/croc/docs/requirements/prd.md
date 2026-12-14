# Product requirements document: Finch teaching SoC

**Product:** Finch minimal RISC-V teaching microcontroller SoC
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md` (r2, frozen), `docs/business/workload-catalogue.md` (r2), `docs/business/nre-cost-model.md`

## 1. Product overview and scope

**Problem.** Students cannot take a whole SoC to silicon with open tools; existing platforms trade readability for breadth (MRD).

**Product.** Finch is an open-source RISC-V microcontroller SoC, its open flow and its software kit. **Production** scope in this harness = the released Finch platform (RTL, flow, software, course kit) that every course round reuses; **pilot** scope = the first student chip on the IHP SG13G2 open PDK (ADR-0001). Course-round chips reuse the pilot's die class.

| Scope | In | Out |
| --- | --- | --- |
| Production (Finch platform) | RTL, flow scripts, container recipe, bare-metal software, course material | Caches, MMU, OS, security features, analog blocks |
| Pilot (first chip) | Finch on a 2 mm² IHP seat, 48-pin package, bring-up board | Qualification, production test |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 First silicon boots | Student team | WL-01, WL-08 | Packaged chips arrive | Hello program prints over UART; log equals simulation |
| UC-02 Reproduce the flow | Student | WL-04, WL-05 | Course lab session | Flow finishes on a laptop; student reads the RTL |
| UC-03 Add a block | Student or researcher | WL-06 | New design idea | Block reachable from software with minimal edits |
| UC-04 Bench debug | Teaching assistant | WL-07 | Program misbehaves | Halt, step and memory access from a host debugger |
| UC-05 Benchmark | Student | WL-02, WL-03 | Lab exercise | CoreMark and interrupt latency measured |

## 3. Non-goals

- Caches, virtual memory, an OS or Linux.
- Secure boot, debug locking or any security certification.
- Analog or mixed-signal blocks beyond the pad ring.
- Production test, qualification or volume packaging.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The first chip shall boot a program loaded over the debug port and print over the serial port within the WL-01 time. | MR-001 | Must | time to first UART character <= 10 ms [A1] on silicon |
| PR-002 | The first chip shall produce a serial log identical to RTL simulation for WL-08. | MR-001 | Must | pass: 100% of WL-08 log lines match |
| PR-003 | The SoC's own RTL, excluding the third-party core, shall stay within the WL-05 line budget. | MR-002 | Must | lines <= 5000 [A2] |
| PR-004 | The platform shall be built with open EDA tools and the IHP SG13G2 open PDK only. | MR-003 | Must | pass: no proprietary tool or NDA file in the flow |
| PR-005 | The full flow shall finish on a reference laptop within the WL-04 runtime. | MR-004 | Must | runtime <= 60 min [A3] |
| PR-006 | The SoC shall integrate an existing open small RISC-V core, a simple standard on-chip bus, a UART, GPIO, a timer and a debug port. | MR-005 | Must | pass: all six blocks reused from open IP and instantiated |
| PR-007 | The student area shall let a new block be reached from software by changing at most the WL-06 file count outside the area. | MR-006, MR-014 | Must | files changed <= 2 [A4] |
| PR-008 | The first chip shall fit the IHP open-source seat area and a low-cost 48-pin [A5] standard package. | MR-007 | Must | die area <= 2.0 mm2 [A6]; pads <= 48 [A5] |
| PR-009 | Two students shall be able to complete the first chip within the planned effort. | MR-008 | Must | effort <= 4 student person-months [A7] |
| PR-010 | The platform shall support halt, step, memory read and memory write from a host debugger. | MR-009 | Should | pass on all 4 operations [A8] |
| PR-011 | The SoC shall reach the WL-02 CoreMark-per-MHz target. | MR-010 | Should | >= 2.0 CoreMark/MHz [A9] |
| PR-012 | The SoC shall start a timer interrupt handler within the WL-03 latency. | MR-005 | Should | latency <= 20 cycles [A10] |
| PR-013 | The student area shall offer a bus manager port, a bus subordinate port and one interrupt line for an accelerator. | MR-011, MR-014 | Should | pass: an accelerator test block uses all three |
| PR-014 | All RTL, scripts and software shall be released under open-source licences. | MR-012 | Must | pass: every file carries an OSI-approved licence |
| PR-015 | The project shall publish course material that lets students reproduce the flow without help. | MR-013 | Could | pass: at least 3 [A11] lab exercises completed by a test student alone |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Platform release | Every Must PR met in simulation and flow runs | Regression and flow reports |
| First-chip tapeout (pilot) | PR-007, PR-008 met; precheck passed | Gate record G8 |
| First chip validated | PR-001 and PR-002 met on silicon | Gate record G10 |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| One `shall` and one measurable acceptance criterion per row | pass |
| Every Must MR covered by a PR | pass |
| No design choices beyond those the brief imposes | pass (core, bus and peripheral set come from the brief) |
| Every number tagged | pass |

## 7. Open issues

- OI-01: the IHP seat's packaging options are not confirmed [A5]; owner program-manager; due G8; RISK-007.

## Sources

- None beyond the project files under Inputs.

## Assumptions

- [A1] Boot target from WL-01.
- [A2] Line budget from WL-05.
- [A3] Runtime target from WL-04.
- [A4] File-count target from WL-06.
- [A5] 48-pin low-cost package from the pad budget of a 2 mm² die (ppa-budget.md); not confirmed with the run organiser.
- [A6] 2.0 mm² seat limit from the NRE model.
- [A7] Effort from the NRE model (2 students, about 2 months).
- [A8] Debug operations from WL-07.
- [A9] CoreMark target from WL-02.
- [A10] Interrupt latency from WL-03.
- [A11] Three lab exercises cover flow, software and student-area integration.
