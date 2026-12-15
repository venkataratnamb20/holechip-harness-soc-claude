# {{PROJECT}}: {{KIND}} on the npu harness

Created {{CREATED}} by `/npu:init`. This project uses the `npu` Claude Code plugin to take this {{KIND}} from concept to silicon, or to its pilot, through gated stages. The project state in `.npu/state.json` is the source of truth for the current stage, gate results, frozen paths, change orders (ECOs) and the project settings below. Check it with `npu-state show` before you start work. Only the `npu-state` and `npu-gate` CLIs write `.npu/` files and `config/gates.toml`; the `npu-guard` hook denies Write and Edit there. While G1 is open, change a setting with `npu-state set` (for example `npu-state set --shuttle tinytapeout-sky130`), then update this section.

## Project settings

| Setting | Value | Meaning |
| --- | --- | --- |
| Product kind | {{KIND}} | Skills written for an NLP inference NPU apply their "Other SoCs" line when the product is not an NPU |
| Document ID prefix | {{DOC_PREFIX}} | First part of every document ID (`{{DOC_PREFIX}}-PR-MRD`); the project name upper-cased with only letters and digits |
| Preset or owner-fixed settings | {{FIXED_SETTINGS}} | Settings the owner fixed before S1 (passed to `/npu:init` or preset for an example); research may question them in an ADR but does not change them silently |
| Segment | {{SEGMENT}} | `edge`, `client`, `datacenter` or `embedded` (state `profile`) |
| Pilot | {{PILOT}} | `open-shuttle`, `fpga`, `commercial-shuttle` or `none` |
| PDK | {{PDK}} | `sky130`, `ihp-sg13g2`, `gf180mcu`, `other` (node chosen elsewhere, see its ADR) or `none` |
| Shuttle | {{SHUTTLE}} | Chosen in S1 by the shuttle-selection skill unless set at init |
| Tile | {{TILE}} | `estimate` (sized from the PPA budget in S3) or a fixed size such as `2x2` tiles or an area in mm² (fit plan and ADR required) |
| Business model | {{BUSINESS_MODEL}} | `commercial` (unit revenue), `ip-licensing` (licence fees and royalties), or `open-source`, `academic`, `internal` (value by adoption or cost avoided, not unit revenue) |
| Automotive | {{AUTOMOTIVE}} | When on: SRS area `SAF`, spec category `Safety`, ISO 26262 and AEC-Q100 items at G2 |
| EDA vendor (deferred track) | {{EDA_VENDOR}} | Preference for the deferred commercial track only (Synopsys, Cadence, Siemens EDA, or undecided); nothing commercial runs in Phase 1 |
| Research as-of date | {{AS_OF}} | If in the past, as-of mode: only sources dated on or before it count, and what did not exist yet is recorded as not available |
| Tracker | {{TRACKER_KIND}} | See "Tracker" below |
| CI | {{CI}} | `github`: `.github/workflows/npu-product-research.yaml` runs `npu-gate ci` on every push and pull request |
| Flow | {{FLOW}} | Open-source tools only in Phase 1 |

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

Machine tables use the exact headers in the plugin's interface contract. The `npu-trace validate` hook checks them after every edit under `docs/product-research/`.

## Document versioning

Every Phase 1 markdown document (not the generated `traceability.md`, not the `.toml` inputs) starts with its H1 title followed by a control table, and ends with a revision history. Format example (the values are illustrative, not project data):

```markdown
# Market requirements document

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-MRD | 0.3 | Draft | 2026-12-14 | product-manager |

...

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-12 | product-manager | First draft |
| 0.3 | 2026-12-14 | product-manager | Differentiators confirmed from the S2 scorecard |
```

- **Document ID:** `{{DOC_PREFIX}}-<AREA>-<FILE>`, with AREA `PR` for `docs/product-research/` and `PRG` for `docs/program/`, and FILE the file name upper-cased without its extension, for example `{{DOC_PREFIX}}-PR-TARGET-SPEC-SHEET` or `{{DOC_PREFIX}}-PRG-RISK-REGISTER`.
- **Version:** `0.x` while drafting (raise the minor number on every substantive change), `1.0` at first approval, then `1.1`, `2.0` and so on. The control table's version always has a matching revision-history row.
- **Status:** `Draft` while written, `Review` while a gate reviews it, `Approved` once `/npu:gate` passes it, `Frozen` only if the team marks frozen documents explicitly.
- **At a gate:** `/npu:gate` runs `npu-gate approve-docs`, which sets each of the gate's versioned documents (the stage's documents and the risk register; at G2 also any concept document edited after G1) to `Approved` with the next major version and a revision row. In any git work tree it then commits the project path (`git add -- .` and `git commit -m "docs({{PROJECT}}): approve for G<n>" -- .` from the project root), runs `npu-gate record`, which stores the document versions and the commit and tags the latest commit that touched the project path `npu/{{PROJECT}}/G<n>`, and commits the files the record wrote (`chore({{PROJECT}}): record G<n>`). The `docs_versioned` check enforces the tables. Pushing commits and tags is the user's decision.

