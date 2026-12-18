# npu harness: agent instructions

This repository is the **soc** plugin (the npu harness): a gate-driven harness that takes an NLP inference NPU from product research to silicon on open-source tools. Phase 1 covers S0–S3 and gates G0–G2: ideation, market sizing, workloads, NRE, business case, MRD, competitors, benchmarks, scorecard, PRD, SRS, PPA budget, power states, interfaces and the target spec sheet. Phase 2 covers S4–S5 and gates G3–G4: state-of-the-art survey, architecture selection, workload analysis, roofline, design-space exploration, KPIs, numerics and the golden model, ISA, architecture spec, micro-architecture, register map, clocks and CDC, power intent, block budgets, and the verification, DFT and physical-design plans. Phase 3 covers S6–S8 and gate G5 on open-source EDA tools: RTL and IP integration, the Tiny Tapeout pilot tile, lint and waivers, the CDC review, SDC, register RTL, cocotb tests compared bit-exactly with the golden model, formal properties, quick synthesis and tile fit, and the DFT implementation; S7 verification starts here and closes at G6.

**Version:** 0.7.0

This file is for agents working **on this repository**. In a chip project made with the plugin, the project's own `CLAUDE.md` and `AGENTS.md` (written by `/soc:init`) are the instructions.

## Supported tools

| Tool | Manifest | What loads |
| --- | --- | --- |
| Claude Code | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | skills, command skills, agents, hooks (`hooks/hooks.json`), MCP servers (`.mcp.json`: sources, perfmodel, eda) |
| Claude app and claude.ai | same | chat: skills and command skills; Cowork: also agents, hooks and (on your computer) the MCP servers |
| Codex | `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` | skills, hooks (`hooks/codex-hooks.json`), MCP servers (`.codex-plugin/mcp.json`, needs the CLIs on PATH) |
| Cursor | `.cursor-plugin/plugin.json` | skills, agents, rules (`rules/`), hooks (`hooks/cursor-hooks.json`), MCP servers (`.cursor-plugin/mcp.json`, needs the CLIs on PATH) |
| Antigravity (experimental) | `.antigravity-plugin/plugin.json` | skills, rules; hooks (`.antigravity-plugin/hooks.json`) need the CLIs on PATH |

All tools share one source: `skills/`, `agents/`, `rules/`, `lib/npu_harness/`, `config/gates.toml` and `schemas/`. Never copy a skill into a tool-specific folder in this repository; `scripts/install.py` renders copies into a user's project when a tool needs them.

## Layout

```text
.claude-plugin/ .codex-plugin/ .cursor-plugin/ .antigravity-plugin/ .agents/plugins/   # one manifest per tool
skills/<name>/SKILL.md        # 20 command skills + 60 capability skills (Agent Skills format)
skills/tiny-tapeout-tile/templates/{sky130,ihp,gf180}/   # vendored Tiny Tapeout templates (Apache-2.0, NOTICE with the source commit; copied unchanged, so ruff skips them)
agents/*.md                   # 18 role subagents
rules/npu-harness.mdc         # rules for Cursor and Antigravity
hooks/hooks.json              # Claude Code hooks; codex-hooks.json, cursor-hooks.json for the others
.mcp.json                     # the sources (npu-source mcp), perfmodel (npu-perf mcp) and eda (npu-eda mcp) MCP servers; .codex-plugin/mcp.json, .cursor-plugin/mcp.json
scripts/cli/                  # npu-state, npu-gate, npu-trace, npu-guard, npu-source, npu-perf, npu-lint, npu-eda launchers (no top-level bin/: claude.ai refuses it)
lib/npu_harness/              # the library (Python >= 3.11, standard library only; the EDA tools are external programs found at run time)
config/gates.toml  schemas/   # gate definitions (G0–G5 built, G6–G12 stubs) and JSON Schemas
examples/                     # five example projects (see examples/README.md)
.github/workflows/            # ci.yaml (tests, plugin validation), tt-examples.yaml (the example Tiny Tapeout tiles)
evals/  tests/  docs/
install.sh  install.ps1       # installers for every tool (scripts/install.py)
```

## Freeze guard

`npu-guard --hook` protects `.npu/**`, `config/gates.toml` and frozen paths. It reads each tool's pre-tool hook JSON and replies in that tool's format (`lib/npu_harness/hosts.py`): Claude Code and Codex `permissionDecision`, Cursor `permission`, Antigravity `decision`. Codex cannot ask the user yet, so commands that need approval are denied there with instructions. The gate checks `frozen_intact` and `state_valid` catch anything the hooks miss, in every tool.

## Working on this repository

- Python: functional style, Google docstrings, PEP 8, `ruff check .` and `ruff format --check .` clean.
- Strict TDD: write the test first, then the code. Hypothesis property tests where they fit. 100 % line and branch coverage of `lib/npu_harness`, `skills`, `evals` and `scripts`, as CI requires. The suite needs no EDA tool: tests that run Verilator, Icarus, Yosys, SymbiYosys or cocotb skip when the tool is missing.
- Run before every commit:

```bash
python3 -m pytest -q --cov=lib/npu_harness --cov=skills --cov=evals --cov=scripts --cov-branch --cov-report=term-missing --cov-fail-under=100
ruff check . && ruff format --check .
python3 scripts/plugin_health.py          # also checks every tool's manifest
claude plugin validate --strict .
for d in examples/*/; do scripts/cli/npu-gate ci --project-dir "$d"; done
```

- Keep the version the same in `pyproject.toml`, `lib/npu_harness/__init__.py` and every manifest; `plugin_health.py` checks it.
- Never put a folder named `bin/` at the top level.
- The binding specs are `docs/dev/phase1-contract.md` (S0–S3), `docs/dev/phase2-contract.md` (S4–S5) and `docs/dev/phase3-contract.md` (S6–S8); the plan is `docs/PLAN.md`.
