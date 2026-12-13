# holechip-harness-soc-claude

Harness to design SOC using Claude.

This is a Claude Code plugin, in planning, that takes an NLP inference NPU (transformer and LLM workloads) from concept to production silicon. The flow runs as 17 stages and 13 gate reviews, from competitor analysis and requirements through RTL, PnR, signoff, GDS tapeout and post-silicon validation.

![Stage flow: 17 stages and 13 gate reviews](docs/images/stage-map.png)

## Status

**Planning.** The [harness plan](docs/PLAN.md) and the [research](docs/research/README.md) behind it are complete. No plugin code exists yet. Phase 1 starts once the open decisions below are settled.

## How the plugin works

| Plugin part | Maps to | Count |
| --- | --- | --- |
| Slash commands (`/npu:*`) | One per stage, plus utilities | 33 |
| Subagents | One per team role, plus a gate reviewer and a research librarian | 29 |
| Skills | Repeatable engineering tasks, auto-loaded by file path where it fits | 80 |
| Hooks | Gate enforcement, freeze and NDA guards, lint, tests, evidence checks | 18 |
| MCP servers | EDA tools, trackers, literature and documents | 16 existing + 4 custom |

The design principles are:

- **Gate-driven.** No stage starts until the previous gate passes. Frozen artifacts change only through an ECO ticket.
- **Traceable.** Every requirement has an ID that links architecture, RTL, tests, coverage and silicon results.
- **Proven by bits.** A Python golden model is the reference, and RTL, gate-level simulation and silicon must match it exactly.
- **Open-source default.** Verilator, cocotb, Yosys, OpenROAD/LibreLane and KLayout on an open PDK, with adapters for Synopsys, Cadence and Siemens.
- **Human approval where it counts.** Tapeout readiness (G8) and production release (G12) always need an approver.

See the [harness architecture diagram](docs/images/harness-architecture.png) for how the parts connect.

## Repository layout

```text
holechip-harness-soc-claude/
├── README.md
├── LICENSE                                # Apache-2.0
└── docs/
    ├── PLAN.md                            # the harness plan
    ├── images/
    │   ├── stage-map.png
    │   └── harness-architecture.png
    └── research/
        ├── README.md                      # research index
        ├── references/                    # provided references
        │   ├── npu-datasheets.md
        │   └── power-and-system.md
        ├── competition/
        │   └── nlp-inference-silicon.md
        ├── lifecycle/
        │   └── asic-lifecycle-teams-gates.md
        └── harness/
            ├── claude-code-plugin-format.md
            ├── mcp-servers.md
            └── eda-tools.md
```

The plugin itself will live in this repository as phase 1 lands; [PLAN.md](docs/PLAN.md) shows its planned layout.

## Roadmap

| Phase | Scope | Exit |
| --- | --- | --- |
| 1 | Skeleton and front office (S0 to S3) | Strawman spec passes G2 |
| 2 | Architecture and golden model (S4) | G3 on a 1B-class language model |
| 3 | Front-end loop (S5 to S7) | Reference design meets G6 coverage in CI |
| 4 | Back end on an open PDK (S8 to S12) | Reference tile passes G8 and goes to a shuttle |
| 5 | Post-silicon and documentation (S13 to S16) | G10 on returned shuttle silicon |
| 6 | Commercial adapters and release | One stage runs end to end on a commercial tool |

The first real deadline is the Tiny Tapeout TTIHP27a shuttle, which closes on 8 March 2027.

## Open decisions

- [ ] Segment: edge module, client SoC IP or datacenter (default: edge and client)
- [ ] Plugin name and command namespace (suggested: `npu`)
- [ ] Pilot PDK and shuttle (suggested: IHP SG13G2 through Tiny Tapeout)
- [ ] Tracking: Linear, or local markdown with the same templates
- [ ] Default mode for each gate (auto, review or approve)
- [ ] Commercial tool access, and which vendor's adapter comes first
- [ ] Automotive profile on or off

## Documentation

- [docs/PLAN.md](docs/PLAN.md): target chip, stage map, teams and RACI, exit checks, subagents, skills, commands, hooks, MCP servers, layout, roadmap, risks and sources
- [docs/research/README.md](docs/research/README.md): the evidence behind the plan, grouped by topic

## License

Apache License 2.0. See [LICENSE](LICENSE).
