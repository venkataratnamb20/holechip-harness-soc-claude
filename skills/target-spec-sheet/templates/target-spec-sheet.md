# NX-1 target specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-TARGET-SPEC-SHEET | 0.1 | Draft | 2026-12-14 | chief-architect |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Derived from:** `docs/product-research/requirements/srs.md`, `docs/product-research/requirements/ppa-budget.md`, `docs/product-research/requirements/power-states.md`, `docs/product-research/requirements/interfaces.md`, `docs/product-research/competition/scorecard.md`

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. It becomes a preliminary datasheet only after silicon characterization (S15). Every row, feature and assumption marked EXAMPLE shows the format only: replace it and delete the marker. The control table carries the document's review status; `**Status:** Target` says what kind of datasheet this is. Keep `**Revision:**` equal to the control table's Version, and replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Key features

- EXAMPLE: Transformer nonlinear operators (softmax, LayerNorm, RMSNorm, GELU, SiLU, RoPE) in hardware with no host fallback (SPEC-018).
- EXAMPLE: At least 20 [A1] output tokens/s on WL-01 within a 5 [A3] W module budget (SPEC-001, SPEC-009).
- EXAMPLE: INT4 and INT8 weights with INT8 and FP16 activations, within 1.0 [A4] point of FP16 accuracy (SPEC-003, SPEC-004).
- EXAMPLE: PCI Express 4.0 [S1] host link and LPDDR5X memory (SPEC-007, SPEC-008).
- EXAMPLE: Secure boot, lockable IEEE 1149.1 [S4] debug and a field-updatable signature scheme (SPEC-013, SPEC-014, SPEC-021).
- EXAMPLE: Pilot tile on SkyWater SKY130 [S5] proving the same architecture bit-exact (SPEC-501 to SPEC-514).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host (PCIe 4.0 x4)"] --> PCIE["PCIe controller + PHY"]
  PCIE --> NOC["On-chip interconnect"]
  CTRL["Control core + secure boot"] --> NOC
  NOC --> NPU["NPU cluster: MAC arrays + nonlinear engines + DMA"]
  NPU --> SRAM["Shared SRAM"]
  NOC --> DDR["LPDDR5X controller + PHY"]
  DDR --> DRAM[("LPDDR5X DRAM")]
  JTAG["JTAG TAP (lockable)"] --> CTRL
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | EXAMPLE: Decode throughput, WL-01 | 20 [A1] | — | — | tokens/s | WL-01 settings, MLPerf Client TPS [S2] | REQ-PERF-001 | [A1] | Medium |
| SPEC-002 | Compute | EXAMPLE: Time to first token, WL-01 | — | — | 1.0 [A2] | s | WL-01 prompt length | REQ-PERF-002 | [A2] | Medium |
| SPEC-003 | Numerics | EXAMPLE: Weight and activation formats | — | INT4, INT8 weights; INT8, FP16 activations | — | — | — | REQ-NUM-003 | COMP-hailo-10h | High |
| SPEC-004 | Numerics | EXAMPLE: Accuracy delta versus FP16 | — | — | 1.0 [A4] | percentage points | WL-01 accuracy benchmark | REQ-NUM-001 | [A4] | Low |
| SPEC-005 | Memory | EXAMPLE: Sustained DRAM read bandwidth | 100 [A5] | — | — | GB/s | streaming kernel | REQ-MEM-001 | [A5] | Medium |
| SPEC-006 | Memory | EXAMPLE: KV-cache context for WL-01 at INT8 | 4096 [A6] | — | — | tokens | no host memory; MVP-scaled (section 6) | REQ-MEM-002 | [A6] | Medium |
| SPEC-007 | Interfaces | EXAMPLE: Host interface | — | PCI Express 4.0 [S1], 4 lanes [A7] | — | — | — | REQ-IF-001 | [S1] | High |
| SPEC-008 | Interfaces | EXAMPLE: DRAM interface data rate | — | LPDDR5X, 128-bit data [A8] | 8533 [S3] | Mbps per pin | JEDEC JESD209-5B [S3] | REQ-IF-003 | [S3] | High |
| SPEC-009 | Power | EXAMPLE: Average active power, WL-01 decode | — | — | 5000 [A3] | mW | REQ-PERF-001 operating point | REQ-PWR-001 | [A3] | Medium |
| SPEC-010 | Power | EXAMPLE: Device power states | — | D0, D0-idle, D3hot, D3cold | — | — | limits in power-states.md | REQ-PWR-003 | [A9] | High |
| SPEC-011 | Area | EXAMPLE: Die area | — | — | 40 [A10] | mm² | — | REQ-AREA-001 | [A10] | Low |
| SPEC-012 | Software | EXAMPLE: Model import | — | ONNX with host CPU fallback | — | — | — | REQ-SW-001 | [A11] | Medium |
| SPEC-013 | Security | EXAMPLE: Boot policy | — | signed firmware only | — | — | — | REQ-SEC-001 | [A12] | High |
| SPEC-014 | Debug | EXAMPLE: Test access port | — | IEEE 1149.1 [S4], lockable | — | — | — | REQ-DBG-001, REQ-SEC-002 | [S4] | High |
| SPEC-015 | Thermal | EXAMPLE: Operating junction temperature | 0 [A13] | — | 105 [A13] | °C | — | REQ-REL-001 | [A13] | Low |
| SPEC-016 | Process | EXAMPLE: Production process node | — | chosen by ADR before G3 | — | — | — | REQ-PROC-002 | [A14] | Low |
| SPEC-017 | Package | EXAMPLE: Module form factor | — | M.2 2280 [A15] | — | — | — | REQ-PKG-001 | [A15] | Medium |
| SPEC-018 | Compute | EXAMPLE: Nonlinear operators in hardware | — | softmax, LayerNorm, RMSNorm, GELU, SiLU, RoPE | — | — | no host fallback | REQ-NUM-004 | [A16] | Medium |
| SPEC-019 | Power | EXAMPLE: Average power over the duty cycle | — | — | 800 [A22] | mW | duty cycle in power-states.md | REQ-PWR-005 | [A22] | Low |
| SPEC-020 | Memory | EXAMPLE: SRAM retained in D3hot-retention | 4 [A23] | — | — | MB | weights kept across D3hot; MVP-scaled (section 6) | REQ-MEM-004 | [A23] | Medium |
| SPEC-021 | Security | EXAMPLE: Signature-scheme agility | — | field-updatable to FIPS 204 or FIPS 205 [S11] | — | — | — | REQ-SEC-003 | [S11] | Low |
| SPEC-022 | Software | EXAMPLE: Licence of RTL and host software | — | Apache License 2.0 [S12] | — | — | — | REQ-SW-003 | [S12] | High |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | EXAMPLE: Process and PDK | — | SkyWater SKY130, 180–130 nm hybrid, open PDK [S5] | — | — | — | REQ-PROC-001 | [S5] | High |
| SPEC-502 | Area | EXAMPLE: Tile footprint | — | 2x2 tiles [A17] | — | — | Tiny Tapeout Sky130 tile about 167 × 108 µm [S6] | REQ-AREA-002 | [S6] | High |
| SPEC-503 | Clock | EXAMPLE: Core clock | 20 [A18] | — | — | MHz | typical corner | REQ-CLK-001 | [A18] | Medium |
| SPEC-504 | Compute | EXAMPLE: Forward-pass cycles, WL-03 | — | — | 50000 [A19] | cycles | WL-03 | REQ-PERF-003 | WL-03 | Medium |
| SPEC-505 | Memory | EXAMPLE: On-tile latch memory | 512 [S7] | — | — | bits | latch storage filling one tile [S7] | REQ-MEM-003 | [S7] | High |
| SPEC-506 | Interfaces | EXAMPLE: Host link | — | SPI target on uio pins | — | — | within 24 [S8] user IO pins | REQ-IF-002 | [S8] | High |
| SPEC-507 | Power | EXAMPLE: Core power, WL-03 | — | — | 20 [A20] | mW | 1.8 V [S13] core, SPEC-503 clock | REQ-PWR-002 | [A20] | Low |
| SPEC-508 | Numerics | EXAMPLE: Golden-model match | — | bit-exact | — | — | every WL-03 vector | REQ-NUM-002 | WL-03 | High |
| SPEC-509 | Debug | EXAMPLE: State read-out | — | over SPI with the clock stopped | — | — | — | REQ-DBG-002 | [A21] | Medium |
| SPEC-510 | Software | EXAMPLE: Host driver | — | Python on the demo board | — | — | — | REQ-SW-002 | [A21] | Medium |
| SPEC-511 | Package | EXAMPLE: Package | — | shuttle standard package and demo board | — | — | — | REQ-PKG-002 | [A17] | High |
| SPEC-512 | Reliability | EXAMPLE: Characterization conditions | — | laboratory ambient only | — | — | — | REQ-REL-002 | [A21] | High |
| SPEC-513 | Compute | EXAMPLE: Nonlinear units | — | softmax, normalisation and GELU units | — | — | no host fallback | REQ-NUM-004 | [A16] | Medium |
| SPEC-514 | Process | EXAMPLE: Open-flow runtime, RTL to GDS | — | — | 4 [A24] | h | project CI runner | REQ-PROC-003 | [A24] | Medium |

