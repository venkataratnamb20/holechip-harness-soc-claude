# secure-iot-mcu: SoC on the npu harness

Created 2026-12-14 by `/npu:init`. This project uses the `npu` Claude Code plugin to take this SoC from concept to silicon, or to its pilot, through gated stages. The project state in `.npu/state.json` is the source of truth for the current stage, gate results, frozen paths, change orders (ECOs) and the project settings below. Check it with `npu-state show` before you start work. Only the `npu-state` and `npu-gate` CLIs write `.npu/` files and `config/gates.toml`; the `npu-guard` hook denies Write and Edit there. While G1 is open, change a setting with `npu-state set` (for example `npu-state set --shuttle tinytapeout-sky130`), then update this section.

## Project settings

| Setting | Value | Meaning |
| --- | --- | --- |
| Product kind | SoC | Skills written for an NLP inference NPU apply their "Other SoCs" line when the product is not an NPU |
| Document ID prefix | SECUREIOTMCU | First part of every document ID (`SECUREIOTMCU-PR-MRD`); the project name upper-cased with only letters and digits |
| Segment | embedded | `edge`, `client`, `datacenter` or `embedded` (state `profile`) |
| Pilot | open-shuttle | `open-shuttle`, `fpga`, `commercial-shuttle` or `none` |
| PDK | sky130 | `sky130`, `ihp-sg13g2`, `gf180mcu`, `other` (node chosen elsewhere, see its ADR) or `none` |
| Shuttle | TTSKY27a | Chosen in S1 by the shuttle-selection skill unless set at init |
| Tile | 2x2 tiles (fixed by the product owner) | `estimate` (sized from the PPA budget in S3) or a fixed size such as `2x2` tiles or an area in mm² (fit plan and ADR required) |
| Business model | commercial | Non-commercial projects measure value by adoption or cost avoided, not unit revenue |
| Automotive | off | When on: SRS area `SAF`, spec category `Safety`, ISO 26262 and AEC-Q100 items at G2 |
| EDA vendor (deferred track) | cadence | Preference for the deferred commercial track only (Synopsys, Cadence, Siemens EDA, or undecided); nothing commercial runs in Phase 1 |
| Research as-of date | 2026-12-14 | If in the past, as-of mode: only sources dated on or before it count, and what did not exist yet is recorded as not available |
| Tracker | markdown | See "Tracker" below |
| CI | github | `github`: `.github/workflows/npu-product-research.yaml` runs `npu-gate ci` on every push and pull request |
| Flow | open | Open-source tools only in main stages 1 to 3 (Icarus, Verilator, Yosys, SymbiYosys, cocotb; LibreLane in the Tiny Tapeout CI); commercial tools wait for the deferred track |

Document prefix: `SECUREIOTMCU` (document IDs such as `SECUREIOTMCU-PR-MRD` and `SECUREIOTMCU-PRG-RISK-REGISTER`).

**Example project: preset answers.** This is one of the plugin's example projects (`examples/secure-iot-mcu/`). There was no user to answer the `/npu:init` questions, so the example's product owner preset every setting and passed it as a flag: `--profile embedded --pdk sky130 --pilot open-shuttle --shuttle TTSKY27a --tile 2x2 --tracker markdown --automotive off --ci github --eda-vendor cadence --business-model commercial --as-of 2026-12-14 --flow open`. The tile size is fixed by the product owner, so S1 and S3 must fit the pilot into 2x2 Tiny Tapeout tiles (or propose optimisations) and record the choice as an ADR. The business model is `commercial` because the product is sold as chips to IoT device makers. The product owner also answers the human-judgement items at G1 and G2 for this example. The concept brief: a secure wireless IoT microcontroller (Bluetooth LE / 802.15.4 class) with a small on-chip NPU for always-on keyword spotting and sensor anomaly detection, plus hardware security (secure boot, crypto acceleration, isolated secure processing), sold as chips to IoT device makers; the MVP is a minimum viable, scaled-down variant of what is on the market.

EDA vendor preference: cadence (deferred commercial track only).

## Stages and commands

Main stage 1 (product research), main stage 2 (architecture and plan) and main stage 3 (design) are built. Later stages are planned and not built yet.

