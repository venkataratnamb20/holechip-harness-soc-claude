# Research

The evidence behind [the harness plan](../PLAN.md), grouped by topic. All notes were researched on 13 December 2026 and cite their sources inline.

```text
docs/research/
├── README.md                              # this index
├── references/                            # the references provided for the project
│   ├── npu-datasheets.md
│   └── power-and-system.md
├── competition/                           # market and competitor evidence (stage S2)
│   └── nlp-inference-silicon.md
├── lifecycle/                             # how chips are built: stages, teams, gates, standards
│   └── asic-lifecycle-teams-gates.md
└── harness/                               # what the plugin is built from
    ├── claude-code-plugin-format.md
    ├── mcp-servers.md
    └── eda-tools.md
```

| Note | Covers | Feeds plan sections |
| --- | --- | --- |
| [references/npu-datasheets.md](references/npu-datasheets.md) | TI SDAA185, Columbia NPU datasheet, Gateworks Venice NPU, Google Coral NPU; datasheet checklist; edge NPU metrics | Target chip envelope; `datasheet-generator` skill |
| [references/power-and-system.md](references/power-and-system.md) | CSEM NPU white paper, NXP AN14700, Intel Core Ultra 200S datasheet, Gateworks NPU vs TPU; power-state requirements | Target chip envelope; `power-state-spec` skill |
| [competition/nlp-inference-silicon.md](competition/nlp-inference-silicon.md) | Edge, client and datacenter LLM inference silicon; differentiators; MLPerf benchmarks; scorecard | S2 competitor analysis; target chip envelope |
| [lifecycle/asic-lifecycle-teams-gates.md](lifecycle/asic-lifecycle-teams-gates.md) | Stages with entry and exit criteria, teams, gate reviews, standards | Stage map; teams and RACI; stage-by-stage plan |
| [harness/claude-code-plugin-format.md](harness/claude-code-plugin-format.md) | Plugin layout, manifest, skills, subagents, the 35 hook events, hook mechanics, MCP config, marketplaces | Subagents; skills; slash commands; hooks; layout |
| [harness/mcp-servers.md](harness/mcp-servers.md) | Chip-design MCP servers, literature and general servers, commercial agentic EDA | MCP servers and external tools |
| [harness/eda-tools.md](harness/eda-tools.md) | Open-source tools by stage, open PDKs, 2026 shuttles, commercial equivalents | MCP servers; build roadmap |

New notes go in the folder that matches their topic. The `/npu:research` command in the plan writes to `docs/research/`; extend this index when it does.
