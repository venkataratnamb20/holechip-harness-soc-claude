# Competitors: Heron accelerator generator

Project: heron · Segment: open and research DNN accelerators for SoC research, plus commercial edge references (as of the concept year) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Method

- One row per product or IP configuration that a researcher or prototyper at the concept date would compare against [A4]; open designs first, commercial edge parts as efficiency references.
- Numbers copied as the source states them; TOPS are dense peak at the precision named first; unknowns are `n/a`.
- Confidence: High = datasheet with conditions or measured silicon in a peer-reviewed paper; Medium = vendor page or estimate table without full conditions; Low = third-party report or key cells missing.
- As-of rule: products announced by the end of 2019 [A4].

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-nvidia-nvdla-2048-mac | NVIDIA | NVDLA, 2048-MAC configuration | Open accelerator IP, standalone | 16 nm area estimate 3.3 mm2; 28 nm 5.5 mm2 | 4.096 [A1] | INT8; configurable INT4 to FP64 | 0.766 max | 5.35 [A2] | 512 KB convolution buffer; DRAM 20 GB/s | 32-bit CSB control bus; 1-bit interrupt; AXI-like DBB data bus | n/a | [S1] | Medium |
| COMP-nvidia-nvdla-32-mac | NVIDIA | NVDLA, 32-MAC configuration | Open accelerator IP, standalone | 16 nm area estimate 0.51 mm2; 28 nm 0.85 mm2 | 0.064 [A1] | INT8; configurable INT4 to FP64 | 0.045 max | 1.42 [A2] | 128 KB convolution buffer; DRAM 0.5 GB/s | 32-bit CSB control bus; 1-bit interrupt; AXI-like DBB data bus | n/a | [S1] | Medium |
| COMP-apache-vta | Apache TVM community | VTA (Versatile Tensor Accelerator) | Open accelerator, FPGA | Edge-class FPGA | n/a | 8-bit inputs configurable | n/a | n/a | n/a | n/a | TVM compiler stack | [S2], [S3] | Low |
| COMP-google-edge-tpu | Google | Edge TPU (Coral USB Accelerator) | Edge accelerator | n/a | 4 | INT8 | 2 board | 2 | n/a | USB 3.0 Type-C, 5 Gbps | TensorFlow Lite | [S4] | Medium |
| COMP-arm-ethos-n77 | Arm | Ethos-N77 | Mobile NPU IP | n/a | 4 | INT8; INT16 | n/a | n/a | 1 to 4 MB internal SRAM | n/a | n/a | [S5] | Low |
| COMP-mit-eyeriss | MIT | Eyeriss, 168-PE research chip | Research accelerator chip | n/a | n/a | n/a | 0.278 typ | n/a | n/a | n/a | n/a | [S6] | Medium |

## Gaps and conflicts

- COMP-nvidia-nvdla-2048-mac and -32-mac: the primer's table is an estimate at INT8 and 1 GHz on ResNet-50 with no on-chip SRAM, not measured silicon [S1]; the primer page read gives no release date or software details, so Software is `n/a`.
- COMP-apache-vta: the paper abstract and the configuration page give no default array shape, clock or power [S2][S3]; every key cell is `n/a`, so Low.
- COMP-google-edge-tpu: the datasheet read is version 1.4 of August 2020 (copyright 2019) [S4]; the 2 W figure has no stated basis, recorded as board-level; 2 TOPS/W is the vendor's own figure.
- COMP-arm-ethos-n77: figures from a third-party article of 2019-10-23 (2048 8x8 MACs per cycle, up to 4 TOP/s, 1 to 4 MB SRAM) [S5]; no Arm document read, so Low. Power and process not stated.
- COMP-mit-eyeriss: the project page gives 168 PEs and 35 frames/s on AlexNet convolutions at 278 mW [S6], but not the process node, clock or precision.
- Left out: Google TPU v1 (datacenter, not an SoC block) and simulators without RTL; no source was read for them in this run.

## Sources

- [S1] NVIDIA, "NVDLA Primer", http://nvdla.org/primer.html, undated (accessed 2026-12-14): MAC array 8–64 by 4–64, convolution buffer 2–32 banks of 4–8 KiB; example configurations at INT8, 1 GHz, ResNet-50 (2048 MACs: 512 KB buffer, 20 GB/s, 5.5 mm2 at 28 nm, 3.3 mm2 at 16 nm, 269 frames/s, 766/291 mW peak/average; 32 MACs: 128 KB, 0.5 GB/s, 0.85/0.51 mm2, 3.6 frames/s, 45/17 mW).
- [S2] T. Moreau et al., "A Hardware-Software Blueprint for Flexible Deep Learning Specialization", arXiv:1807.04188, 2018-07-11, https://arxiv.org/abs/1807.04188 (accessed 2026-12-14).
- [S3] Apache TVM, "VTA Configuration" documentation, undated, https://tvm.apache.org/docs/topic/vta/dev/config.html (accessed 2026-12-14): LOG_INP_WIDTH of 3 means 8-bit inputs; targets pynq, ultra96, sim, tsim.
- [S4] Google Coral, "USB Accelerator datasheet", version 1.4, August 2020, https://coral.ai/static/files/Coral-USB-Accelerator-datasheet.pdf (accessed 2026-12-14): 4 TOPS int8, 2 W, 2 TOPS per watt, USB 3.0 Type-C 5 Gbps, TensorFlow Lite, almost 400 frames/s on MobileNet v2.
- [S5] CNX Software, "Arm Ethos NPU family, Mali-G57 GPU and D37 display processor", 2019-10-23, https://www.cnx-software.com/2019/10/23/arm-ethos-npu-family-mali-g57-gpu-and-d37-display-processor/ (accessed 2026-12-14).
- [S6] MIT, "Eyeriss project page", https://eyeriss.mit.edu/ (accessed 2026-12-14): 168 PEs; AlexNet convolutions at 35 frames/s and 278 mW; ISSCC 2016 and JSSC 2017.

## Assumptions

- [A1] Peak TOPS derived as MACs × 2 operations × 1 GHz, the clock the primer's table assumes [S1] (`competitors.py tops`).
- [A2] TOPS/W derived as Peak TOPS ÷ the primer's peak power at 16 nm for the same configuration [S1]; both are estimates, not measurements.
- [A3] Product data older than 18 months relative to the 2019 concept date was accepted when no newer source existed; rows marked accordingly.
- [A4] As-of rule for this eval: only products and figures that existed by the end of 2019; the Coral datasheet revision read is later but describes a 2019 product.
