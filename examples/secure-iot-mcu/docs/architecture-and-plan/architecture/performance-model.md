# SIM-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-PERFORMANCE-MODEL | 0.2 | Draft | 2026-12-17 | performance-modeler |

The KPIs of the frozen specification evaluated at the selected design point by `npu-perf kpi` (RUN-d7dfb43097, engine version 3).

## 1. Operating point

- Design point DP-02 (`design-space.md`, ADR-0007): 16 INT8 MACs at 64 MHz with utilisation 0.9 from the engine's schedule, a 4 KB engine buffer, a 32-bit NVM weight port of 0.128 GB/s, the AES, SHA-2 and big-number engines at 64 MHz and the secure core at 32 MHz as engines of their own, on a 40 nm technology estimate (`perf/arch.toml`).
- **Reference plane.** The SRS states energies and currents at the chip boundary on a 3.0 V supply (REQ-PWR-001, REQ-PWR-002 and its A26; the workload catalogue's WL-03 and WL-05 are "energy per inference, chip boundary"). The model's energy constants describe the 1.1 V core rail, so KPI-03 and KPI-04 are `plane = "supply"` in `perf/kpis.toml`, and the run divides core-rail energy by the integrated buck converter's efficiency of 0.85 (`design-space.md`, its A10). Section 4 gives the margins with a linear regulator at the 1.7 V and 3.6 V supply ends.
- Targets are the SRS acceptance criteria. Two are unit conversions, because the metric list has no bit rate and no microjoule: KPI-06's 16 Mbit/s on 251-byte packets is 7,969 packets per second (16,000,000 ÷ 2,008 bits, rounded up) [A1]; KPI-03 and KPI-04 state 60 µJ and 45 µJ as 0.06 and 0.045 mJ.
- No `Must` `REQ-PERF-` requirement is verified by Analysis or Simulation, so every KPI below models a requirement the silicon will be tested against; REQ-PERF-003, REQ-PERF-009 and REQ-PERF-010 (Inspection) and REQ-PERF-007 (Test of the pilot) are closed by VP rows (`verification-plan.md`), not by KPIs. KPI-08 and KPI-09 of version 0.1 are retired: the die-area requirement is met by the production die fit of `pd-plan.md` (the model gives cell area, not die area), and WL-15 is a pilot workload.

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Keyword-spotting latency, WL-01 at 64 MHz | REQ-PERF-001 | WL-01 | single | <= 10 | 2.893 | ms | 71.07 | Pass | RUN-d7dfb43097 |
| KPI-02 | Anomaly-detection latency, WL-04 with weights from NVM | REQ-PERF-002 | WL-04 | single | <= 5 | 2.182 | ms | 56.37 | Pass | RUN-d7dfb43097 |
| KPI-03 | Keyword-spotting energy per inference at the 3.0 V supply, WL-01 | REQ-PWR-001 | WL-01 | single | <= 0.06 | 0.01593 | mJ/inference | 73.46 | Pass | RUN-d7dfb43097 |
| KPI-04 | Anomaly-detection energy per inference at the 3.0 V supply, WL-04 | REQ-PWR-002 | WL-04 | single | <= 0.045 | 0.01306 | mJ/inference | 70.98 | Pass | RUN-d7dfb43097 |
| KPI-05 | Secure boot of a 512 KB image, WL-08 | REQ-PERF-004 | WL-08 | single | <= 50 | 20.81 | ms | 58.39 | Pass | RUN-d7dfb43097 |
| KPI-06 | AES-128-CCM packets per second, WL-09 (16 Mbit/s) | REQ-PERF-005 | WL-09 | single | >= 7969 | 10740 | packets/s | 34.75 | Pass | RUN-d7dfb43097 |
| KPI-07 | ECDH P-256 scalar multiplication, WL-10 | REQ-PERF-006 | WL-10 | single | <= 20 | 10.97 | ms | 45.15 | Pass | RUN-d7dfb43097 |

The crypto KPIs are times at the engines' own clocks: the AES, hash and big-number engines at 64 MHz and the secure core at 32 MHz (`[[point.engine]]`), so they no longer move with the NPU's utilisation. KPI-06 is the lowest margin: the secure core's 2,000 cycles of CCM sequencing per packet (62.5 µs) cost twice the AES engine's 35 blocks (30.6 µs) (`workload-analysis.md`, its A8).

## 3. Derived duty-cycle currents (supply plane)

The always-on listening state cannot be modelled by the engine as a `rate` with `avg_power_w`: the engine adds one static power per design point over the whole period, and SIM-1's static power differs between the inference (clock tree, bus and NPU running, 1.5 mW at the core rail) and the 97 % of each 100 ms when only the audio front end and the always-on logic run. So WL-07 is derived here from the run, with every term at the 3.0 V supply.

**WL-07 always-on listening (REQ-PWR-003, at most 300 µA, 900 µW).** In Listening the application core is off; the audio front end (BLK-afe) turns PDM into MFCCs, and the NPU's listen sequencer runs WL-01 on every fifth frame and raises the keyword wake on its own (`architecture-spec.md`, section 5).

| Term | Supply power | Basis |
| --- | --- | --- |
| 10 WL-01 inferences per second | 159.3 µW | 10 × 0.01593 mJ (RUN-d7dfb43097); includes 1.5 mW of static power per inference, which assumes the core in WFI although it is off [A2] |
| Audio front end: PDM decimation and MFCC, 50 frames per second | 17.6 µW | about 11,200 wide multiply-adds per frame at 6 pJ, 3.5 million decimator adds per second at 0.3 pJ, about 10 µW of clock-gated logic, ÷ 0.85 [A3] |
| PDM microphone clock pin at 800 kHz | 72 µW | C × V² × f = 10 pF × (3.0 V)² × 0.8 MHz [A4] |
| 64 MHz RC oscillator, kept running for the front end | 51.8 µW | 40 µA at 1.1 V ÷ 0.85 [A5] |
| Leakage of the powered domains (SRAM 128 KB active, NVM standby, NPU, front-end and bus logic) | 55 µW | 47 µW at the core rail ÷ 0.85 [A6] |
| RTC, low-frequency oscillator, wake logic | 2.7 µW | the S3 sleep tree's always-on leaves [S1] |
| Buck converter quiescent power at light load | 10 µW | an estimate [A7] |
| **Total** | **368.4 µW = 122.8 µA** | 59 % below the 300 µA target [A8] |

The 900 µW budget of S3 assumed 60 µJ per inference [S1]; at 15.93 µJ the inferences are 43 % of the total, and the front end's clock pin and the RC oscillator, not the NPU, are the next levers. The block budget splits this total by block (`block-budget.md`, Listening power tree).

**WL-12 industrial duty cycle (REQ-PWR-008, at most 30 µA).** One WL-04 inference per second × 0.01306 mJ (RUN-d7dfb43097) = 13.06 µW, or 4.35 µA at 3.0 V, plus 5 µJ of feature preparation on the core per inference (1.67 µA, the S3 leaf [S1]), 5 µA to 10 µA for Thread reporting and 1 µA to 2 µA of sleep [S2], is 12.0 µA to 18.0 µA, inside 30 µA [A8].

## 4. Margins and risks

- **Supply ends (REQ-PWR-012).** A buck converter's efficiency barely depends on the input voltage, so the KPI-03 and KPI-04 energies hold from 1.7 V to 3.6 V at η 0.85. If the board leaves out the inductor and the core runs from a linear regulator, KPI-03 falls to 26.17 % margin at 3.6 V (RUN-ec2ec4d7ec) and 65.13 % at 1.7 V (RUN-43ae7e8e71), and KPI-04 to 19.29 % at 3.6 V: every energy target still holds above the 10 % gate margin, so the inductor is a recommendation in the datasheet, not a requirement.
- **Energy margins depend on unmeasured constants.** At the pessimistic set of `design-space.md` section 4 (utilisation 0.5, 6 pJ per operation, 50 pJ per NVM byte, 3 mW static, η 0.80) KPI-03 fails by 1.877 % (RUN-4e03c9f147); with the derived utilisation and the rest pessimistic it passes at 52.5 µJ. RISK-017 stays open until the FPGA prototype measures cycles and the node's energy data arrive.
- **Crypto times rest on published cycle counts** of open-source engines [S3]; SIM-1's own engines may differ. KPI-07 keeps 45 % margin at 64 MHz but fails at 32 MHz (20.9 ms, `workload-analysis.md`), so the crypto clock is a requirement on S5 (`clock-reset.md`).
- **Die area** is no longer a KPI: the cell and macro area of DP-02 is 4.446 mm² (RUN-66408c2f42), and the production die estimate of `pd-plan.md` (macros with their halos, logic at its placement density) is 4.82 mm² [S4], 3.6 % under the 5.0 mm² cap of REQ-AREA-002: thinner than the 10 % gate margin a KPI would need, so it is tracked by RISK-018 and closed by floorplan analysis (VP-055), not reported as a passing KPI.

## 5. Model limits

- One static power per design point: duty-cycled states are derived (the WL-07 derivation above), not modelled.
- Operators and engines run one after another in the model; the NPU's weight prefetch and compute do overlap in the schedule (`design-space.md`, its A7), which per-operator time approximates by taking each layer's compute or weight time, whichever is longer.
- The NPU utilisation (0.9) comes from an analytical cycle schedule, not from a cycle-level simulator: none of Timeloop, ZigZag or SCALE-Sim is installed in this environment [A9]. The FPGA prototype's cycle counter (`PERF_CYCLES`, `register-map.md`) closes it (VP-002).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): listening-power tree (900 µW root, 600 µW of inferences, 150 µW of PDM front end and feature extraction, 3 µW of sleep floor); sleep-state tree (RTC and 32.768 kHz oscillator 0.6 µW, wake logic 0.45 µW, PMU quiescent 0.45 µW, retained 16 KB 1.2 µW); WL-04 feature preparation 5 µJ; reference supply 3.0 V.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md` (SECUREIOTMCU-PR-WORKLOAD-CATALOGUE), its A11: Thread reporting 5 µA to 10 µA, sleep floor 1 µA to 2 µA.
- [S3] lowRISC, OpenTitan AES, HMAC and OTBN documentation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md and sibling pages, source pack `opentitan-aes`, `opentitan-hmac`, `opentitan-otbn`, accessed 2026-12-16.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/pd-plan.md` (SECUREIOTMCU-AP-PD-PLAN): production die estimate and utilisation.

## Assumptions

- [A1] 251 bytes × 8 = 2,008 payload bits per packet; 16,000,000 ÷ 2,008 = 7,968.1 packets per second, rounded up so the target is never looser than the SRS.
- [A2] Inference power = rate × energy per inference = 10 × 15.93 µJ = 159.3 µW at the supply.
- [A3] Audio front end per 20 ms frame: a 512-point radix-2 FFT of 2,304 butterflies (9,216 multiplies), a 480-sample window, 257 magnitudes, about 514 mel multiply-adds, 40 logarithms and a 10 × 40 DCT, about 11,200 multiply-adds; at 50 frames per second and about 6 pJ per 34 × 21-bit multiply-add with its operand reads, 3.4 µW. The decimator adds about 3.5 million times a second (four 26-bit integrators at 800 kHz, combs at 32 kHz, a half-band FIR at 16 kHz) at about 0.3 pJ, 1.1 µW. Control, clocks and memories of about 30 kGE clocked at 4 MHz and gated when idle, about 10 µW. Core-rail total 14.5 µW, rounded up to 15 µW; ÷ 0.85 = 17.6 µW. Estimates, Low confidence.
- [A4] PDM clock output: 10 pF of pad, board trace and microphone input (an estimate), driven at the 3.0 V supply directly (the IO ring is not behind the regulator): 10 pF × 9 V² × 0.8 MHz = 72 µW. The 800 kHz clock is the PDM microphones' low-power range (`golden-model.md`, the decimator).
- [A5] A 64 MHz RC oscillator at about 40 µA from the 1.1 V rail (an estimate for a 40 nm ULP node), trimmed against the 32.768 kHz crystal while it runs.
- [A6] Leakage at 25 °C: the 128 KB application SRAM powered but idle at three times the retention leakage of the S3 sleep tree (1.2 µW for 16 KB [S1], so 0.225 µW per KB, 28.8 µW); the NPU and front-end buffers (4 KB and 8.7 KB, 12.7 KB, 2.9 µW); the NVM in standby between inferences (5 µW); about 350 kGE of bus, peripheral, NPU and front-end logic at about 30 pW per gate (10.5 µW). Total 47.2 µW at the core rail, taken as 47 µW; ÷ 0.85 = 55 µW. Estimates, Low confidence.
- [A7] A buck converter in pulse-frequency mode at a few hundred microamps of load draws a few microamps of quiescent current; 10 µW at the supply is an estimate.
- [A8] Average current = average supply power ÷ 3.0 V: 368.4 µW ÷ 3.0 V = 122.8 µA, (1 − 122.8 ÷ 300) = 59 %; 13.06 µW ÷ 3.0 V = 4.35 µA; 5 µJ per second ÷ 3.0 V = 1.67 µA; 4.35 + 1.67 + 5 + 1 = 12.0 µA and 4.35 + 1.67 + 10 + 2 = 18.0 µA.
- [A9] Checked on 2026-12-16: no `timeloop-model`, `accelergy` or `scalesim` executable and no `zigzag` or `scalesim` Python package in the environment.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | Nine KPIs at DP-02 (an engine-version-1 run, superseded), all passing with at least 15 % margin; derived WL-07 and WL-12 currents; margins, risks and model limits |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-d7dfb43097): energy KPIs at the 3.0 V supply plane through the buck converter's efficiency; crypto KPIs at their engines' clocks; KPI-08 (die area) and KPI-09 (contrived WL-15 KPI) retired; WL-07 derived for the hardware listening loop with every term at the supply, including the PDM clock pin and the RC oscillator; margins at both supply ends; no reference to the authors' findings file |
