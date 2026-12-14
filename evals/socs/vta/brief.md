# Concept brief: Project Otter

**Concept date:** 2018

## Problem and opportunity

The team maintains an open-source deep-learning compiler that targets CPUs and GPUs. Hardware accelerators for deep learning are multiplying, but they are closed. Compiler and systems researchers cannot experiment with hardware/software co-design, and no open, programmable accelerator exposes the traits that mainstream accelerators share: tensor operations, explicit DMA loads and stores, and arbitration between compute and memory traffic.

The team wants a small, generic and customisable accelerator that its compiler can target end to end, from compiler back end through runtime and just-in-time compilation to driver. It will serve both as a research vehicle and as a blueprint that others can extend.

## Target users and deployment

- ML-systems and compiler researchers, students, and hardware designers who explore parameterised accelerators.
- Deployment on inexpensive FPGA system-on-chip development boards (embedded ARM host plus FPGA fabric). A software simulator lets people develop on ordinary workstations.

## Constraints known at concept time

- Open source under the same licence as the compiler project.
- First hardware target: a low-cost, older-generation FPGA SoC board that students can afford. An ASIC is out of scope for the first release.
- Written with high-level synthesis so that researchers can modify it easily.
- Shapes, data types and buffer sizes must be parameters, not hard-wired.
- Must plug into the compiler's existing remote-execution (RPC) workflow, so a laptop can compile, deploy and measure on the board.
- Academic and community budget, with no dedicated silicon team.

## What success looks like

Real convolutional networks compile and run end to end on the FPGA board, with a measurable speedup over the board's embedded CPU. The community retargets the design to other FPGA boards and changes its parameters without rewriting the compiler. The design becomes a common teaching and research reference for accelerator/compiler co-design.
