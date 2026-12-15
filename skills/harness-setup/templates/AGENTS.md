# {{PROJECT}}: agent instructions

This is an npu chip project ({{KIND}}). Codex, Cursor and Antigravity read this file; Claude Code reads `CLAUDE.md`. **`CLAUDE.md` is the source of truth**: read it first for the project settings, stages, commands, artifact paths, document versioning, evidence rules and the gate and ECO process. This file only repeats what no tool may break.

## Tools

- The npu plugin's skills and CLIs drive this project. Install them for your tool as the plugin's README says (Claude Code, Codex, Cursor or Antigravity).
- `npu-state`, `npu-gate`, `npu-trace`, `npu-guard` and `npu-source` must be on PATH: `pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`.
- In a skill, `${CLAUDE_SKILL_DIR}` is that skill's folder, `${CLAUDE_PLUGIN_ROOT}` the plugin root, ``!`command` `` means run it and read the output, and `$ARGUMENTS` is what the user typed after the command.

## Never

- Never edit `.npu/` or `config/gates.toml` by hand; only `npu-state` and `npu-gate` change them.
- Never edit a frozen path (see `npu-state show`) unless an open ECO covers it; `npu-state eco open --paths … --reason …` needs the user's approval.
- Never run `npu-gate record`, `npu-state eco open` or `eco close`, `npu-state set` or `npu-state init --force` without the user's explicit approval.
- Never weaken a check or the gate configuration to pass a gate; fix the documents.

## Always

- Tag every number in `docs/product-research/` with an `[S#]` source or `[A#]` assumption, or cite the trace row that does; check with `npu-trace evidence`.
- Run `npu-trace validate` after editing a product-research document and `npu-gate check G<n>` before asking for a gate decision.
- Download datasheets and references with the plugin's `sources` MCP tools or `npu-source fetch` into `docs/research/sources/`, read them with the `read` and `find` tools or `npu-source text` and `npu-source find`, and cite the page. Never install software to read a PDF.
- Keep document IDs `{{DOC_PREFIX}}-PR-<FILE>` and the revision history as `CLAUDE.md` says; at a gate run `npu-gate approve-docs`, commit, then `npu-gate record`.
