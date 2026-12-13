# holechip-harness-soc-claude
Harness to design SOC using claude

This repository holds the plan for a Claude Code plugin that takes an NLP (transformer and LLM inference) NPU from concept to production silicon. The flow runs as 17 stages and 13 gate reviews.

- **Stages:** concept, competitor analysis, requirements, architecture, design, verification, DFT, PnR, signoff, GDS tapeout, then post-silicon validation, qualification and release.
- **Components:** each stage is a slash command, each team role a subagent, and each repeatable task a skill. Hooks enforce the gates, and MCP servers connect the EDA tools, trackers and document sources.

The plan is at the planning stage. No plugin code exists yet.

## Contents

| Path | What it is |
| --- | --- |
| [docs/PLAN.md](docs/PLAN.md) | The harness plan: target chip, stage map, teams and RACI, stage-by-stage exit checks, subagents, skills, commands, hooks, MCP servers, layout, roadmap, risks, sources |
| [docs/images/stage-map.png](docs/images/stage-map.png) | Stage flow: 17 stages, 13 gates (Mermaid source in PLAN.md) |
| [docs/images/harness-architecture.png](docs/images/harness-architecture.png) | How commands, subagents, hooks, MCP servers and gate review fit together |
| [docs/research/](docs/research/README.md) | Research index: the evidence behind the plan, grouped by topic |
| [docs/research/references/npu-datasheets.md](docs/research/references/npu-datasheets.md) | TI, Columbia, Gateworks and Coral NPU references; datasheet checklist |
| [docs/research/references/power-and-system.md](docs/research/references/power-and-system.md) | CSEM, NXP, Intel Core Ultra 200S and Gateworks references; power-state requirements |
| [docs/research/competition/nlp-inference-silicon.md](docs/research/competition/nlp-inference-silicon.md) | Edge, client and datacenter LLM inference silicon; benchmarks; scorecard |
| [docs/research/lifecycle/asic-lifecycle-teams-gates.md](docs/research/lifecycle/asic-lifecycle-teams-gates.md) | ASIC lifecycle, teams, gate reviews and standards |
| [docs/research/harness/claude-code-plugin-format.md](docs/research/harness/claude-code-plugin-format.md) | Claude Code plugin layout, manifest, skills, subagents, hooks |
| [docs/research/harness/mcp-servers.md](docs/research/harness/mcp-servers.md) | MCP servers for EDA, literature and tracking; commercial agentic EDA |
| [docs/research/harness/eda-tools.md](docs/research/harness/eda-tools.md) | Open-source EDA tools by stage, open PDKs, shuttles, commercial equivalents |

## Plan at a glance

| Item | Count |
| --- | --- |
| Stages | 17 (S0 to S16) |
| Gate reviews | 13 (G0 to G12) |
| Teams | 13 |
| Subagents | 29 |
| Capability skills | 80 |
| Slash commands | 33 (`/npu:*`) |
| Hooks | 18 |
| MCP servers | 16 existing + 4 custom |

## Next steps

1. Settle the open decisions at the end of [docs/PLAN.md](docs/PLAN.md): segment, namespace, pilot PDK, tracker, gate modes, commercial tools, automotive profile.
2. Build phase 1 of the roadmap: manifest, `/npu:init`, `/npu:gate`, state CLI and core hooks.
