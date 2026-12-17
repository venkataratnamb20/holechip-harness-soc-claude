# Reading a Yosys synthesis

`npu-eda synth` records the numbers below; when a run needs explaining, reproduce it by hand with the target's sources in their order (Yosys 0.72 shown):

```bash
yosys -p "read_verilog -sv <sources in order>; synth -top tt_um_nx1_npu -flatten; check; stat"
```

## Generic cells after `synth` (no liberty)

`synth` maps to Yosys's internal gate library. Names start with `$_`:

| Cell | Meaning |
| --- | --- |
| `$_AND_`, `$_OR_`, `$_XOR_`, `$_NAND_`, `$_NOR_`, `$_XNOR_`, `$_ANDNOT_`, `$_ORNOT_`, `$_NOT_`, `$_MUX_` | Combinational gates |
| `$_DFF_P_`, `$_DFF_N_` | Flops on the rising or falling edge, no reset |
| `$_DFF_PN0_`, `$_DFF_PN1_` | Rising-edge flops with an active-low asynchronous reset to 0 or 1 (the house style) |
| `$_DFFE_PN0P_`, `$_DFFE_PN1P_` | The same with a clock enable |
| `$_SDFF_...` | Flops with a synchronous reset |
| `$_DLATCH_P_`, `$_DLATCH_N_` (and `$_DLATCH_PN0_` ...) | Latches: each one fails `synth_fits` unless waived |

With a liberty (`dfflibmap -liberty`, `abc -liberty`, `stat -liberty`), cells carry the library's names (for sky130, `sky130_fd_sc_hd__dfrtp_1` is a flop with an asynchronous reset) and `stat` prints the chip area from the library.

## What the log tells you

| Message | Meaning | Action |
| --- | --- | --- |
| `Latch inferred for signal \mod.\sig from process ...` | An output of a combinational process is not assigned on every path | Default the output at the top of the block, add the `default:` of the `case` |
| `Warning: found logic loop in module ...` (from `check`) | A combinational loop, listed cell by cell | Break it with a register; never waive it |
| `Warning: Wire ... is used but has no driver` | An undriven net (an unassigned output or a misspelled name) | Assign it; `` `default_nettype none`` catches the misspelling earlier |
| `Warning: multiple conflicting drivers for ...` | Two drivers on one net | One process or one `assign` per net |
| `Module ... is not part of the design` or a blackbox in `stat` | A missing source file or a module name mismatch | Add the file to `eda/config.toml` `sources` in order |

## Plausibility

- Flops: about the number of state bits the micro-architecture describes (registers, FIFO words, accumulators); far fewer means state was optimized away, far more means an unintended array of flops (a memory written as `reg [W-1:0] mem [0:D-1]` becomes D × W flops).
- Cells: a block with less than half the cells you expect usually lost an output connection; Tiny Tapeout's "Important!" page gives the same advice.
- Area: the estimate counts cell area only; placement at 60 % density and routing need the rest of the tile.

Yosys command reference: https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd/index_passes.html
