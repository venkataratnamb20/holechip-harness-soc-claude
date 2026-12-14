# Power states: Wren open NPU IP

**Product:** Wren, open RISC-V NPU IP for always-on edge devices
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** IP block inside a partner SoC (production); FPGA board (pilot)
**Numbers from:** `docs/requirements/ppa-budget.md` (Power, Idle power, Retention power, Latency WL-03 and SRAM capacity trees)

## 1. Production states

The host SoC's power controller owns the supplies; Wren requests and honours transitions through its wake input and interrupt (REQ-IF-003).

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | Job running at 1 GHz [S1]; matrix, vector and scalar clocks on as the job needs | 100 [S1] | mW | — | — | — | REQ-PWR-004, REQ-PERF-001 |
| Idle | Clocks gated; logic and all 272 KiB [S1] of local memory powered; program and model kept | 0.5 [S1] | mW | — | <= 0.5 [S1] ms | Host wake input, host write over the AXI subordinate | REQ-PWR-005, REQ-IF-003 |
| Retention | Logic power-gated; 256 KiB [S1] data memory retained; instruction memory reloaded on exit | 0.1 [S1] | mW | — | — | Host wake input | REQ-PWR-006, REQ-MEM-001 |
| Off | Supply removed by the host SoC; nothing kept; host reloads program and model | 0 [A1] | mW | — | — | Host restores power, then reset | REQ-PWR-001 |

Power values are the roots of the Power, Idle power and Retention power trees; the idle exit latency is the "Wake from idle" leaf of the Latency WL-03 tree [S1]. Entry latencies and the retention and off exit latencies have no budget row yet, so they are `—` until the chief architect adds them in S4 [A2].

## 2. Pilot states (FPGA)

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | FPGA build running the WL-17 suite | — | — | — | — | — | REQ-PROC-001 |
| Reset (pilot) | Reset held; local memory contents not guaranteed | — | — | — | — | Host releases reset | REQ-PROC-001 |

FPGA power carries no product target (WL-17 is the pilot criterion) [A3].

## 3. Duty cycle

The WL-15 duty cycle spends nearly all its time in Idle and wakes 10 times a second for keyword spotting; the average-power tree allocates 0.605 mW of the 1 mW cap [S1].

## Sources

- [S1] Project file `docs/requirements/ppa-budget.md`, revision 0.1 (2026-12-14): Power root 100 mW; Idle power root 0.5 mW; Retention power root 0.1 mW; Wake from idle 0.5 ms; local memory 272 KiB with 256 KiB data; core clock 1 GHz from REQ-PERF-001; WL-15 tree 0.605 of 1 mW.

## Assumptions

- [A1] Off draws no NPU power because the host removes the supply.
- [A2] Gap: entry and exit latencies except idle exit are not budgeted in S3.
- [A3] The pilot proves function only (ADR-0001).
