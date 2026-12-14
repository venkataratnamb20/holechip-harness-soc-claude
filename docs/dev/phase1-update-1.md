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
| `tile` | `{"mode": "estimate"}`, or `{"mode": "fixed", "tiles": "2x2"}` (Tiny Tapeout notation: `1x1`, `1x2`, `2x2`, `3x2`, `4x2`, `6x2`, `8x2`), or `{"mode": "fixed", "area_mm2": 0.5}`; optional `"slots": N` | `{"mode": "estimate"}` | `--tile estimate\|<WxH>\|<n>mm2`, `--slots N` |
| `tracker` | `markdown`, `linear`, `github` | `markdown` | `--tracker` |
| `automotive` | `true`, `false` | `false` | `--automotive on\|off` |
| `ci` | `github`, `none` | `github` | `--ci` |
| `eda_vendor` | `synopsys`, `cadence`, `siemens`, `undecided` | `undecided` (init asks and confirms) | `--eda-vendor` |
| `layout_version` | `1`, `2` | `2` for new projects; missing means `1` | none |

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

**Scope.** Versioned documents are every markdown file under `docs/product-research/` except `traceability.md` (generated), plus `docs/program/risk-register.md`. The `.toml` inputs are versioned by git alone. ADRs in `docs/decisions/` keep their own status and date lines. Research notes in `docs/research/` and status reports are working notes and carry no control table.

**Document control table.** Each versioned document starts with its H1 title followed by this machine table:

`| Document | Version | Status | Date | Owner |`

- Document: an ID `<PREFIX>-<AREA>-<FILE>` (regex `^[A-Z0-9]+(-[A-Z0-9]+)+$`). PREFIX is the project name upper-cased with only letters and digits (`edge-llm-m2` → `EDGELLMM2`). AREA is `PR` for `docs/product-research/` and `PRG` for `docs/program/`. FILE is the file stem upper-cased with its hyphens kept (`competitive-brief.md` → `COMPETITIVE-BRIEF`). Templates write the prefix as `{{DOC_PREFIX}}`, e.g. `{{DOC_PREFIX}}-PR-TARGET-SPEC-SHEET`; `/npu:init` records the prefix in `CLAUDE.md`.
- Version: `MAJOR.MINOR` (`0.x` while drafting, `1.0` at first approval, then `1.1`, `2.0` …).
- Status: `Draft`, `Review`, `Approved` or `Frozen`. Date: `YYYY-MM-DD`. Owner: a subagent name or a person.

**Revision history.** A `## Revision history` section with the machine table `| Version | Date | Author | Change |`, at least one row, and a row whose Version equals the control table's Version.

**Check `docs_versioned`** (G1: concept and competition documents; G2: requirements documents; included in `G1 --partial S1` for the concept documents): every present document has a valid control table and a matching revision history.

**At a gate.** The gate skill sets each document of the stage to `Approved` with the next major version (`1.0` the first time), adds a revision row, commits the documents (`git add` + `git commit -m "docs(product-research): approve for G<n>"`), and then runs `npu-gate record`. The record stores `doc_versions` (`{path: version}`), `git` (`{"commit": "<sha>", "dirty": false}`) when the project is in a git work tree, and the tag it created.

**Tags.** `npu-gate record` creates an annotated tag `npu/<project>/<gate>` on HEAD when the project is inside a git work tree (opt out with `--no-tag`; a reopened gate gets `npu/<project>/<gate>-r<N>`). It warns when product-research documents have uncommitted changes.

## 5. Automotive profile (`automotive: true`)

- New SRS area `SAF` (functional safety) and spec category `Safety`.
- New G2 check `automotive_requirements`: passes with detail "automotive profile off" when off; when on, needs at least one `REQ-SAF-NNN` row in the SRS, a spec row in category `Safety` naming an ASIL, and a spec row naming an AEC-Q100 grade.
- Skills cover ISO 26262 (safety goals, ASIL, SPFM/LFM targets, FTTI), AEC-Q100 temperature grades, and optionally ISO/SAE 21434 cybersecurity.

