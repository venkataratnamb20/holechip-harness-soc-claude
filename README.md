# holechip-harness-soc-claude

Harness to design SOC using Claude.

This is a plugin (`npu`) for Claude Code, the Claude app, Codex, Cursor and Antigravity that takes an NLP inference NPU (transformer and LLM workloads), or another SoC, from concept to silicon. The flow runs as seven main stages on open-source tools, from product research through RTL, PnR, GDS release and post-silicon validation. The seven stages group all 17 sub-stages (S0 to S16) and 13 gate reviews (G0 to G12). Commercial production is a deferred track that keeps its place in the plan.

![Seven main stages carry all 17 sub-stages; commercial production waits](docs/images/stage-map.png)

## Status

**Main stages 1 and 2 are built.** Phase 1, product research (S0–S3, gates G0–G2), covers harness setup, ideation, market sizing, workloads, cost and business case, competitor analysis, requirements and the target spec sheet. Phase 2, architecture and plan (S4–S5, gates G3–G4), surveys the state of the art, selects an architecture against the frozen specification, proves it with a performance model and a bit-exact golden model, and plans the micro-architecture. Main stages 3–7 are planned in [PLAN.md](docs/PLAN.md) and not built yet.

- Phase 1 interfaces: [docs/dev/phase1-contract.md](docs/dev/phase1-contract.md)
- Phase 2 interfaces: [docs/dev/phase2-contract.md](docs/dev/phase2-contract.md)
- Evaluation reports: [Phase 1](evals/reports/phase1/report.md), [Phase 2](evals/reports/phase2/report.md)
- Five example projects and their quality scores: [examples/](examples/README.md), [examples-quality.md](evals/reports/phase1/examples-quality.md)

## Install

**Claude Code** (terminal, desktop Code tab, IDE extensions): run these in a Claude Code session. The marketplace is named `holechip` and the plugin `npu`.

```text
/plugin marketplace add venkataratnamb20/holechip-harness-soc-claude
/plugin install npu@holechip
```

From a shell: `claude plugin marketplace add venkataratnamb20/holechip-harness-soc-claude`, then `claude plugin install npu@holechip`.

**Claude app and claude.ai (chat and Cowork)**: Customize > Plugins > Personal plugins > + > Add marketplace > Add from a repository, enter `venkataratnamb20/holechip-harness-soc-claude`, then install `npu`. Chat loads the skills and command skills; agents and hooks load in Cowork and Claude Code only.

**The CLIs anywhere** (`npu-state`, `npu-gate`, `npu-trace`, `npu-guard`, `npu-source`, `npu-perf`, `npu-lint`): Claude Code puts the plugin's `scripts/cli/` on PATH through a SessionStart hook. Any other tool or shell can install them with

```bash
pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude
```

**Codex**: add the marketplace, then install `npu` from the `holechip` marketplace in Codex's `/plugins` list. Codex loads the skills and the hooks in `hooks/codex-hooks.json` (context at session start, the freeze guard on `Bash` and `apply_patch`, the exit check).

```bash
codex plugin marketplace add venkataratnamb20/holechip-harness-soc-claude
```

**Cursor**: the repository carries a Cursor plugin manifest (`.cursor-plugin/plugin.json`: skills, agents, `rules/`, `hooks/cursor-hooks.json`). To install into a project without a marketplace, run the installer from a clone (below) with `--target cursor`. It copies the skills as `npu-<skill>` into `.cursor/skills/`, the always-on rule into `.cursor/rules/`, and merges the freeze guard into `.cursor/hooks.json`.

**Antigravity (experimental)**: `agy plugin install https://github.com/venkataratnamb20/holechip-harness-soc-claude`. Without `agy`, the installer copies the skills into the project's `.agents/skills/` (or `~/.gemini/config/skills/` with `--scope user`). The Antigravity hooks need the CLIs on PATH.

