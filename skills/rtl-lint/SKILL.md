---
name: rtl-lint
description: Use when S6 lints the RTL - running npu-eda lint (Verilator --lint-only -Wall, and Verible when installed) on a target, reading its findings, deciding for each whether to fix the RTL or propose a waiver - or when a lint run fails, a PostToolUse lint hook blocks an HDL edit, or G5 lint_clean is red.
when_to_use: Trigger phrases include "lint", "Verilator warning", "-Wall", "UNUSEDSIGNAL", "WIDTHTRUNC", "DECLFILENAME", "Verible", "lint clean", "lint_off".
---

# RTL lint (S6)

## Purpose

Keep the RTL at zero unwaived lint findings from the first module on, because G5 `lint_clean` needs a fresh `lint` run per judged target with no errors and every warning waived by an `Approved` waiver, and because most lint warnings are real bugs on silicon (a truncated sum, a latch, an undriven output). `npu-eda lint` runs Verilator `--lint-only -Wall` on the target's sources (and Verible when it is installed), applies the Approved waivers of `docs/design/waivers.md`, and records a run (contract §5.1, §7). The `rtl-designer` owns the findings; the hook re-lints every HDL file you edit (§11, hook 13).

**Other SoCs:** identical; third-party IP is linted too, and its findings are waived with the IP's ID in the reason rather than edited in the vendor's files.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, frozen paths.
- `eda/config.toml`: each target's `top`, `sources` (in compile order), `include_dirs`, `defines`, `language` (how `.v` files are read: `.sv` and `.svh` files are always SystemVerilog, so a `verilog` target may hold both).
- `docs/design/waivers.md`: the Waiver table (`waiver-management` skill).
- `${CLAUDE_SKILL_DIR}/references/verilator-warnings.md`: what each common warning means and whether to fix or waive it.

## Outputs

- `eda/runs/RUN-<10 hex>.json`, kind `lint`, written by `npu-eda lint`. Its `results` hold `findings` (each `{tool, rule, severity, file, line, message, waived_by}`), the counts `errors`, `warnings`, `waived`, and `top`; `params` hold the target, the tool and its version line.
- Fixed RTL, or a `Proposed` row in `docs/design/waivers.md` for each finding that stays.

## Procedure

1. **Read the state and the target.** Run `npu-state show --json`; take the targets G5 judges (`pilot` for an open-shuttle pilot, else `production`) from `eda/config.toml`.
2. **Run the linter**: `npu-eda lint --target pilot --json` (MCP: `mcp__plugin_npu_eda__eda_lint`). Exit 1 means at least one unwaived finding; exit 2 means a missing tool or a usage error (run `npu-eda doctor`). Note the run ID it prints.
3. **Read the findings** from the JSON (or `npu-eda show RUN-...`): sort by file and rule. An `error` (a syntax error, `USEBEFOREDECL`, a missing module) stops everything else: fix it first, then re-run, because Verilator reports later problems only once the source elaborates. An error `[npu not-in-sources]` is the harness's own: Verilator read a module of the design from a file that is not one of the target's `sources` (it finds `<module>.sv` in an include folder, or a source includes the file). No waiver covers it: add the file or its glob to `sources` in `eda/config.toml`, as the message says, so that lint, synthesis and the gate judge the same files.
4. **Decide per finding: fix or waive.** The default is fix. Use `${CLAUDE_SKILL_DIR}/references/verilator-warnings.md`: width, latch, multi-driven, blocking-in-sequential, combinational-loop and case-coverage findings are bugs or near-bugs and are fixed in the RTL; unused bits of a fixed interface (the tile's unused inputs, the low bits of an address), a file name that a template fixes, and a pin left unconnected on purpose may be waived. Never silence a finding with a `/* verilator lint_off */` comment in the source: the run would not see it, no one approves it, and `waivers_valid` cannot check it. Unused tile inputs go into `wire _unused = &{...};`, which Verilator exempts by name.
5. **Fix and re-run** until only findings you mean to waive remain. Re-run after every RTL change: a run is stale as soon as one of its inputs (any source, `eda/config.toml`, `waivers.md`) changes, and G5 reads only the latest fresh run.
6. **Propose waivers** for what stays: one `WAIV-NNN` row per rule and location in `docs/design/waivers.md` (Tool `verilator` or `verible`, Rule the warning code exactly as printed, Location `path:line` or `path`, a reason that says why the code is right), Status `Proposed`, Owner you, Approver another role (`waiver-management`). Only `Approved` waivers waive: ask the approver, then re-run `npu-eda lint` so the run's `waived_by` fields carry the IDs.
7. **Cite the run.** Put the final run ID in `docs/design/rtl-design.md` (`## 5. Constraints and quick synthesis`) and report `errors`, `warnings` and `waived`.

## Quality checks

```bash
npu-eda lint --target pilot      # exit 0: no unwaived finding
npu-eda show RUN-0123456789      # the findings and the waivers applied (use the run ID printed)
npu-eda check                    # every cited run fresh and current
npu-gate check G5
```

- `lint_clean`: the latest fresh `lint` run of each judged target has 0 errors and every warning has `waived_by` set to an Approved waiver.
- `waivers_valid`: every Approved `verilator` or `verible` waiver matches at least one finding of the tool's latest run; a waiver that waives nothing is stale and fails, so close it when the code it covered is fixed.

## Pitfalls

- **Fixing the warning, not the bug**: padding a sum with zeros to silence `WIDTHTRUNC` can hide an overflow the golden model would have caught; check the arithmetic against `numerics.md`.
- **Inline `lint_off` comments**: invisible to the run, to the approver and to G5; the gate reviewer treats them as unapproved waivers.
- **Linting one file alone**: a module linted outside its target misses the parameters and defines of the real build; lint the target.
- **A stale run**: editing any source after the lint run makes `lint_clean` fail even when the last run was green; re-run before the gate.
- **Verible noise on Verilog-2005 files**: some Verible style rules ask for SystemVerilog constructs; agree once which rules the project keeps (record it in `rtl-design.md` conventions) instead of waiving every line.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§5.1 `lint` results, §6 `lint_clean` and `waivers_valid`, §7 `npu-eda lint`, §11 hook 13).
- Verilator warnings, one page per code: https://veripool.org/guide/latest/warnings.html
- Verilator `--lint-only` and `-Wall`: https://veripool.org/guide/latest/exe_verilator.html
- Verible linter and its rules: https://github.com/chipsalliance/verible
- Warning reference: `${CLAUDE_SKILL_DIR}/references/verilator-warnings.md`
