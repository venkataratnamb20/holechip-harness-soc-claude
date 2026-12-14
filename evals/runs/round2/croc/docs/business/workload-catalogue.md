# Workload catalogue: Finch open teaching SoC

**Project:** finch
**Revision:** r1
**Date:** 2026-12-14 (as-of mode: 2024-06-30)
**Status:** Draft
**Owner:** product-manager

## Scope

- Use-case catalogue (non-ML adaptation): Workload = use case, Model = the code, flow or kernel exercised, Params = its size, Precision = word width, Seq in and Seq out = inputs and outputs, Batch = concurrent users. It leads with the brief's own success criteria: readability, laptop flow runtime, student effort, working silicon.
- Covers IDEA-01 (teaching SoC) and IDEA-02 (research host). NLP classes do not apply.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Read the whole SoC RTL in a course (IDEA-01) | SoC RTL excluding the reused core | n/a | n/a | n/a | n/a | 1 | Lines of SoC-level RTL | <= 5000 lines [A1] | [A1] |
| WL-02 | Read every flow script (IDEA-01) | Synthesis, place-and-route and sign-off scripts | n/a | n/a | n/a | n/a | 1 | Lines of flow scripts | <= 1500 lines [A2] | [A2] |
| WL-03 | Run the full flow on a laptop (IDEA-01) | RTL to GDS in a container | n/a | n/a | RTL | GDS | 1 | Wall-clock time on a 4-core laptop | <= 1 hour [A3] | [A3] |
| WL-04 | First tape-out by two students (IDEA-01) | Integration, flow and sign-off | 2 students [A4] | n/a | n/a | GDS | 1 | Calendar weeks to sign-off | <= 6 weeks [A4] | [A4] |
| WL-05 | Boot and run student software (IDEA-01, IDEA-02) | Hello-world over the serial port, loaded over the debug port | n/a | 32-bit | program image | serial output | 1 | Boot to first serial character | pass on silicon [A5] | [A5] |
| WL-06 | Control code (IDEA-01, IDEA-02) | CoreMark | n/a | 32-bit | n/a | n/a | 1 | CoreMark/MHz | >= 2.0 CoreMark/MHz [A6] | [S1][A6] |
| WL-07 | Run firmware at a useful clock (IDEA-01, IDEA-02) | Core clock in the open 130 nm process | n/a | 32-bit | n/a | n/a | 1 | Core clock, typical corner | >= 50 MHz [A7] | [A7] |
| WL-08 | Host a student or research block (IDEA-02) | User area attached to the on-chip bus | n/a | 32-bit | bus transactions | bus transactions | 1 | Share of the core area left to user designs | >= 25% [A8] | [A8] |
| WL-09 | Pilot: first student chip boots, bit-exact with RTL simulation (IDEA-01) | Boot program and serial output | n/a | 32-bit | program image | serial output | 1 | Agreement of serial output with RTL simulation | 100% of characters [A9] | [A9] |

## Metric definitions

- **Lines of RTL or scripts:** non-blank, non-comment lines in the repository, excluding vendored IP (the core and the debug module).
- **Flow runtime:** RTL to GDS including sign-off checks, single run, container on a 4-core laptop [A3].
- **CoreMark/MHz:** EEMBC CoreMark rules, compiler and flags stated.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-06 | EEMBC CoreMark | n/a | Standard microcontroller benchmark [A6] |
| WL-01 to WL-04, WL-08 | none | n/a | No public benchmark measures readability or student effort; targets are product-manager assumptions |

## Pilot workload

WL-09: the pilot is the first student chip on the open shuttle; it passes when the boot program's serial output matches RTL simulation.

## Sources

- [S1] lowRISC, Ibex repository README (configuration table: "small" RV32IMC at 2.47 CoreMark/MHz), retrieved 2026-12-14; the table predates the as-of date [A10]. https://github.com/lowRISC/ibex

## Assumptions

- [A1] SoC-level RTL small enough for a student to read in a few evenings; product-manager target.
- [A2] Flow scripts readable in one sitting.
- [A3] "Reasonable time" from the brief, set at one hour.
- [A4] "Two students in a few weeks" from the brief, set at six weeks.
- [A5] Success criterion of the brief: the chip boots software.
- [A6] CoreMark floor of a small RV32IMC core; the reused core's published figure is 2.47 [S1].
- [A7] Clock floor for interactive lab exercises in a 130 nm process; product-manager target.
- [A8] Student area share, product-manager target.
- [A9] Method: pass only on exact agreement with RTL simulation.
- [A10] The README table is read from a 2026 copy; the configurations it lists existed before 2024-06-30 (team knowledge, not verified in an archive).
