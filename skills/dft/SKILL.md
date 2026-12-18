---
name: dft
description: Use when the user runs /npu:dft to start or resume S8, design for test - make the RTL scan-ready (npu-eda dftcheck clean), add the test mode and the test access the S5 DFT plan chose, implement or defer every DFT plan row with its reason in docs/design/dft-implementation.md, and have the test-mode lockout reviewed. Needs S6 begun. Ends with the G5 check. User-invoked only.
argument-hint: "[focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-eda *) Bash(npu-trace validate *) Bash(npu-trace evidence *) Bash(npu-gate check *) mcp__plugin_npu_eda__eda_dftcheck mcp__plugin_npu_eda__eda_synth mcp__plugin_npu_eda__eda_runs mcp__plugin_npu_eda__eda_show
---

# /npu:dft — S8 design for test

## Purpose

Make the RTL testable before it freezes, and implement the DFT plan of S5: every flop on a declared clock with a reset the tester controls, no unexplained latch, loop or gated clock, a test mode that opens the design to the tester and not to an attacker, and each DFT plan row implemented in the RTL or deferred with its reason. S8 ends with S6 at gate G5 RTL freeze (`dft_rules_clean`, `dft_implemented`, contract §6). Scan insertion and ATPG run on the netlist: their coverage is measured in S8 and S9 and judged at G7, not here. Lead and accountable: `npu:dft-engineer`; with `npu:rtl-designer` (RTL review, Module table), `npu:security-architect` (test-mode lockout, advisory) and `npu:physical-design-engineer` (area of the test logic).

**Other SoCs:** same files; a microcontroller adds its debug port and boot-ROM test, an IP block its IEEE 1500 wrapper.

## Inputs

- Arguments: `$ARGUMENTS` (free text adds focus, for example "JTAG on the production die only").
- `.npu/state.json` via `npu-state show --json`: `pilot` (an `open-shuttle` Tiny Tapeout tile has no scan insertion in its flow and few pins), `pdk`, frozen paths.
- Frozen at G4: `docs/architecture-and-plan/micro-architecture/dft-plan.md` (DFT table), `clock-reset.md`, `register-map.md`; `srs.md` (`REQ-DBG-`, `REQ-SEC-`).
- `docs/design/rtl-design.md` (Module table), `eda/config.toml`.
- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`.

## Outputs

| Path | Skill | Owner | Machine tables |
| --- | --- | --- | --- |
| RTL for test access and test mode (`rtl/dft/` or `pilot/tt/src/`) | dft-implementation | dft-engineer (reviewed by rtl-designer) | code |
| `docs/design/dft-implementation.md` | dft-implementation | dft-engineer | DFT implementation, Sign-off |
| `docs/design/rtl-design.md` (Module rows of the DFT modules) | sv-rtl-coding-standards | rtl-designer | Module |
| `docs/design/waivers.md` (`dft` waivers) | waiver-management | dft-engineer | Waiver |
| `eda/runs/RUN-<10 hex>.json` | `npu-eda dftcheck`, `npu-eda synth` | dft-engineer | run records |

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/npu:init`.

