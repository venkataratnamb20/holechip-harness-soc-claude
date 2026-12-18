---
name: rtl
description: Use when the user runs /npu:rtl to start or resume S6, RTL and IP integration - scaffold the Tiny Tapeout tile for an open-shuttle pilot, generate the register RTL, write the RTL of every block from the frozen micro-architecture, integrate IP, implement and review the clock-domain crossings, write the SDC, lint to zero unwaived findings, pass the S6 rows of the verification plan, check the quick synthesis and the tile fit, and collect the sign-offs. Needs G4 passed. Ends with the G5 check. User-invoked only.
argument-hint: "[block|top] [focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-eda *) Bash(npu-trace validate *) Bash(npu-trace evidence *) Bash(npu-lint *) Bash(npu-gate check *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py *) mcp__plugin_npu_eda__eda_doctor mcp__plugin_npu_eda__eda_lint mcp__plugin_npu_eda__eda_sim mcp__plugin_npu_eda__eda_synth mcp__plugin_npu_eda__eda_tt_check mcp__plugin_npu_eda__eda_runs mcp__plugin_npu_eda__eda_show
---

# /npu:rtl — S6 RTL and IP integration

## Purpose

Turn the micro-architecture frozen at G4 into RTL that the open tools accept and the open shuttle can build: every block G5 judges implemented, registers generated from the register map, IP pinned and licensed, every crossing synchronized and reviewed, timing constrained, lint clean, the S6 rows of the verification plan passing, and a quick synthesis that fits. S6 ends with S8 at gate G5 RTL freeze (contract §6). Lead: `npu:rtl-designer`; accountable: `npu:chief-architect`; responsible with them: `npu:compiler-engineer` (register RTL), `npu:dv-engineer` (S6 tests; S7 starts here), `npu:physical-design-engineer` (quick synthesis and tile fit), `npu:security-architect` (advisory review).

**What G5 judges.** For an open-shuttle pilot, the pilot tile: every pilot block (in the pilot-die power-domain table or with an `Area (pilot)` budget row) implemented in `pilot/tt/src/`; a production-only block may be `Deferred` to the commercial track with a reason, and each one has a Module row saying so (File `—` when it has no RTL), because `rtl_plan_valid` needs a row for every block of the Block table. Without a pilot, every block of the Block table.

**Other SoCs:** same order and files; a microcontroller's CPU and peripherals are blocks with modules, its bus IP goes in the IP table.

## Inputs

- Arguments: `$ARGUMENTS` (`<BLK-id>` limits the RTL work to one block; `top` limits it to the top and tile integration; free text adds focus). Validation still checks everything.
- `.npu/state.json` via `npu-state show --json`: `pilot`, `pdk`, `shuttle`, `tile`, frozen paths, open ECOs.
- Frozen and read only: `docs/architecture-and-plan/**` (G4: micro-architecture, register map, clocks, power intent, budgets, verification, DFT and PD plans; G3: architecture spec, ISA, numerics, golden model), `constraints/upf/**`, `rtl/regs/*.rdl`, `perf/**`, `model/**`.
- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`.

## Outputs

| Order | Path | Skill | Owner | Machine tables |
| --- | --- | --- | --- | --- |
| 1 | `eda/config.toml` | `npu-eda tt init`, sv-rtl-coding-standards | rtl-designer | TOML (targets) |
| 1 | `pilot/tt/` (`info.yaml`, `src/`, `test/`, `docs/info.md`), `.github/workflows/tt-test.yaml` and `tt-gds.yaml` (open-shuttle pilot) | tiny-tapeout-tile | rtl-designer | TT template |
| 1 | `docs/design/tile-integration.md` (open-shuttle pilot) | tiny-tapeout-tile | rtl-designer | Pin, Sign-off |
| 2 | `rtl/regs/gen/` (or `pilot/tt/src/` for the tile) | register-map (`regmap.py --emit-sv`) | compiler-engineer | generated |
| 3 | `rtl/<block>/`, `pilot/tt/src/`, `docs/design/rtl-design.md` | sv-rtl-coding-standards, ip-integration | rtl-designer | Module, IP, Sign-off |
| 3 | `docs/design/cdc-review.md` | cdc-implementation | rtl-designer | CDC review, Sign-off |
| 3 | `constraints/sdc/<target>.sdc` | sdc-constraints | rtl-designer | SDC |
| 3 | `docs/design/waivers.md` | rtl-lint, waiver-management | rtl-designer (each waiver's author) | Waiver |
| 4 | `tb/<block>/`, `pilot/tt/test/`, `docs/verification/verification-status.md` | cocotb-testbench, bit-exact-compare | dv-engineer | Test, Sign-off |
| any | `eda/runs/RUN-<10 hex>.json` | `npu-eda` | each run's author | run records |

Every Markdown document under `docs/design/` and `docs/verification/` carries the control table (`<PREFIX>-DE-<FILE>` or `<PREFIX>-VE-<FILE>`) and a revision history (`docs_versioned`).

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/npu:init`.

