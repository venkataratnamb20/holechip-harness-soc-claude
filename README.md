# holechip-harness-soc-claude

Harness to design SOC using Claude.

This is a plugin (`soc`) for Claude Code, the Claude app, Codex, Cursor and Antigravity that takes an NLP inference NPU (transformer and LLM workloads), or another SoC, from concept to silicon. The flow runs as seven main stages on open-source tools, from product research through RTL, PnR, GDS release and post-silicon validation. The seven stages group all 17 sub-stages (S0 to S16) and 13 gate reviews (G0 to G12). Commercial production is a deferred track that keeps its place in the plan.

![Seven main stages carry all 17 sub-stages; commercial production waits](docs/images/stage-map.png)

## Status

**Main stages 1 to 3 are built.** Phase 1, product research (S0–S3, gates G0–G2), covers harness setup, ideation, market sizing, workloads, cost and business case, competitor analysis, requirements and the target spec sheet. Phase 2, architecture and plan (S4–S5, gates G3–G4), surveys the state of the art, selects an architecture against the frozen specification, proves it with a performance model and a bit-exact golden model, and plans the micro-architecture. Phase 3, design (S6–S8, gate G5), writes the RTL from the frozen micro-architecture on open-source EDA tools, builds an open-shuttle pilot as a Tiny Tapeout tile, tests the RTL bit-exactly against the golden model, makes it scan-ready and freezes it; S7 verification starts here and closes at G6. Main stages 4–7 are planned in [PLAN.md](docs/PLAN.md) and not built yet.

- Phase 1 interfaces: [docs/dev/phase1-contract.md](docs/dev/phase1-contract.md)
- Phase 2 interfaces: [docs/dev/phase2-contract.md](docs/dev/phase2-contract.md)
- Phase 3 interfaces: [docs/dev/phase3-contract.md](docs/dev/phase3-contract.md)
- Evaluation reports: [Phase 1](evals/reports/phase1/report.md), [Phase 2](evals/reports/phase2/report.md)
- Five example projects and their quality scores: [examples/](examples/README.md), [examples-quality.md](evals/reports/phase1/examples-quality.md)

## Install

**Claude Code** (terminal, desktop Code tab, IDE extensions): run these in a Claude Code session. The marketplace is named `holechip` and the plugin `soc`.

```text
/plugin marketplace add venkataratnamb20/holechip-harness-soc-claude
/plugin install soc@holechip
```

From a shell: `claude plugin marketplace add venkataratnamb20/holechip-harness-soc-claude`, then `claude plugin install soc@holechip`.

**Claude app and claude.ai (chat and Cowork)**: Customize > Plugins > Personal plugins > + > Add marketplace > Add from a repository, enter `venkataratnamb20/holechip-harness-soc-claude`, then install `npu`. Chat loads the skills and command skills; agents and hooks load in Cowork and Claude Code only.

**The CLIs anywhere** (`npu-state`, `npu-gate`, `npu-trace`, `npu-guard`, `npu-source`, `npu-perf`, `npu-lint`, `npu-eda`): Claude Code puts the plugin's `scripts/cli/` on PATH through a SessionStart hook. Any other tool or shell can install them with

```bash
pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude
```

**Codex**: add the marketplace, then install `npu` from the `holechip` marketplace in Codex's `/plugins` list. Codex loads the skills and the hooks in `hooks/codex-hooks.json` (context at session start, the freeze guard on `Bash` and `apply_patch`, the exit check).

```bash
codex plugin marketplace add venkataratnamb20/holechip-harness-soc-claude
```

**Cursor**: the repository carries a Cursor plugin manifest (`.cursor-plugin/plugin.json`: skills, agents, `rules/`, `hooks/cursor-hooks.json`). To install into a project without a marketplace, run the installer from a clone (below) with `--target cursor`. It copies the skills as `soc-<skill>` into `.cursor/skills/`, the always-on rule into `.cursor/rules/`, and merges the freeze guard into `.cursor/hooks.json`.

**Antigravity (experimental)**: `agy plugin install https://github.com/venkataratnamb20/holechip-harness-soc-claude`. Without `agy`, the installer copies the skills into the project's `.agents/skills/` (or `~/.gemini/config/skills/` with `--scope user`). The Antigravity hooks need the CLIs on PATH.

