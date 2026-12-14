# Interfaces: Wren open NPU

**Product:** Wren open NPU IP for wearable, hearable and IoT SoCs
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

The production product is an IP block, so its interfaces are on-chip ports, not pins; the pilot test die has pins. Host-bus choice: AMBA AXI4 for the IP (forced by MR-009) and SPI for the pilot (ADR-0003).

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| AXI4 manager | Memory | AMBA AXI4 [S1] | 128 bits [A1] | one beat per cycle at 500 MHz [A2], 8 GB/s peak [A3] | Model weights, activations and DMA to partner SoC memory | REQ-IF-001, REQ-MEM-003 |
| AXI4 subordinate | Host | AMBA AXI4 [S1] | 32 bits [A1] | up to 500 MHz [A2] | Control registers, local-memory loading by the host | REQ-IF-002 |
| Completion and fault interrupt | IO | — | 1 signal [A4] | — | Run complete or fault to the host interrupt controller | REQ-IF-003 |
| Debug test access port | Debug | IEEE 1149.1 [S2] with RISC-V external debug | TDI, TDO, TCK, TMS [S2] | 25 MHz TCK [A5] | Halt, step, memory access; gated by debug-enable | REQ-DBG-001, REQ-SEC-003 |
| Debug-enable input | IO | — | 1 signal [A4] | — | SoC lifecycle controller allows or blocks debug | REQ-SEC-003 |
| Clock and reset | Clock | — | 2 signals [A4] | 500 MHz [A2] | Single core clock and active-low reset from the SoC | REQ-CLK-001 |
| Power-management handshake | IO | — | request and acknowledge, 2 signals [A4] | — | Idle, retention and off entry with the SoC power controller | REQ-PWR-005 |

## 2. Pilot test die interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SPI target | Host | SPI mode 0 | 4 pins [A6] | <= 10 MHz [A7] | Load program and WL-14 inputs; read results | REQ-IF-004 |
| JTAG | Debug | IEEE 1149.1 [S2] | 4 pins [S2] | <= 10 MHz [A7] | RISC-V external debug on the pilot | REQ-DBG-001 |
| Status outputs | IO | — | 3 pins [A6] | — | Done, error and busy flags | REQ-IF-004 |
| Clock and reset | Clock | — | 2 pins [A6] | 50 MHz [A8] | Core clock from the bring-up board; active-low reset | REQ-CLK-002 |

### Pin map

| Pins | Direction | Signal | Notes |
| --- | --- | --- | --- |
| P1 to P4 | in, in, in, out | SPI SCK, CS_N, MOSI, MISO | SPI target |
| P5 to P8 | in, in, in, out | TCK, TMS, TDI, TDO | JTAG |
| P9 to P11 | out | DONE, ERROR, BUSY | status |
| P12, P13 | in | CLK, RST_N | clock and reset |

Thirteen signal pins [A6] are used, plus supplies; the MPW package pin count is confirmed in S12 (open item IO-01).

## 3. Electrical and timing notes

- Production: on-chip ports follow the partner's timing; AXI4 runs in the NPU clock domain, and a partner adds a clock-domain crossing if its fabric runs on another clock.
- Pilot: pad drive and speed come from the IHP SG13G2 IO library; the pilot keeps IO rates at or below 10 MHz [A7] until the pad data is read.

## 4. Open items

- IO-01: confirm the sample package pin count and pad ring for the Europractice IHP run (owner requirements-engineer, due G8, RISK-007).

## Sources

- [S1] Arm, AMBA AXI protocol specification (AXI4), as named in the brief's integration constraint; read in S4.
- [S2] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009 (IEEE 1149.1 uses TDI, TDO, TCK and TMS), as listed in the interface-spec skill catalogue. https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf

## Assumptions

- [A1] Bus widths from SRS assumption A17.
- [A2] Production clock from SRS assumption A2.
- [A3] Peak = 128 bits ÷ 8 × 500 MHz; sustained at 30% of peak still covers the 1.35 GB/s of REQ-MEM-003.
- [A4] Signal counts of the integration ports, requirements-engineer judgement.
- [A5] Debug clock, typical for on-chip debug transports.
- [A6] Pilot pin plan above.
- [A7] Pilot IO rate cap pending IHP pad data.
- [A8] Pilot clock from SRS assumption A14.
