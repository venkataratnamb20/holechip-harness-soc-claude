# Power states: client NPU IP (CN-4K)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-POWER-STATES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Integration:** CN-4K is an IP block inside a licensee's client SoC. It has no host-visible PCI power states of its own; the SoC power controller moves it between the states below through the request and acknowledge handshake of REQ-IF-004, and the Windows or Linux driver asks the SoC for those moves. Power and latency numbers come from `docs/product-research/requirements/ppa-budget.md` [S1]; the pilot states come from its pilot trees.

## 1. Production device states

Reference configuration on the 5 nm-class reference node, typical corner [S1].

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D0-active | All domains on; MAC array, non-GEMM unit, DMA and 2048 [S1] KiB local SRAM running at 1.25 [S1] GHz; peak shown | 1500 [S1] | mW | — | — | — | REQ-PWR-001, REQ-PWR-005 |
| D0-idle | All domains powered, sub-block clocks gated, SRAM contents kept | 20 [S1] | mW | <= 5 µs [S1] | <= 10 µs [S1] | Job doorbell write on the AXI4-Lite port; context interrupt | REQ-PWR-003, REQ-PWR-005 |
| Retention | Compute, DMA and all but 64 [S1] KiB of SRAM power-gated; firmware and descriptors kept in the retained 64 [S1] KiB; always-on wake logic on | 0.5 [S1] | mW | <= 100 µs [S1] | <= 200 µs [S1] | Power-controller request on the handshake; doorbell latched by always-on logic | REQ-PWR-004, REQ-PWR-005 |
| Off | Every domain power-gated, nothing retained; firmware reloaded and re-authenticated on exit | 0.05 [S1] | mW | <= 100 µs [S1] | <= 2000 µs [S1] | Power-controller request on the handshake | REQ-PWR-005, REQ-SEC-003 |

## 2. Pilot tile states

Sky130 pilot at 1.8 [S3] V and 50 [S2] MHz.

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | Clock running; 4 × 4 MAC array, softmax and RMSNorm unit, requantisation and IO active on WL-13 | 10 [S1] | mW | — | — | — | REQ-PWR-006 |
| Clock-stopped (pilot) | Host stops the clock; registers and accumulators keep their contents; only leakage | 0.05 [S1] | mW | <= 1 cycle [A1] | <= 1 cycle [A1] | Host restarts the clock from the dev kit | REQ-PWR-008 |

## 3. Host mapping

| Host or SoC view | CN-4K state | Who requests it |
| --- | --- | --- |
| Job running | D0-active | Driver submits a job (doorbell) |
| No job queued, NPU expected soon (camera on, call active) | D0-idle | Hardware, when the job queue empties |
| NPU unused for a while (licensee policy) | Retention | Driver through the SoC power controller |
| System sleep or NPU disabled | Off | SoC power controller |

The idle timeouts are licensee policy; the IP documents the latencies above so the licensee can set them.

## 4. Transitions

| From | To | Latency | Steps | Req |
| --- | --- | --- | --- | --- |
| D0-active | D0-idle | <= 5 µs [S1] | Gate sub-block clocks | REQ-PWR-005, REQ-CLK-003 |
| D0-idle | D0-active | <= 10 µs [S1] | Ungate clocks, restart pipelines | REQ-PWR-005 |
| D0-idle | Retention | <= 100 µs [S1] | Drain DMA, save context to retained SRAM, isolate and power-gate | REQ-PWR-005 |
| Retention | D0-active | <= 200 µs [S1] | Power ramp, restore context, resume firmware | REQ-PWR-005 |
| D0-idle | Off | <= 100 µs [S1] | Drain DMA, isolate and power-gate | REQ-PWR-005 |
| Off | D0-active | <= 2000 µs [S1] | Power ramp, firmware load, firmware authentication by the SoC root of trust, initialisation | REQ-PWR-005, REQ-SEC-003 |

## 5. Duty-cycle average power

Background effect during a call (WL-06, WL-07): one frame every 33.3 ms [A2] at 30 [S4] frames/s, with at most 1 [S4] mJ of NPU energy per frame, gives at most 30 mW of active energy rate [S4][A2]. Between frames the core sits in D0-idle at up to 20 [S1] mW. Because the 1 mJ per-frame figure already covers the frame's active time, the call-long average is at most about 30 mW plus the idle share; the idle share is bounded by 20 mW [S1][A2], so the average stays under 50 mW [S1][S4][A2], about 3% [A2] of the 1,500 mW peak [S1].

## 6. DVFS operating points

One operating point is specified for the MVP: 1.25 [S1] GHz at nominal voltage on the reference node. Licensees may add lower points; the IP's timing is closed at nominal only (REQ-CLK-001), so lower points are the licensee's characterisation.

## 7. Platform hooks

- The power-state handshake (REQ-IF-004) is a request and acknowledge pair per transition; the interface file lists it.
- Two interrupt lines, one per context (REQ-IF-003), wake the driver on completion and errors.
- The pilot has no power-management pins; the dev kit controls its clock (REQ-PWR-008).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: Power (production) root 1,500 mW; Idle power 20 mW; Retention power 0.5 mW with 64 KiB retained; Off power 0.05 mW; transition latencies D0-idle 5 and 10 µs, Retention 100 and 200 µs, Off 100 and 2,000 µs; SRAM 2,048 KiB; clock 1.25 GHz; pilot power 10 mW and clock-stopped 0.05 mW.
- [S2] Tiny Tapeout, `ttsky-verilog-template` `src/config.json`, retrieved 2026-12-14: `CLOCK_PERIOD` 20 ns, 50 MHz. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json
- [S3] SkyWater `sky130_fd_sc_hd__dfxtp_1` liberty JSON, characterisation corner `tt_100C_1v80` (1.80 V typical), retrieved 2026-12-14. https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/e95890ac25f7109e8cb0347b586a41edb48f52f3/cells/dfxtp/sky130_fd_sc_hd__dfxtp_1__tt_100C_1v80.lib.json
- [S4] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-06 at 30 frames/s; WL-07 at most 1 mJ per frame.

## Assumptions

- [A1] Pilot clock stop and restart take effect within one clock edge, because the pilot has no power gating; the dev kit's clock source controls it.
- [A2] Duty-cycle arithmetic: 1,000 ms ÷ 30 = 33.3 ms per frame; 1 mJ × 30 frames/s = 30 mW; plus at most 20 mW of D0-idle between frames gives under 50 mW; 50 ÷ 1,500 ≈ 3%. The bound is conservative because idle time and frame time overlap.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: four production states and two pilot states from the PPA budget, transitions, call duty cycle |
| 1.0 | 2026-12-14 | example product owner | Approved for G2 (auto) |
