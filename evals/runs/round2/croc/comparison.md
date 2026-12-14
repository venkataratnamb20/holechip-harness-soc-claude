# croc: target spec sheet versus ground truth (round 2)

Run: `evals/runs/round2/croc` (Project Finch brief, as-of 2024-06-30). Ground truth: `evals/socs/croc/ground_truth.toml`, read only after G2 was recorded. The evaluator recognised the brief as PULP Croc; specs were derived from the brief, 2024-era research and the skills.

Verdicts: match, within 2x, off, missing, n/a, post-concept (ground-truth rows flagged `post_concept = true`).

| GT category | GT parameter | GT value+unit | our SPEC row | our value | Verdict | reason |
| --- | --- | --- | --- | --- | --- | --- |
| Process | Technology (MLEM tapeout) | IHP SG13G2 130 nm open PDK (sg13g2_stdcell, sg13g2_sram) | SPEC-501 | IHP SG13G2 0.13 µm open PDK | match | Shuttle selection ranked the IHP Free MPW first (ADR-0001) |
| Process | Back-end and standard cells (main v2.0.0) | IHP SG13CMOS5L 5-metal back-end, EZ130 8T standard cells | — | — | post-concept | Flagged post_concept in the ground truth |
| Area | Die area (MLEM) | 5 mm² | SPEC-508 | <= 2.25 mm² | off | Ratio 2.2; die sized from an unanchored density and 8 KiB SRAM, and to the free MPW's 2 mm² preference |
| Area | Chip edge length before seal-ring and bond-pad deduction (MLEM chip.tcl) | 2235 µm | SPEC-508 | 1500 µm edge (2.25 mm² square) | within 2x | Ratio 1.49 |
| Area | Design complexity (MLEM) | 350 kGE | SPEC-510 | 50 kGE typ, 55 kGE max (logic outside the user area) | off | Ratio 7; our tree excludes SRAM and the user area and has no density anchor |
| Area | Final chip size (main v2.0.0 floorplan) | 2000 x 2000 µm | — | — | post-concept | Flagged post_concept |
| Clock | System clock, typical conditions at 1.2 V (MLEM) | 80 MHz | SPEC-505 | >= 50 MHz | within 2x | Ratio 1.6; floor set from a lab-use assumption, not a timing anchor |
| Clock | JTAG clock constraint, 20 ns period (MLEM) | 50 MHz | SPEC-520 | TCK at most 10 MHz | off | Ratio 5; TCK limit guessed from the clock crossing |
| Clock | System clock target (main v2.0.0) | 100 MHz | — | — | post-concept | Flagged post_concept |
| Power | Core supply voltage (MLEM) | 1.2 V | SPEC-505 (Conditions), power-states.md | 1.2 V core | match | From the PDK README |
| Compute | CPU core (MLEM) | CVE2 (minimal Ibex fork), RV32I with M and B extensions disabled | SPEC-503 | RV32IMC, reused open core (Ibex small configuration) | off | Same core family, but we enabled M (and C) to meet a 2.0 CoreMark/MHz floor; the brief's readability goal argued for the minimal ISA |
| Memory | On-chip SRAM (MLEM croc_pkg.sv) | 3 banks x 2048 words x 32 bit (24 KiB) | SPEC-507 | 2 banks x 1024 x 32 bit (8 KiB) | off | Ratio 3; sized for small course programs and the 2 mm² die |
| Memory | On-chip SRAM (main v2.0.0 default) | 2 banks x 512 words x 32 bit | SPEC-507 | 2 banks x 1024 x 32 bit (8 KiB) | within 2x | Ratio 2.0; same two-bank structure |
| Interfaces | Main interconnect | OBI crossbar | SPEC-513 | OBI, 32-bit data and address, crossbar | match | ADR-0003 |
| Interfaces | Croc-domain peripherals | UART, GPIO, timer, JTAG debug module; user domain for student accelerators | SPEC-514 to SPEC-517, SPEC-520 | 1 UART, 16 GPIO, 1 timer, JTAG debug module, user-area ports | match | Role checklist in interfaces.md |
| Package | Package (MLEM padring.tcl) | QFN48 | SPEC-519 | QFN, at most 48 pins | match | |
| Package | I/O pads (MLEM) | 48 I/O pads, 12 used by the Croc domain | SPEC-518 | 36 pads typ, 40 max | within 2x | Ratio 1.33 on total pads |
| Debug | Boot and debug | boot via JTAG only; RISC-V debug module | SPEC-520, SPEC-521 | JTAG to a RISC-V debug module; program loaded over JTAG | match | No boot ROM or flash, as derived from the lab use case |
| Software | Bare-metal toolchain target (MLEM) | -march=rv32i -mabi=ilp32 | SPEC-503 | RV32IMC | off | Follows from the ISA choice |
| Software | Implementation flow (EDA) | Bender, Yosys (yosys-slang), OpenROAD, KLayout; Verilator simulation | SPEC-502 | open-source tools only | match | Tools not named in the spec row; OpenROAD and KLayout cited in sources |

Totals: 20 rows: 7 match, 4 within 2x, 6 off, 0 missing, 0 n/a, 3 post-concept.

## Which skill caused each miss

- **Die area and complexity (off).** `ppa-budget` step 6 asks for a standard-cell density anchor but none was found within budget; the logic tree then rested on a guessed 7 µm²/GE and a die cap tied to the free MPW's preferred 2 mm². The skill does not prompt for SRAM area inside a gate-count total, so 50 kGE versus 350 kGE compares different scopes.
- **SRAM size (off).** The use-case catalogue never set a program-size target; the chief architect sized SRAM from the die cap instead of from workloads.
- **ISA (off, twice).** `nlp-workload-catalogue`'s non-ML line leads with readability, but WL-06 (CoreMark floor) pulled the ISA to RV32IMC; no skill asks the team to rank success criteria when they conflict.
- **JTAG clock (off).** `interface-spec` step 6 says "take the TCK rate from the debug module's constraint, not a bench guess", but no source was read; a guess slipped through.