## 5. Categories not covered

A category with no row is listed here with the reason, rather than filled with a forced row.

| Scope | Category | Status | Reason |
| --- | --- | --- | --- |
| EXAMPLE: Production | Clock | deferred | The NPU clock is set with the DVFS table in S4 (see `power-states.md`) |
| EXAMPLE: Production | Reliability | deferred | Qualification belongs to the deferred commercial track |
| EXAMPLE: Pilot | Thermal | n/a | Characterized at laboratory ambient only (REQ-REL-002) |
| EXAMPLE: Pilot | Security | n/a | Debug stays open by design; secure boot is a PRD non-goal for the pilot |
| EXAMPLE: Production | Safety | n/a | Automotive profile off (state `automotive` is false): no ASIL or AEC-Q100 targets |
| EXAMPLE: Pilot | Safety | n/a | Automotive profile off; the pilot is not a safety element |

## 6. MVP scale

EXAMPLE: The MRD declares NX-1 a minimum viable product at half the market references' context length and on-chip memory [A25]. Rows set below the market references on purpose, so reviewers can judge them against the references rather than read them as shortfalls:

| Spec | MVP target | Market reference | Scale |
| --- | --- | --- | --- |
| EXAMPLE: SPEC-006 | 4096 [A6] tokens | 8192 [A25] tokens | 1/2 |
| EXAMPLE: SPEC-020 | 4 [A23] MB | 8 [A25] MB | 1/2 |