| Sub-stage | Command | Lead subagent | Exit gate | Entry needs |
| --- | --- | --- | --- | --- |
| S0 Harness and program setup | `/npu:init` | `npu:cad-engineer` | G0 Kickoff | — |
| S1 Concept and business case | `/npu:concept` | `npu:product-manager` | judged at G1 | G0 passed |
| S2 Competitor analysis | `/npu:compete` | `npu:competitive-analyst` | G1 Concept approval | G0 passed |
| S3 Requirements and target spec sheet | `/npu:requirements` | `npu:requirements-engineer` (chief architect accountable) | G2 Spec freeze | G1 passed |
| S4 Architecture and performance model (research-led) | `/npu:arch` | `npu:chief-architect`, with `npu:architecture-researcher`, `npu:performance-modeler`, `npu:ml-numerics-engineer` and `npu:compiler-engineer` | G3 Architecture review | G2 passed |
| S5 Micro-architecture | `/npu:uarch` | `npu:rtl-designer` (chief architect accountable), with `npu:dv-engineer`, `npu:dft-engineer` and `npu:physical-design-engineer` | G4 Micro-architecture review | G3 passed |
| S6 RTL and IP integration | `/npu:rtl` | `npu:rtl-designer` (chief architect accountable), with `npu:compiler-engineer`, `npu:dv-engineer`, `npu:physical-design-engineer` and `npu:security-architect` | G5 RTL freeze (with S8) | G4 passed |
| S7 Functional verification (starts in stage 3, closes at G6) | `/npu:verify` | `npu:dv-engineer`, with `npu:formal-engineer` | G6 (not built yet); its S6 rows count at G5 | S6 begun |
| S8 DFT | `/npu:dft` | `npu:dft-engineer`, with `npu:security-architect` | G5 RTL freeze | S6 begun |
| S9 onward | `/npu:synth` and later | — | G6 to G12 | not built yet |

S4 chooses the architecture from the state of the art rather than inventing it in isolation: `npu:architecture-researcher` surveys published, open-source and shipping NPU and accelerator architectures and techniques into `sota-survey.md` with every source pinned in the source pack; `npu:performance-modeler` analyses what the SRS workloads demand; `npu:chief-architect` builds at least three candidate architectures from the survey, models them with `npu-perf sweep`, scores them against the frozen `REQ-` IDs in `architecture-selection.md` and records the choice in an ADR; then the selected design point is proven (roofline, KPIs with margin at prefill and decode, numerics, golden model, ISA, architecture spec).

Main stage 3 runs on open-source EDA tools that `npu-eda doctor` checks (Icarus Verilog, Verilator, Yosys, SymbiYosys, cocotb; the OSS CAD Suite provides them): `/npu:rtl` writes the RTL from the frozen micro-architecture, `/npu:verify` tests it bit-exactly against the golden vectors from the first block on, `/npu:dft` makes it scan-ready, and G5 RTL freeze judges all three. With an open-shuttle pilot, `/npu:rtl` builds the pilot tile from the official Tiny Tapeout template for the PDK (`npu-eda tt init`) in `pilot/tt/`, a valid Tiny Tapeout project when copied to a repository root; `.github/workflows/tt-test.yaml` and `tt-gds.yaml` (from `npu-eda tt workflows --write`) run the template's cocotb test and the GDS action in CI. Every `npu-eda` run (`lint`, `sim`, `synth`, `dftcheck`, `tt check`) writes a record in `eda/runs/`, the evidence G5 reads. S6, S7 and S8 may run at once (`npu-state show` prints `Running together: …`); each command closes its own stage by name (`npu-state end S6`, `npu-state end S7`, `npu-state end S8`), and a plain `npu-state end` exits 1 while several run. When G5 passes, S6 and S8 are closed and S7 continues to G6.

Utility commands:

| Command | Use it to |
| --- | --- |
| `/npu:stage 1`, `/npu:stage 2`, `/npu:stage 3` | Run S0 to S3, S4 and S5, or S6 to S8, in order, stopping at each gate |
| `/npu:arch-research [topic] [--refresh]` | Refresh the state-of-the-art survey (while S4 is open) or write a research note on one architecture topic |
| `/npu:status` | See the stage, gate results, next-gate blockers and top risks (`--write` saves a weekly report) |
| `/npu:next` | Get the next action and the command for it |
| `/npu:gate G<n> [--mode auto\|review\|approve]` | Review, version, commit and record a gate (default mode `auto`) |
| `/npu:trace [ID]` | Check the MR → PR → REQ → SPEC chain |
| `/npu:risk [add\|review\|close RISK-NNN]` | Update the risk register |
| `/npu:research <topic>` | Write a cited note into `docs/research/` |
| `/npu:review <path>` | Get an adversarial fresh-eyes review of one file |
| `/npu:doctor [--write-lock]` | Check tools (the optional stage-2 tools, and the stage-3 EDA tools through `npu-eda doctor`) and refresh the toolchain lock |
| `/npu:sources [plan\|fetch\|add\|find\|read\|list\|check]` | Plan, download and read the datasheets and papers of the source pack |

