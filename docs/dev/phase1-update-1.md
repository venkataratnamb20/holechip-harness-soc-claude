# Phase 1 update 1: open decisions, layout v2, versioning, CI and examples

This change spec amends [phase1-contract.md](phase1-contract.md). Each owner folds the parts below into the contract sections it maintains; until then, this file wins where the two differ.

## 1. Decisions (from the user, 14 December 2026)

| Open decision | Decision | Where it lands |
| --- | --- | --- |
| Segment (edge, client, datacenter) | `/npu:init` **asks**; default `edge` | init, state `profile` (alias `--segment`) |
| GitHub CI/CD | Use GitHub Actions like the Tiny Tapeout `ttsky-verilog-template` (gds, docs, test, fpga workflows) | §6 |
| Pilot PDK and shuttle | `/npu:init` **asks with options**; default **Sky130** (compatible with all the open-source tools); options IHP SG13G2, GF180MCU, FPGA only | state `pdk`, `shuttle` |
| Pilot tile size and shuttle slots | **Asks**; default: estimate from the SoC and suggest. If the user sets a size, propose ways to fit into it or optimise | state `tile`, skills §7 |
| Tracking | **Asks with options**; default local **markdown**; options Linear, GitHub Issues | state `tracker` |
| Default gate mode | **auto** for every gate | `config/gates.toml` |
| Automotive profile | **Asks with options**; default **off** | state `automotive`, §5 |
| Deferred track: EDA vendor adapter | The plan supports **all vendors** (Synopsys, Cadence, Siemens EDA). `/npu:init` **asks** which one the project prefers and **confirms** it when it was not given; nothing is built for it in Phase 1 | state `eda_vendor` |
| Versioning | **Git and GitHub** (fits CI, tags and pull requests better than SVN); every document carries a version block and revision history; gate passes record versions and the git commit and create a tag | §4 |
| Examples | Five **minimum viable or scaled-down** products, judged against market products | §8 |

## 2. State fields (all optional; old state files get the defaults on read)

