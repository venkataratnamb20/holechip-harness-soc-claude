# PDK anchors for area budgets (open PDKs)

Dimensions and densities that the `ppa-budget` skill uses to turn logic size, on-chip memory and pad count into area budgets for the open PDKs the harness supports: SkyWater sky130 (the default PDK), IHP SG13G2 and GF180MCU, plus the Tiny Tapeout tile outlines used by the pilot's tile-fit step. Every number below comes from a PDK file or document listed under Sources, with the date it was read. Derived values (areas, densities, per-bit figures) are computed from those numbers and labelled as derived. Section 5 is the plugin's one source of Tiny Tapeout tile geometry; section 8 holds public, Low-confidence anchors for commercial nodes. Source tags [S#] refer to the list at the end of this file; in a project's `ppa-budget.md`, list the original source again under that file's own `## Sources`.

**Dates matter.** These values were read in December 2026. A project with an earlier concept date (`as_of` in the state) must check the PDK's release history: a macro or cell library that did not exist at the concept date is not an anchor for that project.

## 1. Standard-cell density

A gate equivalent (GE) is the area of a two-input, drive-strength-one NAND gate in the cell library; it lets a logic size in GE be turned into silicon area for a given technology [S15]. Raw density is 1000 ÷ NAND2 area (kGE per mm² at 100% utilisation), derived from the LEF cell size.

| PDK | Library | NAND2 cell | Size (µm) | Area (µm²) | Raw density (kGE/mm²) | Source |
| --- | --- | --- | --- | --- | --- | --- |
| sky130 | sky130_fd_sc_hd | sky130_fd_sc_hd__nand2_1 | 1.38 × 2.72 | 3.7536 | 266.4 | [S4] |
| IHP SG13G2 | sg13g2_stdcell | sg13g2_nand2_1 | 1.92 × 3.78 | 7.2576 | 137.8 | [S1] |
| GF180MCU (7-track) | gf180mcu_fd_sc_mcu7t5v0 | gf180mcu_fd_sc_mcu7t5v0__nand2_1 | 2.8 × 3.92 | 10.976 | 91.1 | [S8] |
| GF180MCU (9-track) | gf180mcu_fd_sc_mcu9t5v0 | gf180mcu_fd_sc_mcu9t5v0__nand2_1 | 2.8 × 5.04 | 14.112 | 70.9 | [S9] |

The sky130 hd cells sit on the `unithd` site and run at 1.8 V [S4][S19]; SKY130 is a 180–130 nm hybrid process [S20]. The IHP core site is 0.48 × 3.78 µm [S1].

## 2. Utilisation

Cells never fill the core. OpenLane's default core utilisation is 50% and its default placement target density is 0.4 [S13]; a sky130 shuttle project lowered the core utilisation to 20% to fix routing congestion [S14]. Plan logic area as GE × NAND2 area ÷ utilisation, start from the flow's default, and lower it for SRAM-heavy or congested designs. Record the utilisation you assume as an `[A#]` assumption.

## 3. SRAM macros

Per-bit figures are derived: macro area ÷ (words × bits). Small macros pay a large fixed periphery, so size memories from the macro you will actually use, not from the best per-bit figure.

| PDK | Macro | Words × bits | Size (µm) | Area (µm²) | µm² per bit | Source |
| --- | --- | --- | --- | --- | --- | --- |
| sky130 | sky130_sram_1kbyte_1rw1r_32x256_8 (OpenRAM, one read-write and one read port) | 256 × 32 | 479.78 × 397.5 | 190712.55 | 23.28 | [S5] |
| sky130 | sky130_sram_2kbyte_1rw1r_32x512_8 (OpenRAM, one read-write and one read port) | 512 × 32 | 683.1 × 416.54 | 284538.47 | 17.37 | [S5] |
| sky130 | sky130_sram_1kbyte_1rw1r_8x1024_8 (OpenRAM, one read-write and one read port) | 1024 × 8 | 455.3 × 446.46 | 203273.24 | 24.81 | [S5] |
| sky130 | RAM32 DFF RAM macro (Tiny Tapeout, single read-write port) | 32 × 32 | 401 × 136 | 54536 | 53.26 | [S3] |
| IHP SG13G2 | RM_IHPSG13_1P_256x8 (single port) | 256 × 8 | — | 17546.88 | 8.57 | [S3] |
| IHP SG13G2 | RM_IHPSG13_1P_1024x32_c2_bm_bist (single port) | 1024 × 32 | 416.64 × 336.46 | 140182.69 | 4.28 | [S2] |
| IHP SG13G2 | RM_IHPSG13_1P_2048x32_c2_bm_bist (single port) | 2048 × 32 | 416.64 × 626.7 | 261108.29 | 3.98 | [S2] |
| IHP SG13G2 | RM_IHPSG13_1P_1024x64_c2_bm_bist (single port) | 1024 × 64 | 784.48 × 336.46 | 263946.14 | 4.03 | [S2] |
| IHP SG13G2 | RM_IHPSG13_1P_2048x64_c2_bm_bist (single port) | 2048 × 64 | 784.48 × 626.7 | 491633.62 | 3.75 | [S2] |
| GF180MCU | gf180mcu_fd_ip_sram__sram64x8m8wm1 (single port) | 64 × 8 | 431.86 × 232.88 | 100571.56 | 196.43 | [S10] |
| GF180MCU | gf180mcu_fd_ip_sram__sram256x8m8wm1 (single port) | 256 × 8 | 431.86 × 340.88 | 147212.44 | 71.88 | [S10] |
| GF180MCU | gf180mcu_fd_ip_sram__sram512x8m8wm1 (single port) | 512 × 8 | 431.86 × 484.88 | 209400.28 | 51.12 | [S10] |

Notes:

- **sky130 on Tiny Tapeout.** Register and latch storage is often the practical choice: about 320 flip-flops (40 bytes) or up to 512 latch bits fit in one tile, and the RAM32 macro above needs a 3x2 tile project [S3]. The shuttle notes that sky130 memory macros are much less dense than IHP's [S3].
- The sky130 pre-built OpenRAM set covers 1, 2 and 4 KB configurations and points to the OpenRAM generator for other sizes [S5]. Single-port sky130 macros were not found in that set; their density is unverified, so do not assume it is better than the 1rw1r figures.
- The Tiny Tapeout memory page lists twelve single-port and nine dual-port IHP macro sizes and calls its table rough guidance [S3]; the IHP LEF files are the primary source [S2].
- GF180MCU macros are byte-wide; wider memories are built from several of them side by side.

## 4. IO cells and pad pitch

The pad ring is two pad-cell heights wider and taller than the core, plus corners. When pads abut, the pad pitch equals the pad cell width (derived); filler cells widen it. Tiny Tapeout pilots use the shuttle's pad ring and need none of this.

| PDK | IO cell | Size (µm) | Role | Source |
| --- | --- | --- | --- | --- |
| sky130 | sky130_fd_io__top_gpiov2 | 80 × 200 | General-purpose IO pad | [S6] |
| sky130 | sky130_ef_io__corner_pad | 200 × 204 | Corner | [S7] |
| IHP SG13G2 | sg13g2_IOPadIn, sg13g2_IOPadOut4mA to 30mA, sg13g2_IOPadInOut4mA to 30mA, sg13g2_IOPadAnalog | 80 × 180 | Signal pads; IO site 1 × 180 µm for fillers | [S12] |
| IHP SG13G2 | sg13g2_Corner | 180 × 180 | Corner | [S12] |
| GF180MCU | gf180mcu_fd_io__bi_t (also in_c, in_s, dvdd, dvss) | 75 × 350 (est.) | Bidirectional and supply pads; height includes the bond pad | [S11] |
| GF180MCU | gf180mcu_fd_io__cor | 355 × 355 (est.) | Corner | [S11] |

Whether the sky130 and IHP cell outlines include the bond pad is unverified here; read the PDK's IO documentation before a full-die floorplan. The GF180MCU figures are the library's own estimates (est.).

## 5. Tiny Tapeout tiles

This section is the one source of Tiny Tapeout tile geometry for the plugin: the `shuttle-selection` skill's `tile-fit.toml` and this skill's pilot area root both take their numbers from here. Re-read the chosen run's template before G2, because shapes and sizes can change between runs.

| Shuttle | Tile shape | Size (µm) | Note | Source |
| --- | --- | --- | --- | --- |
| Tiny Tapeout Sky130 | 1x1 | about 167 × 108 | single tile, as the template states it | [S16] |
| Tiny Tapeout Sky130 | valid shapes | 1x1, 1x2, 2x2, 3x2, 4x2, 6x2, 8x2 | template `info.yaml` | [S16] |
| Tiny Tapeout Sky130 | 1x1 block | 161.00 × 111.52 | block outline | [S21] |
| Tiny Tapeout Sky130 | 1x2 block | 161.00 × 225.76 | block outline | [S21] |
| Tiny Tapeout Sky130 | 2x2 block | 334.88 × 225.76 | block outline | [S21] |
| Tiny Tapeout Sky130 | 3x2 block | 508.76 × 225.76 | block outline | [S21] |
| Tiny Tapeout Sky130 | 4x2 block | 682.64 × 225.76 | block outline | [S21] |
| Tiny Tapeout Sky130 | 6x2 block | 1030.40 × 225.76 | block outline | [S21] |
| Tiny Tapeout Sky130 | 8x2 block | 1378.16 × 225.76 | block outline | [S21] |
| Tiny Tapeout IHP | 1x1 | about 202 × 155 | single tile | [S18] |
| Tiny Tapeout IHP | valid shapes | 1x1, 1x2, 2x2, 3x2, 4x2, 6x2, 8x2, 3x4, 4x4, 5x4, 6x4, 8x4 | template `info.yaml` | [S18] |
| Tiny Tapeout IHP | 1x1 block | 202.08 × 154.98 | block outline | [S21] |
| Tiny Tapeout IHP | 1x2 block | 202.08 × 313.74 | block outline | [S21] |
| Tiny Tapeout IHP | 2x2 block | 419.52 × 313.74 | block outline | [S21] |
| Tiny Tapeout IHP | 3x2 block | 636.96 × 313.74 | block outline | [S21] |
| Tiny Tapeout IHP | 4x2 block | 854.40 × 313.74 | block outline | [S21] |
| Tiny Tapeout IHP | 6x2 block | 1289.28 × 313.74 | block outline | [S21] |
| Tiny Tapeout IHP | 8x2 block | 1724.16 × 313.74 | block outline | [S21] |
| Tiny Tapeout IHP | 3x4 block | 636.96 × 710.64 | block outline | [S21] |
| Tiny Tapeout IHP | 4x4 block | 854.40 × 710.64 | block outline | [S21] |
| Tiny Tapeout IHP | 5x4 block | 1071.84 × 710.64 | block outline | [S21] |
| Tiny Tapeout IHP | 6x4 block | 1289.28 × 710.64 | block outline | [S21] |
| Tiny Tapeout IHP | 8x4 block | 1724.16 × 710.64 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 1x1 | about 340 × 160 | single tile | [S22] |
| Tiny Tapeout GF180MCU | valid shapes | 1x1, 1x2, 2x2, 3x2, 4x2, 3x4, 4x4 | template `info.yaml`; no 6x2 or 8x2 | [S22] |
| Tiny Tapeout GF180MCU | 1x1 block | 346.64 × 160.72 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 1x2 block | 346.64 × 325.36 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 2x2 block | 711.20 × 325.36 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 3x2 block | 1075.76 × 325.36 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 4x2 block | 1440.32 × 325.36 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 3x4 block | 1075.76 × 736.96 | block outline | [S21] |
| Tiny Tapeout GF180MCU | 4x4 block | 1440.32 × 736.96 | block outline | [S21] |

**Which 2x2 area applies to a digital project.** The block outline: a Sky130 2x2 digital project is 334.88 × 225.76 µm = 75,602.5 µm² (about 0.0756 mm²) [S21]. The analog specification's "about 334 × 225 µm" for 2x2 and "160 × 225 µm" for 1x2 are the same blocks, rounded [S17]. Four single tiles, 4 × 167 × 108 µm = 72,144 µm² [S16], understate the 2x2 block by about 4.6%, because a multi-tile block also spans the channels between its tiles. So: book the pilot area root (fixed mode) at the block outline, and give `tile_fit.py` the outlines in `[tile.outlines]`. The block outlines come from the shuttle tools' `tile_sizes.yaml` for each PDK [S21]; for Sky130 they agree with the `DIEAREA` of the digital template DEF files. The tools list a few more shapes than the templates offer (for example GF180 4x8); only the offered shapes are in the table. Without an outline, W × H single tiles is a slight underestimate and therefore a safe fit. The tinytapeout.com specification pages give no digital tile dimensions for IHP or GF180; the FAQ gives about 160 × 100 µm for the Sky130 runs TT04 to TT10 [S23].

**Estimate mode** (state `tile` `{"mode": "estimate"}`): compute the core area (section 6, steps 1 to 3) and suggest the smallest tile configuration whose outline area × planned utilisation covers it; if the design must be split, count the shuttle slots (one project per slot). Record the suggestion and its assumption.

**Fixed mode** (state `tile` with `tiles` or `area_mm2`): the pilot area tree's root equals the fixed outline area (for `area_mm2`, that value), so G2's `budget_valid` enforces the fit. If the estimate does not fit, rank options by estimated saving: scale the array or datapath, cut SRAM (registers, external memory), lower precision, bit-serial or time-multiplexed compute, move blocks to an FPGA companion, split across tiles or slots, or pilot only the critical block; record the choice as an ADR.

## 6. From gates, SRAM and pads to a die-area estimate

1. **Logic area** = logic size (GE) × NAND2 area ÷ utilisation.
2. **Memory area** = Σ macro areas × (1 + halo), where the halo is the keep-out and power-ring allowance around each macro, written as an `[A#]`.
3. **Core area** = logic area + memory area + any analog or third-party blocks.
4. **Core-limited die edge** = √(core area) + 2 × pad cell height (+ seal ring and margin as an `[A#]`).
5. **Pad-limited die edge** = ⌈pads ÷ 4⌉ × pad pitch + 2 × corner size.
6. **Die edge** = max(core-limited edge, pad-limited edge); die area = edge². Say in the assumption which limit decided it.

**Illustration (IHP SG13G2, not a project value).** 100 kGE of logic at the 50% default utilisation [S13] is 100,000 × 7.2576 µm² ÷ 0.5 ≈ 1.45 mm² [S1]; 16 KiB of SRAM as four 1024 × 32 macros is 4 × 140,182.69 µm² ≈ 0.56 mm² [S2] before halos. The core of about 2.01 mm² gives a core-limited edge of about 1.42 + 2 × 0.18 ≈ 1.78 mm [S12]. With 40 pads, the pad-limited edge is 10 × 0.08 + 2 × 0.18 = 1.16 mm [S12], so the die is core-limited at about 1.78 mm square (about 3.2 mm²). The same memory in the sky130 2 KB macros would take 8 × 284,538.47 µm² ≈ 2.28 mm² [S5]: memory density differs by about four times between these PDKs, so never carry a per-bit figure from one PDK to another.

## 7. When the project's PDK is not in this table

- **Other PDK or a commercial node** (`pdk` `other`): start from section 8 for a 16/12 nm or 5/4 nm class node, then find the same three anchors for that node as of the concept date: standard-cell NAND2 area or published logic density, SRAM bitcell or macro density from the foundry, an IP vendor or a paper, and the IO cell size. Cite each with its date and give the leaves Medium or Low confidence; a published die area of a comparable chip is a sanity check, not an anchor. Never reuse the open-PDK numbers for a different node.
- **No PDK** (`pdk` `none`, for example process-agnostic soft IP or an FPGA-only pilot): budget logic in kGE and memory in KiB, which do not depend on the node, and give area only at a named reference node with its source, or leave area out and list it under the spec sheet's categories not covered.
- **No anchor found:** say so in an assumption, give the leaf Low confidence and open a `RISK-`; do not let an unsourced density cut memory or die area.

## 8. Commercial-node anchors (16/12 nm and 5/4 nm class)

For `pdk` `other` or a production scenario on a commercial node, these public anchors replace a guess. Every source found is secondary (press or analyst reporting of a foundry paper, an estimate from pitches, or a die analysis), so every row is Low confidence: cite the row's source, keep the leaf Low, and replace it with the foundry's PDK data once the project has it. Transistor densities (MTr/mm²) describe the densest standard cells on a test structure or product, not the placed density of a whole design; a shipping chip's die-level density is lower because of SRAM periphery, IO, analog and routing.

| Node class | Anchor | Value | Confidence | Source |
| --- | --- | --- | --- | --- |
| 16/12 nm (TSMC 16 nm FinFET) | SRAM bitcell, high-density 128 Mbit test array | 0.07 µm² per bit | Low | [S24] |
| 16/12 nm (TSMC 16 nm FinFET) | Logic density | about 2× TSMC 28 nm HKMG (foundry claim at IEDM 2013); no absolute figure verified | Low | [S24] |
| 16/12 nm (TSMC 16FFC libraries) | Logic density | more than 2× the area benefit of 28 nm (library vendor claim); 7.5-, 9- and 10.5-track libraries | Low | [S25] |
| 7 nm (TSMC N7), bridge between the two classes | Logic density, high-density cells | about 91.2 MTr/mm² (calculated by WikiChip) | Low | [S26] |
| 7 nm (TSMC N7), bridge between the two classes | SRAM bitcell, high density | 0.027 µm² | Low | [S26] |
| 5/4 nm (TSMC N5) | SRAM bitcell, high density | 0.021 µm² (ISSCC 2020 paper as reported) | Low | [S27][S28] |
| 5/4 nm (TSMC N5) | Logic density | 1.84× N7 (foundry claim at IEDM 2019); about 171.3 MTr/mm² (WikiChip estimate from pitches) | Low | [S27] |
| 5/4 nm (TSMC N5) | Logic density, measured | about 137.6 MTr/mm² for 2-fin high-density cells on a shipping SoC (die analysis) | Low | [S29] |
| 5/4 nm (TSMC N4) | Logic density | 143.7 MTr/mm² (comparison table entry without a cited source) | Low | [S30] |

How to use them: logic area = transistor count ÷ density only for a first estimate, with the density, the transistor count per gate and the utilisation each stated as an `[A#]`; prefer the lower, measured density over the foundry's peak claim; SRAM area = bits × bitcell area ÷ array efficiency (an `[A#]`; macros add periphery, so small arrays are far less dense than the bitcell suggests). IO and analog blocks have no public density; take them from an IP vendor quote or a comparable die, or leave them out and say so.

## Sources

- [S1] IHP Open PDK, `ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef` (CoreSite 0.48 × 3.78 µm; sg13g2_nand2_1 1.92 × 3.78 µm), accessed 2026-12-14, https://github.com/IHP-GmbH/IHP-Open-PDK/blob/main/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef
- [S2] IHP Open PDK, SRAM macro LEFs `ihp-sg13g2/libs.ref/sg13g2_sram/lef/RM_IHPSG13_1P_<words>x<bits>_c2_bm_bist.lef` (1024x32, 2048x32, 1024x64, 2048x64), accessed 2026-12-14, https://github.com/IHP-GmbH/IHP-Open-PDK/tree/main/ihp-sg13g2/libs.ref/sg13g2_sram/lef
- [S3] Tiny Tapeout memory specification (flip-flop and latch capacity per tile, RAM32 macro, IHP SG13G2 pregenerated SRAM tables), accessed 2026-12-13, https://tinytapeout.com/specs/memory/
- [S4] SkyWater sky130_fd_sc_hd library, `cells/nand2/sky130_fd_sc_hd__nand2_1.lef` (1.38 × 2.72 µm, site unithd), accessed 2026-12-14, https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/nand2/sky130_fd_sc_hd__nand2_1.lef
- [S5] Efabless sky130 SRAM macros (README and the LEFs of the 1rw1r 32x256, 32x512 and 8x1024 macros), accessed 2026-12-14, https://github.com/efabless/sky130_sram_macros
- [S6] SkyWater sky130_fd_io library, `cells/top_gpiov2/sky130_fd_io__top_gpiov2.lef` (80 × 200 µm), accessed 2026-12-14, https://github.com/google/skywater-pdk-libs-sky130_fd_io/blob/main/cells/top_gpiov2/sky130_fd_io__top_gpiov2.lef
- [S7] open_pdks, `sky130/custom/sky130_fd_io/lef/sky130_ef_io__corner_pad.lef` (200 × 204 µm), accessed 2026-12-14, https://github.com/RTimothyEdwards/open_pdks/blob/master/sky130/custom/sky130_fd_io/lef/sky130_ef_io__corner_pad.lef
- [S8] GF180MCU 7-track library, `cells/nand2/gf180mcu_fd_sc_mcu7t5v0__nand2_1.lef` (2.8 × 3.92 µm), accessed 2026-12-14, https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_sc_mcu7t5v0/blob/main/cells/nand2/gf180mcu_fd_sc_mcu7t5v0__nand2_1.lef
- [S9] GF180MCU 9-track library, `cells/nand2/gf180mcu_fd_sc_mcu9t5v0__nand2_1.lef` (2.8 × 5.04 µm), accessed 2026-12-14, https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_sc_mcu9t5v0/blob/main/cells/nand2/gf180mcu_fd_sc_mcu9t5v0__nand2_1.lef
- [S10] GF180MCU SRAM IP, `cells/gf180mcu_fd_ip_sram__sram<N>x8m8wm1/*.lef` (64x8, 256x8, 512x8), accessed 2026-12-14, https://github.com/google/globalfoundries-pdk-ip-gf180mcu_fd_ip_sram
- [S11] GF180MCU PDK documentation, gf180mcu_fd_io "2.0 Library Features" (cells 75 × 350 µm est. including the bond pad; corner 355 × 355 µm est.; 60 × 60 µm bond-pad opening), accessed 2026-12-14, https://gf180mcu-pdk.readthedocs.io/en/latest/IPs/IO/gf180mcu_fd_io/features.html
- [S12] IHP Open PDK, `ihp-sg13g2/libs.ref/sg13g2_io/lef/sg13g2_io.lef` (pads 80 × 180 µm, corner 180 × 180 µm, IO site 1 × 180 µm), accessed 2026-12-14, https://github.com/IHP-GmbH/IHP-Open-PDK/blob/main/ihp-sg13g2/libs.ref/sg13g2_io/lef/sg13g2_io.lef
- [S13] OpenLane configuration README (FP_CORE_UTIL default 50 percent; PL_TARGET_DENSITY default 0.4), accessed 2026-12-14, https://foss-eda-tools.googlesource.com/efabless/openlane/+/HEAD/configuration/README.md
- [S14] sky130 MPW-002 slot 004 commit "changed FP_CORE_UTIL to 20 to solve routing congestion issue", accessed 2026-12-14, https://foss-eda-tools.googlesource.com/third_party/shuttle/sky130/mpw-002/slot-004/+/4ad3dbf9e92f42fc9425b74fb8c57aabc209e0a4
- [S15] Wikipedia, "Gate equivalent" (two-input, drive-strength-one NAND as the unit area), accessed 2026-12-14, https://en.wikipedia.org/wiki/Gate_equivalent
- [S16] Tiny Tapeout Sky130 template, `info.yaml` ("A single tile is about 167x108 uM"; valid shapes 1x1 to 8x2), accessed 2026-12-14, https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S17] Tiny Tapeout analog specification ("Area - sky130A": 1x2 tiles = 160 × 225 µm, 2x2 tiles = 334 × 225 µm, approximate; analog projects are 1x2 or 2x2), accessed 2026-12-14, https://tinytapeout.com/specs/analog/
- [S18] Tiny Tapeout IHP template, `info.yaml` ("A single tile is about 202x155 uM"; valid values 1x1, 1x2, 2x2, 3x2, 4x2, 6x2, 8x2, 3x4, 4x4, 5x4, 6x4 or 8x4), accessed 2026-12-14, https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S19] SkyWater PDK documentation, foundry-provided digital standard cell libraries (sky130_fd_sc_hd at VDD 1.8 V), accessed 2026-12-14, https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html
- [S20] SkyWater PDK README ("SKY130 is a mature 180nm-130nm hybrid technology"; not intended for production use), accessed 2026-12-14, https://github.com/google/skywater-pdk
- [S21] Tiny Tapeout tt-support-tools, block outlines per shape in `tech/sky130A/tile_sizes.yaml`, `tech/ihp-sg13g2/tile_sizes.yaml` and `tech/gf180mcuD/tile_sizes.yaml` (`"0 0 width height"` in µm; Sky130 1x1 161.00 × 111.52 and 2x2 334.88 × 225.76, matching the `DIEAREA` of `tech/sky130A/def/tt_block_WxH_pg.def`; IHP 1x1 202.08 × 154.98; GF180 1x1 346.64 × 160.72), accessed 2026-12-14, https://github.com/TinyTapeout/tt-support-tools/tree/main/tech
- [S22] Tiny Tapeout GF180MCU template, `info.yaml` ("A single tile is about 340x160 uM"; valid values 1x1, 1x2, 2x2, 3x2, 4x2, 3x4 or 4x4), accessed 2026-12-14, https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S23] Tiny Tapeout FAQ, "How big can my design be?" ("For TT04 to TT10, the standard tile size is about 160x100 um"; no IHP or GF180 dimensions), accessed 2026-12-14, https://tinytapeout.com/faq/
- [S24] Tech Design Forums, "TSMC 16nm finFET, Ge 20nm p-finFET set for IEDM", 2013-10-01 (preview of TSMC's IEDM 2013 paper: twice the transistor density of its 28 nm HKMG process; 128 Mbit SRAM at 0.07 µm² per bit), secondary, accessed 2026-12-14, https://www.techdesignforums.com/?p=4199
- [S25] Synopsys Foundation IP team, "Get Optimal PPA for 16FFC SoCs with Synopsys Logic Libraries & Embedded Memories", 2016-10-24 (more than two times the area benefit of 28 nm; 7.5T, 9T and 10.5T libraries; no absolute density), secondary, accessed 2026-12-14, https://www.synopsys.com/articles/optimal-ppa-16ff.html
- [S26] WikiChip Fuse, "TSMC 7nm HD and HP Cells, 2nd Gen 7nm, And The Snapdragon 855 DTCO", undated (N7 high-density cells calculated at about 91.2 MTr/mm²; high-density SRAM bitcell 0.027 µm²), secondary, accessed 2026-12-14, https://fuse.wikichip.org/?p=2408
- [S27] WikiChip Fuse, "TSMC Details 5 nm", undated (TSMC reported 1.84× density over N7 at IEDM; estimated device density 171.3 MTr/mm²; high-density SRAM cell 0.021 µm²), secondary, accessed 2026-12-14, https://fuse.wikichip.org/?p=3398
- [S28] SemiWiki (Don Draper), "TSMC's 5nm 0.021um2 SRAM Cell Using EUV and High Mobility Channel with Write Assist at ISSCC2020", 2020-03-06 (reports Chang et al., ISSCC 2020), secondary, accessed 2026-12-14, https://semiwiki.com/semiconductor-manufacturers/tsmc/283487-tsmcs-5nm-0-021um2-sram-cell-using-euv-and-high-mobility-channel-with-write-assist-at-isscc2020/
- [S29] Angstronomics (SkyJuice), "The TRUTH of TSMC 5nm", 2022-06-25 (die analysis of an Apple A15: 2-fin high-density N5 cells about 137.6 MTr/mm², contacted poly pitch about 51 nm), secondary, accessed 2026-12-14, https://www.angstronomics.com/p/the-truth-of-tsmc-5nm
- [S30] Wikipedia, "5 nm process", comparison table (TSMC N5 138.2 MTr/mm² and 0.021 µm² bitcell; N4 143.7 MTr/mm²; no inline citation for these cells), secondary, accessed 2026-12-14, https://en.wikipedia.org/wiki/5_nm_process
