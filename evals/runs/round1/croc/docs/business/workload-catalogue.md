# Use-case catalogue: Finch teaching SoC

**Project:** finch
**Revision:** r2
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**Concept as-of year:** 2024 [S1]

## Scope

- Non-ML SoC: per the nlp-workload-catalogue skill's "Other SoCs" line, this is a **use-case catalogue** with the same table. Workload = use case; Model = firmware or flow step; Params = code or design size; Precision = word width; Seq in / Seq out = message sizes; Batch = concurrent sessions.
- Covers IDEA-01 (the SoC) and IDEA-02 (course kit): boot and run software, a standard CPU benchmark, interrupts, the flow on a laptop, readability, student extension, debug and the silicon bring-up check.
- No accuracy rows: nothing is quantised; the bit-exactness check is WL-08.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Boot and print over the serial port after a debug-port program load | Bare-metal C "hello" program | <= 2 KiB code [A1] | 32-bit | program image over debug port | text over UART | 1 | Time from reset release to first UART character | <= 10 ms [A2] | [S1][A1][A2] |
| WL-02 | Standard CPU benchmark | CoreMark | <= 8 KiB code and data [A3] | 32-bit | n/a | score report over UART | 1 | CoreMark per MHz | >= 2.0 CoreMark/MHz [A4] | [S2][A3][A4] |
| WL-03 | Timer interrupt service | Timer compare interrupt toggling a GPIO | n/a | 32-bit | timer event | GPIO edge | 1 | Interrupt latency to first handler instruction | <= 20 cycles [A5] | [A5] |
| WL-04 | Full flow on a laptop | Synthesis to signed-off GDS in the open flow container | whole SoC [A6] | n/a | RTL and scripts | GDS and reports | 1 | Wall-clock runtime on a laptop | <= 60 min [A7] | [S1][A6][A7] |
| WL-05 | Readability of the SoC | SoC RTL excluding the third-party core | n/a | n/a | n/a | n/a | 1 | Lines of SoC-level RTL | <= 5000 lines [A8] | [S1][A8] |
| WL-06 | Student extension | Add a small user block in the reserved area and reach it from software | n/a | 32-bit | bus transactions | bus responses | 1 | Files changed outside the user area | <= 2 files [A9] | [S1][A9] |
| WL-07 | Debug session | Halt, single-step, read and write memory from a host debugger | n/a | 32-bit | debug commands | register and memory values | 1 | Debug operations work through the debug port | pass on all 4 operations [A10] | [S1][A10] |
| WL-08 | Silicon bring-up check (pilot) | WL-01 plus an SRAM march test | WL-01 image plus 1 test [A11] | 32-bit | test image | UART log | 1 | Agreement of silicon output with RTL simulation | 100% of output lines [A11] | [A11] |

## Metric definitions

- **Time to first UART character:** from reset release to the start bit of the first character, program already loaded.
- **CoreMark per MHz:** CoreMark iterations per second divided by the clock in MHz, reported with compiler and flags.
- **Interrupt latency:** cycles from the timer event to the first instruction of the handler.
- **Flow runtime:** wall-clock time of the containerised flow on the reference laptop [A7].
- **Lines of SoC-level RTL:** non-blank, non-comment lines of the SoC's own RTL, excluding the core and PDK cells.
- **Agreement with simulation:** every UART log line of silicon equals the RTL simulation log.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-02 | EEMBC CoreMark | 1.0 [A3] | Report format per the CoreMark run rules (compiler, flags, memory placement) |
| others | none | n/a | Teaching metrics are our own [A2]–[A10] |

## Pilot workload

WL-08 is the silicon pass criterion: the first student tapeout "comes back working and boots software" [S1].

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] OpenHW Group, "CVE2 (CV32E20)" repository README, https://github.com/openhwgroup/cve2 (accessed 2026-12-14): a fork of Ibex; RV32IMC "small" configuration 2.47 CoreMark/MHz and 26.60 kGE (Yosys); RV32EC "micro" 0.904 CoreMark/MHz.

## Assumptions

- [A1] A hello-world C program with UART driver fits in 2 KiB.
- [A2] 10 ms from reset to the first character is instant for a student at the bench.
- [A3] CoreMark 1.0 built with code and data under 8 KiB so it runs from on-chip SRAM; revised in S3 (r2) after the chief architect sized the SRAM to fit the 2 mm² die.
- [A4] At least 2.0 CoreMark/MHz: a small RV32IMC core reaches 2.47 in its own repository [S2]; the floor allows for SRAM wait states.
- [A5] Interrupt latency of 20 cycles or less for a two-stage core without caches.
- [A6] The whole SoC, small enough for a two-student team.
- [A7] One hour on a laptop with 8 cores and 16 GB of memory keeps a lab session practical.
- [A8] 5000 lines is about what a student can read in a week; readability goal of the brief.
- [A9] Adding a block should touch at most the bus map and the top-level wiring.
- [A10] Halt, step, memory read and memory write are the four operations a student needs at bring-up.
- [A11] The silicon log must match simulation exactly; one march test plus WL-01.