| Field | Values | Default | `npu-state init` flag |
| --- | --- | --- | --- |
| `profile` | `edge`, `client`, `datacenter`, `embedded` | `edge` | `--profile` or `--segment` |
| `pdk` | `sky130`, `ihp-sg13g2`, `gf180mcu`, `other`, `none` | **`sky130`** (was `ihp-sg13g2`) | `--pdk` |
| `shuttle` | free text, e.g. `tinytapeout-sky130`, `tinytapeout-ihp`, `ihp-free-mpw`, `wafer-space-gf180`, `chipfoundry-sky130`, `none` | `null` (chosen in S1) | `--shuttle` |
| `tile` | `{"mode": "estimate"}`, or `{"mode": "fixed", "tiles": "2x2"}` (Tiny Tapeout notation, a shape the PDK's shuttle offers, §7), or `{"mode": "fixed", "area_mm2": 0.5}`; optional `"slots": N` | `{"mode": "estimate"}` | `--tile estimate\|<WxH>\|<n>mm2`, `--slots N` |
| `tracker` | `markdown`, `linear`, `github` | `markdown` | `--tracker` |
| `automotive` | `true`, `false` | `false` | `--automotive on\|off` |
| `ci` | `github`, `none` | `github` | `--ci` |
| `eda_vendor` | `synopsys`, `cadence`, `siemens`, `undecided` | `undecided` (init asks and confirms) | `--eda-vendor` |
| `layout_version` | `1`, `2` | `2` for new projects; missing means `1` | none |
| `business_model` | `commercial`, `open-source`, `academic`, `internal`, `ip-licensing` | `commercial` | `--business-model` |

`npu-state set` accepts all of these while G1 is open. `npu-state show --json` exposes them.

## 3. Layout v2 (`layout_version: 2`)

Every product-research document lives under `docs/product-research/`, one folder per sub-stage area:

```text
docs/product-research/
├── concept/        ideation.md, market-sizing.md, market-model.toml, workload-catalogue.md,
│                   nre-cost-model.md, nre-inputs.toml, shuttle-scores.toml, business-case.md, mrd.md
├── competition/    competitors.md, benchmarks.md, scorecard.md, competitive-brief.md
└── requirements/   prd.md, srs.md, ppa-budget.md, power-states.md, interfaces.md,
                    target-spec-sheet.md, traceability.md
```

Cross-stage files stay where they are: `docs/program/risk-register.md`, `docs/program/status/`, `docs/decisions/ADR-NNNN-*.md`, `docs/research/<slug>.md`.

- G1 freezes `docs/product-research/concept/mrd.md`; G2 freezes `docs/product-research/**`.
- The PostToolUse validation hook covers `docs/product-research/**` in v2 (and the old folders in v1).
- The library resolves every artifact path from `layout_version`, so v1 projects (the eval runs) keep working. Skills, templates, commands and agents use **v2 paths only**.

## 4. Document versioning

**Scope.** Versioned documents are every markdown file under `docs/product-research/` except `traceability.md` (generated), plus `docs/program/risk-register.md` (versioned from G0 on). The `.toml` inputs are versioned by git alone. ADRs in `docs/decisions/` keep their own status and date lines. Research notes in `docs/research/` and status reports are working notes and carry no control table.

**Document control table.** Each versioned document starts with its H1 title followed by this machine table:

`| Document | Version | Status | Date | Owner |`

- Document: an ID `<PREFIX>-<AREA>-<FILE>` (regex `^[A-Z0-9]+(-[A-Z0-9]+)+$`). PREFIX is the project name upper-cased with only letters and digits (`edge-llm-m2` → `EDGELLMM2`). AREA is `PR` for `docs/product-research/` and `PRG` for `docs/program/`. FILE is the file stem upper-cased with its hyphens kept (`competitive-brief.md` → `COMPETITIVE-BRIEF`). Templates write the prefix as `{{DOC_PREFIX}}`, e.g. `{{DOC_PREFIX}}-PR-TARGET-SPEC-SHEET`; `/npu:init` records the prefix in `CLAUDE.md`.
- Version: `MAJOR.MINOR` (`0.x` while drafting, `1.0` at first approval, then `1.1`, `2.0` …).
- Status: `Draft`, `Review`, `Approved` or `Frozen`. Date: `YYYY-MM-DD`. Owner: a subagent name or a person.

**Revision history.** A `## Revision history` section with the machine table `| Version | Date | Author | Change |`, at least one row, and a row whose Version equals the control table's Version.

**Check `docs_versioned`** (G0: the risk register; G1: concept and competition documents and the risk register; G2: requirements documents and the risk register; included in `G1 --partial S1` for the concept documents): every present document has a valid control table and a matching revision history.

**At a gate.** The gate skill runs `npu-gate approve-docs G<n> [--reviewer NAME]`: each document the gate judges (G0 the risk register; G1 the concept and competition documents and the risk register; G2 the requirements documents, the risk register and any concept or competition document changed since its approval) gets `Approved`, the next major version (`1.0` the first time) and a revision row, wherever its revision history sits; the command never commits. The skill commits the documents (in a project nested in a larger repository, only the project path, with the project name in the message), then runs `npu-gate record`, then commits the two files `record` lists (`to_commit`: `.npu/state.json` and `.npu/gates/G<n>.json`). The record stores `doc_versions` (`{path: version}` of every versioned document present, not only the stage's), `git` (`{"commit": "<sha>", "dirty": false}`) when the project is in a git work tree, and the tag it created.

**Tags.** `npu-gate record` creates an annotated tag `npu/<project>/<gate>` when the project is inside a git work tree (opt out with `--no-tag`; a reopened gate gets `npu/<project>/<gate>-r<N>`). The tag and the record's `git.commit` are HEAD, or, for a project nested below the work tree's top level (the `examples/*` of the plugin repository, or several projects sharing a repository), the latest commit that touched the project folder; `dirty` then looks only inside the project, and a warning names the project when that commit is not HEAD. It warns when product-research documents have uncommitted changes.

## 5. Automotive profile (`automotive: true`)

- New SRS area `SAF` (functional safety) and spec category `Safety`.
- New G2 check `automotive_requirements`: passes with detail "automotive profile off" when off; when on, needs at least one `REQ-SAF-NNN` row in the SRS, a spec row in category `Safety` naming an ASIL, and a spec row naming an AEC-Q100 grade.
- Skills cover ISO 26262 (safety goals, ASIL, SPFM/LFM targets, FTTI), AEC-Q100 temperature grades, and optionally ISO/SAE 21434 cybersecurity.

## 6. CI/CD on GitHub

**Chip projects.** `/npu:init` (with `ci: github`) writes `.github/workflows/npu-product-research.yaml`, modelled on the Tiny Tapeout template's workflows. On push, pull request and manual dispatch it checks out the project, checks out the plugin (`venkataratnamb20/holechip-harness-soc-claude`, ref from the `NPU_PLUGIN_REF` variable, default `main`), sets up Python 3.11, and runs:

`npu-gate ci [--summary FILE] [--json]` (new CLI command): validate every product-research document (errors fail); run `state_valid`; re-run, for every passed or waived gate, the checks its record lists (any failure fails: this catches drift in frozen files; a check that the waive record already lists as failed is reported as `waived` and does not fail the build, otherwise a waived gate would fail CI for ever); the integrity checks `state_valid` and `frozen_intact` are always required, even when an older record does not list them; run the other checks the gate gained after its decision as `new` (advisory: they never fail the build, so a plugin upgrade cannot fail a frozen project) and report recorded checks the plugin no longer has as `retired`; run the next open gate's checks for information only; write a markdown summary (to `$GITHUB_STEP_SUMMARY` in CI). Exit 0 or 1. Later phases add gds, test and fpga jobs as in the template.

**The plugin repository.** `.github/workflows/ci.yaml`: ruff check and format, pytest with 100% coverage, `scripts/plugin_health.py`, `claude plugin validate --strict .`, and `npu-gate ci` for every project under `examples/`.

## 7. Tile size and fit

- Tile shapes and sizes depend on the shuttle; `lib/npu_harness/tiles.py` holds them with their sources (the templates' `info.yaml` and the shuttle tools' `tile_sizes.yaml`). Sky130 (TTSKY): `1x1` … `8x2` (`1x1`, `1x2`, `2x2`, `3x2`, `4x2`, `6x2`, `8x2`), a tile about 167 × 108 µm (1x1 die box 161.00 × 111.52 µm, 2x2 334.88 × 225.76 µm). GF180MCU (TTGF): `1x1`, `1x2`, `2x2`, `3x2`, `4x2`, `3x4`, `4x4`, a tile about 340 × 160 µm (346.64 × 160.72 µm). IHP SG13G2 (TTIHP): the Sky130 shapes; its template repeats the Sky130 tile size, but the tools' 1x1 box is 202.08 × 154.98 µm. `npu-state init|set --tile` refuses a shape the PDK's shuttle does not offer; `--pdk other|none` keeps the Sky130 list.
- **Estimate mode.** From the die-area estimate (ppa-budget, `pdk-anchors.md`), suggest the smallest tile configuration that fits at the planned utilisation, plus the number of shuttle slots, and record it.
- **Fixed mode.** Compute the gap between the estimate and the fixed area; propose ranked options with estimated savings: scale the array or datapath, cut SRAM (registers, external memory), lower precision, bit-serial or time-multiplexed compute, move blocks to an FPGA companion, split across tiles or slots, or pilot only the critical block. Record the choice as an ADR. The pilot area tree's root in ppa-budget equals the fixed area, so `budget_valid` enforces the fit.

## 8. Example projects and quality evaluation

Five examples, each a **minimum viable or scaled-down** product, at `examples/<name>/` (a complete project: `CLAUDE.md`, `.npu/`, `config/`, `.github/workflows/`, `docs/product-research/**`, `docs/program/`, `docs/decisions/`, `docs/research/`):

| Name | Product |
| --- | --- |
| `edge-llm-m2` | Edge LLM accelerator, M.2 module |
| `client-npu-ip` | Client PC NPU, licensable IP |
| `adas-vision-soc` | Automotive ADAS vision SoC (automotive on) |
| `secure-iot-mcu` | Secure IoT wireless MCU with a small NPU |
| `smart-camera-soc` | Smart-camera vision SoC |

The quality bar's market reference products are chosen by its research agent and are listed only in `quality-bar.toml`, so example authors stay blind to them.

Each example also has `examples/<name>/quality/`:

- `quality-bar.toml`, written by a research agent that never sees the example:
  ```toml
  [meta]
  example = "<name>"
  class = "<product class>"
  mvp_note = "What a scaled-down MVP is expected to keep and what it may scale"
  sources = ["https://..."]

  [[reference]]
  name = "<market product>"
  vendor = "<vendor>"
  year = 2025
  datasheet = "https://..."

  [[parameter]]              # what a datasheet of this class states
  category = "Compute"       # a spec-sheet Category
  parameter = "Peak INT8 throughput"
  aliases = ["TOPS", "INT8"] # words that identify the row in our spec sheet
  why = "Headline figure on every datasheet in the class"
  typical_min = "<low>"
  typical_max = "<high>"
  unit = "TOPS"
  mvp_scalable = true        # an MVP may scale this; judge against the declared scale
  sources = ["https://..."]

  [[document]]               # depth expected of the product-research documents
  path = "docs/product-research/competition/competitors.md"
  table = "competitor"       # a machine-table kind from the contract
  min_rows = 5
  why = "At least the three references plus two more"
  ```
- `quality-review.md`, written by an independent reviewer: a verdict table `| Category | Parameter | Our SPEC | Our value | Market range | Verdict | Reason |` with Verdict one of `in range`, `scaled` (consistent with the declared MVP scale), `justified` (out of range with a stated reason), `unjustified`, `missing`, `n/a`; and a document rubric `| Document | Completeness | Correctness | Evidence | Clarity | Comment |` (1–5).
- `quality-score.json` and `quality-score.md` from `evals/score_quality.py`.

## 9. Fix round from the example builds

The five examples were built to test the plugin; [`evals/reports/phase1/examples-findings.md`](../../evals/reports/phase1/examples-findings.md) lists what they found. The harness changes (the skills have their own):

| Findings | Change |
| --- | --- |
| A2, E2, I3, C1, N1 | The benchmark validator accepts `WL-`, `MR-` and `ADR-` IDs (alone or with tags) in the Source of `OURS` rows, as the skill and `normalize.py lint` do. |
| E3, C8 | Placeholder checks: only the upper-case `EXAMPLE` token and a cell that is exactly `example` are template markers (`product owner (example)` is prose); quoted text such as a datasheet's "TBD" is not a placeholder. |
| R1 | `npu-trace validate` warns (`dangling-reference`) about IDs cited anywhere in a document that no project document defines; `npu-trace matrix` lists them. Warnings only. |
| A5, I10, C4, N7, I9 | The risk register is versioned from G0: `docs_versioned` runs at G0, G1 and G2 and checks it; `doc_versions` lists every versioned document present at the gate. |
| A4, E1, I1, C6, N2, A3, N4 | `npu-gate approve-docs`; `npu-gate record` records and tags a nested project's own latest commit, scopes `dirty` to the project, names the project in its messages and lists the files to commit (`to_commit`, `--json`). |
| (plugin upgrades) | `npu-gate ci` re-runs the checks a gate record lists, plus `state_valid` and `frozen_intact`, which stay required; other checks added later are `new` and advisory. |
| A6, E7, I8, N5 | `business_case_refreshed` needs the brief or scorecard cited and a number under `## S2 refresh`; `mrd_differentiators` counts only top-level items that do not start with "Dropped". |
| A1, I11 | Tile shapes per PDK (§7). |
| A11, E9, C3 | `npu-trace evidence [PATH...] [--strict] [--json]`: the untagged-number lint of the evaluation scripts. |
| I2, C9, N6 | `npu-trace validate PATH`: a relative PATH is read from the current directory first, else from the project. |
| N9 | Business model `ip-licensing`. |
| A10, I6, C5 | `npu-gate record --reviewer "product-owner (unattended)"` and its notes are stored as given. |
