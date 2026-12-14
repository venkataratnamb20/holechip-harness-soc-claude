# Competitors: Otter open accelerator

Project: vta · Segment: open and low-cost deep-learning accelerators for research and teaching · Revision: r1 · Date: 2026-12-14 (as of the brief's concept year) · Owner: competitive-analyst

## Method

- One row per product or open design available at the concept date that a researcher could use to study accelerator and compiler co-design, plus the board's own CPU, which the brief names as the speedup baseline.
- Numbers are copied as the source states them; derived values carry an `[A#]` that names the formula. Unknown values are `n/a`.
- Confidence: `High` = vendor datasheet with conditions; `Medium` = vendor page or paper without full conditions; `Low` = press report or estimate.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-nvidia-nvdla | NVIDIA | NVDLA (256-MAC configuration) | Open accelerator RTL | 16 nm in the vendor's estimate | 0.512 [A1] | INT8; INT16, FP16 configurable | 0.135 max, 0.048 average [S1] | 3.8 [A2] | Configurable convolution buffer; SDRAM over the data backbone | 32-bit control bus, AXI-like data backbone, 1-bit interrupt | Caffe parser and compiler; Linux kernel and user-mode drivers | [S1] | Medium |
| COMP-xilinx-research-finn | Xilinx Research | FINN binarised-network framework | Open FPGA dataflow generator | n/a | n/a | binary weights and activations | 25 board, upper bound [S2] | n/a | On-chip weights | n/a | FINN framework, network-specific HLS | [S2] | Medium |
| COMP-intel-movidius-neural-compute-stick | Intel | Movidius Neural Compute Stick (Myriad 2) | USB inference accelerator | n/a | n/a | n/a | n/a | n/a | n/a | USB 3.0 | n/a | [S3] | Low |
| COMP-xilinx-zynq-7020-cortex-a9 | Xilinx | Zynq-7020 dual-core Cortex-A9 (board CPU baseline) | Embedded CPU | 28 nm | n/a | n/a | n/a | n/a | DDR3 through the processing system | four 64-bit AXI HP ports to the fabric | The team's compiler CPU back end | [S4] | High |

## Gaps and conflicts

- COMP-nvidia-nvdla: the page gives a configuration table for ResNet-50 at INT8, 1 GHz and 16 nm, with 256 MACs at 46 frames/s, 1.0 mm² and 135 mW peak, 48 mW average [S1]. Peak TOPS is derived [A1]; TOPS/W uses peak power [A2]. The FPGA sample platform is stated to be for validation only and not comparable with FPGA accelerators [S1], so a student board deployment is not a supported use. The ID keeps vendor and product only; the configuration is in Product.
- COMP-xilinx-research-finn: results are on a ZC706 platform at under 25 W total system power, 21,906 CIFAR-10 classifications per second at 80.1% accuracy [S2]; binarised networks only. Peak compute is not stated.
- COMP-intel-movidius-neural-compute-stick: the report read states the Myriad 2 VPU, USB 3.0 and the USD 79 price [S3]; compute and power were not stated there.
- COMP-xilinx-zynq-7020-cortex-a9: Cortex-A9 at up to 667 MHz in the -1 speed grade; 28 nm family [S4][S5]. Its achieved INT8 throughput is not published in the sources read.
- Left out: Xilinx DeePhi DPU and NVIDIA Jetson TX2 (not fetched within the research budget); the Google Edge TPU (announced without figures at the concept date [unverified]).

## Sources

- [S1] NVDLA project, "NVDLA Primer", undated, https://nvdla.org/primer.html (accessed 2026-12-14, stored copy)
- [S2] Y. Umuroglu et al., "FINN: A Framework for Fast, Scalable Binarized Neural Network Inference", arXiv:1612.07119v1, 2016-12-01, https://arxiv.org/abs/1612.07119v1 (accessed 2026-12-14)
- [S3] TechCrunch, "Movidius launches a $79 deep-learning USB stick", 2017-07-20, https://techcrunch.com/2017/07/20/movidius-launches-a-79-deep-learning-usb-stick (accessed 2026-12-14)
- [S4] Xilinx, "Zynq-7000 SoC Data Sheet: Overview" (DS190) v1.11.1, 2018-07-02, https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf (accessed 2026-12-14)
- [S5] AMD, Zynq 7000 product brief (family uses 28 nm HPL logic), copyright 2023, https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_Product_Brief.pdf (accessed 2026-12-14)

## Assumptions

- [A1] Peak TOPS = 256 MACs × 2 ops per MAC × 1 GHz (competitors.py tops), from the configuration stated in [S1].
- [A2] TOPS/W = 0.512 ÷ 0.135 W peak power of the same configuration [S1]; peak compute and peak power taken together.
