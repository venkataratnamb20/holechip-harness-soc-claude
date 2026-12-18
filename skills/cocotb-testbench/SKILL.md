---
name: cocotb-testbench
description: Use when S6 or S7 writes or runs cocotb 2.x tests beside the RTL - block benches under tb/ and the Tiny Tapeout tile test in pilot/tt/test/ on Icarus or Verilator - records them in the Test table of docs/verification/verification-status.md, or when npu-eda sim fails, G5 tests_pass or golden_compared is red, or someone asks how to test a block.
when_to_use: Trigger phrases include "cocotb", "testbench", "unit test the RTL", "npu-eda sim", "results.xml", "tile test", "gate-level test", "Test table", "verification-status.md", "TEST-".
paths:
  - docs/verification/verification-status.md
  - tb/**/*.py
  - pilot/tt/test/**/*.py
---

# cocotb benches beside the RTL (S6–S7)

## Purpose

Test every block in Python with cocotb as soon as its RTL exists, against the golden model's vectors, and keep the evidence in one table. S7 starts with S6: the verification plan's `S6` rows must pass at G5, and every implemented golden operation must be compared bit-exactly with its vectors (`golden_compared`); the other rows continue to G6. `npu-eda sim` runs `make` in each `sim_dirs` folder of a target, parses cocotb's `results.xml` and records a `sim` run with each test's `path::function`, status, simulated time and seed, and the vector files the tests read (contract §5.1, §6, §7). The `dv-engineer` owns the benches and `docs/verification/verification-status.md`.

