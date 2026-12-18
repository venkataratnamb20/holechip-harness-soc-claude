# Waveforms: dump, open, read

## Dumping

| Bench | How it dumps | File |
| --- | --- | --- |
| Block bench (`tb/<block>/`, the cocotb-testbench template) | `WAVES=1` (off by default in the template) makes cocotb's Icarus makefile add a dump module; run `make WAVES=1` in the folder, because `npu-eda sim` builds in a scratch `SIM_BUILD` that it removes, the dump with it; with Verilator it adds `--trace` | `sim_build/<toplevel>.fst` (Icarus) |
| Tiny Tapeout tile test (`pilot/tt/test/`) | `tb.v` calls `$dumpfile("tb.fst"); $dumpvars(0, tb);` and the Makefile passes `-fst`: on every run in the unchanged template, or only with `npu-eda sim --target pilot --set WAVES=1` once the calls are under `+waves` (cocotb-testbench skill) | `pilot/tt/test/tb.fst` |
| Formal counterexample (`formal/`) | SymbiYosys writes it on a failed assertion or a reached cover | `formal/<name>_<task>/engine_0/trace.vcd` |

FST is compact and the default; to get VCD from the tile test, change `tb.v` to `$dumpfile("tb.vcd")` and run `make -B FST=` (the template's README says so). Waveform files are build outputs: the project `.gitignore` excludes `*.fst` and `*.vcd`.

To keep a failing run small, dump only the failing test: `make COCOTB_TEST_FILTER=<test>` in the folder, or `npu-eda sim --test <test>`.

## Opening

```bash
gtkwave pilot/tt/test/tb.fst pilot/tt/test/tb.gtkw   # with the template's saved signal list
gtkwave tb/mac/sim_build/mac_lane.fst
surfer tb/mac/sim_build/mac_lane.fst
```

In GTKWave, save the signals you add as a `.gtkw` file beside the test (the tile template ships `tb.gtkw`), so the next person opens the same view; commit the `.gtkw`, not the dump.

## Reading a failure

1. Jump to the sim time the failure message gives (GTKWave: Time > Jump to; Surfer: the time field).
2. Put the failing output, its valid, the clock and the reset on top.
3. Walk back one register stage at a time to the first value that is wrong, comparing with what the golden model or the protocol says it should be.
4. Check the inputs at the cycle the DUT sampled them: most "RTL bugs" in a new bench are stimulus applied on the wrong edge.
5. An `x` or `z` value at gate level usually means a flop never reset or an input never driven.

## References

- GTKWave: https://gtkwave.github.io/gtkwave/
- Surfer: https://surfer-project.org/
- cocotb waveform options (`WAVES`): https://docs.cocotb.org/en/stable/building.html
- Tiny Tapeout test template README (FST and VCD): https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/test/README.md
