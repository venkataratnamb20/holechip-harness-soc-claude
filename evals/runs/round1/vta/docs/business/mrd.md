# Market requirements document: Otter open accelerator

**Project:** vta
**Revision:** r2
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2018)
**Status:** Draft
**Owner:** product-manager

## Product vision

An open, small and parameterised deep-learning accelerator that the team's compiler targets end to end, from back end to runtime, JIT and driver, so that researchers and students can study and extend hardware and software co-design on an affordable FPGA board (IDEA-01, IDEA-02).

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Research users on FPGA boards | IDEA-01 | ML-systems or compiler researcher | End-to-end compile and run, measurable speedup, modifiable design, open licence |
| Teaching-kit course seats | IDEA-02 | Instructor of an accelerator or compiler course | Board cost, simulator for laptops, documentation |

## Use cases

- Compile and run ResNet-class networks end to end on the board and measure speedup (WL-01 to WL-06).
- Change hardware parameters and recompile without touching the compiler (WL-07).
- Develop on a laptop with the simulator, then run on the board (WL-08).
- Bring up the first board build (WL-09).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Compile real convolutional networks from the team's compiler and run them end to end on the FPGA board | Research users on FPGA boards | Must | WL-01, WL-06, IDEA-01 |
| MR-002 | See a measurable speedup over the board's embedded CPU | Research users on FPGA boards | Must | WL-01, WL-02, WL-03, COMP-xilinx-zynq-7020-cortex-a9 |
| MR-003 | Study tensor operations, explicit DMA loads and stores, and arbitration between compute and memory traffic on real hardware | Research users on FPGA boards | Must | IDEA-01, COMP-nvidia-nvdla |
| MR-004 | Change tensor shapes, data types and buffer sizes as parameters without rewriting the compiler | All | Must | WL-07, IDEA-01 |
| MR-005 | Modify the hardware design easily without hardware-description expertise | All | Must | IDEA-01 |
| MR-006 | Compile, deploy and measure from a laptop through the compiler's remote-execution workflow | All | Must | IDEA-01 |
| MR-007 | Run on a low-cost FPGA SoC board that students can afford | All | Must | IDEA-02, [S1], COMP-intel-movidius-neural-compute-stick |
| MR-008 | Use and extend the design under the same open-source licence as the compiler | All | Must | IDEA-01 |
| MR-009 | Develop and test on an ordinary workstation without a board | All | Should | WL-08, IDEA-02 |
| MR-010 | Retarget the design to other FPGA boards | Research users on FPGA boards | Should | WL-07 |
| MR-011 | Keep quantised network accuracy close to the full-precision model | Research users on FPGA boards | Should | WL-04 |
| MR-012 | Run deeper networks than the first test network | Research users on FPGA boards | Could | WL-05, WL-06 |
| MR-013 | Learn the design from tutorials and course material | Teaching-kit course seats | Should | IDEA-02 |
| MR-014 | Get enough throughput on ResNet-class networks to run studies in reasonable time, not only functional tests | Research users on FPGA boards | Should | WL-03, COMP-nvidia-nvdla |

## Differentiators

- End-to-end compiler stack integration: leads the best alternative, COMP-xilinx-zynq-7020-cortex-a9, by 2 points [S2] and COMP-nvidia-nvdla and COMP-xilinx-research-finn by 6 points [S2] (scorecard, compiler-stack criterion; MR-001, MR-006).
- Openness and modifiability: editable HLS with shapes, data types and buffers as parameters; leads COMP-nvidia-nvdla and COMP-xilinx-research-finn by 2 points [S2] (scorecard, openness criterion; MR-004, MR-005, MR-008).
- Student-affordable on a USD 199 [S1] board with a workstation simulator: leads COMP-nvidia-nvdla by 6 points [S2] and is at parity with the closed COMP-intel-movidius-neural-compute-stick (scorecard, cost criterion; MR-007, MR-009).

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- FPGA first; an ASIC is out of scope for the first release (ADR-0001).
- Written in high-level synthesis; academic budget, no silicon team (brief).

## Out of scope

- ASIC tapeout; training; recurrent networks for speech and translation in the first release (IDEA-07 parked); binarised-network dataflow generators.

## Questions for S2

- Open accelerators with an end-to-end compiler: COMP-nvidia-nvdla is open but ships its own Caffe-based compiler; COMP-xilinx-research-finn is open but network-specific (answered, competitors.md).
- Performance bar: COMP-nvidia-nvdla's vendor table gives 4.6 ResNet-50 inferences/s per 256 MACs at 100 MHz after scaling [S3] (answered, benchmarks.md).

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the workload catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed from the scorecard; COMP- evidence added; MR-014 added |

## Sources

- [S1] CNX Software, "Xilinx Zynq-7020 based PYNQ-Z1 Arm + FPGA Board is Meant to be Programmed with Python", 2018-06-15: USD 199 from Digilent. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board

- [S2] Project file `docs/competition/scorecard.md`, revision r1: gap table.
- [S3] Project file `docs/competition/benchmarks.md`, revision r1: BM-01.

## Assumptions

None in this revision.
