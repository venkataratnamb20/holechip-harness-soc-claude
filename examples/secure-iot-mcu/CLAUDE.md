# secure-iot-mcu: SoC on the npu harness

Created 2026-12-14 by `/npu:init`. This project uses the `npu` Claude Code plugin to take this SoC from concept to silicon, or to its pilot, through gated stages. The project state in `.npu/state.json` is the source of truth for the current stage, gate results, frozen paths, change orders (ECOs) and the project settings below. Check it with `npu-state show` before you start work. Only the `npu-state` and `npu-gate` CLIs write `.npu/` files and `config/gates.toml`; the `npu-guard` hook denies Write and Edit there. While G1 is open, change a setting with `npu-state set` (for example `npu-state set --shuttle tinytapeout-sky130`), then update this section.

## Project settings

| Setting | Value | Meaning |
| --- | --- | --- |
| Product kind | SoC | Skills written for an NLP inference NPU apply their "Other SoCs" line when the product is not an NPU |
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
| Flow | open | Open-source tools only in Phase 1 |

Document prefix: `SECUREIOTMCU` (document IDs such as `SECUREIOTMCU-PR-MRD` and `SECUREIOTMCU-PRG-RISK-REGISTER`).

**Example project: preset answers.** This is one of the plugin's example projects (`examples/secure-iot-mcu/`). There was no user to answer the `/npu:init` questions, so the example's product owner preset every setting and passed it as a flag: `--profile embedded --pdk sky130 --pilot open-shuttle --shuttle TTSKY27a --tile 2x2 --tracker markdown --automotive off --ci github --eda-vendor cadence --business-model commercial --as-of 2026-12-14 --flow open`. The tile size is fixed by the product owner, so S1 and S3 must fit the pilot into 2x2 Tiny Tapeout tiles (or propose optimisations) and record the choice as an ADR. The business model is `commercial` because the product is sold as chips to IoT device makers. The product owner also answers the human-judgement items at G1 and G2 for this example. The concept brief: a secure wireless IoT microcontroller (Bluetooth LE / 802.15.4 class) with a small on-chip NPU for always-on keyword spotting and sensor anomaly detection, plus hardware security (secure boot, crypto acceleration, isolated secure processing), sold as chips to IoT device makers; the MVP is a minimum viable, scaled-down variant of what is on the market.

EDA vendor preference: cadence (deferred commercial track only).

## Stages and commands

Main stage 1, product research, is built. Later stages are planned and not built yet.

| Sub-stage | Command | Lead subagent | Exit gate | Entry needs |
| --- | --- | --- | --- | --- |
| S0 Harness and program setup | `/npu:init` | `npu:cad-engineer` | G0 Kickoff | — |
| S1 Concept and business case | `/npu:concept` | `npu:product-manager` | judged at G1 | G0 passed |
| S2 Competitor analysis | `/npu:compete` | `npu:competitive-analyst` | G1 Concept approval | G0 passed |
| S3 Requirements and target spec sheet | `/npu:requirements` | `npu:requirements-engineer` (chief architect accountable) | G2 Spec freeze | G1 passed |
| S4 onward | `/npu:arch` and later | — | G3 to G12 | not built yet (Phase 2+) |

Utility commands:

| Command | Use it to |
| --- | --- |
| `/npu:stage 1` | Run S0 to S3 in order, stopping at each gate |
| `/npu:status` | See the stage, gate results, next-gate blockers and top risks (`--write` saves a weekly report) |
| `/npu:next` | Get the next action and the command for it |
| `/npu:gate G<n> [--mode auto\|review\|approve]` | Review, version, commit and record a gate (default mode `auto`) |
| `/npu:trace [ID]` | Check the MR → PR → REQ → SPEC chain |
| `/npu:risk [add\|review\|close RISK-NNN]` | Update the risk register |
| `/npu:research <topic>` | Write a cited note into `docs/research/` |
| `/npu:review <path>` | Get an adversarial fresh-eyes review of one file |
| `/npu:doctor [--write-lock]` | Check tools and refresh the toolchain lock |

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