## 7. Comparison with top competitors

EXAMPLE: values in this table come from the plugin's competitor research for illustration; in a project, copy them from `docs/product-research/competition/scorecard.md` (top weighted totals) and the normalized values in `docs/product-research/competition/benchmarks.md`, never from memory.

| Metric | OURS (target) | COMP-hailo-10h | COMP-nxp-ara240 | Basis |
| --- | --- | --- | --- | --- |
| EXAMPLE: LLM decode | 20 [A1] tokens/s on WL-01 | 2B models above 10 tokens/s [S9] | Llama2-7B at 14 tokens/s [S10] | Not normalized; use benchmarks.md values |
| EXAMPLE: Typical power | 5 [A3] W | 2.5 W [S9] | 6.5 W [S10] | Vendor typical figures |
| EXAMPLE: Host interface | PCIe 4.0 x4 [A7] | PCIe Gen3 x4 [S9] | PCIe Gen4 x4, USB 3.2 [S10] | Datasheets |
| EXAMPLE: Hardware nonlinear operators | Yes (SPEC-018) | Not stated | Not stated | Datasheets |

## 8. Open items

- EXAMPLE: OI-01: confirm the WL-01 accuracy benchmark and threshold for SPEC-004; owner product-manager; before G2; RISK-003.
- EXAMPLE: OI-02: confirm the pad limits of the chosen shuttle and with them SPEC-503 and the SPI clock; owner requirements-engineer; before G2.