Stage commands are user-invoked only. Do not start a stage's work without its command, and do not skip a gate.

## Artifacts (fixed paths, layout v2)

| Path | Sub-stage | Machine table |
| --- | --- | --- |
| `.npu/state.json`, `.npu/gates/G<n>.json` | any | JSON, written by the CLIs |
| `config/toolchain.lock` | S0 | TOML, written by `npu-state doctor --write-lock` |
| `.github/workflows/npu-product-research.yaml` | S0 | CI workflow (when CI is `github`) |
| `docs/program/risk-register.md` | any | Risk table |
| `docs/program/status/<YYYY-MM-DD>.md` | any | none |
| `docs/decisions/ADR-NNNN-<slug>.md` | any | none |
| `docs/research/<slug>.md` | any | none |
| `docs/research/sources/` (`sources.toml` + downloaded files and their text) | any | written by `npu-source`; only `sources.toml` is committed |
| `docs/product-research/concept/ideation.md` | S1 | Idea table |
| `docs/product-research/concept/market-sizing.md` (+ `market-model.toml`) | S1 | none (tagged numbers) |
| `docs/product-research/concept/workload-catalogue.md` | S1 | Workload table |
| `docs/product-research/concept/nre-cost-model.md` (+ `nre-inputs.toml`, `shuttle-scores.toml`) | S1 | none |
| `docs/product-research/concept/business-case.md` | S1–S2 | none |
| `docs/product-research/concept/mrd.md` | S1–S2 | MRD table and `## Differentiators` |
| `docs/product-research/competition/competitors.md` | S2 | Competitor table |
| `docs/product-research/competition/benchmarks.md` | S2 | Benchmark table |
| `docs/product-research/competition/scorecard.md` | S2 | Scorecard table and `## Weighted totals` |
| `docs/product-research/competition/competitive-brief.md` | S2 | none |
| `docs/product-research/requirements/prd.md` | S3 | PRD table |
| `docs/product-research/requirements/srs.md` | S3 | SRS table |
| `docs/product-research/requirements/ppa-budget.md` | S3 | Budget table |
| `docs/product-research/requirements/power-states.md` | S3 | Power-state table |
| `docs/product-research/requirements/interfaces.md` | S3 | Interface table |
| `docs/product-research/requirements/target-spec-sheet.md` | S3 | Spec table |
| `docs/product-research/requirements/traceability.md` | S3 | generated by `npu-trace matrix --write` |
| `docs/architecture-and-plan/architecture/sota-survey.md` | S4 | Reference-architecture and Technique tables |
| `docs/architecture-and-plan/architecture/workload-analysis.md` | S4 | Operator table |
| `docs/architecture-and-plan/architecture/architecture-selection.md` | S4 | Selection matrix, Candidate table and `## Weighted totals` |
| `docs/architecture-and-plan/architecture/design-space.md` | S4 | Design-point table |
| `docs/architecture-and-plan/architecture/roofline.md` | S4 | Roofline table |
| `docs/architecture-and-plan/architecture/performance-model.md` | S4 | KPI table |
| `docs/architecture-and-plan/architecture/numerics.md` | S4 | Numerics table |
| `docs/architecture-and-plan/architecture/isa.md` | S4 | ISA table |
| `docs/architecture-and-plan/architecture/architecture-spec.md` | S4 | Block, Memory and Partition tables |
| `docs/architecture-and-plan/architecture/golden-model.md` | S4 | none; cites the golden-model run |
| `perf/model.toml`, `perf/arch.toml`, `perf/kpis.toml` | S4 | TOML inputs of `npu-perf` |
| `perf/runs/RUN-<10 hex>.json` | S4 | run records written by `npu-perf` (evidence for every modelled number) |
| `model/` (golden model package, `model/tests/`, `model/vectors/manifest.toml`) | S4 | Python, standard library, bit-exact |
| `docs/architecture-and-plan/allocation.md` | S4, S5 | generated by `npu-trace allocation --write` |
| `docs/architecture-and-plan/micro-architecture/microarch-spec.md` | S5 | Sub-block and Port tables |
| `docs/architecture-and-plan/micro-architecture/register-map.md` | S5 | Register table (`rtl/regs/<block>.rdl` generated from it) |
| `docs/architecture-and-plan/micro-architecture/clock-reset.md` | S5 | Clock, Reset and CDC tables |
| `docs/architecture-and-plan/micro-architecture/power-intent.md` (+ `constraints/upf/top.upf`) | S5 | Power-domain table |
| `docs/architecture-and-plan/micro-architecture/block-budget.md` | S5 | Budget table |
| `docs/architecture-and-plan/micro-architecture/verification-plan.md` | S5 | VP table |
| `docs/architecture-and-plan/micro-architecture/dft-plan.md` | S5 | DFT table |
| `docs/architecture-and-plan/micro-architecture/pd-plan.md` | S5 | PD table |
| `eda/config.toml` | S6 | TOML targets (top, sources, SDC, simulation folders) |
| `eda/runs/RUN-<10 hex>.json` | S6–S8 | run records written by `npu-eda` (evidence for every lint, test, synthesis and DFT number) |
| `pilot/tt/` (`info.yaml`, `src/`, `test/`, `docs/info.md`) | S6 | Tiny Tapeout template (open-shuttle pilot) |
| `.github/workflows/tt-test.yaml`, `tt-gds.yaml` | S6 | written by `npu-eda tt workflows --write` |
| `rtl/<block>/*.v`, `rtl/<block>/*.sv`, `rtl/regs/gen/` | S6 | RTL; the register RTL is generated by `regmap.py --emit-sv` |
| `constraints/sdc/<target>.sdc` | S6 | SDC |
| `docs/design/rtl-design.md` | S6 | Module, IP and Sign-off tables |
| `docs/design/tile-integration.md` | S6 | Pin and Sign-off tables (open-shuttle pilot) |
| `docs/design/cdc-review.md` | S6 | CDC review and Sign-off tables |
| `docs/design/waivers.md` | S6–S12 | Waiver table |
| `docs/design/dft-implementation.md` | S8 | DFT implementation and Sign-off tables |
| `tb/<block>/` (`Makefile`, `test_*.py`), `pilot/tt/test/` | S7 | cocotb tests |
| `formal/<name>.sby` | S7 | SymbiYosys jobs |
| `docs/verification/verification-status.md` | S7 | Test and Sign-off tables |

