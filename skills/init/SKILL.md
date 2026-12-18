---
name: init
description: Use when the user runs /soc:init to start S0, harness and program setup, for a new chip project - ask for the open project settings (segment, PDK and shuttle, tile size, tracker, automotive, EDA vendor), create the .npu state, check tools and write the toolchain lock, write the project CLAUDE.md, AGENTS.md and CI workflow, create the docs folders, seed the risk register, then check gate G0. User-invoked only.
argument-hint: "[--project NAME] [--kind npu|soc|ip] [--segment edge|client|datacenter|embedded] [--pdk sky130|ihp-sg13g2|gf180mcu|other|none] [--shuttle NAME] [--pilot open-shuttle|fpga|commercial-shuttle|none] [--tile estimate|WxH|Nmm2] [--slots N] [--tracker markdown|linear|github] [--automotive on|off] [--eda-vendor synopsys|cadence|siemens|undecided] [--ci github|none] [--business-model commercial|ip-licensing|open-source|academic|internal] [--as-of YYYY-MM-DD] [--force]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state init *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-state doctor *) Bash(npu-trace validate *) Bash(npu-gate check *)
---

# /soc:init — S0 harness and program setup

## Purpose

Create a chip project that the npu harness can drive: project state in `.npu/` with the project's settings, a checked toolchain with its lock file, a project `CLAUDE.md` (and an `AGENTS.md` that points Codex, Cursor and Antigravity at it), the GitHub Actions workflow, the layout-v2 `docs/` folders and a seeded risk register. Settings the user did not pass are asked with Claude Code's question tool (in plain text in tools without one), defaults first. S0 ends at gate G0 Kickoff. Lead subagent: `soc:cad-engineer`; accountable: program manager.

**Other SoCs:** pass `--kind soc` (or `--kind ip` for a licensable block); the same questions apply, and the stage skills use their "Other SoCs" lines.

## Inputs

- Arguments: `$ARGUMENTS`

  | Flag | Values | Default | Asked if missing |
  | --- | --- | --- | --- |
  | `--project NAME` | lower-case kebab name | current folder name in kebab form | no |
  | `--kind` | `npu`, `soc`, `ip` | `npu` | no (`CLAUDE.md` only, not a CLI flag) |
  | `--segment` (alias `--profile`) | `edge`, `client`, `datacenter`, `embedded` | `edge` | yes |
  | `--pdk` | `sky130`, `ihp-sg13g2`, `gf180mcu`, `other`, `none` | `sky130` | yes (with the pilot) |
  | `--shuttle` | free text, for example `tinytapeout-sky130`, `chipfoundry-sky130`, `tinytapeout-ihp`, `ihp-free-mpw`, `wafer-space-gf180`, `none` | unset (chosen in S1) | no |
  | `--pilot` | `open-shuttle`, `fpga`, `commercial-shuttle`, `none` | from the PDK answer | through the PDK question |
  | `--tile` | `estimate`, a Tiny Tapeout size the PDK's shuttle offers (Sky130: `1x1`, `1x2`, `2x2`, `3x2`, `4x2`, `6x2`, `8x2`; GF180: `1x1` to `4x2`, `3x4`, `4x4`; IHP: see the tile note in step 2), or an area such as `0.5mm2` | `estimate` | yes (not for FPGA only) |
  | `--slots N` | shuttle slots | unset | no |
  | `--tracker` | `markdown`, `linear`, `github` | `markdown` | yes |
  | `--automotive` | `on`, `off` | `off` | yes |
  | `--eda-vendor` | `synopsys`, `cadence`, `siemens`, `undecided` | `undecided` | yes, and confirmed back |
  | `--ci` | `github`, `none` | `github` | no |
  | `--business-model` | `commercial`, `ip-licensing` (licence fees and royalties), `open-source`, `academic`, `internal` | `commercial` | no |
  | `--as-of` | `YYYY-MM-DD` concept date | today | no |
  | `--force` | re-create the state over an existing project | off | no; only if the user typed it |

  The gate mode is not asked: every gate defaults to `auto` (`config/gates.toml`).
