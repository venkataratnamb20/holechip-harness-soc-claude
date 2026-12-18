---
name: regression-triage
description: Use when a cocotb test or a regression run fails in S6 or S7 - reproducing it with its seed, isolating the first failing test and the first divergence, opening the FST waveform in GTKWave or Surfer at the failing time, deciding whether the bench, the RTL or the plan is wrong, and recording the failure as a bug note - or when npu-eda sim exits 1 or G5 tests_pass is red.
when_to_use: Trigger phrases include "test failed", "regression failure", "triage", "reproduce", "seed", "waveform", "GTKWave", "Surfer", "FST", "flaky test", "bug note".
---

# Regression triage (S6–S7)

## Purpose

Turn a red regression into one understood failure, its fix and a record, fast. A failure is reproduced from its run record (test, seed, simulator), cut down to the first failing test and its first divergence, explained from the waveform, and fixed where the fault is: the bench, the RTL, or (rarely) the plan through an ECO. G5 `tests_pass` fails while any test of the latest fresh `sim` runs fails or a `Pass` row disagrees with the runs (contract §5.1, §6). The `dv-engineer` triages; the `rtl-designer` fixes the RTL.

**Other SoCs:** identical; firmware-driven tests add the program image and its build to what must be reproduced.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, frozen paths.
- The failing run: `npu-eda runs --kind sim` lists them; `npu-eda show RUN-...` gives each test's `name` (`path::function`), `status`, `sim_time_ns` and `seed`, the simulator and the input files.
- The test's `results.xml` and waveform (`sim_build/*.fst` or the tile test's `tb.fst`).
- `docs/verification/verification-status.md` (Test table, `## 4. Failures and bugs`).
- `${CLAUDE_SKILL_DIR}/references/waveforms.md`: dumping and viewing waveforms.

## Outputs

- A fixed bench or RTL, and a passing fresh `sim` run.
- A bug note under `## 4. Failures and bugs` of `verification-status.md` for every failure that reached a recorded run: date, test, seed, first divergence, cause, fix, the run that shows the fix, status (open or closed).
- Test table rows updated: `Fail` while it fails, `Pass` only after a fresh run passed it.

## Procedure

1. **Read the state and the failing run.** Run `npu-state show --json`, then `npu-eda runs --kind sim` and `npu-eda show RUN-...` for the latest run of the target. Take the first failing test in run order: later failures often follow from it.
2. **Reproduce it alone, with its seed**: `npu-eda sim --target pilot --dir tb/mac --test test_dot_i8_golden_vectors --seed 1377424946` (by hand: `make COCOTB_TEST_FILTER=test_dot_i8_golden_vectors COCOTB_RANDOM_SEED=1377424946` in the folder). If it passes alone, the failure depends on test order or on state a previous test left behind: reset fully at the start of every test.
3. **Read the failure message.** A golden comparison reports its first divergence (vector file, line, element, expected, got, inputs, sim time, seed; `bit-exact-compare`); an assertion reports its condition. A timeout or a missing valid usually means a handshake stall, not wrong arithmetic.
4. **Open the waveform** at the reported sim time: the benches dump FST when asked (`make WAVES=1` in a block-bench folder; `npu-eda sim --target pilot --set WAVES=1` for a tile whose `tb.v` dumps under `+waves`, as the cocotb-testbench skill sets it up; the unchanged Tiny Tapeout `tb.v` always writes `tb.fst`); open it with GTKWave or Surfer as `${CLAUDE_SKILL_DIR}/references/waveforms.md` shows, and walk back from the wrong output to the first wrong internal value.
5. **Decide where the fault is.** The bench (stimulus packing, sampling edge, a wrong expectation): fix the bench. The RTL: hand the first wrong signal, the time and the waveform to the `rtl-designer`; never patch the RTL from the bench side. The plan or the golden model (a requirement the RTL cannot meet as frozen): stop and report it for an ECO the user approves; never edit `model/vectors/` or loosen a comparison.
6. **Fix, re-run the single test, then the whole target** (`npu-eda sim --target pilot`), because a fix can break another test.
7. **Record.** Write or close the bug note with the run IDs, set the Test rows from the latest fresh run, and run the Quality checks. A test that fails only sometimes is flaky: find the race (usually a read on the rising edge, or an unseeded random source) instead of re-running until green.

## Quality checks

```bash
npu-eda runs --kind sim                        # the latest run per target, fresh or stale
npu-eda sim --test test_dot_i8_golden_vectors --target pilot   # the single failing test, reproduced
npu-eda show RUN-0123456789                    # every test passed in the fresh run (use the run ID printed)
npu-gate check G5
```

- `tests_pass`: no test of the latest fresh `sim` runs fails; every `cocotb` row's Status agrees with them.

## Pitfalls

- **Triaging the last failure** instead of the first: the first divergence is usually the cause.
- **Re-running until green**: a flaky test hides a race or an unseeded random; fix it.
- **Losing the seed**: a random failure without its seed cannot be reproduced; cocotb prints it and the run records it.
- **Fixing the expectation to match the RTL**: the golden vectors are the reference; a disagreement is either an RTL bug or an ECO.
- **Huge waveforms**: dump only the failing test (`--test`) or a scope; the `.gitignore` keeps `*.fst` and `*.vcd` out of the repository.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§5.1 `sim` results, §6 `tests_pass`, §7 `npu-eda sim`, `runs`, `show`).
- cocotb: reproducing with `COCOTB_RANDOM_SEED` and `COCOTB_TEST_FILTER`: https://docs.cocotb.org/en/stable/library_reference.html
- GTKWave: https://gtkwave.github.io/gtkwave/
- Surfer waveform viewer: https://surfer-project.org/
- Waveforms: `${CLAUDE_SKILL_DIR}/references/waveforms.md`
