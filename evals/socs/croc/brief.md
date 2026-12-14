# Concept brief: Project Finch

**Concept date:** 2024

## Problem and opportunity

Chip-design teaching usually stops at RTL simulation or FPGA. Commercial EDA licences, process design kits under non-disclosure agreements and tapeout costs keep students away from real silicon. A university VLSI group wants a minimal, readable RISC-V microcontroller SoC that students can take all the way to silicon with a fully open-source flow. Later student teams should be able to extend it with their own peripherals or accelerators.

## Target users and deployment

- Bachelor and master students and teaching assistants in digital-design and VLSI courses.
- Researchers who need a simple host system for small experimental accelerators.
- Hobbyists and other universities that want a reproducible open flow.
- Deployment: a teaching platform plus, in each course round, small student chips from a multi-project shuttle, tested on a lab board.

## Constraints known at concept time

- Open-source licences for all RTL, scripts and software.
- Only open EDA tools for synthesis, place-and-route and layout, and an open-source 130 nm-class PDK available through low-cost multi-project shuttles.
- Readability over configurability: students must be able to read the whole RTL and every flow script.
- Reuse existing open IP: a small RISC-V core, a simple standard on-chip bus, a serial port, GPIO, a timer and a debug port. Keep a clear area where students add their own designs.
- The full flow must run in a container on an ordinary laptop in reasonable time.
- The first chip is built by a team of two students in a few weeks. Die size and pad count are limited by the shuttle's small-die offering, and a low-cost standard package is used.
- Academic budget: shuttle seats and student time.

## What success looks like

The first student tapeout comes back working and boots software. Students can reproduce the flow without help. The platform is adopted in a course that produces several student layouts and tapeouts each year.
