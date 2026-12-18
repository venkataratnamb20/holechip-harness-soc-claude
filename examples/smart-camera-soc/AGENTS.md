# smart-camera-soc: agent instructions

This is an npu chip project (SoC). Codex, Cursor and Antigravity read this file; Claude Code reads `CLAUDE.md`. **`CLAUDE.md` is the source of truth**: read it first for the project settings, stages, commands, artifact paths, document versioning, evidence rules and the gate and ECO process. This file only repeats what no tool may break.

## Tools

- The npu plugin's skills and CLIs drive this project. Install them for your tool as the plugin's README says (Claude Code, Codex, Cursor or Antigravity).
- `npu-state`, `npu-gate`, `npu-trace`, `npu-guard`, `npu-source`, `npu-perf` and `npu-lint` must be on PATH, and `npu-eda` from main stage 3: `pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`.
- Main stage 3 (design) needs the open EDA tools: run `npu-eda doctor` (Icarus Verilog, Verilator, Yosys, SymbiYosys and cocotb; the OSS CAD Suite provides them).
- In a skill, `${CLAUDE_SKILL_DIR}` is that skill's folder, `${CLAUDE_PLUGIN_ROOT}` the plugin root, ``!`command` `` means run it and read the output, and `$ARGUMENTS` is what the user typed after the command.

## Never

- Never edit `.npu/` or `config/gates.toml` by hand; only `npu-state` and `npu-gate` change them.
- Never edit a frozen path (see `npu-state show`) unless an open ECO covers it; `npu-state eco open --paths … --reason …` needs the user's approval.
- Never run `npu-gate record`, `npu-state eco open` or `eco close`, `npu-state set` or `npu-state init --force` without the user's explicit approval.
- Never weaken a check or the gate configuration to pass a gate; fix the documents.
- Never silence a lint, synthesis or DFT finding inside the RTL (`verilator lint_off`); propose a waiver in `docs/design/waivers.md`, approved by someone other than its owner.
- Never edit the RTL, the tile sources, the SDC or `docs/design/**` (except `waivers.md`) after G5 without an ECO.

## Always

- Tag every number in `docs/product-research/`, `docs/architecture-and-plan/`, `docs/design/` and `docs/verification/` with an `[S#]` source or `[A#]` assumption, or cite the trace row or `RUN-` record that does; check with `npu-trace evidence`, and with `npu-perf check` and `npu-eda check` that every cited run is fresh.
- Run `npu-trace validate` after editing a product-research, architecture, design or verification document, `npu-lint <file>` after writing UPF, SystemRDL, HDL, SDC, golden-model Python or `perf/*.toml`, `npu-eda lint` after every RTL change, and `npu-gate check G<n>` (G5 for main stage 3) before asking for a gate decision.
- Download datasheets and references with the plugin's `sources` MCP tools or `npu-source fetch` into `docs/research/sources/`, read them with the `read` and `find` tools or `npu-source text` and `npu-source find`, and cite the page. Never install software to read a PDF.
- Keep document IDs `SMARTCAMERASOC-PR-<FILE>` (`SMARTCAMERASOC-AP-<FILE>` under `docs/architecture-and-plan/`, `SMARTCAMERASOC-DE-<FILE>` under `docs/design/`, `SMARTCAMERASOC-VE-<FILE>` under `docs/verification/`) and the revision history as `CLAUDE.md` says; at a gate run `npu-gate approve-docs`, commit, then `npu-gate record`.
