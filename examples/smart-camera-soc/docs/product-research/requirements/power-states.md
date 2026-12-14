# Power states: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-POWER-STATES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Integration:** SCS-1 is the main SoC of a camera or doorbell board running Linux; it controls its own states through an external PMIC and wakes from GPIO, RTC and Wi-Fi module events [S1].
**Budget:** every power and latency number below is a root of `docs/product-research/requirements/ppa-budget.md` [S2].

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | WL-12 pipeline running: sensor at 30 frames/s, ISP, H.265 main stream, H.264 sub-stream, JPEG and WL-01 detection at 20 frames/s; DRAM active; all domains on | 1000 [S2] | mW | — | — | — | REQ-PWR-001, REQ-PERF-012 |
| Idle | Network connected; sensor in standby; NPU, ISP and encoder clock-gated; application core idle; DRAM in active power-down; 2 Gb DRAM contents kept [S3] | 150 [S2] | mW | <= 10 ms [S2] | <= 50 ms [S2] | Network packet, GPIO (PIR, button), RTC timer, software timer | REQ-PWR-002 |
| Standby | Suspend to RAM: logic die power-gated except the always-on domain; DRAM in self-refresh keeps the Linux image; 32 KiB always-on SRAM retained [S2] | 25 [S2] | mW | <= 100 ms [S2] | <= 500 ms to the first encoded frame [S2] | GPIO (PIR, doorbell button), Wi-Fi module wake GPIO, RTC alarm | REQ-PWR-003, REQ-PERF-013, REQ-MEM-005 |
| Off | Only the always-on domain powered: RTC, wake logic and 32 KiB always-on SRAM; DRAM off; cold boot needed [S2] | 1 [S2] | mW | <= 200 ms [S2] | <= 3000 ms to the first encoded frame [S2] | Power button GPIO, RTC alarm | REQ-PWR-004, REQ-MEM-005 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | WL-14 layer computing at 50 MHz [S4] on the 1.2 V core [S5]; 2 KiB SRAM active | 25 [S2] | mW | — | — | — | REQ-PWR-501 |
| Idle (pilot) | Tiny Tapeout clock stopped by the dev kit; logic and SRAM leakage only; SRAM contents kept while powered | 2 [S2] | mW | <= 1 clock cycle [A1] | <= 1 clock cycle [A1] | Clock restart from the dev kit | REQ-PWR-501, REQ-MEM-501 |

## 3. Host mapping

The "host" of SCS-1 is its own Linux kernel; states map to standard Linux power-management states [A2].

| SCS-1 state | Linux state | Entered by | Left by |
| --- | --- | --- | --- |
| Active | Running, runtime PM active | Pipeline start | Pipeline stop |
| Idle | Runtime suspend of the media devices; CPU idle | Media driver runtime suspend | Media driver runtime resume |
| Standby | Suspend to RAM (`mem`) | `echo mem > /sys/power/state` from the camera application | Wake GPIO or RTC alarm |
| Off | Power off with RTC wake armed | `poweroff` | Power button or RTC alarm, cold boot |

## 4. Transitions

| From | To | Latency | Steps (budget rows) | Req |
| --- | --- | --- | --- | --- |
| Active | Idle | <= 10 ms [S2] | Stop pipeline and gate media clocks | REQ-PWR-002 |
| Idle | Active | <= 50 ms [S2] | Ungate media clocks; restart the sensor stream | REQ-PWR-002 |
| Active or Idle | Standby | <= 100 ms [S2] | Stop and flush; save context to DRAM; DRAM self-refresh entry; power-gate domains | REQ-PWR-003 |
| Standby | Active | <= 500 ms to the first encoded frame [S2] | Wake detect and power-up; DRAM self-refresh exit and core resume; sensor power-up; ISP 3A; first encoded frame | REQ-PERF-013 |
| Any | Off | <= 200 ms [S2] | Sync file systems; power off | REQ-PWR-004 |
| Off | Active | <= 3000 ms to the first encoded frame [S2] | Power ramp and boot ROM; secure boot verification; bootloader and kernel; application and sensor start | REQ-PWR-004, REQ-SEC-001 |

