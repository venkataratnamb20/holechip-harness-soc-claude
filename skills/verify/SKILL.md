---
name: verify
description: Use when the user runs /soc:verify to start or resume S7, functional verification, beside the RTL - cocotb benches for every verification-plan row of the implemented blocks, bit-exact comparison with the golden vectors, the Test table, regression triage, and SymbiYosys proofs where the plan asks for formal (with --formal, formal only). Needs S6 begun. Checks the G5 test rows; S7 closes at G6. User-invoked only.
argument-hint: "[block|top] [--formal] [focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-eda *) Bash(sby *) Bash(npu-trace validate *) Bash(npu-trace evidence *) Bash(npu-gate check *) mcp__plugin_npu_eda__eda_sim mcp__plugin_npu_eda__eda_runs mcp__plugin_npu_eda__eda_show
---

# /soc:verify — S7 functional verification (starts with the RTL)

## Purpose

Show that the RTL does what the plan says, as soon as it exists: every verification-plan row of the implemented blocks gets a cocotb test or a formal proof, every golden operation is compared bit-exactly with the vectors frozen at G3, and every result is in the Test table backed by a fresh run. S7 starts in main stage 3 and closes at G6 in main stage 5 (coverage closure, gate-level simulation; not built yet); at G5 the `S6` rows of the plan must pass and the golden comparison must be complete (`tests_pass`, `golden_compared`, contract §6). Lead and accountable: `soc:dv-engineer`; responsible: `soc:formal-engineer` (properties), `soc:rtl-designer` (fixes).

**Other SoCs:** same files; a microcontroller adds firmware-driven tests, a root of trust adds security properties to the formal rows.

## Inputs

- Arguments: `$ARGUMENTS` (`<BLK-id>` or `top` limits the work; `--formal` runs only the formal rows; free text adds focus).
- `.npu/state.json` via `npu-state show --json`: `pilot`, frozen paths, open ECOs.
- Frozen: `docs/architecture-and-plan/micro-architecture/verification-plan.md` (G4), `golden-model.md`, `numerics.md`, `isa.md` and `model/vectors/` (G3). After G5 the RTL is frozen too: a fix is an ECO.
- `docs/design/rtl-design.md` (implemented modules), `docs/design/cdc-review.md`, `eda/config.toml`.
- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`.

## Outputs

| Path | Skill | Owner | Machine tables |
| --- | --- | --- | --- |
| `tb/<block>/Makefile`, `tb/<block>/test_*.py` | cocotb-testbench, bit-exact-compare | dv-engineer | code |
| `pilot/tt/test/` (open-shuttle pilot: `test.py`, `tb.v`, `Makefile`) | cocotb-testbench | dv-engineer | TT template |
| `formal/<name>.sby`, `formal/<name>_formal.sv` | formal-sva | formal-engineer | SymbiYosys |
| `docs/verification/verification-status.md` | cocotb-testbench, regression-triage | dv-engineer | Test, Sign-off |
| `eda/runs/RUN-<10 hex>.json` | `npu-eda sim` | dv-engineer | run records |

`docs/verification/verification-status.md` carries the control table (`<PREFIX>-VE-VERIFICATION-STATUS`) and a revision history.

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /soc:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/soc:init`.

