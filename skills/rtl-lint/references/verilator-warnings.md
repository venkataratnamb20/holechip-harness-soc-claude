# Verilator warnings: fix or waive

The codes `npu-eda lint` reports most often under `verilator --lint-only -Wall`, what they mean on silicon, and the default decision. Each code has its own page in the Verilator guide: https://veripool.org/guide/latest/warnings.html (Verilator 5 split the old `WIDTH` code into `WIDTHEXPAND`, `WIDTHTRUNC`, `WIDTHXZEXPAND` and `WIDTHCONCAT`).

| Code | Meaning | Typical cause | Default |
| --- | --- | --- | --- |
| `UNUSEDSIGNAL` | A signal, or some of its bits, is never read | A port of a fixed interface (tile inputs), an address's low bits, a debug signal | Fix or waive: remove what is truly dead; collect fixed-interface inputs in `wire _unused = &{...};`; waive only what neither fits |
| `UNUSEDPARAM` | A parameter is never used | A copied module | Fix: delete it |
| `UNDRIVEN` | A signal, or some of its bits, has no driver | An output never assigned, a missing `else` default | Fix: every output and every bit gets a driver (Tiny Tapeout: assign unused outputs to 0) |
| `WIDTHEXPAND` | An operand is narrower than the expression it is used in | Unsized or unextended operands; signed values mixed with unsigned | Fix: extend explicitly (`{{8{a[7]}}, a}`, `{4'b0, x}`) so the intent is visible |
| `WIDTHTRUNC` | A value is wider than its destination and is truncated | A sum assigned to a register of the operand width | Fix: widen the destination or show the slice; check the arithmetic against the numerics table |
| `WIDTHCONCAT` | An unsized constant inside a concatenation | `{a, 0}` | Fix: size the constant (`1'b0`) |
| `CASEINCOMPLETE` | A `case` does not cover every value and has no `default` | A missing state | Fix: add `default:` (it also prevents a latch) |
| `CASEOVERLAP` | Two items of a `case` match the same value | A copy-paste error | Fix |
| `LATCH` | An `always_comb` block infers a latch | A path that leaves an output unassigned | Fix: assign every output at the top of the block; a latch memory by design is waived as a `dft` `latch` finding instead |
| `COMBDLY` | A non-blocking `<=` in combinational logic | `<=` inside `always @(*)` | Fix: use `=` |
| `BLKSEQ` | A blocking `=` in sequential logic | `=` inside `always @(posedge clk)` | Fix: use `<=` |
| `BLKANDNBLK` | One variable assigned both blocking and non-blocking | Mixed styles in one block | Fix |
| `MULTIDRIVEN` | A signal is driven from more than one `always` block | Two processes writing one register | Fix: one process per register |
| `UNOPTFLAT` | A combinational loop, or a signal Verilator cannot order | A real loop, or a bus that feeds its own bits through logic | Fix a real loop (Yosys `check` reports `found logic loop`); split the bus into separate signals otherwise |
| `DECLFILENAME` | The file name differs from the module name | The Tiny Tapeout template's `src/project.v` holding `tt_um_<name>` | Fix: rename the file (and `info.yaml`, `test/Makefile`); waive only if a tool requires the name. `npu-eda tt init` already names the top file after its module (`src/tt_um_<name>.v`), so a tile it made does not show this |
| `PINCONNECTEMPTY` | An instance leaves a port connected to nothing, `.port()` | An output that is not needed | Waive: when the open port is intended; prefer connecting it to a named `_unused` wire |
| `PINMISSING` | An instance omits a port | Port added to a module, instance not updated | Fix |
| `IMPLICIT` | A net is declared implicitly | A missing declaration (with `` `default_nettype wire``) | Fix: declare it; `` `default_nettype none`` turns this into an error |
| `SYNCASYNCNET` | A net is an asynchronous reset of some flops and a synchronous input (often a synchronous reset) of others | One reset used in two styles | Fix or waive: give every flop of a domain the same reset style; waive only a deliberate mix (a reset that also clears a counter synchronously), with that reason |
| `USEBEFOREDECL` | A signal is referenced before it is declared | Declarations placed after the process that uses them | Fix: declare every signal near the top of the module |
| `GENUNNAMED` | A generate block has no name | `for (...) begin` without a label | Fix: name it (`begin : g_lane`), so hierarchical names are stable for waivers and waveforms |
| `TIMESCALEMOD` | Some files have a `` `timescale`` and some do not | A testbench file with one, RTL without | Fix: give no RTL file a `` `timescale``; set it in the testbench or the simulator |
| `EOFNEWLINE` | The file does not end with a newline | Editor setting | Fix |

## Errors that are not warnings

Syntax errors, `USEBEFOREDECL` (an error in Verilator 5), missing modules and unresolved includes are `error` findings; `lint_clean` fails on any of them and no waiver applies. A missing module usually means `eda/config.toml`'s `sources` lack a file or list it after the module that instantiates a package from it.
