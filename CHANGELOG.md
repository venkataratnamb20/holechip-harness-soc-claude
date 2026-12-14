# Changelog

All notable changes to the `npu` plugin. Versions follow [Semantic Versioning](https://semver.org/); the version is the same in `pyproject.toml`, `lib/npu_harness/__init__.py` and every tool's manifest.

## 0.3.0 — 2026-12-14

Multi-tool support, laid out like ECC: one source of skills, agents, rules and hooks, with one manifest per tool.

### Added

- Codex: `.codex-plugin/plugin.json`, the `holechip` marketplace in `.agents/plugins/marketplace.json`, and `hooks/codex-hooks.json` (session context, the freeze guard on `Bash` and `apply_patch`, the exit check).
- Cursor: `.cursor-plugin/plugin.json`, the always-on rule `rules/npu-harness.mdc` and `hooks/cursor-hooks.json` (`beforeShellExecution`, and `preToolUse` for `Write` and `Delete`).
- Antigravity (experimental): `.antigravity-plugin/plugin.json` and `.antigravity-plugin/hooks.json`.
- `scripts/install.py` with `install.sh` and `install.ps1`: installs the CLIs (pipx or pip), then Claude Code, Codex, Cursor and Antigravity. For Cursor and Antigravity without a plugin install, it copies the skills as `npu-<skill>` with real paths. `--dry-run` prints the plan.
- `npu-guard --hook` reads each tool's pre-tool hook payload and answers in that tool's format (`lib/npu_harness/hosts.py`). Codex cannot ask the user, so a command that needs approval is denied there with instructions to ask.
- `/npu:init` (harness-setup) also writes a short `AGENTS.md` that points Codex, Cursor and Antigravity at the project's `CLAUDE.md`. The five examples have one too.
- `AGENTS.md` for agents working on this repository, and this changelog.
- `scripts/plugin_health.py` checks every tool's manifest, the marketplaces and that all versions agree.

## 0.2.0 — 2026-12-14

### Fixed

- claude.ai and Cowork refused the plugin ("1 plugin failed validation") because it had a top-level `bin/` folder. The CLI launchers moved to `scripts/cli/`; a SessionStart hook puts them on PATH in Claude Code, and `plugin_health.py` now rejects a top-level `bin/`.

### Added

- The library installs with pip (`pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`) and provides `npu-state`, `npu-gate`, `npu-trace` and `npu-guard` as console scripts, with the gate configuration and schemas packaged.
- `npu-state env [--hook]` prints or persists the PATH line for the CLIs.

## 0.1.0 — 2026-12-14

First release: main stage 1, product research (S0–S3, gates G0–G2).

- 13 command skills, 23 capability skills, 8 subagents and the Claude Code hooks.
- The four CLIs, the gate configuration and JSON Schemas.
- Sky130 by default; `/npu:init` asks for the segment, PDK and shuttle, tile, tracker, automotive profile and EDA vendor.
- Git versioning of documents with gate tags.
- Six evaluation runs and five example projects, each scored against a market quality bar.