**Other SoCs:** identical; a CPU subsystem adds firmware-driven tests that load a program image and compare its output with the reference model.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (an `open-shuttle` tile also has the template's `pilot/tt/test/`), frozen paths.
- Frozen at G4: `verification-plan.md` (VP rows: feature, block, method, goal, Stage); `clock-reset.md` (clock periods); frozen at G3: `numerics.md`, `isa.md`, `golden-model.md` and `model/vectors/manifest.toml`.
- `eda/config.toml` (each target's `sim_dirs`), `docs/design/rtl-design.md` (modules).
- `${CLAUDE_SKILL_DIR}/templates/Makefile`, `${CLAUDE_SKILL_DIR}/templates/test_mac_lane.py` (a block bench that runs bit-exact against a vector file), `${CLAUDE_SKILL_DIR}/templates/verification-status.md`.

## Outputs

- `tb/<block>/Makefile` and `tb/<block>/test_*.py` per block; the tile test `pilot/tt/test/test.py` (with the template's `tb.v` and `Makefile`); each folder in the target's `sim_dirs`.
- `eda/runs/RUN-<10 hex>.json`, kind `sim`, from `npu-eda sim`.
- `docs/verification/verification-status.md` (Document `{{DOC_PREFIX}}-VE-VERIFICATION-STATUS`, Owner `dv-engineer`) with `## 1. Regression`, `## 2. Tests`, `## 3. Golden comparison`, `## 4. Failures and bugs`, `## 5. Sign-off`, `## Sources`, `## Assumptions`, `## Revision history`.

Exact headers (contract §4):

```text
| ID | Test | VP | Block | Kind | Status |
| Role | Scope | Date | Note |
```

| Column | Rule |
| --- | --- |
| `ID` | `TEST-NNN`, unique |
| `Test` | `path::function` for a cocotb test (`tb/mac/test_mac_lane.py::test_dot_i8_golden_vectors`); `path` for a SymbiYosys task (`formal/<name>.sby`) or another check |
| `VP` | The `VP-` IDs it verifies |
| `Kind` | `cocotb`, `formal`, `lint`, `synth`, `inspection` or `analysis` |
| `Status` | `Pass`, `Fail` or `Planned`; a `cocotb` row is `Pass` only when the latest fresh `sim` run of its target ran it and it passed |
| Sign-off | A `dv-engineer` row covering `tests` |

## Procedure

1. **Read the state and the plan.** Run `npu-state show --json`. List the VP rows of the judged blocks, the `S6` rows first; list the Numerics ops that the Op implementation table of `rtl-design.md` declares `Implemented` for the judged target (it has one row for each op the ISA rows of a judged block name): each needs a bit-exact test. Copy `${CLAUDE_SKILL_DIR}/templates/verification-status.md` and fill the control table (Document `{{DOC_PREFIX}}-VE-VERIFICATION-STATUS`, Version `0.1`, Status `Draft`, Owner `dv-engineer`).
2. **Lay out the benches.** A block bench is `tb/<block>/` with the template `Makefile` (cocotb 2.x variables: `COCOTB_TOPLEVEL`, `COCOTB_TEST_MODULES`; `TOPLEVEL` and `MODULE` are deprecated) and `test_<block>.py`; list the folder in the target's `sim_dirs` in `eda/config.toml`. The tile test stays in the template's `pilot/tt/test/` (`test.py`, `tb.v`, `Makefile` with `PROJECT_SOURCES` naming every `src/` file).
3. **Write one test per feature of a VP row**, from `${CLAUDE_SKILL_DIR}/templates/test_mac_lane.py`:
   - Start the clock at the Clock-table period (`Clock(dut.clk, 20, unit="ns")`), hold reset with every input driven, release it.
   - Drive inputs on the falling edge and read outputs on the next falling edge, so no read races a flop update; read values with `.to_unsigned()` or `.to_signed()` (cocotb 2.x `LogicArray`; `.integer` and `BinaryValue` are gone).
   - Data-path tests read the golden vectors and compare exactly (`bit-exact-compare` skill): name each vector file by its whole project path in one string literal, `"model/vectors/<file>.jsonl"`, so `npu-eda sim` records it in `results.vectors`; find it with the template's `project_file()` so the same test runs in the project and in a CI copy of the tile.
   - Randomised stimulus uses Python's `random` seeded by cocotb (`COCOTB_RANDOM_SEED`); a failure names its seed.
   - Declare every test with the template's `bench_test` wrapper instead of `@cocotb.test()`, so that no test ends with a pin write still pending. A value assigned to a pin (`dut.x.value = 1`) reaches the simulator only when the test next awaits a trigger. With cocotb 2.1 and Icarus Verilog 14 (the OSS CAD Suite), the simulator crashes at exit (`Segmentation fault`) when the last test of a run returns or raises after such an assignment without awaiting anything: a helper that drives pins and returns, an assertion right after a write, or a plain last line `dut.in_valid.value = 0`. Writing the value the pin already has counts too; waveform dumping makes no difference; an earlier test that ends this way is harmless, because the next test's first trigger applies the write. cocotb's makefile then deletes `results.xml`, so the run loses every result, the passing tests and the first-divergence message with them, and `npu-eda sim --test <name>` hits it whenever the chosen test ends that way. `bench_test` awaits one simulator time step in a `finally` after the test body (any awaited trigger does: a clock edge, `ReadWrite()`, `Timer(1, unit="step")`), pass or fail. The tile test needs the same wrapper around the template's `test.py` tests.
4. **Tile test (open-shuttle pilot).** Test through the eight tile ports only: the CI gate-level test runs the same `test.py` on the hardened netlist (`make GATES=yes`), where internal names do not exist and every flop starts at X until reset. Keep its timing to the pins' protocol (for SPI, the command frames of the micro-architecture).
   - **Waveforms off by default.** The Tiny Tapeout template's bench dumps every signal to `tb.fst` on every run (`$dumpfile` and `$dumpvars` in an `initial` block), which is slow and large once a test runs millions of clock cycles. The vendored template stays as upstream ships it; in your copy `pilot/tt/test/tb.v` put the two calls under `if ($test$plusargs("waves"))`, and in `pilot/tt/test/Makefile` add `ifeq ($(WAVES),1)`, `PLUSARGS += +waves`, `endif` before the cocotb include. Then `npu-eda sim --target pilot` runs without a dump and `npu-eda sim --target pilot --set WAVES=1` (or `make WAVES=1`) writes `tb.fst` for triage. Both files are inputs of the sim run, so re-run after the edit. The block-bench template `Makefile` has `WAVES ?= 0` for the same reason (cocotb's own switch for Icarus and Verilator); its dump lands in `SIM_BUILD`, which `npu-eda sim` keeps in a scratch folder and removes, so dump a block bench with `make WAVES=1` in its folder.
5. **Run.** `npu-eda sim --target pilot` (MCP: `mcp__plugin_npu_eda__eda_sim`) runs every `sim_dirs` folder on Icarus; `SIM=verilator` is allowed for speed. One folder or one test: `npu-eda sim --target pilot --dir tb/mac --test test_dot_i8_golden_vectors`; a seed: `--seed 1377424946`; a make variable of the bench: `--set NAME=VALUE` (repeatable, recorded in the run's params; `SIM`, the seed, the filter and `GATES` are not settable this way). By hand, `make` in the folder writes `results.xml`; whether it then fails on a failing test depends on the cocotb version (2.0 exits 0, 2.1 runs the results check), so read the file, or run `python -m cocotb_tools.check_results results.xml` as the Tiny Tapeout `test.yaml` does. When `make` ends without `results.xml`, `npu-eda sim` reports what the simulator printed before it stopped: each test's verdict, the exception or crash lines (the first-divergence message among them) and the last lines of the output; "the simulator crashed at exit" after the tests were reported is the pending-pin-write crash above.
6. **Fill the Test table** from the latest fresh run: one `TEST-NNN` row per test function (and per formal task, lint or synthesis check that verifies a VP row), `Pass` only for tests that run passed, `Fail` honestly, `Planned` for S7 rows not written yet. Cite the run ID in `## 1. Regression` and each golden vector file with its run in `## 3. Golden comparison`.
7. **Triage failures** before anything else (`regression-triage`); every open failure is a row in `## 4. Failures and bugs`.
8. **Sign off** (`dv-engineer` covering `tests`) and run the Quality checks.

## Quality checks

```bash
npu-eda sim --target pilot            # exit 1 when a test fails
npu-trace validate docs/verification/verification-status.md
npu-eda check                         # every cited run fresh and current
npu-gate check G5
```

- `tests_pass`: Test table rules; every `cocotb` row's Status agrees with the latest fresh `sim` run of its target; no test of those runs fails; every judged block has a `Pass` row of Kind `cocotb`, with that block in its Block cell, that the latest fresh `sim` run of the judged target passed; every VP row with Stage `S6` of a judged block has a `Pass` row. A plan frozen before stage 3 may hold no `S6` row, so the block rule is the one that always asks something: give each pilot block its own test row (the detail reads "3 judged blocks tested; 0 S6 rows covered").
- `golden_compared`: for every Numerics op the Op implementation table declares `Implemented` for the judged target, that op's vector file is named by a passing test file (its literal path is in a Python file of the folders a passing fresh `sim` run executed). Reading the file and comparing every line is the test's job and the reviewer's to confirm (G5-H2).

## Pitfalls

- **Expected values computed in the test**: a bench that re-implements the arithmetic shares the RTL's misunderstanding; compare with the golden vectors.
- **A vector path built in pieces** (`root / "model" / "vectors" / name`): the run cannot see which file was read and `golden_compared` fails; write the path as one literal.
- **Probing internal signals in the tile test**: it passes in RTL and fails in the gate-level test; use the pins.
- **cocotb 1.x code**: `units=`, `.integer`, `BinaryValue`, `cocotb.fork` and `MODULE`/`TOPLEVEL` fail or warn on cocotb 2.x.
- **A green `make`**: cocotb 2.0's make returns 0 with failing tests; trust `results.xml` and the run record.
- **A test that ends on a pin write**: with cocotb 2.1 and Icarus Verilog 14 the simulator crashes at exit when the last test of a run ends with a pin write still pending, and the makefile deletes `results.xml`; declare tests with `bench_test`, which awaits a time step after the body.
- **Stale status**: editing a test or the RTL makes the run stale; re-run before updating the table and before the gate.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§2 paths, §4 Test table, §5.1 `sim` results, §6 `tests_pass` and `golden_compared`, §7 `npu-eda sim`).
- cocotb documentation (quickstart, Makefile variables, writing tests): https://docs.cocotb.org/en/stable/
- Upgrading to cocotb 2.0 (renamed variables and APIs): https://docs.cocotb.org/en/stable/upgrade-2.0.html
- Tiny Tapeout, testing your design with cocotb: https://tinytapeout.com/hdl/testing/