2. **Check the entry gate.** Run `npu-state begin S6 --command /npu:rtl`. A rerun of an interrupted `/npu:rtl` resumes. If it refuses, show the reason and stop: S6 needs G4 passed (`/npu:uarch`, then `/npu:gate G4`). S6, S7 and S8 may be active together (`/npu:verify` and `/npu:dft` can run beside this command; `npu-state show` then prints `Running together: …`). After G5, `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml` and `docs/design/**` except `docs/design/waivers.md` change only through an ECO the user approves.

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result; do not write their files yourself meanwhile. Common rules for every brief: the contract's exact §4 headers; every Markdown document starts with its H1 and the control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-DE-<FILE>` under `docs/design/`, `<PREFIX>-VE-<FILE>` under `docs/verification/`, version `0.x`, status `Draft`) and ends with `## Revision history`; every `Block` cell a `BLK-` ID of the frozen Block table; every number tagged `[S#]` or `[A#]` or citing the `RUN-` ID it comes from, pasted from the run; no `TBD`, `TBC`, `TODO`, `XXX` or lone `?`; run `npu-trace validate <file>` after each document; the S4 and S5 documents are frozen (a needed change is an ECO for the user); never run `npu-gate record`, `npu-state begin`/`end` or `npu-state eco`; never write under `.npu/`. When `$ARGUMENTS` names a block or `top`, each brief limits the work to it.
   1. **Tools (this session).** Run `npu-eda doctor`. If Icarus or Verilator, Yosys or cocotb is missing, stop and suggest `/npu:doctor` (the OSS CAD Suite provides all but Verible); every later step needs them.
   2. **Tile and targets — `npu:rtl-designer`** (`subagent_type: "npu:rtl-designer"`). Brief: for an open-shuttle `pilot`, run `npu-eda tt init --pdk <sky130|ihp|gf180, from the state's pdk> --name <project name>` (it copies the vendored Tiny Tapeout template into `pilot/tt/` without overwriting, writes the top source as `src/tt_um_<name>.v` with the module of that name, already named in `info.yaml`, `test/Makefile` and `test/tb.v`, so there is nothing to rename, and adds the `pilot` target to `eda/config.toml`); copy the pin map from the interface spec (`interfaces.md`, `### Pin map`, frozen at G2) before writing `info.yaml`, each pin with the signal and the direction the map gives it, map the pins to the external ports of the Port table, and write `docs/design/tile-integration.md` and the `info.yaml` pinout; a pin the RTL must use differently needs an ECO on the interface spec, named with its `ECO-NNN` in the deviations section of `rtl-design.md`, because no check compares the tile with the pin map and the gate reviewer does (G5-H15) (skill `tiny-tapeout-tile`; `npu-eda tt pinout` prints the Pin table skeleton with the ports it finds in the Port table); run `npu-eda tt workflows --write`. Without a pilot, add the `production` target to `eda/config.toml` by hand. Report the targets, the tile size and the pin map.
   3. **Registers — `npu:compiler-engineer`** (`subagent_type: "npu:compiler-engineer"`). Brief: run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py --emit-sv` (for a tile add `--out pilot/tt/src` and one `--block BLK-<block>` per pilot block that has registers), never edit the generated files, add their glob to the target's `sources` in `eda/config.toml` when the script's `Note:` says no target lists them (`"pilot/tt/src/*.sv"` for a tile; the target's `language` stays `verilog`), and check them with `regmap.py --check --emit-sv` and the same options. Report the modules generated per block and their bus protocol.
   4. **RTL — `npu:rtl-designer`.** Brief: user arguments "$ARGUMENTS"; write the RTL of every judged block from its sub-block and port rows (skill `sv-rtl-coding-standards`), instantiating the generated register blocks; integrate IP with a pinned version and an SPDX licence (`ip-integration`); implement every S5 crossing with the library synchronizer it names and a reset synchronizer per domain, and write `docs/design/cdc-review.md` (`cdc-implementation`); write `constraints/sdc/<target>.sdc` from the Clock table (`sdc-constraints`); fill the Module and IP tables of `docs/design/rtl-design.md` (every block of the Block table gets a row; a production-only block on an open-shuttle project is `Deferred` with its reason, and with File `—` when it has no RTL) and its Op implementation table (`| Op | Block | Target | Status | Note |`: exactly one row for every Numerics op that an ISA row of a judged block names, `Implemented` for the ops the target's RTL executes and `Deferred` with the reason for the others, such as the production operations of a block the pilot shares; `golden_compared` asks for vectors of the implemented ops only and fails when the table is missing). Run `npu-eda lint --target <target>` after every block until it exits 0, fixing findings and proposing waivers only where `rtl-lint` allows (`waiver-management`; the approver is never the owner). Report modules per block, crossings reviewed, waivers proposed and the lint run ID.
   5. **S6 tests — `npu:dv-engineer`** (`subagent_type: "npu:dv-engineer"`). Brief: write cocotb tests beside the RTL for every verification-plan row with Stage `S6` and a bit-exact test for every golden operation an implemented block executes (skills `cocotb-testbench`, `bit-exact-compare`: vector files named by literal `model/vectors/...` paths); add each folder to the target's `sim_dirs`; run `npu-eda sim --target <target>`; write the Test table of `docs/verification/verification-status.md`; send failures to the rtl-designer with the first divergence (`regression-triage`). Report tests by VP row, the run ID and any failure.
   6. **Quick synthesis — `npu:physical-design-engineer`** (`subagent_type: "npu:physical-design-engineer"`). Brief: run `npu-eda synth --target <target>` (skill `synthesis-check`), with the target's pinned liberty if one is set; report cells, flops, latches, blackboxes, area, its method and, for the tile, `fill_pct` and `fits` at the G5 headroom. A latch or blackbox goes to the rtl-designer; a tile that does not fit goes to the chief architect with the shortfall.
   7. **Security review — `npu:security-architect`** (`subagent_type: "npu:security-architect"`). Brief: review the RTL of the debug lock, key storage and test-mode paths against the `REQ-SEC-` and `REQ-DBG-` requirements; add an advisory Sign-off row (Scope `rtl`, Note `advisory: ...`) to `rtl-design.md`; report findings to the rtl-designer and any accepted risk for the risk register. Advisory at G5: findings do not block the gate unless the chief architect makes them blocking.
   8. **Accountable review — `npu:chief-architect`** (`subagent_type: "npu:chief-architect"`). Brief: review the RTL documents against the frozen architecture and budget; approve or reject each `Proposed` waiver you are the approver of; decide any `Deferred` module, every `Deferred` op of the Op implementation table (no reason may hide an operation the pilot's S6 verification rows or the pilot instruction's Numerics row require; the gate reviewer checks it, G5-H16) and every row of the "Deviations from the micro-architecture" section of `rtl-design.md` (the rtl-designer lists there each budget overrun, read from the `modules` of the synthesis run against the leaves of `block-budget.md`, each added pin that the frozen Port table does not have, and each `Could` requirement the RTL does not meet; a row is accepted with your reason or names the ECO to ask the user for); add your Sign-off row (Scope `rtl, ip, waivers`) to `rtl-design.md`; record ADRs for choices S6 made (an IP, a tile change). If an area does not fit or a frozen document is wrong, tell the user an ECO is needed; open none yourself.

4. **Validate.**

   ```bash
   npu-trace validate docs/design/rtl-design.md docs/design/cdc-review.md docs/design/waivers.md docs/design/tile-integration.md docs/verification/verification-status.md
   npu-eda lint --target pilot
   npu-eda synth --target pilot
   npu-eda tt check
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py --check --emit-sv   # a tile: add --out pilot/tt/src --block BLK-<block>
   npu-eda check
   npu-gate check G5
   ```

   Use the `production` target instead of `pilot` for a project without an open-shuttle pilot, and skip `npu-eda tt check` and `tile-integration.md`. If anything is red, send each failing line to its owner (RTL, Module table, lint, CDC, SDC, tile, waivers: rtl-designer; registers: compiler-engineer; synthesis and fit: physical-design-engineer; tests and golden comparison: dv-engineer; DFT checks: `/npu:dft`) and re-run, at most three rounds; then report what is still red. `dft_rules_clean` and `dft_implemented` belong to S8 and stay red until `/npu:dft` has run: `npu-gate check G5 --partial S6` shows the S6 share alone, and it is what the Stop hook (`npu-gate exit-check`) runs while S6 is the stage being worked on (the whole of G5 once S8 runs; S7 never blocks).

5. **Close.** Run `npu-state end S6`: while several of S6, S7 and S8 run, a plain `npu-state end` exits 1 and lists them. Tell the user: files written; modules per block and the deferred ones; IP and licences; crossings reviewed; lint, synthesis and sim run IDs with their counts; the tile fit; waivers proposed and approved; the security review's findings; the `npu-gate check G5` result. Then suggest `/npu:verify` (S7: the remaining verification-plan rows, formal properties) and `/npu:dft` (S8: scan-ready RTL and the DFT plan), and when G5 is green, `/npu:gate G5` (default `auto`; G5 freezes the RTL, the tile sources, the SDC, `eda/config.toml` and `docs/design/**` except `waivers.md`; tests, formal and `docs/verification/**` stay open to G6) or `/npu:gate G5 --mode review` for an independent review.

## Quality checks

```bash
npu-trace evidence docs/design docs/verification   # numbers without a tag, run ID or trace ID
npu-eda runs                                       # every EDA run, fresh or stale
npu-eda check
npu-gate check G5
```

## Pitfalls

- **Editing frozen S5 documents**: a missing port, register or crossing is an ECO on the micro-architecture, not a quiet edit of the RTL around it.
- **Hand-written register blocks**: they drift from the register map; generate them, and `registers_implemented` checks the generated files.
- **Lint at the end**: a hundred findings at once get waived instead of fixed; lint after every block.
- **Stale runs**: any source edit after a lint, sim or synth run makes it stale; re-run before the gate, and cite only fresh runs.
- **Sources outside `pilot/tt/src/`**: the Tiny Tapeout flow builds nothing else; `npu-eda tt check` names a listed source that is missing.
- **A tile that does not fit, found at the GDS action**: run `npu-eda synth` per block as it lands, not once at the end.
- **A tile that fits with a block over its budget**: `synth_fits` compares the area with the tile only. A budget overrun, an added pin and a `Could` requirement that is not met are written in `rtl-design.md`, "Deviations from the micro-architecture", with the chief architect's decision, or the gate reviewer finds them at G5-H14.
- After G5 even a one-line RTL fix is an ECO, so finish the reviews before recording the gate.

## References

- Phase 3 interface contract (§0 what G5 judges, §2 paths, §4 tables, §5 runs and the tile, §6 G5, §7 CLIs, §8 subagents; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
- Phase 2 contract (§4.2 S5 tables the RTL implements): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 1 contract (§5 state, §10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Plan, S6 row and the G5 exit criteria: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
