# Scan-ready rules and their fixes

`npu-eda dftcheck` reports these rule categories (contract §5.1); each finding names its rule, the object (a cell, net or instance) and a message. The rule names in the headings are the ones the tool is expected to print; always copy the rule name from the finding into a waiver if one is ever right, and give the waiver Tool `dft` (a waiver waives only findings of its own tool). The fixes below keep the RTL testable by full scan with mux-D flops, which the open DFT flow (OpenROAD `dft`, Fault) inserts on the netlist.

## Latches (`latch`)

- Why: a latch is not a scan cell; ATPG cannot load or observe it, and it breaks the shift path.
- Fix: complete combinational assignments (a default for every output, `default:` in every `case`).
- By design (a latch memory): waive with Tool `dft`, Rule as reported, and test it functionally (a march test through the controller), as the DFT plan's memory-test row says. The same waived findings let the latch count of synthesis pass: `synth_fits` accepts a latch only when the dftcheck `latch` findings of the target are all waived.

## Combinational loops (`comb-loop`)

- Why: a loop has no stable value in test, oscillates, and blocks ATPG.
- Fix: break it with a register. Never waive.

## Flops on an undeclared clock (`undeclared-clock`)

- Why: every scan chain is clocked by a test clock the tester controls; a flop clocked by a data signal, a divided clock or a ripple counter cannot be shifted.
- Fix: clock every flop by a clock of the Clock table (and the SDC); make slow logic run on a clock enable (`if (tick) q <= d;`), not on a divided clock. A clock the table lacks is a micro-architecture change (an ECO after G4).

## Uncontrollable asynchronous reset (`async-reset`)

- Why: during shift, an asynchronous reset driven by internal logic (a reset synchronizer's output, a software reset, a watchdog) can clear flops at random and corrupt the chain.
- Fix: in test mode the reset pin drives the reset directly.

```verilog
// cdc_reset_sync (cdc-implementation library) already has the bypass:
assign rst_sync_n = test_mode ? rst_async_n : sync_q[STAGES-1];
// A software reset is gated off in test mode:
assign rst_core_n = rst_sync_n & (test_mode | ~soft_reset);
```

## Gated clock without a test bypass (`gated-clock`)

- Why: a gated clock stays off during shift when its enable comes from functional logic.
- Fix: use a clock enable instead of a gated clock wherever power allows (the usual choice on a Tiny Tapeout tile); where a clock gate is needed, use an integrated clock-gating cell whose enable is `en | test_en`, so test mode forces it open. Never gate a clock with an AND of a clock and a signal.

```verilog
// Clock enable instead of a gated clock:
always @(posedge clk or negedge rst_n)
  if (!rst_n) acc <= {W{1'b0}};
  else if (en) acc <= acc_next;
```

## Undriven or multi-driven nets (`undriven`, `multi-driven`)

- Why: an undriven net is X in test and simulation; two drivers fight.
- Fix: drive every net once (tie unused inputs of instances to constants, collect unused outputs in an `_unused` wire, one process per register).

## Test mode

One `test_mode` signal (a pin, or a JTAG instruction on a production die) switches the design into its test configuration: reset synchronizers bypassed, clock gates open, scan paths selected. It must not open a way around security: entering test mode clears or locks secrets (keys, debug-unlock state) unless the device is unlocked, and the `security-architect` reviews that lockout.

## References

- OpenROAD DFT (scan insertion on the netlist): https://openroad.readthedocs.io/en/latest/main/src/dft/README.html
- Fault (open ATPG and scan insertion): https://github.com/AUCOHL/Fault
- IEEE 1149.1 test access port: https://standards.ieee.org/ieee/1149.1/4484/
