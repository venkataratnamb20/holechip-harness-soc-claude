# holechip-harness-soc-claude

Harness to design SOC using Claude.

This is a Claude Code plugin, in planning, that takes an NLP inference NPU (transformer and LLM workloads) from concept to silicon. The flow runs as seven main stages on open-source tools, from product research through RTL, PnR, GDS release and post-silicon validation. The seven stages group all 17 sub-stages (S0 to S16) and 13 gate reviews (G0 to G12). Commercial production is a deferred track that keeps its place in the plan.

![Seven main stages carry all 17 sub-stages; commercial production waits](docs/images/stage-map.png)

## Status

**Planning.** The [harness plan](docs/PLAN.md) and the [research](docs/research/README.md) behind it are complete. No plugin code exists yet. Phase 1 starts once the open decisions below are settled.

The first silicon is a pilot tile on the open IHP SG13G2 PDK through a Tiny Tapeout shuttle. It proves the gates, hooks, open flow and bring-up path, not production PPA.

## The seven main stages

| Main stage | Sub-stages and gates | Open-source tools |
| --- | --- | --- |
| 1. Product research | S0 setup (G0), S1 concept, S2 competitors (G1), S3 requirements (G2) | Claude Code, paper-search and pdf MCP servers, MLPerf workloads, requirements in markdown and YAML |
| 2. Architecture and plan | S4 architecture (G3), S5 micro-architecture (G4) | Timeloop/Accelergy, ZigZag, SCALE-Sim v3, LLMCompass, gem5, Python golden model, TVM, MLIR, IREE, PeakRDL |
| 3. Design | S6 RTL (G5), S8 DFT; S7 verification starts | Verilator lint, Verible, svlint, pyslang, Yosys, Fault, cocotb |
| 4. Layout, PnR etc. | S9 synthesis and LEC (G7), S10 PnR, S11 signoff | Yosys and ABC, EQY, LibreLane 3 or OpenROAD-flow-scripts, OpenSTA, OpenROAD PSM, KLayout, Magic, Netgen |
| 5. Test and verification | S7 closes (G6) | cocotb, pyuvm and cocotb-coverage on Verilator or Icarus, SymbiYosys, EQY, nextpnr on Lattice ECP5 or iCE40 |
| 6. Release with GDS | G8 tapeout readiness (approve), S12 tapeout | KLayout checks and export, shuttle precheck, SHA-256 checksum, Tiny Tapeout or Europractice IHP |
| 7. Post-silicon validation | S13 board and firmware (G9), S14 bring-up and validation (G10), S15 characterization | KiCad 9, RISC-V GCC or LLVM, OpenOCD, sigrok and PulseView, PyVISA and pytest |
| Deferred commercial track | S15 qualification (G11), S16 production ramp (G12) | Starts after pilot silicon passes G10 |

Sub-stage and gate IDs did not change. S7 verification runs across stages 3 to 5, so netlist freeze (G7) comes before verification complete (G6). The [plan](docs/PLAN.md#main-stages-and-open-source-tools) lists what each stage defers to the commercial track.

## How the plugin works

| Plugin part | Maps to | Count |
| --- | --- | --- |
| Slash commands (`/npu:*`) | One per sub-stage, plus utilities such as `/npu:stage` and `/npu:firmware` | 35 |
| Subagents | One per team role, plus a gate reviewer and a research librarian | 29 |
| Skills | Repeatable engineering tasks, auto-loaded by file path where it fits | 83 |
| Hooks | Gate enforcement, freeze and NDA guards, lint, tests, evidence checks | 18 |
| MCP servers | EDA tools, trackers, literature and documents | 14 existing + 4 custom |

The design principles are:

- **Gate-driven.** No stage starts until the previous gate passes. Frozen artifacts change only through an ECO ticket.
- **Traceable.** Every requirement has an ID that links architecture, RTL, tests, coverage and silicon results.
- **Proven by bits.** A Python golden model is the reference, and RTL, gate-level simulation and silicon must match it exactly.
- **Open-source first, commercial later.** Every stage runs on open tools and an open PDK. Synopsys, Cadence and Siemens adapters wait for the deferred track.
- **Human approval where it counts.** Tapeout readiness (G8) always needs an approver, and so will production release (G12) when the deferred track starts.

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

| Phase | Main stages | Scope | Exit |
| --- | --- | --- | --- |
| 1 | 1 | Skeleton and front office (S0 to S3) | Strawman spec passes G2 |
| 2 | 2 | Architecture and golden model (S4) | G3 on a 1B-class language model |
| 3 | 3 and 5 | Front-end loop (S5 to S7) | Reference design meets G6 coverage in CI |
| 4 | 4 and 6 | Back end on an open PDK (S8 to S12) | Reference tile passes G8 and goes to a shuttle |
| 5 | 7 | Post-silicon, firmware and documentation (S13 to S15) | G10 on returned shuttle silicon |
| 6 | Deferred | Commercial production: commercial PDK, vendor adapters, qualification | One stage runs end to end on a commercial tool; G11 and G12 become reachable |

The first real deadline is the Tiny Tapeout TTIHP27a shuttle, which closes on 8 March 2027.

## Open decisions

- [ ] Segment: edge module, client SoC IP or datacenter (default: edge and client)
- [ ] Plugin name and command namespace (suggested: `npu`)
- [ ] Pilot PDK and shuttle (suggested: IHP SG13G2 through Tiny Tapeout)
- [ ] Pilot tile size and number of shuttle slots
- [ ] Tracking: Linear, or local markdown with the same templates
- [ ] Default mode for each gate (auto, review or approve)
- [ ] Automotive profile on or off
- [ ] Deferred track: which vendor's adapter comes first

## Documentation

- [docs/PLAN.md](docs/PLAN.md): target chip and pilot tile, stage map, main stages and open-source tools, teams and RACI, exit checks, subagents, skills, commands, hooks, MCP servers, layout, roadmap, risks and sources
- [docs/research/README.md](docs/research/README.md): the evidence behind the plan, grouped by topic

## License

Apache License 2.0. See [LICENSE](LICENSE).