## IDs and the trace chain

`IDEA-NN`, `WL-NN`, `MR-NNN`, `COMP-<slug>`, `PR-NNN`, `REQ-<AREA>-NNN`, `SPEC-NNN`, `RISK-NNN`, `ADR-NNNN`. The chain runs upward: a `SPEC` row's Req cell names `REQ` IDs; a `REQ`'s Source names `PR` or `MR` IDs; a `PR`'s Source names `MR` IDs. Never reuse or renumber an ID; retire it in prose instead.

## Evidence rules

- Every number in a `docs/` file carries a tag: `[S#]` for a source listed in that file's `## Sources` section, or `[A#]` for an assumption listed in its `## Assumptions` section. An untagged number is a defect. Tags are file-local: re-list a source you reuse. Control-table and revision-history versions and dates are document metadata, not claims.
- One tag in a table row covers every number repeated in that row; do not copy the same tag into every cell. A trace ID (`WL-`, `MR-`, `REQ-`, `SPEC-`, `ADR-`) is evidence for a number it carries over from that row.
- Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval and the citation goes stale.
- `npu-trace evidence [PATH ...]` lists numbers that carry neither a tag nor a trace ID; run it before G1 and G2 (checklist items G1-H11 and G2-H14).
- Sources are documents a reader can open (URLs, standards, datasheets, the project's own files). Plugin files are guidance, not sources.
- Keep datasheets and references in the source pack (`/npu:sources` plans and fills it; the plugin's `sources` MCP tools do the same as the CLI): `npu-source fetch <url>` downloads one into `docs/research/sources/` and prints its `[S#]` line; `npu-source text <name> --pages N` and `npu-source find <regex>` read it page by page, so cite the page (`[S3] p. 4`). Never install software to read a PDF. When a site refuses a download, the user saves the file and runs `npu-source add <file> --url <url>`. `npu-source check` before a gate.
- In as-of mode, a source dated after the as-of date does not count as evidence.
- Competitor and spec rows carry a confidence: `High`, `Medium` or `Low`.
- No `TBD`, `TBC`, `TODO`, `XXX` or lone `?` in a machine table. Write `n/a` for an unknown competitor value and `—` for an empty spec cell.
- Report numbers in chat only with their source, a file citation or a run ID.

## Gates

- Default mode is `auto` for every gate. `auto`: checks green → recorded; for G1 and G2, which freeze files, the user first answers the human-judgement items. `review`: an independent `npu:gate-reviewer` scores the evidence. `approve`: review plus the user's explicit approval.
- Run gates with `/npu:gate`. Claude never records a gate decision outside that command. Recording asks the user for permission every time; that prompt is intended.
- `npu-gate record` refuses a pass while any automated check fails. A waiver needs a written reason and the user's decision. Re-deciding a gate that is not open needs `--reopen --notes "<why>"` and the user's explicit request; its tag gets an `-r<N>` suffix.
- Gate records live in `.npu/gates/G<n>.json`; each pass also has a git tag when the project is inside a git work tree (its own repository or nested in another).
- When no user can answer (a scheduled run, an example build), a gate runs unattended: auto mode passes on the automated checks only, the reviewer is recorded as `"<role> (unattended)"` and the human-judgement items are listed as "pending human confirmation" until an attended run confirms them.

## Freeze and change control (ECO)

- G1 freezes `docs/product-research/concept/mrd.md`. G2 freezes `docs/product-research/**`. Frozen files are hashed when the gate passes; the `frozen_intact` check (and `npu-gate ci`) fails if one changes without an open ECO, whatever tool changed it.
- The `npu-guard` hook denies Write and Edit on frozen paths unless an open ECO lists them.
- To change a frozen file, ask the user for an ECO with the reason and the paths. With their approval (the CLI asks for permission), run `npu-state eco open --paths <path> [<path> ...] --reason "<why>"`. Make the change, raise the document's version and add a revision row, rerun `npu-trace validate`, `npu-trace matrix` and `npu-gate check` for the gate that froze the path, then `npu-state eco close ECO-NNN`.
- Record the reason for any change to a frozen number as an ADR.

## Tracker

{{TRACKER}}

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
