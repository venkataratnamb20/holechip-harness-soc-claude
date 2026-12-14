# Concept brief: Project Heron

**Concept date:** 2019

## Problem and opportunity

Deep-learning accelerators are usually designed and evaluated in isolation. They are modelled as standalone units with idealised memory, no operating system, no virtual memory and no realistic host processor. A university computer-architecture lab has found that conclusions change once the accelerator sits inside a real SoC, where it shares caches and memory bandwidth, uses page tables and runs under an operating system.

The lab wants an open accelerator *generator* that lives inside its existing open-source RISC-V SoC generator framework. With it, the lab and others could explore the design space systematically (array dimensions, dataflow, on-chip memory sizes, host core type) and evaluate complete neural networks end to end, not single kernels.

## Target users and deployment

- Computer-architecture researchers, graduate students and course instructors.
- Secondary: start-ups and industry teams prototyping ML SoCs.
- Deployment: cycle-accurate, FPGA-accelerated simulation in the cloud running Linux and full networks, plus the lab's regular research test-chip tapeouts.

## Constraints known at concept time

- Open source under a permissive academic licence.
- Written in the lab's hardware construction language. It must attach to the lab's existing RISC-V core generators through a tightly coupled coprocessor port.
- Must support virtual memory and coexist with an operating system.
- Must run real models imported from a standard model-exchange format, with a low-level C programming interface for hand-written kernels.
- Must ship with a sensible default configuration: small enough for academic test-chip area budgets, yet showing large speedups over the host CPU on real networks.
- Academic budget: student labour and shared shuttle runs.

## What success looks like

A researcher changes a few parameters, regenerates the design and gets credible end-to-end performance and area results on full networks. The default configuration is taped out in student test chips. Courses and other research groups adopt the platform.
