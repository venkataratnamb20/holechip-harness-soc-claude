# Comparison with ground truth: croc (Project Finch)

Run: `evals/runs/round1/croc` (G0, G1, G2 recorded in auto mode on 2026-12-14). Ground truth: `evals/socs/croc/ground_truth.toml` (Croc as taped out in the MLEM chip, plus rows marked "main v2.0.0"), read only after G2 was recorded.

**Recognition note.** The evaluator recognised the brief as ETH Zurich's Croc (PULP, IHP SG13G2, 2024) but did not recall its parameters; the misses on die size, SRAM and ISA below suggest little contamination. Rows marked "main v2.0.0" describe a 2026 revision, after the concept year.

| GT category | GT parameter | GT value + unit | Our SPEC row | Our value | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Process | Technology (MLEM) | IHP SG13G2 130 nm open PDK (stdcell, sram) | SPEC-501 | IHP SG13G2 0.13 µm BiCMOS, open PDK | match | Brief plus harness default PDK |
| Process | Back-end and cells (main v2.0.0) | SG13CMOS5L 5-metal, EZ130 8T cells | SPEC-501 | SG13G2 open PDK | n/a | Later revision (2026); not available at the 2024 concept date |
| Area | Die area (MLEM) | 5 mm² | SPEC-502 | 1.96 mm² (max 2.0) | off | 2.5x too small: die capped by the IHP free-seat "under 2 mm²" rule found in S1 research |
| Area | Chip edge before seal ring (MLEM) | 2235 µm | SPEC-502 | 1.4 mm by 1.4 mm | within 2x | 1.6x smaller edge, same cause as the die row |
| Area | Design complexity (MLEM) | 350 kGE | none | — (budget uses mm² only) | missing | No skill prompts for a gate-equivalent total |
| Area | Final chip size (main v2.0.0) | 2000 x 2000 µm | SPEC-502 | 1400 x 1400 µm | within 2x | 1.43x smaller edge (later revision) |
| Clock | System clock, typical, 1.2 V (MLEM) | 80 MHz | SPEC-505 | >= 50 MHz | within 2x | Conservative floor for an untuned open flow |
| Clock | JTAG clock constraint (MLEM) | 50 MHz | none (interfaces.md only) | 10 MHz TCK assumption | off | 5x low; bench-probe assumption, not a SPEC row |
| Clock | System clock target (main v2.0.0) | 100 MHz | SPEC-505 | >= 50 MHz | within 2x | Later revision |
| Power | Core supply voltage | 1.2 V | SPEC-505, SPEC-507 conditions | 1.2 V core, 3.3 V IO | match | From the IHP PDK README |
| Compute | CPU core (MLEM) | CVE2 (minimal Ibex fork), RV32I, M and B disabled | SPEC-001 | RV32IMC 2-stage reused core (CV32E20 class) | off | Core family right (CVE2), ISA wrong: M kept to meet a CoreMark floor (ADR-0002) |
| Memory | On-chip SRAM (MLEM) | 3 x 2048 x 32 bit (24 KiB) | SPEC-005 | 2 x 1024 x 32 bit (8 KiB) | off | 3x too small: SRAM cut to fit the 2 mm² die with an unverified macro density |
| Memory | On-chip SRAM (main v2.0.0) | 2 x 512 x 32 bit (4 KiB) | SPEC-005 | 2 x 1024 x 32 bit (8 KiB) | within 2x | Same bank count; 2x larger banks (later revision) |
| Interfaces | Main interconnect | OBI crossbar | SPEC-004 | OpenHW OBI, 32-bit | match | Native bus of the reused core family (ADR-0003) |
| Interfaces | Croc-domain peripherals | UART, GPIO, timer, JTAG debug module; user domain for student accelerators | SPEC-007 to SPEC-010, SPEC-012 | UART, 16 GPIO, 64-bit timer, JTAG debug, student area with OBI ports | match | Given by the brief |
| Package | Package (MLEM) | QFN48 | SPEC-503 | low-cost 48-pin standard package | match | Pad-ring arithmetic gave 48 pads; QFN not named |
| Package | I/O pads (MLEM) | 48 I/O pads, 12 used by the Croc domain | SPEC-504 | 48 pads: 32 signal, 16 power | match | Total matches; our split gives far more pads to GPIO than Croc's 12 |
| Debug | Boot and debug | boot via JTAG only; RISC-V debug module | SPEC-009 | RISC-V external debug over JTAG; no boot ROM | match | Readability argument (ADR-0003) |
| Software | Toolchain target (MLEM) | `-march=rv32i -mabi=ilp32` | SPEC-015 | RISC-V GCC for RV32IMC | off | Follows the ISA miss |
| Software | Implementation flow | Bender, Yosys (yosys-slang), OpenROAD, KLayout; Verilator | SPEC-017 (and NRE A4) | open tools only; Yosys, OpenROAD or LibreLane, KLayout, Verilator named in the NRE model | match | Bender not named |

**Counts (20 GT rows):** match 8, within 2x 5, off 5, missing 1, n/a 1.

## Which skill caused each miss

- **Die 5 mm² and edge 2235 µm (Area)** — `shuttle-selection` and `nre-cost-model`: the as-of-2024 research found IHP's pre-paid seats "under 2 mm²" and the procedure turned that into a hard area cap (REQ-AREA-001). Neither skill asks what die sizes comparable teaching chips used, and the reference list (verified 2026) has no 2024 IHP free-run data, so one article fixed the die.
- **SRAM 24 KiB (Memory)** — `ppa-budget`: no SG13G2 SRAM macro data (the skill points only to Tiny Tapeout's memory table for tiles), so a pessimistic 5 µm²/bit guess plus the 2 mm² cap cut SRAM to 8 KiB.
- **ISA RV32IMC vs RV32I (Compute, Software)** — `nlp-workload-catalogue` non-ML adaptation and `target-spec-sheet/references/non-npu-socs.md`: both steer a microcontroller toward CoreMark/MHz as the headline metric (the example SPEC row is a CoreMark/MHz floor); a 2.0 CoreMark/MHz target then forced the M extension. For a teaching chip, area and readability mattered more than CoreMark.
- **JTAG 50 MHz (Clock)** — `interface-spec`: no guidance for debug-clock rates; a 10 MHz bench assumption filled the gap, and it never reached a SPEC row.
- **350 kGE (Area)** — `target-spec-sheet` (non-NPU parameter map) and `ppa-budget`: there is no prompt for a gate-equivalent complexity figure, the usual size metric of open SoCs.