Machine tables use the exact headers in the plugin's interface contracts (`phase1-contract.md`, `phase2-contract.md`, `phase3-contract.md`). The `npu-trace validate` hook checks them after every edit under `docs/product-research/`, `docs/architecture-and-plan/`, `docs/design/` and `docs/verification/`; the `npu-lint` hook lints written UPF, SystemRDL, HDL (Verilator, with the approved waivers), SDC, the tile's `info.yaml` and `docs/info.md`, golden-model Python and `perf/*.toml` files.

## Document versioning

Every markdown document under `docs/product-research/`, `docs/architecture-and-plan/`, `docs/design/` and `docs/verification/`, and the risk register (not the generated `traceability.md` and `allocation.md`, not the `.toml` inputs), starts with its H1 title followed by a control table, and ends with a revision history. Format example (the values are illustrative, not project data):

```markdown
# Market requirements document

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-MRD | 0.3 | Draft | 2026-12-14 | product-manager |

...

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-12 | product-manager | First draft |
| 0.3 | 2026-12-14 | product-manager | Differentiators confirmed from the S2 scorecard |
```

- **Document ID:** `SECUREIOTMCU-<AREA>-<FILE>`, with AREA `PR` for `docs/product-research/`, `AP` for `docs/architecture-and-plan/`, `DE` for `docs/design/`, `VE` for `docs/verification/` and `PRG` for `docs/program/`, and FILE the file name upper-cased without its extension, for example `SECUREIOTMCU-PR-TARGET-SPEC-SHEET` or `SECUREIOTMCU-PRG-RISK-REGISTER`.
- **Version:** `0.x` while drafting (raise the minor number on every substantive change), `1.0` at first approval, then `1.1`, `2.0` and so on. The control table's version always has a matching revision-history row.
- **Status:** `Draft` while written, `Review` while a gate reviews it, `Approved` once `/npu:gate` passes it, `Frozen` only if the team marks frozen documents explicitly.
- **At a gate:** `/npu:gate` runs `npu-gate approve-docs`, which sets each of the gate's versioned documents (the stage's documents and the risk register; at G2 also any concept document edited after G1) to `Approved` with the next major version and a revision row. In any git work tree it then commits the project path (`git add -- .` and `git commit -m "docs(secure-iot-mcu): approve for G<n>" -- .` from the project root), runs `npu-gate record`, which stores the document versions and the commit and tags the latest commit that touched the project path `npu/secure-iot-mcu/G<n>`, and commits the files the record wrote (`chore(secure-iot-mcu): record G<n>`). The `docs_versioned` check enforces the tables. Pushing commits and tags is the user's decision.

