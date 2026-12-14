# PDK anchors for area budgets (open PDKs)

Dimensions and densities that the `ppa-budget` skill uses to turn logic size, on-chip memory and pad count into area budgets for the open PDKs the harness supports: SkyWater sky130 (the default PDK), IHP SG13G2 and GF180MCU, plus the Tiny Tapeout tile outlines used by the pilot's tile-fit step. Every number below comes from a PDK file or document listed under Sources, with the date it was read. Derived values (areas, densities, per-bit figures) are computed from those numbers and labelled as derived. Source tags [S#] refer to the list at the end of this file; in a project's `ppa-budget.md`, list the original source again under that file's own `## Sources`.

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

| Shuttle | Tile shape | Size (µm) | Note | Source |
| --- | --- | --- | --- | --- |
| Tiny Tapeout Sky130 | 1x1 | about 167 × 108 | single tile | [S16] |
| Tiny Tapeout Sky130 | 1x2 | about 160 × 225 | stated for analog templates | [S17] |
| Tiny Tapeout Sky130 | 2x2 | about 334 × 225 | stated for analog templates | [S17] |
| Tiny Tapeout Sky130 | valid shapes | 1x1, 1x2, 2x2, 3x2, 4x2, 6x2, 8x2 | template `info.yaml` | [S16] |
| Tiny Tapeout IHP | 1x1 | about 202 × 155 | single tile | [S18] |
| Tiny Tapeout IHP | valid shapes | 1x1, 1x2, 2x2, 3x2, 4x2, 6x2, 8x2, 3x4, 4x4, 5x4, 6x4, 8x4 | template `info.yaml` | [S18] |

A multi-tile outline is larger than the sum of single tiles because it includes the spacing between them; that digital multi-tile projects get the same outlines as the analog templates is unverified here, so confirm the outline in the chosen shuttle's tile template before G2.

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

- **Other PDK or a commercial node** (`pdk` `other`): find the same three anchors for that node as of the concept date: standard-cell NAND2 area or published logic density, SRAM bitcell or macro density from the foundry, an IP vendor or a paper, and the IO cell size. Cite each with its date and give the leaves Medium or Low confidence; a published die area of a comparable chip is a sanity check, not an anchor. Never reuse the open-PDK numbers for a different node.
- **No PDK** (`pdk` `none`, for example process-agnostic soft IP or an FPGA-only pilot): budget logic in kGE and memory in KiB, which do not depend on the node, and give area only at a named reference node with its source, or leave area out and list it under the spec sheet's categories not covered.
- **No anchor found:** say so in an assumption, give the leaf Low confidence and open a `RISK-`; do not let an unsourced density cut memory or die area.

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
- [S17] Tiny Tapeout analog specification (1x2 tiles about 160 × 225 µm, 2x2 tiles about 334 × 225 µm), accessed 2026-12-13, https://tinytapeout.com/specs/analog/
- [S18] Tiny Tapeout IHP template, `info.yaml` ("A single tile is about 202x155 uM"; valid shapes 1x1 to 8x4), accessed 2026-12-14, https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S19] SkyWater PDK documentation, foundry-provided digital standard cell libraries (sky130_fd_sc_hd at VDD 1.8 V), accessed 2026-12-14, https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html
- [S20] SkyWater PDK README ("SKY130 is a mature 180nm-130nm hybrid technology"; not intended for production use), accessed 2026-12-14, https://github.com/google/skywater-pdk
