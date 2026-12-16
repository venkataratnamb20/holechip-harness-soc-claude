# SIM-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-PERFORMANCE-MODEL | 0.1 | Draft | 2026-12-16 | performance-modeler |

The KPIs of the frozen specification evaluated at the selected design point by `npu-perf kpi` (RUN-82124d5b61).

## 1. Operating point

- Design point DP-02 (`design-space.md`, ADR-0007): 16 INT8 MACs at 64 MHz, a 4 KB engine buffer, a 32-bit NVM weight port of 0.128 GB/s, the crypto engines at 64 MHz and the secure core at 32 MHz, on a 40 nm technology estimate with utilisation 0.5 (`perf/arch.toml`).
- Targets are the SRS acceptance criteria. Two are unit conversions, because the metric list has no bit rate and no microjoule: KPI-06's 16 Mbit/s on 251-byte packets is 7,969 packets per second (16,000,000 ÷ 2,008 bits, rounded up) [A1]; KPI-03 and KPI-04 state 60 µJ and 45 µJ as 0.06 and 0.045 mJ.
- First iteration: with the crypto engines on the secure core's 32 MHz clock, an unrecorded run put WL-10 at 21.44 ms, a margin of -7.2 % on KPI-07 [A2]. The architecture was changed (engines on a 64 MHz clock, ADR-0007), not the target.

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Keyword-spotting latency, WL-01 at 64 MHz | REQ-PERF-001, REQ-PERF-003, REQ-PERF-009 | WL-01 | single | <= 10 | 5.189 | ms | 48.11 | Pass | RUN-82124d5b61 |
| KPI-02 | Anomaly-detection latency, WL-04 with weights from NVM | REQ-PERF-002, REQ-MEM-003 | WL-04 | single | <= 5 | 2.064 | ms | 58.72 | Pass | RUN-82124d5b61 |
| KPI-03 | Keyword-spotting energy per inference, WL-01 | REQ-PWR-001 | WL-01 | single | <= 0.06 | 0.01672 | mJ/inference | 72.14 | Pass | RUN-82124d5b61 |
| KPI-04 | Anomaly-detection energy per inference, WL-04 | REQ-PWR-002 | WL-04 | single | <= 0.045 | 0.01049 | mJ/inference | 76.68 | Pass | RUN-82124d5b61 |
| KPI-05 | Secure boot of a 512 KB image, WL-08 | REQ-PERF-004, REQ-PERF-010 | WL-08 | single | <= 50 | 20.81 | ms | 58.39 | Pass | RUN-82124d5b61 |
| KPI-06 | AES-128-CCM packets per second, WL-09 (16 Mbit/s) | REQ-PERF-005 | WL-09 | single | >= 7969 | 23190 | packets/s | 191 | Pass | RUN-82124d5b61 |
| KPI-07 | ECDH P-256 scalar multiplication, WL-10 | REQ-PERF-006 | WL-10 | single | <= 20 | 10.97 | ms | 45.15 | Pass | RUN-82124d5b61 |
| KPI-08 | Production die area | REQ-AREA-002 | — | — | <= 5 | 4.221 | mm2 | 15.59 | Pass | RUN-82124d5b61 |
| KPI-09 | WL-15 pointwise layer on the production NPU (datapath the pilot proves bit-exact) | REQ-PERF-007 | WL-15 | single | <= 10 | 1 | ms | 90 | Pass | RUN-82124d5b61 |

Notes on coverage. REQ-PERF-003 (16 MACs) and REQ-PERF-009 (core at 64 MHz) are the conditions under which KPI-01 is met, and REQ-PERF-010 (secure core at 32 MHz) the condition of KPI-05; as point KPIs of their own they would show 0 % margin by definition, since they are inspection requirements. REQ-PERF-007 is a bit-exactness requirement: the golden model proves it (`golden-model.md`, `numerics.md`), and KPI-09 only places its WL-15 layer on the production engine against the 10 ms the pilot must meet (REQ-PERF-011). These rows exist because G3 asks for a KPI row on every `Must` performance requirement (see `quality/phase2-findings.md`).

