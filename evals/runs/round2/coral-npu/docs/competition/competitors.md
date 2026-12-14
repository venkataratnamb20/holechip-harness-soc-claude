# Competitors: Wren open NPU IP

Project: wren · Segment: always-on edge NPU IP for wearable, hearable and IoT SoCs (MRD) · Revision: r1 · Date: 2026-12-14 · As of: 2025-01-01 · Owner: competitive-analyst

## Method

- One row per IP configuration or chip, announced on or before 2025-01-01; sources dated on or before it.
- IP configurations are compared at a small always-on size (about 256 MACs [A1]) where the source allows; the configuration is in the Product cell.
- Numbers are copied as stated, in normalised units; unknowns are `n/a`. Derived values carry an `[A#]` tag that names the formula.
- Confidence follows the datasheet-mining rules: vendor press release without conditions is Medium; third-party report, recall or title-only source is Low.
- Research budget: five web calls went to the top three licensed IP blocks; the other rows rest on sources not fetched in full and are Low (`[A6]`).

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-arm-ethos-u85 | Arm | Ethos-U85 (256 MACs) | Edge IP, microcontroller NPU | n/a | 0.512 [A1] | INT8 weights with INT8 or INT16 activations | n/a | n/a | 29 to 267 KB internal RAM across configurations | Up to six 128-bit AXI; paired with Cortex-M7, M55, M85 or Cortex-A hosts | Proprietary offline compiler and TFLite Micro runtime [A2] | [S1] | Low |
| COMP-ceva-neupro-nano-npn64 | Ceva | NeuPro-Nano (NPN64) | Edge IP, self-sufficient tiny-ML NPU | n/a | n/a | INT8 (64 MACs); 4 to 32-bit integer; 4-bit weights | n/a | n/a | n/a; vendor claims up to 80% model memory reduction with its compression | n/a | TFLite Micro and microTVM; runs control code without a companion MCU | [S2] | Medium |
| COMP-cadence-neo-npu | Cadence | Neo NPU (256 MACs) | Edge IP, scalable NPU | 7 nm (clock quoted) | 0.64 [A3] | INT8; INT4, INT16, FP16 | n/a | n/a | n/a | n/a | NeuroWeave SDK | [S3] | Low |
| COMP-sifive-intelligence-x390 | SiFive | Intelligence X390 | Edge IP, RISC-V vector AI core | n/a | n/a | n/a | n/a | n/a | n/a | VCIX coprocessor interface | n/a | [S4] | Low |
| COMP-syntiant-ndp120 | Syntiant | NDP120 | Edge accelerator chip, always-on audio | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | [S5] | Low |
| COMP-nvidia-nvdla | NVIDIA | NVDLA (nv_small) | Open-source edge IP | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | [S6] | Low |

## Gaps and conflicts

- COMP-arm-ethos-u85: the source quotes 256 GOPS to 4 TOPS at 1 GHz for 128 to 2048 MACs and 20% better efficiency than Ethos-U65, but no power or TOPS/W [S1]; the 256-MAC peak is derived [A1].
- COMP-ceva-neupro-nano-npn64: the release gives MAC counts (32 or 64) and a 2x sparsity claim but no clock, so Peak TOPS stays `n/a` [S2].
- COMP-cadence-neo-npu: the release quotes 8 GOPS to 80 TOPS for 256 to 32K MACs and 1.25 GHz in 7 nm; the 256-MAC peak assumes that clock [A3], which the 8 GOPS floor contradicts, so the row is Low [S3].
- COMP-sifive-intelligence-x390: the article quotes 4x the performance and vector bandwidth of the X280 but no vector length or MAC count; its URL was not kept in this run's notes and must be re-found before G2 [S4] [unverified].
- COMP-syntiant-ndp120: named as an MLPerf Tiny v1.2 energy submitter; no result values read [S5].
- COMP-nvidia-nvdla: open-source RTL with a project site [S6]; only the page title was read, its release year is recalled and not cited, so configuration values stay `n/a` [S6] [A6].
- No open-source NPU in this table ships a compiler from mainstream frameworks to the NPU that the sources read confirm [A5].

## Sources

- [S1] CNX Software, "Arm Ethos-U85 NPU delivers up to 4 TOPS for edge AI applications in Cortex-M7 to Cortex-A520 SoCs", 2024-04-09, https://www.cnx-software.com/2024/04/09/arm-ethos-u85-npu-delivers-up-to-4-tops-for-edge-ai-applications-in-cortex-m7-to-cortex-a520-socs/ (accessed 2026-12-14)
- [S2] Ceva press release via Edge AI and Vision Alliance, "Ceva Extends its Smart Edge IP Leadership, Adding New TinyML Optimized NPUs for AIoT Devices", 2024-06-24, https://www.edge-ai-vision.com/2024/06/ceva-extends-its-smart-edge-ip-leadership-adding-new-tinyml-optimized-npus-for-aiot-devices-to-enable-edge-ai-everywhere/ (accessed 2026-12-14)
- [S3] CNX Software, "Cadence Neo NPU IP scales from 8 GOPS to 80 TOPS", 2023-09-15, https://www.cnx-software.com/2023/09/15/cadence-neo-npu-ip-scales-from-8-gops-to-80-tops/ (accessed 2026-12-14)
- [S4] Hackster.io news article on the SiFive Intelligence X390, citing SiFive's announcement of 2023-10-11 (accessed 2026-12-14; URL not retained) [unverified]
- [S5] Hackster.io, "MLCommons Releases Latest MLPerf Tiny Benchmark Results for On-Device TinyML" (v1.2, 2024), https://hackster.io/news/mlcommons-releases-latest-mlperf-tiny-benchmark-results-for-on-device-tinyml-3f820ae12aae (accessed 2026-12-14)
- [S6] NVDLA, "NVDLA Primer", https://nvdla.org/primer.html (search result title only, 2026-12-14)

## Assumptions

- [A1] Derived: 256 MACs × 2 ops per MAC × 1 GHz (the clock S1 quotes) = 0.512 TOPS (`competitors.py tops`).
- [A2] Recalled, not in the source read: Arm's Ethos-U toolchain is a proprietary offline compiler feeding TFLite Micro.
- [A3] Derived: 256 MACs × 2 ops per MAC × 1.25 GHz (the 7 nm clock S3 quotes) = 0.64 TOPS; optimistic.
- [A4] Not used.
- [A5] Judgement from the rows above and their sources.
- [A6] Web budget of 15 calls reached; rows not fetched stay Low with `n/a` values.