## 5. Duty-cycle average power

| Profile | Duty cycle | Average power | Req |
| --- | --- | --- | --- |
| Battery doorbell | 10 events a day of 30 s each in Active, the rest in Standby [A3] | (300 s x 1000 mW + 86100 s x 25 mW) ÷ 86400 s = 28.4 mW [S2][A3] | REQ-PWR-005 |
| Wired camera, continuous recording | 100% Active [A3] | 1000 mW [S2] | REQ-PWR-001 |
| Wired camera, motion-triggered recording | 2 h a day Active, the rest Idle [A3] | (7200 s x 1000 mW + 79200 s x 150 mW) ÷ 86400 s = 220.8 mW [S2][A3] | REQ-PWR-002 |

The doorbell average of 28.4 mW meets the 30 mW cap of REQ-PWR-005 [S3]. It is dominated by standby (86100 s x 25 mW = 2,152.5 J of the 2,452.5 J a day, 88%) [S2][A3], so the DRAM self-refresh power is the lever (RISK-011).

## 6. DVFS operating points

| Domain | Point | Clock | Use | Req |
| --- | --- | --- | --- | --- |
| Application core | Nominal | 1.0 GHz [S3] | Active and Idle | REQ-CLK-001 |
| Application core | Low | 500 MHz [A4] | Idle housekeeping | REQ-PWR-002 |
| NPU | Nominal | 500 MHz [S3] | WL-01 at 20 frames/s | REQ-CLK-002 |
| NPU | Low | 250 MHz [A4] | WL-03 or WL-07 only, where 30 frames/s or 2 ms leave headroom | REQ-PWR-001 |

Supply voltages per point are deferred to S4: no 22 nm library data was read in this run [A4].

## 7. Platform hooks

- External PMIC with an enable GPIO per rail group (core, DRAM, always-on, IO) and a power-good input [A5].
- Wake inputs on always-on GPIOs: PIR sensor, doorbell button, Wi-Fi module host-wake; RTC alarm from the 32.768 kHz crystal (REQ-CLK-003) [S3].
- DRAM self-refresh is controlled by the SoC's DDR3L controller; the in-package DRAM keeps its VDD and VDDQ rails in Standby [A5].

## Sources

- [S1] Project file `docs/product-research/requirements/prd.md`, version 1.0 (approved at G2): UC-03 doorbell press, PR-016.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md`, version 1.0 (approved at G2): roots of Power (production) 1,000 mW, Idle power 150 mW, Retention power 25 mW, Off power 1 mW, Power (pilot) 25 mW, Idle power (pilot) 2 mW; transition-latency roots (idle entry 10 ms, idle exit 50 ms, standby entry 100 ms, standby exit 500 ms, off entry 200 ms, off exit 3,000 ms) and their steps.
- [S3] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved at G2): REQ-PWR-001 to REQ-PWR-005, REQ-PERF-013, REQ-MEM-001, REQ-MEM-005, REQ-CLK-001 (1.0 GHz), REQ-CLK-002 (500 MHz), REQ-CLK-003.
- [S4] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved at G2): REQ-CLK-501 pilot clock 50 MHz.
- [S5] IHP, IHP-Open-PDK README, read 2026-12-14: digital core supply 1.2 V. https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] The pilot clock is gated by the Tiny Tapeout dev kit, so entering and leaving idle takes at most one cycle of the tile clock.
- [A2] Mapping to standard Linux power-management states (runtime PM, suspend to RAM, power off) chosen by the requirements engineer; the BSP (REQ-SW-004) implements it.
- [A3] Duty cycles chosen by the product manager: a doorbell with 10 events a day of 30 s; a wired camera that records continuously; a wired camera that records 2 h a day on motion.
- [A4] Low DVFS points at half the nominal clocks, chief-architect choice; voltages wait for the 22 nm library in S4.
- [A5] Board power architecture chosen by the requirements engineer: an external PMIC with rail-group enables and power-good, and DRAM rails kept in Standby.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: four production states and two pilot states from the PPA budget, Linux mapping, transitions, duty-cycle averages, DVFS points |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G2 (auto) |