Machine tables use the exact headers in the plugin's interface contract. The `npu-trace validate` hook checks them after every edit under `docs/product-research/`.

## Document versioning

Every Phase 1 markdown document (not the generated `traceability.md`, not the `.toml` inputs) starts with its H1 title followed by a control table, and ends with a revision history. Format example (the values are illustrative, not project data):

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

- **Document ID:** `SECUREIOTMCU-<AREA>-<FILE>`, with AREA `PR` for `docs/product-research/` and `PRG` for `docs/program/`, and FILE the file name upper-cased without its extension, for example `SECUREIOTMCU-PR-TARGET-SPEC-SHEET` or `SECUREIOTMCU-PRG-RISK-REGISTER`.
- **Version:** `0.x` while drafting (raise the minor number on every substantive change), `1.0` at first approval, then `1.1`, `2.0` and so on. The control table's version always has a matching revision-history row.
- **Status:** `Draft` while written, `Review` while a gate reviews it, `Approved` once `/npu:gate` passes it, `Frozen` only if the team marks frozen documents explicitly.
- **At a gate:** `/npu:gate` sets each document of the stage to `Approved` with the next major version, adds a revision row, commits the documents (`git add` + `git commit -m "docs(product-research): approve for G<n>"`), then runs `npu-gate record`, which stores the document versions and the commit and creates the tag `npu/secure-iot-mcu/G<n>`. The `docs_versioned` check enforces the tables. Pushing commits and tags is the user's decision.

## IDs and the trace chain

`IDEA-NN`, `WL-NN`, `MR-NNN`, `COMP-<slug>`, `PR-NNN`, `REQ-<AREA>-NNN`, `SPEC-NNN`, `RISK-NNN`, `ADR-NNNN`. The chain runs upward: a `SPEC` row's Req cell names `REQ` IDs; a `REQ`'s Source names `PR` or `MR` IDs; a `PR`'s Source names `MR` IDs. Never reuse or renumber an ID; retire it in prose instead.

## Evidence rules

- Every number in a `docs/` file carries a tag: `[S#]` for a source listed in that file's `## Sources` section, or `[A#]` for an assumption listed in its `## Assumptions` section. An untagged number is a defect. Tags are file-local: re-list a source you reuse. Control-table and revision-history versions and dates are document metadata, not claims.
- Sources are documents a reader can open (URLs, standards, datasheets, the project's own files). Plugin files are guidance, not sources.
- In as-of mode, a source dated after the as-of date does not count as evidence.
- Competitor and spec rows carry a confidence: `High`, `Medium` or `Low`.
- No `TBD`, `TBC`, `TODO`, `XXX` or lone `?` in a machine table. Write `n/a` for an unknown competitor value and `—` for an empty spec cell.
- Report numbers in chat only with their source, a file citation or a run ID.

## Gates

- Default mode is `auto` for every gate. `auto`: checks green → recorded; for G1 and G2, which freeze files, the user first answers the human-judgement items. `review`: an independent `npu:gate-reviewer` scores the evidence. `approve`: review plus the user's explicit approval.
- Run gates with `/npu:gate`. Claude never records a gate decision outside that command. Recording asks the user for permission every time; that prompt is intended.
- `npu-gate record` refuses a pass while any automated check fails. A waiver needs a written reason and the user's decision. Re-deciding a gate that is not open needs `--reopen --notes "<why>"` and the user's explicit request; its tag gets an `-r<N>` suffix.
- Gate records live in `.npu/gates/G<n>.json`; each pass also has a git tag when the project is a git repository.

## Freeze and change control (ECO)

- G1 freezes `docs/product-research/concept/mrd.md`. G2 freezes `docs/product-research/**`. Frozen files are hashed when the gate passes; the `frozen_intact` check (and `npu-gate ci`) fails if one changes without an open ECO, whatever tool changed it.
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