## IDs and the trace chain

`IDEA-NN`, `WL-NN`, `MR-NNN`, `COMP-<slug>`, `PR-NNN`, `REQ-<AREA>-NNN`, `SPEC-NNN`, `RISK-NNN`, `ADR-NNNN`. The chain runs upward: a `SPEC` row's Req cell names `REQ` IDs; a `REQ`'s Source names `PR` or `MR` IDs; a `PR`'s Source names `MR` IDs. Never reuse or renumber an ID; retire it in prose instead, with the word `retired` or `withdrawn` on the same line as the ID (for example "KPI-02 is retired: …"), so the trace checks do not report it as dangling.

Main stage 2 adds `REF-<slug>` (surveyed reference architecture), `TECH-NN` (technique), `CAND-NN` (candidate architecture), `DP-NN` (design point), `KPI-NN` (modelled KPI), `BLK-<slug>` (architecture block), `VP-NNN` (verification-plan item) and `RUN-<10 hex>` (a performance or golden-model run in `perf/runs/`). The allocation chain runs downward: `REQ` → `BLK` and `KPI` (S4) → `VP` (S5); `npu-trace allocation --write` regenerates `allocation.md`.

Main stage 3 adds `IP-NNN` (integrated or reused IP), `WAIV-NNN` (a waiver of a tool finding or a gate rule) and `TEST-NNN` (a test, proof or check that verifies VP rows); `RUN-<10 hex>` also names an EDA run in `eda/runs/`. The allocation chain extends: `VP` → `TEST` (Test table), `BLK` → module (Module table), `BLK` → pin (Pin table). RTL modules, ports and instances keep their Verilog names.

## Evidence rules