**All tools from a clone** (like ECC's installer): `install.sh` (macOS, Linux) and `install.ps1` (Windows) install the CLIs with pipx or pip, then each tool. `--dry-run` prints the plan without changing anything.

```bash
git clone https://github.com/venkataratnamb20/holechip-harness-soc-claude
cd holechip-harness-soc-claude
./install.sh --target all --project-dir ~/chips/my-npu --dry-run      # then again without --dry-run
```

| Tool | Manifest | Skills | Commands | Subagents | Hooks | MCP servers | Rules |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Claude Code | `.claude-plugin/` | yes | `/soc:*` | yes | `hooks/hooks.json` | `.mcp.json` | `CLAUDE.md` in the project |
| Claude app, claude.ai | `.claude-plugin/` | yes | `/soc:*` | Cowork only | Cowork only | Cowork on your computer | `CLAUDE.md` in the project |
| Codex | `.codex-plugin/`, `.agents/plugins/` | yes | `/skills` or a `$` mention | — | `hooks/codex-hooks.json` | `.codex-plugin/mcp.json` (CLIs on PATH) | `AGENTS.md` in the project |
| Cursor | `.cursor-plugin/` or the installer | yes (`soc-<skill>`) | `/soc-<skill>` | plugin only | `hooks/cursor-hooks.json` (lint reports as context; Cursor cannot block after a write) | `.cursor-plugin/mcp.json` (CLIs on PATH) | `rules/npu-harness.mdc`, `AGENTS.md` |
| Antigravity | `.antigravity-plugin/` or the installer | yes | ask for the skill | — | experimental | add `npu-source mcp`, `npu-perf mcp` and `npu-eda mcp` by hand | `AGENTS.md` in the project |

Outside Claude Code the command skills keep `disable-model-invocation: true`, so the agent runs them only when you invoke them: `/soc-init` in Cursor, `/skills` or `$` in Codex, or by name where the tool has no skill menu. `/soc:init` writes an `AGENTS.md` next to `CLAUDE.md` so Codex, Cursor and Antigravity read the project rules. The freeze guard answers each tool in its own hook format; Codex cannot ask the user yet, so a command that needs approval is denied there with instructions to ask. The gate checks (`npu-gate check`, `npu-gate ci`) catch a frozen file changed by any tool.

The hooks and CLIs need Python 3.11 or later; they use the standard library only. Main stage 3 also needs the open-source EDA tools on PATH, in `$NPU_EDA_HOME/bin` or under `[tools] home` of the project's `eda/config.toml`: Yosys, cocotb and Icarus Verilog or Verilator are required, SymbiYosys and EQY recommended, Verible and nextpnr optional. The [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build) provides all but Verible, and `npu-eda doctor` reports what is found. The plugin has no top-level `bin/` folder on purpose: claude.ai and Cowork refuse a plugin that has one.

## Quick start

```text
/soc:init                                                        # S0: asks segment, PDK, tile, tracker, automotive, EDA vendor; then /soc:gate G0
/soc:concept                                                     # S1: ideas, market, workloads, NRE, business case, MRD
/soc:compete                                                     # S2: competitors, benchmarks, scorecard
/soc:gate G1                                                     # concept approval
/soc:requirements                                                # S3: PRD, SRS, PPA budget, power states, interfaces, target spec sheet
/soc:gate G2                                                     # spec freeze
/soc:arch                                                        # S4: SOTA survey, workloads, candidates and selection, perf model, golden model, ISA, architecture spec
/soc:gate G3                                                     # architecture review
/soc:uarch                                                       # S5: micro-architecture, registers, clocks and CDC, power intent, block budgets, DV/DFT/PD plans
/soc:gate G4                                                     # micro-architecture review
/soc:rtl                                                         # S6: Tiny Tapeout tile, register RTL, RTL, IP, CDC review, SDC, lint, S6 tests, quick synthesis
/soc:verify                                                      # S7 (starts here, closes at G6): cocotb tests, bit-exact golden compare, formal with --formal
/soc:dft                                                         # S8: scan-ready RTL, test access, the DFT plan implemented or deferred
/soc:gate G5                                                     # RTL freeze
```

`/soc:stage 1`, `/soc:stage 2` and `/soc:stage 3` run the same sequences and stop at each gate. `/soc:arch-research` runs or refreshes the state-of-the-art survey on its own. `/soc:status`, `/soc:next`, `/soc:trace`, `/soc:risk`, `/soc:research`, `/soc:sources`, `/soc:review` and `/soc:doctor` are utilities. For a retrospective or non-commercial project, `/soc:init` also takes `--as-of YYYY-MM-DD`, `--pilot fpga|none|commercial-shuttle` and `--business-model open-source|academic|internal`.

## What Phase 1 contains

| Part | Count | Where |
| --- | --- | --- |
| Command skills (`/soc:*`, user-invoked only) | 14 | `skills/{init,concept,compete,requirements,stage,status,next,gate,trace,risk,research,sources,review,doctor}` |
| Capability skills | 24 | `skills/<name>/` with templates, references and scripts |
| Subagents | 8 | `agents/` (cad-engineer, product-manager, competitive-analyst, requirements-engineer, chief-architect, program-manager, gate-reviewer, research-librarian) |
| Hooks | 6 | `hooks/hooks.json`: state context, freeze guard for Write/Edit and Bash, table validation, stage exit check, state-change notice |
| CLIs | 5 | `scripts/cli/npu-state`, `npu-gate`, `npu-guard`, `npu-trace`, `npu-source` (library in `lib/npu_harness/`; also `pip install`-able) |
| MCP server | 1 | `sources` (`npu-source mcp`): fetch, add, read, find, list and check the source pack |
| Gate definitions | G0–G2 | `config/gates.toml` (G3–G4 come with Phase 2 and G5 with Phase 3; G6–G12 are stubs and are refused) |

## What Phase 2 adds

Main stage 2 chooses the architecture from the state of the art and proves that it meets the frozen specification before any RTL is written.

| Part | Count | Where |
| --- | --- | --- |
| Command skills | 3 | `/soc:arch` (S4), `/soc:uarch` (S5), `/soc:arch-research` (survey on its own) |
| Capability skills | 22 | Research and selection: `architecture-research`, `architecture-selection`. Modelling: `transformer-workload-analysis`, `roofline-analysis`, `design-space-exploration`, `dataflow-and-array-sizing`, `memory-hierarchy-sizing`, `noc-and-interconnect`. Numerics: `numerics-quantization`, `nonlinear-ops-engine`, `python-golden-model`, `test-vector-generation`. Specs: `npu-isa-design`, `architecture-spec-writer`. S5: `microarch-spec-writer`, `register-map`, `clock-reset-cdc`, `low-power-upf`, `block-budget`, `verification-plan`, `dft-architecture`, `physical-design-plan` |
| Subagents | 8 new, 1 extended | `architecture-researcher`, `performance-modeler`, `ml-numerics-engineer`, `compiler-engineer`, `rtl-designer`, `dv-engineer`, `dft-engineer`, `physical-design-engineer`; `chief-architect` now leads S4 and selects the architecture |
| Hooks | 2 new | `npu-lint --hook` after every write (golden-model ruff and pytest, HDL lint, UPF, SystemRDL, perf inputs); `npu-lint --evidence-hook` on SubagentStop (a report that states numbers without a source, run ID or trace ID is sent back) |
| CLIs | 2 new | `npu-perf` (workload, sweep, kpi, golden, import, runs, check, show), `npu-lint`; `npu-trace allocation` maps requirements to blocks, KPIs and verification items |
| MCP server | 1 new | `perfmodel` (`npu-perf mcp`): the performance model and the golden-model runner as tools |
| Gate definitions | G3, G4 | 22 checks at G3 (survey, selection, workloads, roofline, design space, KPIs with margin at the frozen operating point, numerics with the datapath terms of every accumulating op, quantised accuracy shown per workload, golden model and its coverage at production sizes, ISA with its golden functions and their operands, architecture spec, fresh runs from the current engine, allocation, accepted decision records) and 17 at G4 (sub-blocks and connected ports with sign-offs, register map, a port or register for every command, clocks, resets and CDC between blocks, power intent, sequences and UPF against the power states, block budgets with the power-state roots, the pilot's counted cells and die fit, verification including analysis rows and the pilot's S6 rows, DFT and PD plans, accepted decision records, S5 issued after G3) |

How S4 picks an architecture:

1. **Survey.** `architecture-researcher` surveys published, open-source and shipping NPUs and accelerators into a Reference-architecture table and a Technique table (`sota-survey.md`), every source pinned in the project's source pack and dated no later than the project's as-of date.
2. **Workloads.** `npu-perf workload` turns the frozen workload catalogue into operations, bytes and arithmetic intensity per operator, for prefill and decode.
3. **Candidates and selection.** At least three candidates built from the surveyed references and techniques are mapped to design points, modelled with `npu-perf sweep` (roofline, area, power) and scored in a weighted matrix whose criteria cite requirement IDs. The winner is recorded in an ADR.
4. **Proof.** At the selected design point, every KPI must pass with the G3 margin (10 % by default) at prefill and decode (`npu-perf kpi`), and golden model v1, a bit-exact integer package copied from the template, must pass its tests and stay inside its error bounds (`npu-perf golden`). Every number the documents take from the model cites a content-addressed run (`RUN-…`), and a run whose inputs changed is stale and fails G3.

## What Phase 3 adds

Main stage 3 writes the RTL from the frozen micro-architecture and freezes it at G5, on open-source EDA tools only. A project whose pilot is an open shuttle builds the pilot as a Tiny Tapeout tile from the official template of its PDK, and G5 judges that tile; any other project is judged on its production target.

| Part | Count | Where |
| --- | --- | --- |
| Command skills | 3 | `/soc:rtl` (S6), `/soc:verify` (S7, which starts beside the RTL and closes at G6), `/soc:dft` (S8) |
| Capability skills | 14 | RTL: `sv-rtl-coding-standards`, `rtl-lint`, `waiver-management`, `ip-integration`, `cdc-implementation`, `sdc-constraints`, `synthesis-check`, `tiny-tapeout-tile`. Verification: `cocotb-testbench`, `bit-exact-compare`, `formal-sva`, `regression-triage`, `fpga-prototyping`. DFT: `dft-implementation` |
| Subagents | 2 new, 7 extended | `formal-engineer` and `security-architect`; `rtl-designer` leads S6, `dv-engineer` S7 and `dft-engineer` S8, with `compiler-engineer` (register RTL), `physical-design-engineer` (quick synthesis and tile fit), `chief-architect` (accountable for S6, approves design waivers) and `gate-reviewer` (G5 checklist) |
| Hooks | 3 new checks | The `npu-lint --hook` entry of Phase 2 gains hooks 13–15 (table below); no new hook entry |
| CLIs | 1 new | `npu-eda` (doctor, lint, sim, synth, dftcheck, tt init/check/workflows/pinout, import, runs, show, check, mcp); `regmap.py --emit-sv` writes the register RTL; `npu-state end [STAGE]` ends one of the design stages running together |
| MCP server | 1 new | `eda` (`npu-eda mcp`): tool check, lint, simulation, quick synthesis, DFT rules, the tile check and the run store as tools |
| Templates | 3 vendored | The Tiny Tapeout Verilog templates for sky130, IHP SG13G2 and GF180MCU in `skills/tiny-tapeout-tile/templates/`, each with its Apache-2.0 licence and a `NOTICE` naming the source commit |
| Gate definition | G5 | 19 checks at the RTL freeze (modules traced to blocks with sign-offs, IP licences, lint with every finding fixed or waived, valid waivers, the CDC review against the S5 crossings, SDC for every clock and port, generated registers, the Tiny Tapeout tile, quick synthesis that fits the tile with 40 % headroom, tests passing and bit-exact against the golden vectors, DFT rules and the DFT plan, fresh EDA runs) |
| Scorer and CI | 2 | `evals/score_phase3.py` scores a project out of 100; `.github/workflows/tt-examples.yaml` runs the cocotb tests of every example tile and, on demand, the Tiny Tapeout GDS action |

The hooks `npu-lint --hook` runs after a write:

| # | Files | Check |
| --- | --- | --- |
| 7 | `*.sv`, `*.svh`, `*.v` outside `rtl/` and `pilot/tt/src/` | `verilator --lint-only -Wall` and Verible on the file, when installed |
| 8 | `model/**/*.py` | ruff, then the matching golden-model tests |
| 10 | `*.upf`, `*.rdl`, `perf/**/*.toml` outside `perf/runs/` | UPF against the Power-domain table, SystemRDL structure, performance inputs |
| 13 | `rtl/**/*.{v,sv,svh}`, `pilot/tt/src/**/*.{v,sv}` | Verilator lint of the whole target that holds the file, as `npu-eda lint`, with the waivers applied; an Icarus parse when Verilator is missing |
| 14 | `constraints/sdc/*.sdc` | The file parses; `create_clock` names and periods match the Clock table; every timing exception carries a reason or a waiver |
| 15 | `pilot/tt/info.yaml`, `pilot/tt/docs/info.md` | The Tiny Tapeout precheck rules that need no other file |

`npu-lint` with no path runs the same checks on every such file of the project except the golden model, and skips simulation and formal work output (`sim_build/`, `results.xml`, `formal/<name>_<task>/`). RTL files of one target that are linted together share one Verilator run.

How S6 to S8 reach G5:

1. **Tools, tile and targets.** `npu-eda doctor` reports the tools. For an open-shuttle pilot, `npu-eda tt init --pdk sky130|ihp|gf180 --name <name>` copies the vendored template into `pilot/tt/` and adds the `pilot` target to `eda/config.toml`; a copy of `pilot/tt/` at the root of a repository is a valid Tiny Tapeout project.
2. **RTL.** `regmap.py --emit-sv` generates the register blocks from the register map, and `rtl-designer` writes each block from the frozen micro-architecture. Every lint finding is fixed or waived in `docs/design/waivers.md`, where a waiver names its tool, rule, location, an approver other than its owner and an expiry. The crossings of the S5 CDC table are reviewed against the RTL, and the SDC creates every clock, gives every port an I/O delay and every timing exception a reason.
3. **Tests.** `dv-engineer` writes cocotb tests beside the RTL that compare it bit-exactly with the golden vectors of S4 (`npu-eda sim`); `formal-engineer` adds SymbiYosys proofs where the verification plan asks for formal. S6, S7 and S8 may be active together.
4. **Synthesis and DFT.** `npu-eda synth` checks that the design has no latch and fits the tile with the G5 headroom; `npu-eda dftcheck` checks the scan rules (latches, loops, clocks, gated clocks, asynchronous resets); the S5 DFT plan is implemented or deferred with a reason.

Every tool run is a content-addressed record in `eda/runs/` (`RUN-…`), like the performance runs: a run whose inputs changed is stale and is not evidence at G5. The real layout test is the Tiny Tapeout GDS action in CI; `npu-eda tt workflows --write` writes the project's workflows and `npu-eda import` records the action's result.

The design principles are:

- **Gate-driven.** No stage starts until its entry gate passes. Gate records, project state and gate settings change only through the CLIs, and recording a gate decision asks the user.
- **Frozen means frozen.** G1 to G4 freeze their documents (G3 also freezes `perf/` and the golden model in `model/`), and G5 freezes the RTL, the tile sources, the SDC, `eda/config.toml` and the design documents except `waivers.md`. Edits need an approved ECO; frozen files are hashed so changes made outside the tools are caught.
- **Traceable.** Every requirement has an ID that links market need → product requirement → system requirement → spec-sheet row.
- **Evidence first.** Every number carries a source `[S#]` or assumption `[A#]` tag, and datasheets are downloaded into the project's source pack and cited by page.
- **Open-source first, commercial later.** Every stage runs on open tools and an open PDK.

## The seven main stages

| Main stage | Sub-stages and gates | Open-source tools |
| --- | --- | --- |
| 1. Product research (built) | S0 setup (G0), S1 concept, S2 competitors (G1), S3 requirements (G2) | Claude Code, this plugin's CLIs, MLPerf workloads, requirements in markdown tables |
| 2. Architecture and plan (built) | S4 architecture (G3), S5 micro-architecture (G4) | The plugin's analytical model (`npu-perf`) and golden-model template; external results from Timeloop/Accelergy, ZigZag, SCALE-Sim v3, LLMCompass or ONNXim recorded with `npu-perf import`; PeakRDL for the SystemRDL the register-map script writes |
| 3. Design (built) | S6 RTL (G5), S8 DFT; S7 verification starts | The plugin's `npu-eda` on Icarus Verilog, Verilator, Yosys, SymbiYosys and cocotb (Verible when present); the Tiny Tapeout templates for sky130, IHP SG13G2 and GF180MCU; LibreLane through the Tiny Tapeout GDS action in CI |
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

The same operations are MCP tools from the plugin's `sources` server (`npu-source mcp`, standard library only), so an agent can download and read PDFs without shell access: `fetch`, `add`, `read`, `find`, `list` and `check`, named `mcp__plugin_npu_sources__<tool>` in Claude Code. `/soc:sources` plans the key documents for the current stage, downloads them and lists any a site refused; the `pdf-reading` skill tells any agent how to find a value, read its page with its conditions and cite it.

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

Every example was then reworked, and it passed the 19 G3 and 14 G4 checks of 0.6.0. Fresh reviewers (round 2) raised the mean to 26.8 of 40. No project is ready to record G3 yet; the common remaining blocker is accuracy evidence for the chosen quantisation. The examples' gates stay unrecorded.

Independent gate reviews then failed G3 and G4 in all five on judgement items again, so 0.7.0 hardened both gates (22 and 17 checks) and the S4 and S5 skills. The examples fail the new checks until their documents are reworked; the [migration report](docs/dev/phase2-hardening-0.7.0.md) lists what each one lacks.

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
├── .github/workflows/     # ci.yaml (tests, plugin validation), tt-examples.yaml (the example Tiny Tapeout tiles)
├── agents/                # 18 subagents (8 Phase 1, 8 Phase 2, 2 Phase 3)
├── skills/                # 20 command skills + 60 capability skills (one source for every tool)
│   └── tiny-tapeout-tile/templates/  # vendored Tiny Tapeout templates: sky130, ihp, gf180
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
│   ├── score_phase2.py
│   ├── score_phase3.py
│   └── score_quality.py   # example quality scorer
├── examples/              # five example projects; see examples/README.md
├── .mcp.json             # the sources, perfmodel and eda MCP servers for Claude Code (Codex and Cursor: .codex-plugin/, .cursor-plugin/)
├── scripts/cli/           # npu-state, npu-gate, npu-guard, npu-trace, npu-source, npu-perf, npu-lint, npu-eda (put on PATH by a SessionStart hook)
├── scripts/plugin_health.py  # plugin self-check, incl. every tool's manifest and version
├── scripts/install.py     # multi-tool installer
├── tests/                 # see tests/README.md
│   ├── unit/              # library modules
│   ├── guard/             # freeze guard and Bash guard, incl. the bypass table
│   ├── cli/               # the eight CLIs and the three MCP servers in process
│   ├── integration/       # CLI launchers, hook JSON, MCP sessions, full Phase 1 flow
│   ├── plugin/            # plugin self-check, packaging, installer
│   ├── skills/            # skill scripts and skill files
│   ├── evals/             # scorer and aggregator
│   └── fixtures/          # a valid and a defective Phase 1 project
└── docs/                  # PLAN.md, Phase 1, Phase 2 and Phase 3 contracts, research, images
```

## Project decisions

These used to be open decisions; they are now settled. `/soc:init` asks each one with options and records the answer in `.npu/state.json`. A flag answers it up front, and `npu-state set` can change it until G1 passes. The full table is in [docs/PLAN.md](docs/PLAN.md#risks-and-open-decisions).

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
- [docs/dev/phase3-contract.md](docs/dev/phase3-contract.md): Phase 3 paths, IDs, tables, EDA runs and `eda/config.toml`, the Tiny Tapeout tile, CLIs, MCP server, hooks, the G5 gate, CI and evals
- [AGENTS.md](AGENTS.md): working on this repository with any agent
- [CHANGELOG.md](CHANGELOG.md): what changed in each version
- [docs/research/README.md](docs/research/README.md): the evidence behind the plan

## License

Apache License 2.0. See [LICENSE](LICENSE).