2. **Check the entry gate.** Run `npu-state begin S8 --command /npu:dft`. It needs G4 passed and S6 begun (`/npu:rtl`); S6, S7 and S8 may be active together (`npu-state show` prints `Running together: …`). If it refuses, show the reason and stop. A rerun resumes. While S8 is the latest running design stage, the Stop hook (`npu-gate exit-check`) runs the whole of G5, not the S6 share. After G5, `docs/design/**` (except `waivers.md`) and the RTL are frozen: a change is an ECO the user approves.

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result. Common rules for every brief: the contract's exact §4 headers; `dft-implementation.md` carries its control table (`<PREFIX>-DE-DFT-IMPLEMENTATION`, version `0.x`, status `Draft`) and revision history; Item cells copy the S5 DFT Items unchanged; every number tagged or citing its `RUN-` ID; no placeholders; `npu-trace validate` after each edit; never run `npu-gate record`, `npu-state begin`/`end` or `npu-state eco`; never write under `.npu/`.
   1. **Scan-ready RTL and the plan — `npu:dft-engineer`** (`subagent_type: "npu:dft-engineer"`). Brief: user arguments "$ARGUMENTS"; run `npu-eda dftcheck --target <target>` and fix its findings in the RTL as the `dft-implementation` skill shows (clock enables instead of divided or gated clocks, a test-mode bypass on every reset synchronizer, no latch or loop); add the `test_mode` signal and the test access the DFT plan chose (on a Tiny Tapeout tile: pins shared with a functional interface under test mode, or a register-driven self-test; a TAP on the production die); implement each DFT plan row or mark it `Deferred` or `Not applicable` with the reason (ATPG and scan insertion run on the netlist and are judged at G7); write `docs/design/dft-implementation.md`; propose `dft` waivers only for findings that are right by design (a latch memory covered by a march test). Report the findings fixed, the rows by status, the test pins and the run ID.
   2. **RTL review — `npu:rtl-designer`** (`subagent_type: "npu:rtl-designer"`). Brief: review every RTL change of step 3.1 against the coding standards and the frozen micro-architecture; add the DFT modules to the Module table of `rtl-design.md`; update the pin map in `tile-integration.md` if test pins are shared; run `npu-eda lint --target <target>` until it exits 0. Report the modules added and the lint run ID.
   3. **Test-mode lockout — `npu:security-architect`** (`subagent_type: "npu:security-architect"`). Brief: review the test mode and the test access against the `REQ-SEC-` and `REQ-DBG-` requirements (test mode or the TAP must not read keys or bypass the debug lock); add an advisory Sign-off row (Scope `dft-implementation`, Note `advisory: ...`) to `dft-implementation.md`; report findings to the dft-engineer.
   4. **Area — `npu:physical-design-engineer`** (`subagent_type: "npu:physical-design-engineer"`). Brief: run `npu-eda synth --target <target>` with the test logic in; report the area, `fill_pct` and `fits` at the G5 headroom, and any shortfall to the chief architect.

4. **Validate.**

   ```bash
   npu-eda dftcheck --target pilot
   npu-trace validate docs/design/dft-implementation.md docs/design/rtl-design.md
   npu-eda synth --target pilot
   npu-eda check
   npu-gate check G5
   ```

   Use the `production` target for a project without an open-shuttle pilot. If `dft_rules_clean` or `dft_implemented` is red, send it to the dft-engineer; a lint or synthesis line to the rtl-designer or physical-design engineer; re-run, at most three rounds; then report what is still red.

5. **Close.** Run `npu-state end S8`: while several of S6, S7 and S8 run, a plain `npu-state end` exits 1 and lists them; ending S8 leaves the Stop hook following the latest other running stage. Tell the user: findings fixed and waived; the test mode and the test pins; DFT rows by status with each deferral's reason; the security review's findings; the area with the test logic; the `npu-gate check G5` result. When every G5 check is green (with `/npu:rtl` and `/npu:verify`), suggest `/npu:gate G5` (default `auto`) or `/npu:gate G5 --mode review`. ATPG coverage comes with the netlist (S8 and S9) and is judged at G7.

## Quality checks

```bash
npu-eda runs --kind dftcheck     # the latest dftcheck run per target, fresh or stale
npu-trace evidence docs/design/dft-implementation.md
npu-gate check G5
```

## Pitfalls

- **Promising ATPG coverage at G5**: it needs the netlist; a number here is invented.
- **Divided clocks and gated clocks** without a bypass: the most common scan-ready findings; replace them with clock enables.
- **A test mode that unlocks debug or reads keys**: the security architect's review exists for this.
- **Test pins without the pin map**: a shared `uio` pin needs its `uio_oe` and the Pin table to agree in both modes.
- **Rewording an S5 Item**: `dft_implemented` matches the text exactly.
- **Leaving out the production die's rows**: an S5 row with Blocks `all` meets every judged block, so `dft_implemented` wants a row for it even when the item is about the production die ("Production scan"); on a pilot it is a `Deferred` row whose Note says so.

## References

- Phase 3 interface contract (§4 DFT implementation table, §5.1 `dftcheck` results, §6 `dft_rules_clean` and `dft_implemented`, §8 subagents; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
- Phase 2 contract (§4.2 DFT table of S5): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Plan, S8 row: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