- Every number in a `docs/` file carries a tag: `[S#]` for a source listed in that file's `## Sources` section, or `[A#]` for an assumption listed in its `## Assumptions` section. An untagged number is a defect. Tags are file-local: re-list a source you reuse. Control-table and revision-history versions and dates are document metadata, not claims.
- One tag in a table row covers every number repeated in that row; do not copy the same tag into every cell. A trace ID (`WL-`, `MR-`, `REQ-`, `SPEC-`, `ADR-`) is evidence for a number it carries over from that row.
- Cite another document by its document ID or a row ID (`SECUREIOTMCU-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval and the citation goes stale.
- `npu-trace evidence [PATH ...]` lists numbers that carry neither a tag nor a trace ID; run it before G1 and G2 (checklist items G1-H11 and G2-H14).
- Sources are documents a reader can open (URLs, standards, datasheets, the project's own files). Plugin files are guidance, not sources.
- Keep datasheets and references in the source pack (`/npu:sources` plans and fills it; the plugin's `sources` MCP tools do the same as the CLI): `npu-source fetch <url>` downloads one into `docs/research/sources/` and prints its `[S#]` line; `npu-source text <name> --pages N` and `npu-source find <regex>` read it page by page, so cite the page (`[S3] p. 4`). Never install software to read a PDF. When a site refuses a download, the user saves the file and runs `npu-source add <file> --url <url>`. `npu-source check` before a gate.
- In as-of mode, a source dated after the as-of date does not count as evidence.
- Competitor and spec rows carry a confidence: `High`, `Medium` or `Low`.
- No `TBD`, `TBC`, `TODO`, `XXX` or lone `?` in a machine table. Write `n/a` for an unknown competitor value and `—` for an empty spec cell.
- Numbers produced by `npu-perf` (operators, roofline, design points, KPIs) and by the golden model cite their `RUN-` ID; a run whose inputs changed is stale and is not evidence (`npu-perf check`), so re-run it after editing `perf/*.toml` or `model/`.
- Numbers produced by `npu-eda` (lint counts, tests passed, cells, area, fill, DFT findings) cite their `RUN-` ID; editing a source, `eda/config.toml`, the SDC or `waivers.md` makes the runs that read it stale (`npu-eda check`). Only `Approved` waivers in `docs/design/waivers.md` waive a finding, and the approver is never the owner.
- In S4 the survey's references are sourced, pinned with `npu-source`, and dated on or before the as-of date; candidates are scored only on criteria that cite `REQ-` IDs.
- Report numbers in chat only with their source, a file citation or a run ID. A hook blocks an `npu:` subagent's final report once when a prose line states a number with neither.

## Gates

- Default mode is `auto` for every gate. `auto`: checks green → recorded; for G1 and G2, which freeze files, the user first answers the human-judgement items. `review`: an independent `npu:gate-reviewer` scores the evidence. `approve`: review plus the user's explicit approval.
- Run gates with `/npu:gate`. Claude never records a gate decision outside that command. Recording asks the user for permission every time; that prompt is intended.
- `npu-gate record` refuses a pass while any automated check fails. A waiver needs a written reason and the user's decision. Re-deciding a gate that is not open needs `--reopen --notes "<why>"` and the user's explicit request; its tag gets an `-r<N>` suffix.
- Gate records live in `.npu/gates/G<n>.json`; each pass also has a git tag when the project is inside a git work tree (its own repository or nested in another).
- When no user can answer (a scheduled run, an example build), a gate runs unattended: auto mode passes on the automated checks only, the reviewer is recorded as `"<role> (unattended)"` and the human-judgement items are listed as "pending human confirmation" until an attended run confirms them.

## Freeze and change control (ECO)

- G1 freezes `docs/product-research/concept/mrd.md`. G2 freezes `docs/product-research/**`. G3 freezes `docs/architecture-and-plan/architecture/**`, `perf/**` and `model/**` (the golden model v1 and its vectors). G4 freezes `docs/architecture-and-plan/**`, `constraints/upf/**` and `rtl/regs/*.rdl` (the SystemRDL; the register RTL that S6 generates beside it freezes at G5).
- G5 freezes `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml` and `docs/design/**` except `docs/design/waivers.md`; `tb/**`, `pilot/tt/test/**`, `formal/**` and `docs/verification/**` stay open while S7 continues to G6.
- Frozen files are hashed when the gate passes; the `frozen_intact` check (and `npu-gate ci`) fails if one changes without an open ECO, whatever tool changed it.
- The `npu-guard` hook denies Write and Edit on frozen paths unless an open ECO lists them.
- To change a frozen file, ask the user for an ECO with the reason and the paths. With their approval (the CLI asks for permission), run `npu-state eco open --paths <path> [<path> ...] --reason "<why>"`. Make the change, raise the document's version and add a revision row, rerun `npu-trace validate`, `npu-trace matrix` and `npu-gate check` for the gate that froze the path, then `npu-state eco close ECO-NNN`.
- Record the reason for any change to a frozen number as an ADR.

## Tracker

Markdown in `docs/program/` (status reports and risk register)

- `linear`: gates as milestones and stage work as issues, through the Linear MCP connector when it is connected; if it is not, use markdown and say so.
- `github`: gates as milestones and stage work as issues in this repository, through `gh` (or the GitHub MCP server).
- `markdown`: status reports in `docs/program/status/` and risks in `docs/program/risk-register.md`; nothing leaves the repository.

Never create, post or update tracker items without the user's go-ahead.

## Working rules for Claude in this project

1. Start with `npu-state show`; follow the stage commands; never skip a gate.
2. Delegate stage work to the named lead subagent; use `npu:gate-reviewer` for reviews, never a fork.
3. After editing anything under `docs/`, raise the document's version, add a revision row and run `npu-trace validate <file>`.
4. Record decisions as ADRs with the decision-record skill.
5. Do not install tools, push to remotes, post to the tracker, open ECOs or change settings without asking.
6. Keep PDK files, foundry data and anything under NDA out of prompts, web requests and commits.
7. In main stage 3, run `npu-eda doctor` before the first RTL, `npu-eda lint` after every RTL change, and `npu-eda check` before citing a run; never silence a tool finding inline: propose a waiver in `docs/design/waivers.md`.
