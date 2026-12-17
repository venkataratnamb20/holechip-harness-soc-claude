# PDKs, action tags and tile sizes

From the vendored templates' `gds.yaml` workflows and `tt-support-tools` (commit a329b99)
`tech/<pdk>/tile_sizes.yaml`, read 2026-12-17. `npu_harness.tttile.PDKS` holds the same data.

| Template | Action `pdk` | Action tag | Runner | Single tile (µm) | `tiles` values the precheck accepts |
| --- | --- | --- | --- | --- | --- |
| `sky130` (ttsky-verilog-template 9b7c4c5) | `sky130A` | `ttsky27a` | ubuntu-26.04 | 161.00 × 111.52 | micro, 1x1, 1x2, 2x2, 3x2, 3x4, 4x2, 4x4, 5x4, 6x2, 6x4, 8x2, 8x4 |
| `ihp` (ttihp-verilog-template 3b87b05) | `ihp-sg13g2` | `ttihp27a` | ubuntu-26.04 | 202.08 × 154.98 | 1x1, 1x2, 2x1, 2x2, 3x1, 3x2, 3x4, 4x1, 4x2, 4x4, 5x4, 6x1, 6x2, 6x4, 8x1, 8x2, 8x4 |
| `ihp` | `ihp-sg13cmos5l` (the template's default) | `ttihp27a` | ubuntu-26.04 | 202.08 × 154.98 | the same and micro |
| `gf180` (ttgf-verilog-template e0d770f) | `gf180mcuD` | `ttgf26c` | ubuntu-24.04 | 346.64 × 160.72 | micro, 1x1, 2x1, 3x1, 4x1, 1x2, 2x2, 3x2, 3x4, 4x2, 4x4, 4x6, 4x8 |

The templates' comments list the shapes each shuttle offers ("Valid values: …"), a subset of the
table; the shuttle's own announcement is the final word on what a round sells.

Quick synthesis without a liberty file estimates the area from typical cells of each PDK
(`sky130_fd_sc_hd`, `sg13g2_stdcell`, `gf180mcu_fd_sc_mcu7t5v0`; the numbers and their sources
are in `npu_harness.edasynth`). `fits` requires the area to stay below
`tile area × (1 − tile_area_headroom_pct / 100)`: 60 % of the tile by default, the Tiny Tapeout
default placement density (`PL_TARGET_DENSITY_PCT` 60 in the template's `src/config.json`).
