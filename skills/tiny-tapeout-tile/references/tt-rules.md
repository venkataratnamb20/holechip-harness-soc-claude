# Tiny Tapeout checks applied by `npu-eda tt check`

The rules below are those of the Tiny Tapeout precheck that need no LibreLane run, ported from
`tt-support-tools` (commit a329b99): `project_info.py` (`ProjectInfo`, `PinoutSection`),
`project_checks.py` (`check_info_md`, `check_info_yaml`) and `project.py` (`check_ports`,
`find_top_verilog`). The messages are the precheck's own, so an error here reads the same as in
the shuttle's CI. Hook 15 (`npu-lint --hook`) applies the rules that need no other file when
`pilot/tt/info.yaml` or `pilot/tt/docs/info.md` is written.

## info.yaml

| Rule | Message |
| --- | --- |
| `yaml_version` present and 6 | `Missing 'yaml_version'`, `Unsupported YAML version: N, expected 6` |
| `project` section, a mapping | `Missing 'project' section` |
| `title`, `author`, `description` present and not empty | `Missing key 'title' in 'project' section`, `Project title cannot be empty` |
| `tiles` one of the PDK's `tile_sizes.yaml` keys | `Invalid value for 'tiles' in 'project' section: 9x9` |
| `analog_pins` an integer from 0 to 6; none on a micro tile; `uses_vapwr` needs one | `Invalid value for 'analog_pins' …` |
| `language` present and not empty | `Missing key 'language' in 'project' section` |
| `top_module` a string starting `tt_um_`, not `tt_um_microtile_group_` | `Top module must start with 'tt_um_' (e.g. tt_um_my_project)` |
| `source_files` a non-empty list of strings | `'source_files' must be a non-empty list` |
| `clock_hz` an integer | `Invalid value for 'clock_hz' in 'project' section, must be an integer` |
| `pinout`: every `ui[0..7]`, `uo[0..7]`, `uio[0..7]` key, `ua[n]` only from 0 up, no other key, at least one pin filled | `Missing 'ui[3]' in 'pinout' section`, `Please fill in the 'pinout' section` |

Hook 15 checks `tiles` against every PDK's sizes (the PDK is in `eda/config.toml`); `tt check`
against the pilot target's PDK.

## docs/info.md

The file exists and its "How it works" and "How to test" sections no longer hold the template's
text (`Missing 'How it works' section in docs/info.md`); the harness also requires both headings.

## Sources and the top module

- Every `source_files` entry exists in `pilot/tt/src/` (`Source file src/x.v is missing`).
- `top_module` is declared (`module tt_um_…`) in exactly one of them.
- Its ports are exactly `ui_in` input [7:0], `uo_out` output [7:0], `uio_in` input [7:0],
  `uio_out` output [7:0], `uio_oe` output [7:0], `ena`, `clk`, `rst_n` inputs (a micro tile: `clk`,
  `rst_n`, `ui_in`, `uo_out`; analog pins add `ua` inout [7:0]); power ports `VPWR`, `VGND`,
  `VDPWR`, `VAPWR` are tolerated.

## The Pin table

`docs/design/tile-integration.md` holds `| Pin | Port | Block | Direction | Description |`: known
pins only, each once, `ui_in` rows `in`, `uo_out` rows `out`; each non-blank pinout entry
`ui[n]`/`uo[n]`/`uio[n]` has the row `ui_in[n]`/`uo_out[n]`/`uio[n]` with the same meaning, and
each such row has a non-blank pinout entry.