## 6. CI/CD on GitHub

**Chip projects.** `/npu:init` (with `ci: github`) writes `.github/workflows/npu-product-research.yaml`, modelled on the Tiny Tapeout template's workflows. On push, pull request and manual dispatch it checks out the project, checks out the plugin (`venkataratnamb20/holechip-harness-soc-claude`, ref from the `NPU_PLUGIN_REF` variable, default `main`), sets up Python 3.11, and runs:

`npu-gate ci [--summary FILE] [--json]` (new CLI command): validate every product-research document (errors fail); run `state_valid`; re-run the checks of every passed or waived gate (any failure fails: this catches drift in frozen files; a check that the waive record already lists as failed is reported as `waived` and does not fail the build, otherwise a waived gate would fail CI for ever); run the next open gate's checks for information only; write a markdown summary (to `$GITHUB_STEP_SUMMARY` in CI). Exit 0 or 1. Later phases add gds, test and fpga jobs as in the template.

**The plugin repository.** `.github/workflows/ci.yaml`: ruff check and format, pytest with 100% coverage, `scripts/plugin_health.py`, `claude plugin validate --strict .`, and `npu-gate ci` for every project under `examples/`.

## 7. Tile size and fit

- Tiny Tapeout Sky130 tiles are about 167 × 108 µm; projects use `1x1` up to `8x2` tiles (per the `ttsky-verilog-template` `info.yaml`; verify for the chosen shuttle).
- **Estimate mode.** From the die-area estimate (ppa-budget, `pdk-anchors.md`), suggest the smallest tile configuration that fits at the planned utilisation, plus the number of shuttle slots, and record it.
- **Fixed mode.** Compute the gap between the estimate and the fixed area; propose ranked options with estimated savings: scale the array or datapath, cut SRAM (registers, external memory), lower precision, bit-serial or time-multiplexed compute, move blocks to an FPGA companion, split across tiles or slots, or pilot only the critical block. Record the choice as an ADR. The pilot area tree's root in ppa-budget equals the fixed area, so `budget_valid` enforces the fit.

## 8. Example projects and quality evaluation

Five examples, each a **minimum viable or scaled-down** product, at `examples/<name>/` (a complete project: `CLAUDE.md`, `.npu/`, `config/`, `.github/workflows/`, `docs/product-research/**`, `docs/program/`, `docs/decisions/`, `docs/research/`):

| Name | Product | Market references for the quality bar |
| --- | --- | --- |
| `edge-llm-m2` | Edge LLM accelerator, M.2 module | Hailo-10H, Axelera Metis, DeepX DX-M1 |
| `client-npu-ip` | Client PC NPU, licensable IP | Intel NPU (Core Ultra), AMD XDNA 2, Arm Ethos-U85 |
| `adas-vision-soc` | Automotive ADAS vision SoC (automotive on) | Mobileye EyeQ, TI TDA4VM, Ambarella CV3-AD |
| `secure-iot-mcu` | Secure IoT wireless MCU (non-NPU) | Nordic nRF54L15, STM32U5, Silicon Labs EFR32MG24 |
| `smart-camera-soc` | Smart-camera vision SoC | Ambarella CV25, Rockchip RV1106 |

Each example also has `examples/<name>/quality/`:

- `quality-bar.toml`, written by a research agent that never sees the example:
  ```toml
  [meta]
  example = "edge-llm-m2"
  class = "Edge LLM accelerator module"
  mvp_note = "What a scaled-down MVP is expected to keep and what it may scale"
  sources = ["https://..."]

  [[reference]]
  name = "Hailo-10H"
  vendor = "Hailo"
  year = 2024
  datasheet = "https://..."

  [[parameter]]              # what a datasheet of this class states
  category = "Compute"       # a spec-sheet Category
  parameter = "Peak INT8 throughput"
  aliases = ["TOPS", "INT8"] # words that identify the row in our spec sheet
  why = "Headline figure on every datasheet in the class"
  typical_min = "20"
  typical_max = "60"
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
