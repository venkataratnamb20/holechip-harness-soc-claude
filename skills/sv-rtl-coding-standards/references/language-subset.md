# The language subset the open tools share

Tested on 2026-12-17 with the OSS CAD Suite build of that date: Icarus Verilog 14.0 (devel), Verilator 5.055, Yosys 0.72. CI may use older versions (the Tiny Tapeout `test.yaml` installs Icarus from the Ubuntu archive), so stay inside this subset even when a newer tool accepts more. "Yes" means the construct parses and behaves as written; "lint" means `verilator --lint-only -Wall` is clean.

| Construct | Icarus (`-g2012`) | Verilator (lint) | Yosys `read_verilog -sv` | Use it? |
| --- | --- | --- | --- | --- |
| Verilog-2005 module, `always @(*)`, `always @(posedge clk or negedge rst_n)` | yes | yes | yes | yes: the default for tile sources |
| `logic`, `always_ff`, `always_comb`, `always_latch` | yes | yes | yes | yes in `.sv` files |
| `typedef enum logic [1:0] {...} state_t` | yes | yes | yes | yes |
| `typedef struct packed {...}` | yes | yes | yes | yes |
| `package` with `pkg::NAME` references | yes | yes | yes | yes; list the package file first in `sources` |
| `import pkg::*;` (module header or body) | yes | yes | no (`syntax error, unexpected TOK_IMPORT`) | no: qualify the names |
| `parameter int`, `localparam int`, `$clog2` | yes | yes | yes | yes |
| `unique case`, `priority case` | warns "qualities are ignored" | yes | yes | avoid: it promises nothing in Icarus; write a full `case` with `default` |
| `interface` / `modport` at a port | partial | yes | parses, limited elaboration | no in synthesizable code |
| `bind` | yes | yes | no | testbenches only; formal harnesses instantiate the DUT instead |
| Concurrent SVA `assert property (@(posedge clk) a \|-> b)` | no | yes | no (open-source front end) | no; see the `formal-sva` skill |
| Hierarchical reference `u_sub.sig` | yes | yes | no: becomes an implicit wire, an error under `` `default_nettype none`` | testbenches only |
| `initial` block or declaration initialiser on a state flop | yes (simulation only) | yes | kept as an init value; no ASIC meaning | no: reset the flop |
| Reference before declaration | error ("Unable to bind") | error `USEBEFOREDECL` | accepted | no: declare first |
| One file, module name differs from file name | yes | warning `DECLFILENAME` | yes | no: one module per file, named after it |

## Notes

- `-g2012`: cocotb's Icarus makefile passes it for every source; a plain `iverilog` call needs it for `.sv` files (https://steveicarus.github.io/iverilog/usage/command_line_flags.html).
- Verilator `-Wall` turns style warnings on; each code is explained at https://verilator.org/guide/latest/warnings.html. The `rtl-lint` skill says which to fix and which may be waived.
- Yosys's built-in front end covers a subset of SystemVerilog; the commercial Verific front end (Tabby CAD Suite) reads more. Everything here assumes the open front end, as LibreLane and the Tiny Tapeout precheck use it (the precheck parses every source with `read_verilog -sv`): https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd/index_frontends.html
- Tiny Tapeout accepts Verilog and SystemVerilog sources listed in `info.yaml` (`language` is documentation only) and requires the top module name to start with `tt_um_`: https://tinytapeout.com/hdl/important/