## 3. Derived duty-cycle currents

From the KPI energies, at 3.0 V [S1]:

- **WL-07 always-on listening (REQ-PWR-003, at most 300 µA).** 10 inferences per second × 0.01672 mJ (RUN-82124d5b61) = 167 µW, plus 150 µW for the PDM front end and feature extraction and 3 µW of sleep floor [S1], is 320 µW, or about 107 µA: 64 % below the target [A3].
- **WL-12 industrial duty cycle (REQ-PWR-008, at most 30 µA).** One WL-04 inference per second × 0.01049 mJ (RUN-82124d5b61) = 10.5 µW, or 3.5 µA, plus 5 µA to 10 µA for Thread reporting and 1 µA to 2 µA of sleep [S2], is 10 µA to 16 µA, inside 30 µA [A3].

## 4. Margins and risks

- **Thinnest margin: die area, 15.6 %** (KPI-08, RUN-82124d5b61). It rests on the S3 area leaves, which are estimates without foundry data; with twice the MAC area and 4.5 mm² of fixed area the margin falls to 9.3 % (`design-space.md`, section 4). RISK-013 and the new RISK-018 carry it.
- **Energy margins depend on unmeasured constants.** KPI-03 passes with 72 % margin at the base constants but only 0.4 % at the pessimistic set of `design-space.md` (utilisation 0.3, 6 pJ per operation, 50 pJ per NVM byte, 3 mW static). RISK-017 stays open until the FPGA prototype measures cycles and the node's energy data arrive.
- **Crypto times rest on published cycle counts** of open-source engines [S3]; SIM-1's own engines may differ. KPI-07 keeps 45 % margin at 64 MHz but fails at 32 MHz, so the crypto clock is a requirement on S5 (`clock-reset.md`).

## 5. Model limits

- The builtin engine has one compute roof per design point. The crypto workloads therefore enter as cycle-equivalents that reproduce their engine times (`workload-analysis.md`, section 1); their energy figures in the run are not meaningful and are not used.
- One utilisation (0.5) for every layer type and every dataflow; depthwise layers on a weight-stationary array are less efficient than pointwise layers, which the sensitivity point (0.3) covers.
- No SRAM-capacity, NVM-port-width or bus-contention terms; no external cycle-level cross-check, because none of Timeloop, ZigZag or SCALE-Sim is installed in this environment [A4].

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET), listening-power tree: PDM front end and feature extraction 150 µW, sleep floor 3 µW; reference supply 3.0 V.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md` (SECUREIOTMCU-PR-WORKLOAD-CATALOGUE), its A11: Thread reporting 5 µA to 10 µA, sleep floor 1 µA to 2 µA.
- [S3] lowRISC, OpenTitan AES, HMAC and OTBN documentation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md and sibling pages, source pack `opentitan-aes`, `opentitan-hmac`, `opentitan-otbn`, accessed 2026-12-16.

## Assumptions

- [A1] 251 bytes × 8 = 2,008 payload bits per packet; 16,000,000 ÷ 2,008 = 7,968.1 packets per second, rounded up so the target is never looser than the SRS.
- [A2] `npu-perf kpi --no-record` on 2026-12-16 with the crypto workloads at 32 MHz; deliberately not recorded, so it has no run ID.
- [A3] Average current = average power ÷ 3.0 V; the listening and duty-cycle states add the S3 budget's non-NPU terms to the modelled inference energy.
- [A4] Checked on 2026-12-16: no `timeloop-model`, `accelergy` or `scalesim` executable and no `zigzag` or `scalesim` Python package in the environment.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | Nine KPIs at DP-02 from RUN-82124d5b61, all passing with at least 15 % margin; derived WL-07 and WL-12 currents; margins, risks and model limits |