- The current folder (the project root).

**As-of mode.** A past `--as-of` date puts research in as-of mode: every research skill uses only sources dated on or before that date, treats it as "today", and records anything that did not exist yet (a benchmark suite, a shuttle, a product) as not available. The gate reviewer applies the same cut-off.

## Outputs

| Path | Written by |
| --- | --- |
| `.npu/state.json` (settings above, `layout_version` 2), `.npu/gates/`, `.npu/eco/`, `.npu/logs/` | `npu-state init` |
| `config/toolchain.lock` | `npu-state doctor --write-lock` |
| `CLAUDE.md` | `harness-setup` (template `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/CLAUDE.md`) |
| `AGENTS.md` | `harness-setup` (template `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/AGENTS.md`) |
| `.github/workflows/npu-product-research.yaml` (when `ci` is `github`) | `harness-setup` (template `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/npu-product-research.yaml`) |
| `docs/product-research/concept/`, `docs/product-research/competition/`, `docs/product-research/requirements/`, `docs/program/`, `docs/decisions/`, `docs/research/` | `harness-setup` |
| `docs/program/risk-register.md` (control table, Risk table, revision history) | `harness-setup` from `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md` |

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "No harness state here yet - expected for a new project."`

   If the block says `command not found`, run `npu-state show` with the Bash tool. If that also fails, the plugin's CLIs are not on `PATH`: in Claude Code a SessionStart hook adds `scripts/cli/` (suggest `/reload-plugins` or a new session); elsewhere, run them as `python3 <plugin root>/scripts/cli/npu-state …` (the plugin root is two folders above this skill's folder) or install them with `pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`. If none works, stop and tell the user. If it shows an existing project and `$ARGUMENTS` does not contain `--force`, stop: tell the user the project already exists, show its stage, and suggest `/soc:status` (settings can change with `npu-state set` while G1 is open). Never add `--force` yourself; if the user did, the harness asks them to confirm it.

2. **Ask for the missing settings.** Parse `$ARGUMENTS`. For every setting marked "asked" in the Inputs table that is missing, ask with the `AskUserQuestion` tool, single-select, the default first and labelled "(Recommended)". The tool takes at most four questions per call, so use two calls and skip any question whose value was passed:

   **Call 1**
   - **Segment** (header "Segment"): "Edge (Recommended)" — on-device and embedded-system modules; "Client" — PC and laptop NPUs; "Datacenter" — server accelerators; "Embedded" — microcontroller-class and always-on parts.
   - **Pilot PDK and shuttle** (header "Pilot PDK"): "Sky130 (Recommended)" — supported by every open tool in the flow, via a Tiny Tapeout or ChipFoundry shuttle; "IHP SG13G2" — via Tiny Tapeout IHP runs or IHP's open MPW; "GF180MCU" — via wafer.space or Tiny Tapeout GF runs; "FPGA only" — no tape-out in the pilot. The user can type another PDK (recorded as `other`, with an ADR in S1).
   - **Tile size** (header "Tile size"; skip if the user already chose FPGA only): "Estimate from the SoC (Recommended)" — S3 sizes the die from the PPA budget and suggests the smallest tile configuration and slot count; "I'll set a size" — the design must fit a fixed area.
   - **Tracker** (header "Tracker"): "Markdown (Recommended)" — status and risks in `docs/program/`; "Linear" — through the Linear MCP connector; "GitHub Issues" — through `gh`.

   **Call 2**
   - **Fixed tile size** (header "Tile"; only when the answer was "I'll set a size"): offer the PDK's shapes. Sky130 (a tile is about 167 × 108 µm [S1]): "1x2", "2x2", "4x2", "8x2", and the user can type `1x1`, `3x2` or `6x2`. GF180MCU (about 340 × 160 µm [S2]): "1x2", "2x2", "4x2", "4x4", and the user can type `1x1`, `3x2` or `3x4`; there is no `6x2` or `8x2`. IHP SG13G2 (about 202 × 155 µm [S3]): "1x2", "2x2", "4x2", "8x2"; its template also lists `3x4` to `8x4`, which `npu-state init` accepts only if the harness lists them for IHP. The sizes and the block outline of every shape are in section 5 of `${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/references/pdk-anchors.md`. An area such as `0.5mm2` is always accepted.
   - **Automotive** (header "Automotive"): "Off (Recommended)"; "On" — adds ISO 26262 safety and AEC-Q100 requirements and gate items.
   - **EDA vendor for the deferred commercial track** (header "EDA vendor"): "Undecided (Recommended)", "Synopsys", "Cadence", "Siemens EDA". Say in the question that all three are supported later and that nothing commercial runs in Phase 1.

   Map the answers: Sky130 → `--pdk sky130 --pilot open-shuttle`; IHP SG13G2 → `--pdk ihp-sg13g2 --pilot open-shuttle`; GF180MCU → `--pdk gf180mcu --pilot open-shuttle`; FPGA only → `--pdk none --pilot fpga --shuttle none`; a typed PDK → `--pdk other --pilot open-shuttle` (or `commercial-shuttle` if they say so); Siemens EDA → `--eda-vendor siemens`. A `--pilot` the user passed wins over the mapping. Leave `--shuttle` unset unless the user named one; S1 chooses it.

3. **Confirm back.** Before creating anything, show one short table of every setting you will use (project, kind, segment, pilot, PDK, shuttle, tile and slots, tracker, automotive, EDA vendor, CI, business model, as-of date, gate mode `auto`). State the EDA vendor explicitly: "EDA vendor preference: <value> (deferred commercial track only)". Say whether the as-of date puts the project in as-of mode. If an answer was unclear, ask once more about that setting only.

4. **Create the state and open S0.** Run:

   ```bash
   npu-state init --project <NAME> --profile <SEGMENT> --pdk <PDK> --pilot <PILOT> [--shuttle <SHUTTLE>] --tile <estimate|WxH|Nmm2> [--slots <N>] --tracker <TRACKER> --automotive <on|off> --eda-vendor <VENDOR> --ci <github|none> --business-model <MODEL> --as-of <YYYY-MM-DD> --flow open
   ```

   (append `--force` only if the user typed it). `--kind` is not a CLI flag; keep it for step 5. If the command exits non-zero, show the message and stop. Then run `npu-state begin S0 --command /soc:init`; if it refuses because a different command is active, show which one and ask the user whether to finish it first or end it with `npu-state end`; for any other refusal, show the reason and stop.

5. **Delegate to `soc:cad-engineer`.** Use the Agent tool with `subagent_type: "soc:cad-engineer"` (a named subagent, not a fork), and wait for its result; if it runs in the background, continue at step 6 only when its report arrives, and do not write its files yourself meanwhile. Brief it with:
   - Project root: the current folder; the settings from step 3, including the product kind (`NLP inference NPU`, `SoC` or `IP block`).
   - Tasks, in order (harness-setup and eda-env-doctor skills):
     1. `npu-state doctor --write-lock` and a summary of required and optional tools for this pilot kind (the FPGA profile when the pilot is `fpga`); note the EDA vendor preference as deferred-track only.
     2. Write `CLAUDE.md` from `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/CLAUDE.md` and `AGENTS.md` from `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/AGENTS.md`, filling every placeholder, merging with any existing file.
     3. Create `docs/product-research/concept`, `docs/product-research/competition`, `docs/product-research/requirements`, `docs/program`, `docs/decisions`, `docs/research`, each with a `.gitkeep`.
     4. Seed `docs/program/risk-register.md` from `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md` (control table at `0.1` with its revision row); close, never delete, seed risks that do not apply; add the tile and automotive seed risks when the settings call for them.
     5. When `ci` is `github`: write `.github/workflows/npu-product-research.yaml` from `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/npu-product-research.yaml`.
     6. Append the harness lines to `.gitignore` from `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/gitignore` if missing.
     7. Check whether the project is inside a git work tree (`git rev-parse --is-inside-work-tree`) and whether it is its own repository or nested in another (compare `git rev-parse --show-toplevel` with the root); for `linear` say whether a Linear MCP connector is available, for `github` whether `gh` is signed in.
   - Rules: no other tools' configuration folders (`.cursor/`, `.codex/`, `.agents/`); no installs, image pulls, `git init`, commits or tracker setup (list the commands instead); never write under `.npu/`; never run `npu-gate record`, `npu-state begin`/`end`/`set`; every number in `docs/` tagged `[S#]` or `[A#]`.
   - Report: files written or merged, doctor summary, closed or added seed risks, git and tracker results, `npu-gate check G0` lines, commands needing the user's go-ahead.

6. **Validate.**

   ```bash
   npu-trace validate docs/program/risk-register.md
   npu-gate check G0
   grep -n '{{' CLAUDE.md AGENTS.md docs/program/risk-register.md
   ```

   If a check fails or a placeholder is left, send the failing lines back to `soc:cad-engineer` to fix and re-run, at most three rounds; then report what is still red and why. A missing required tool (Python 3.11 or newer, git) is the user's to fix; explain it with the eda-env-doctor guidance.

7. **Close.** Run `npu-state end`. Tell the user what was created, the settings recorded, the doctor summary, the `npu-gate check G0` result, the CI workflow (it runs once the project is pushed to GitHub; pin the plugin with the `NPU_PLUGIN_REF` repository variable), and any commands awaiting their go-ahead (for example `git init`, the container pull). Then suggest `/soc:gate G0` (default `auto`; `/soc:gate G0 --mode review` or `approve` for an independent review or their sign-off). At a pass the gate approves the risk register (`npu-gate approve-docs`), commits the project path and tags `npu/<project>/G0` when the project is inside a git work tree, its own repository or nested in another. After G0 passes, S1 starts with `/soc:concept`.

## Quality checks

```bash
npu-state show
npu-state show --json        # profile, pdk, shuttle, tile, tracker, automotive, ci, eda_vendor, layout_version 2
npu-state doctor
npu-trace validate docs/program/risk-register.md
npu-gate check G0
grep -n '{{' CLAUDE.md AGENTS.md docs/program/risk-register.md    # must print nothing
```

## Pitfalls

- Asking about a setting the user already passed wastes a turn; ask only for missing ones, and never more than four questions per call.
- Never pass `--force` unless the user typed it: it overwrites the project state.
- A wrong `--as-of` silently changes what counts as evidence; confirm the date when it is not today.
- `--pdk sky130` with `--pilot fpga` is contradictory; FPGA only means `--pdk none`.
- A fixed tile size is a hard constraint: S3 must produce a fit plan and an ADR, and the pilot area budget root equals the fixed area.
- The EDA vendor is a preference for the deferred commercial track; do not run, license or install commercial tools.
- `npu-state doctor` runs on the host; EDA tools inside the IIC-OSIC-TOOLS container show as missing there. That does not block G0.
- Do not record G0 here. `/soc:gate G0` does that.

## References

- [S1] Tiny Tapeout `ttsky-verilog-template`, `info.yaml` (tile size and valid tile configurations): https://github.com/TinyTapeout/ttsky-verilog-template
- [S2] Tiny Tapeout `ttgf-verilog-template`, `info.yaml` (about 340 × 160 µm; 1x1 to 4x2, 3x4, 4x4), read 2026-12-14: https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S3] Tiny Tapeout `ttihp-verilog-template`, `info.yaml` (about 202 × 155 µm; 1x1 to 8x2 and 3x4 to 8x4), read 2026-12-14: https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- Phase 1 interface contract and update 1 (plugin guidance): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md`