2. **Check the entry gate.** Run `npu-state begin S7 --command /soc:verify`. It needs G4 passed and S6 begun (`/soc:rtl`); S6, S7 and S8 may be active together (`npu-state show` prints `Running together: …`). If it refuses, show the reason and stop. A rerun resumes. The Stop hook (`npu-gate exit-check`) never blocks on S7, because S7 feeds G6, which is not built; it follows the latest other running stage (S6 or S8).

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result. Common rules for every brief: the contract's exact §4 headers; the verification status keeps its control table (`<PREFIX>-VE-VERIFICATION-STATUS`, version `0.x`, status `Draft`) and revision history; every number tagged or citing its `RUN-` ID; no placeholders; `npu-trace validate` after each edit; the golden vectors and the frozen documents are never edited; never run `npu-gate record`, `npu-state begin`/`end` or `npu-state eco`; never write under `.npu/`. With `--formal`, skip step 3.1 and run only step 3.2.
   1. **Benches — `soc:dv-engineer`** (`subagent_type: "soc:dv-engineer"`). Brief: user arguments "$ARGUMENTS"; for every verification-plan row of an implemented block with Method `simulation`, write cocotb tests beside the RTL (skill `cocotb-testbench`), the `S6` rows first; compare every golden operation bit-exactly with its vector file named by its literal `model/vectors/...` path (`bit-exact-compare`); test the tile through its pins only, so the CI gate-level test runs the same `test.py`; run `npu-eda sim --target <target>`; fill the Test table from the latest fresh run (`Pass` only when that run passed it, `Planned` for rows not written yet); triage every failure to its first divergence and send RTL faults to the rtl-designer (`regression-triage`). Report tests per VP row, the run IDs, failures and bug notes.
   2. **Formal — `soc:formal-engineer`** (`subagent_type: "soc:formal-engineer"`). Run this step for every plan row with Method `formal` of an implemented block (with `--formal`, this step alone). Brief: write a harness around the unchanged RTL and a `.sby` job per row (skill `formal-sva`: immediate assertions with `$past`, covers, `bmc`, `prove`, `cover` tasks; `multiclock on` for a crossing), run `sby -f formal/<name>.sby`, and add a `formal` Test row that is `Pass` only when every task ended `DONE (PASS, rc=0)`. Report the jobs, their results and any counterexample.
   3. **Fixes — `soc:rtl-designer`** (`subagent_type: "soc:rtl-designer"`), only when a bench or a proof found an RTL fault before G5. Brief: fix the RTL from the first divergence or the counterexample, re-run `npu-eda lint`, and tell the dv-engineer to re-run. After G5 the RTL is frozen: report the fault to the user for an ECO instead.

4. **Validate.**

   ```bash
   npu-eda sim --target pilot
   npu-trace validate docs/verification/verification-status.md
   npu-eda check
   npu-gate check G5
   ```

   Use the `production` target for a project without an open-shuttle pilot. If `tests_pass` or `golden_compared` is red, send it to the dv-engineer (a failing test: with its first divergence to the rtl-designer) and re-run, at most three rounds; then report what is still red. The other G5 checks belong to `/soc:rtl` and `/soc:dft`.

5. **Close.** Run `npu-state end S7`: while several of S6, S7 and S8 run, a plain `npu-state end` exits 1 and lists them. Tell the user: tests and proofs written per VP row; the sim run IDs with passed, failed and skipped counts; the golden files compared; formal results; open bugs; the `tests_pass` and `golden_compared` lines of `npu-gate check G5`. Then suggest `/soc:gate G5` once every G5 check is green (with `/soc:rtl` and `/soc:dft`). After G5 passes, S6 and S8 are closed and S7 goes on: `tb/**`, `pilot/tt/test/**`, `formal/**` and `docs/verification/**` stay open, and the remaining rows close at G6, which this plugin does not build yet.

## Quality checks

```bash
npu-eda runs --kind sim     # the latest sim run per target, fresh or stale
npu-trace evidence docs/verification
npu-gate check G5
```

## Pitfalls

- **Expected values written by hand** for a golden operation: they do not count for `golden_compared`; use the vectors.
- **Internal probes in the tile test**: they pass in RTL and fail in the CI gate-level test.
- **Formal proofs that pass vacuously**: an over-constrained `assume`; the covers show it.
- **A `Pass` copied from an old run**: the table must agree with the latest fresh run; re-run after every RTL or test change.
- **Fixing the RTL after G5 from a test**: it is frozen; the fix is an ECO the user approves.

## References

- Phase 3 interface contract (§2 paths, §4 Test table, §5.1 `sim` runs, §6 `tests_pass` and `golden_compared`, §8 `dv-engineer` and `formal-engineer`; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
- Phase 1 contract (§10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Plan, S7 row: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