## Sources

- [S1] D. Das Sharma, "What's the Difference Going from PCIe 3.0 to PCIe 6.0?", Electronic Design, https://www.electronicdesign.com/industrial-automation/article/21136215/whats-the-difference-going-from-pcie-30-to-pcie-60
- [S2] MLCommons, MLPerf Client benchmark (TPS and TTFT definitions), https://mlcommons.org/benchmarks/client/
- [S3] JEDEC JESD209-5B announcement (LPDDR5X, 8533 Mbps), https://www.businesswire.com/news/home/20210728005691/en/JEDEC-Publishes-New-and-Updated-Standards-for-Low-Power-Memory-Devices-Used-in-5G-and-AI-Applications
- [S4] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009, https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf
- [S5] SkyWater SKY130 open-source PDK README ("a mature 180nm-130nm hybrid technology"), https://github.com/google/skywater-pdk
- [S6] Tiny Tapeout Sky130 template `info.yaml` (tile about 167 × 108 µm), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S7] Tiny Tapeout memory specification (up to 512 latch bits per tile), https://tinytapeout.com/specs/memory/
- [S8] Tiny Tapeout GPIO specification, https://tinytapeout.com/specs/gpio
- [S9] Hailo-10H product page, https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/
- [S10] NXP Ara240 DNPU fact sheet, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
- [S11] NIST, approval of FIPS 203, 204 and 205, 13 August 2024, https://www.nist.gov/news-events/news/2024/08/announcing-approval-three-federal-information-processing-standards-fips
- [S12] Apache License, Version 2.0, https://www.apache.org/licenses/LICENSE-2.0
- [S13] SkyWater PDK documentation, foundry-provided standard cell libraries (sky130_fd_sc_hd at 1.8 V), https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html

## Assumptions

- [A1] EXAMPLE: Throughput target from REQ-PERF-001.
- [A2] EXAMPLE: First-token target from REQ-PERF-002.
- [A3] EXAMPLE: Module power cap from REQ-PWR-001.
- [A4] EXAMPLE: Accuracy tolerance from REQ-NUM-001.
- [A5] EXAMPLE: Bandwidth from REQ-MEM-001.
- [A6] EXAMPLE: Context length from REQ-MEM-002.
- [A7] EXAMPLE: Lane count from REQ-IF-001.
- [A8] EXAMPLE: Bus width from interfaces.md.
- [A9] EXAMPLE: State list from power-states.md.
- [A10] EXAMPLE: Die-area cap from REQ-AREA-001.
- [A11] EXAMPLE: Software scope from REQ-SW-001.
- [A12] EXAMPLE: Boot policy from REQ-SEC-001.
- [A13] EXAMPLE: Junction temperature range from REQ-REL-001.
- [A14] EXAMPLE: Node decision deferred to the architecture stage.
- [A15] EXAMPLE: Form factor from REQ-PKG-001.
- [A16] EXAMPLE: Operator list from REQ-NUM-004.
- [A17] EXAMPLE: Tile booking from REQ-AREA-002 and the shuttle choice.
- [A18] EXAMPLE: Pilot clock from REQ-CLK-001.
- [A19] EXAMPLE: Cycle budget from REQ-PERF-003.
- [A20] EXAMPLE: Pilot power from REQ-PWR-002.
- [A21] EXAMPLE: Pilot bring-up scope from the PRD.
- [A22] EXAMPLE: Average-power target from REQ-PWR-005 and the duty cycle in power-states.md.
- [A23] EXAMPLE: Retained SRAM from REQ-MEM-004 and the SRAM capacity budget tree.
- [A24] EXAMPLE: Flow runtime from REQ-PROC-003.
- [A25] EXAMPLE: Market reference values and the MVP scale as declared in the MRD (SRS section 3).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | EXAMPLE: First target from SRS version 0.1 |