**All tools from a clone** (like ECC's installer): `install.sh` (macOS, Linux) and `install.ps1` (Windows) install the CLIs with pipx or pip, then each tool. `--dry-run` prints the plan without changing anything.

```bash
git clone https://github.com/venkataratnamb20/holechip-harness-soc-claude
cd holechip-harness-soc-claude
./install.sh --target all --project-dir ~/chips/my-npu --dry-run      # then again without --dry-run
```

| Tool | Manifest | Skills | Commands | Subagents | Hooks | MCP servers | Rules |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Claude Code | `.claude-plugin/` | yes | `/npu:*` | yes | `hooks/hooks.json` | `.mcp.json` | `CLAUDE.md` in the project |
| Claude app, claude.ai | `.claude-plugin/` | yes | `/npu:*` | Cowork only | Cowork only | Cowork on your computer | `CLAUDE.md` in the project |
| Codex | `.codex-plugin/`, `.agents/plugins/` | yes | `/skills` or a `$` mention | — | `hooks/codex-hooks.json` | `.codex-plugin/mcp.json` (CLIs on PATH) | `AGENTS.md` in the project |
| Cursor | `.cursor-plugin/` or the installer | yes (`npu-<skill>`) | `/npu-<skill>` | plugin only | `hooks/cursor-hooks.json` (lint reports as context; Cursor cannot block after a write) | `.cursor-plugin/mcp.json` (CLIs on PATH) | `rules/npu-harness.mdc`, `AGENTS.md` |
| Antigravity | `.antigravity-plugin/` or the installer | yes | ask for the skill | — | experimental | add `npu-source mcp` and `npu-perf mcp` by hand | `AGENTS.md` in the project |

Outside Claude Code the command skills keep `disable-model-invocation: true`, so the agent runs them only when you invoke them: `/npu-init` in Cursor, `/skills` or `$` in Codex, or by name where the tool has no skill menu. `/npu:init` writes an `AGENTS.md` next to `CLAUDE.md` so Codex, Cursor and Antigravity read the project rules. The freeze guard answers each tool in its own hook format; Codex cannot ask the user yet, so a command that needs approval is denied there with instructions to ask. The gate checks (`npu-gate check`, `npu-gate ci`) catch a frozen file changed by any tool.

The hooks and CLIs need Python 3.11 or later; they use the standard library only. The plugin has no top-level `bin/` folder on purpose: claude.ai and Cowork refuse a plugin that has one.

## Quick start

```text
/npu:init                                                        # S0: asks segment, PDK, tile, tracker, automotive, EDA vendor; then /npu:gate G0
/npu:concept                                                     # S1: ideas, market, workloads, NRE, business case, MRD
/npu:compete                                                     # S2: competitors, benchmarks, scorecard
/npu:gate G1                                                     # concept approval
/npu:requirements                                                # S3: PRD, SRS, PPA budget, power states, interfaces, target spec sheet
/npu:gate G2                                                     # spec freeze
/npu:arch                                                        # S4: SOTA survey, workloads, candidates and selection, perf model, golden model, ISA, architecture spec
/npu:gate G3                                                     # architecture review
/npu:uarch                                                       # S5: micro-architecture, registers, clocks and CDC, power intent, block budgets, DV/DFT/PD plans
/npu:gate G4                                                     # micro-architecture review
```

`/npu:stage 1` and `/npu:stage 2` run the same sequences and stop at each gate. `/npu:arch-research` runs or refreshes the state-of-the-art survey on its own. `/npu:status`, `/npu:next`, `/npu:trace`, `/npu:risk`, `/npu:research`, `/npu:sources`, `/npu:review` and `/npu:doctor` are utilities. For a retrospective or non-commercial project, `/npu:init` also takes `--as-of YYYY-MM-DD`, `--pilot fpga|none|commercial-shuttle` and `--business-model open-source|academic|internal`.

## What Phase 1 contains

| Part | Count | Where |
| --- | --- | --- |
| Command skills (`/npu:*`, user-invoked only) | 14 | `skills/{init,concept,compete,requirements,stage,status,next,gate,trace,risk,research,sources,review,doctor}` |
| Capability skills | 24 | `skills/<name>/` with templates, references and scripts |
| Subagents | 8 | `agents/` (cad-engineer, product-manager, competitive-analyst, requirements-engineer, chief-architect, program-manager, gate-reviewer, research-librarian) |
| Hooks | 6 | `hooks/hooks.json`: state context, freeze guard for Write/Edit and Bash, table validation, stage exit check, state-change notice |
| CLIs | 5 | `scripts/cli/npu-state`, `npu-gate`, `npu-guard`, `npu-trace`, `npu-source` (library in `lib/npu_harness/`; also `pip install`-able) |
| MCP server | 1 | `sources` (`npu-source mcp`): fetch, add, read, find, list and check the source pack |
| Gate definitions | G0–G2 | `config/gates.toml` (G3–G4 come with Phase 2; G5–G12 are stubs and are refused) |

## What Phase 2 adds

Main stage 2 chooses the architecture from the state of the art and proves that it meets the frozen specification before any RTL is written.

| Part | Count | Where |
| --- | --- | --- |
| Command skills | 3 | `/npu:arch` (S4), `/npu:uarch` (S5), `/npu:arch-research` (survey on its own) |
| Capability skills | 22 | Research and selection: `architecture-research`, `architecture-selection`. Modelling: `transformer-workload-analysis`, `roofline-analysis`, `design-space-exploration`, `dataflow-and-array-sizing`, `memory-hierarchy-sizing`, `noc-and-interconnect`. Numerics: `numerics-quantization`, `nonlinear-ops-engine`, `python-golden-model`, `test-vector-generation`. Specs: `npu-isa-design`, `architecture-spec-writer`. S5: `microarch-spec-writer`, `register-map`, `clock-reset-cdc`, `low-power-upf`, `block-budget`, `verification-plan`, `dft-architecture`, `physical-design-plan` |
| Subagents | 8 new, 1 extended | `architecture-researcher`, `performance-modeler`, `ml-numerics-engineer`, `compiler-engineer`, `rtl-designer`, `dv-engineer`, `dft-engineer`, `physical-design-engineer`; `chief-architect` now leads S4 and selects the architecture |
| Hooks | 2 new | `npu-lint --hook` after every write (golden-model ruff and pytest, HDL lint, UPF, SystemRDL, perf inputs); `npu-lint --evidence-hook` on SubagentStop (a report that states numbers without a source, run ID or trace ID is sent back) |
| CLIs | 2 new | `npu-perf` (workload, sweep, kpi, golden, import, runs, check, show), `npu-lint`; `npu-trace allocation` maps requirements to blocks, KPIs and verification items |
| MCP server | 1 new | `perfmodel` (`npu-perf mcp`): the performance model and the golden-model runner as tools |
| Gate definitions | G3, G4 | 19 checks at G3 (survey, selection, workloads, roofline, design space, KPIs with margin at the frozen operating point, numerics, golden model and its coverage at production sizes, ISA and its golden functions, architecture spec, fresh runs from the current engine, allocation) and 14 at G4 (sub-blocks and connected ports with sign-offs, register map, clocks and CDC between blocks, power intent and UPF against the power states, block budgets and die fit, verification including analysis rows, DFT and PD plans) |

How S4 picks an architecture:

1. **Survey.** `architecture-researcher` surveys published, open-source and shipping NPUs and accelerators into a Reference-architecture table and a Technique table (`sota-survey.md`), every source pinned in the project's source pack and dated no later than the project's as-of date.
2. **Workloads.** `npu-perf workload` turns the frozen workload catalogue into operations, bytes and arithmetic intensity per operator, for prefill and decode.
3. **Candidates and selection.** At least three candidates built from the surveyed references and techniques are mapped to design points, modelled with `npu-perf sweep` (roofline, area, power) and scored in a weighted matrix whose criteria cite requirement IDs. The winner is recorded in an ADR.
4. **Proof.** At the selected design point, every KPI must pass with the G3 margin (10 % by default) at prefill and decode (`npu-perf kpi`), and golden model v1, a bit-exact integer package copied from the template, must pass its tests and stay inside its error bounds (`npu-perf golden`). Every number the documents take from the model cites a content-addressed run (`RUN-…`), and a run whose inputs changed is stale and fails G3.

The design principles are:

- **Gate-driven.** No stage starts until its entry gate passes. Gate records, project state and gate settings change only through the CLIs, and recording a gate decision asks the user.
- **Frozen means frozen.** G1 to G4 freeze their documents (G3 also freezes `perf/` and the golden model in `model/`). Edits need an approved ECO; frozen files are hashed so changes made outside the tools are caught.
- **Traceable.** Every requirement has an ID that links market need → product requirement → system requirement → spec-sheet row.
- **Evidence first.** Every number carries a source `[S#]` or assumption `[A#]` tag, and datasheets are downloaded into the project's source pack and cited by page.
- **Open-source first, commercial later.** Every stage runs on open tools and an open PDK.

## The seven main stages

| Main stage | Sub-stages and gates | Open-source tools |
| --- | --- | --- |
| 1. Product research (built) | S0 setup (G0), S1 concept, S2 competitors (G1), S3 requirements (G2) | Claude Code, this plugin's CLIs, MLPerf workloads, requirements in markdown tables |
| 2. Architecture and plan (built) | S4 architecture (G3), S5 micro-architecture (G4) | The plugin's analytical model (`npu-perf`) and golden-model template; external results from Timeloop/Accelergy, ZigZag, SCALE-Sim v3, LLMCompass or ONNXim recorded with `npu-perf import`; PeakRDL for the SystemRDL the register-map script writes |
| 3. Design | S6 RTL (G5), S8 DFT; S7 verification starts | Verilator lint, Verible, svlint, pyslang, Yosys, Fault, cocotb |
| 4. Layout, PnR etc. | S9 synthesis and LEC (G7), S10 PnR, S11 signoff | Yosys and ABC, EQY, LibreLane 3 or OpenROAD-flow-scripts, OpenSTA, OpenROAD PSM, KLayout, Magic, Netgen |
| 5. Test and verification | S7 closes (G6) | cocotb, pyuvm and cocotb-coverage on Verilator or Icarus, SymbiYosys, EQY, nextpnr on Lattice ECP5 or iCE40 |
| 6. Release with GDS | G8 tapeout readiness (approve), S12 tapeout | KLayout checks and export, shuttle precheck, SHA-256 checksum, Tiny Tapeout or Europractice IHP |
| 7. Post-silicon validation | S13 board and firmware (G9), S14 bring-up and validation (G10), S15 characterization | KiCad 9, RISC-V GCC or LLVM, OpenOCD, sigrok and PulseView, PyVISA and pytest |
| Deferred commercial track | S15 qualification (G11), S16 production ramp (G12) | Starts after pilot silicon passes G10 |

## Datasheets and references

Competitor, benchmark and requirement numbers come from documents. `npu-source` keeps them in the project's source pack, `docs/research/sources/`:

```bash
npu-source fetch https://vendor.example/ds/part.pdf --title "Vendor Part datasheet"   # download, store, extract the text
npu-source add ~/Downloads/part.pdf --url https://vendor.example/ds/part.pdf          # a file saved from a browser
npu-source find "NETD|supply current" -i       # where a value is: source, page, line
npu-source text part --pages 4-6               # read those pages
npu-source check                               # every file present and unchanged
```

The same operations are MCP tools from the plugin's `sources` server (`npu-source mcp`, standard library only), so an agent can download and read PDFs without shell access: `fetch`, `add`, `read`, `find`, `list` and `check`, named `mcp__plugin_npu_sources__<tool>` in Claude Code. `/npu:sources` plans the key documents for the current stage, downloads them and lists any a site refused; the `pdf-reading` skill tells any agent how to find a value, read its page with its conditions and cite it.

The plugin manifests start the server for Claude Code, Codex and Cursor. Where a tool gets the skills from the installer instead (or in Antigravity), add the server to that tool's MCP settings, with the CLIs on PATH:

```json
{ "mcpServers": { "sources": { "command": "npu-source", "args": ["mcp"] } } }
```

It reads PDFs with the Python standard library, including encrypted files that open without a password, so nothing has to be installed. It warns about scanned pages and fonts without a character map. `sources.toml` (URL, date, SHA-256) is committed; the vendor files are not. When a vendor site refuses the download, the agents name the document so you can save it from a browser and run `npu-source add`. The [source-pack guide](skills/datasheet-mining/references/source-pack.md) has the details, and the [PDF evaluation](evals/reports/pdf-extraction/report.md) compares the reader with poppler's pdftotext on 18 real datasheets (mean token recall 0.989, number recall 0.978).

## Evaluation

Phase 1 was tested on six open-source designs, four NPUs and two SoCs: NVDLA (nv_small), Gemmini, Coral NPU, VTA, OpenTitan Earl Grey and Croc. Each run took a blind concept brief through S0–S3 and G0–G2, and its target spec sheet was compared with what the real project built. An independent audit tested the CLIs and hooks adversarially. Findings from both fed a fix round across every skill, command, CLI and hook. The [evaluation report](evals/reports/phase1/report.md) has the results; [evals/README.md](evals/README.md) explains the corpus, runs and reports.

Update 1 added five [example projects](examples/README.md), each a minimum viable version of a product class on the market: an edge LLM M.2 module, a client PC NPU IP, an automotive ADAS vision SoC, a secure IoT MCU and a smart-camera SoC. Each was built blind to a market quality bar drawn from real datasheets, then scored by an independent reviewer. All five pass G0–G2 and score 87–94 out of 100. The [example quality report](evals/reports/phase1/examples-quality.md) gives the results and the remaining weaknesses; the defects the examples found fed a second fix round.

Phase 2 was tested on the five example projects. Fresh agents took each one through S4 and S5 from the skill files alone.

Independent architecture reviews of all five (round 1, plugin 0.5.0) then failed every project on judgement items that the automated checks had passed, at a mean of 22.4 of 40. Their 16 harness defects shaped 0.6.0: stricter G3 and G4 checks, a per-operator performance engine, and golden-model coverage at production sizes.

Every example was then reworked, and it passes the 19 G3 and 14 G4 checks. Fresh reviewers (round 2) raised the mean to 26.8 of 40. No project is ready to record G3 yet; the common remaining blocker is accuracy evidence for the chosen quantisation. The examples' gates stay unrecorded.

Details are in the [Phase 2 report](evals/reports/phase2/report.md) and the [round-2 summary](evals/reports/phase2/architecture-review/round2/README.md).

Update 2 (0.4.0) made datasheets readable and citable without installing anything. The built-in PDF reader matches poppler's pdftotext on 18 real datasheets (714 pages) with mean token recall 0.989 and number recall 0.978. The `sources` MCP server passes a session driven by the official MCP Python SDK, including a live download from GitHub. `evals/plugin/` holds a `claude plugin eval` suite for the command and skills. The [PDF and source-pack report](evals/reports/pdf-extraction/report.md) has the details.

## Development

```bash
python3 -m pytest -q --cov=lib/npu_harness --cov=skills --cov=evals --cov=scripts --cov-branch
ruff check . && ruff format --check .
claude plugin validate --strict .
python3 scripts/plugin_health.py
python3 evals/aggregate_phase1.py --runs evals/runs/round2 --out evals/reports/phase1/summary-round2.md
```

Python follows the project rules: functional style, Google docstrings, tests first, property-based tests with Hypothesis, 100% line and branch coverage. [tests/README.md](tests/README.md) explains how the suite is organised.

## Repository layout

```text
holechip-harness-soc-claude/
├── .claude-plugin/        # plugin.json (name: npu), marketplace.json (holechip)
├── .codex-plugin/         # Codex manifest
├── .agents/plugins/       # Codex marketplace (holechip)
├── .cursor-plugin/        # Cursor manifest
├── .antigravity-plugin/   # Antigravity manifest and hooks (experimental)
├── AGENTS.md              # instructions for agents working on this repository
├── install.sh install.ps1 # installers for every tool (scripts/install.py)
├── agents/                # 16 subagents (8 Phase 1, 8 Phase 2)
├── skills/                # 17 command skills + 46 capability skills (one source for every tool)
├── rules/npu-harness.mdc  # always-on rule for Cursor and Antigravity
├── hooks/                 # hooks.json (Claude Code), codex-hooks.json, cursor-hooks.json
├── lib/npu_harness/       # shared library (stdlib only); setup.py + pyproject.toml make it pip-installable
├── config/gates.toml      # gate definitions
├── schemas/               # JSON Schemas for state, gate records and table rows
├── evals/                 # see evals/README.md
│   ├── socs/              # eval corpus: blind briefs and ground truth
│   ├── runs/round1/       # six eval projects on the plugin as first built
│   ├── runs/round2/       # two eval projects on the updated plugin
│   ├── reports/phase1/    # report, audit, round summaries, example quality and findings
│   ├── reports/pdf-extraction/  # PDF reader against pdftotext on real datasheets
│   ├── pdf_extraction.py  # that comparison
│   ├── score_phase1.py
│   ├── aggregate_phase1.py
│   └── score_quality.py   # example quality scorer
├── examples/              # five example projects; see examples/README.md
├── .mcp.json             # the sources and perfmodel MCP servers for Claude Code (Codex and Cursor: .codex-plugin/, .cursor-plugin/)
├── scripts/cli/           # npu-state, npu-gate, npu-guard, npu-trace, npu-source, npu-perf, npu-lint (put on PATH by a SessionStart hook)
├── scripts/plugin_health.py  # plugin self-check, incl. every tool's manifest and version
├── scripts/install.py     # multi-tool installer
├── tests/                 # see tests/README.md
│   ├── unit/              # library modules
│   ├── guard/             # freeze guard and Bash guard, incl. the bypass table
│   ├── cli/               # the seven CLIs and both MCP servers in process
│   ├── integration/       # CLI launchers, hook JSON, MCP sessions, full Phase 1 flow
│   ├── plugin/            # plugin self-check, packaging, installer
│   ├── skills/            # skill scripts and skill files
│   ├── evals/             # scorer and aggregator
│   └── fixtures/          # a valid and a defective Phase 1 project
└── docs/                  # PLAN.md, Phase 1 and Phase 2 contracts, research, images
```

## Project decisions

These used to be open decisions; they are now settled. `/npu:init` asks each one with options and records the answer in `.npu/state.json`. A flag answers it up front, and `npu-state set` can change it until G1 passes. The full table is in [docs/PLAN.md](docs/PLAN.md#risks-and-open-decisions).

| Decision | Default |
| --- | --- |
| Segment (edge, client, datacenter, embedded) | edge |
| Pilot PDK and shuttle (any open PDK) | sky130 through Tiny Tapeout |
| Pilot tile size and slots | estimated from the SoC; a fixed size gets fit options |
| Tracking (markdown, Linear, GitHub Issues) | markdown |
| Gate mode | auto |
| Automotive profile (ISO 26262, AEC-Q100) | off |
| Deferred commercial vendor (Synopsys, Cadence, Siemens EDA) | asked and confirmed at init |
| CI | GitHub Actions, modelled on the Tiny Tapeout template |

## Documentation

- [docs/PLAN.md](docs/PLAN.md): the full harness plan for all seven stages
- [docs/dev/phase1-contract.md](docs/dev/phase1-contract.md): Phase 1 paths, IDs, tables, CLIs and gates
- [docs/dev/phase2-contract.md](docs/dev/phase2-contract.md): Phase 2 paths, IDs, tables, run records, perf inputs, CLIs, MCP server, hooks and gates
- [AGENTS.md](AGENTS.md): working on this repository with any agent
- [CHANGELOG.md](CHANGELOG.md): what changed in each version
- [docs/research/README.md](docs/research/README.md): the evidence behind the plan

## License

Apache License 2.0. See [LICENSE](LICENSE).
