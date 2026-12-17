# Evaluations

How Phase 1 of the `npu` plugin is evaluated on real open-source designs.

| Path | Contents |
| --- | --- |
| `socs/<soc-id>/` | The corpus: a blind concept `brief.md` and a sourced `ground_truth.toml` per design. [socs/README.md](socs/README.md) has the selection, the protocol and the scoring rules |
| `runs/round1/<soc-id>/` | Six Phase 1 projects (NVDLA nv_small, Gemmini, Coral NPU, VTA, OpenTitan Earl Grey, Croc) made with the plugin as first built |
| `runs/round2/<soc-id>/` | Two projects (Croc, Coral NPU) made with the updated plugin by runners who had not seen their ground truth |
| `reports/phase1/` | [report.md](reports/phase1/report.md) (the Phase 1 evaluation report), `audit.md` (independent audit and re-audit), `summary-round1.md`, `summary-round1-first-scorer.md` and `summary-round2.md`; [examples-quality.md](reports/phase1/examples-quality.md) (the five examples against their market quality bars) and [examples-findings.md](reports/phase1/examples-findings.md) (plugin defects the examples found, with fix status) |
| `score_phase1.py` | Scores one run out of 100: gates 25, category coverage 10, accuracy 40, evidence 10, trace 15 |
| `aggregate_phase1.py` | Re-scores every run of one round and writes a summary with verdicts, findings and skill ratings |
| `score_phase2.py` | Scores Phase 2 (S4–S5) projects out of 100: gates 40 (G3 and G4 checks), KPI margin 15, allocation 15, fresh cited runs 10, evidence 10, numerics within the golden bound 10. Also reports, unscored, the survey size and references beyond the template, dataflows, candidates, the selected design point, and Peak TOPS and on-chip memory of surveyed corpus designs against `socs/*/ground_truth.toml`. `python3 evals/score_phase2.py examples/*/ --out evals/reports/phase2/summary.md` (add `--json`) |
| `score_phase3.py` | Scores Phase 3 (S6–S8) projects out of 100: gates 40 (G5 checks), tests passing 15, S6 verification-plan rows with a passing test 15, unwaived lint and DFT findings 15, tile fit 10 (quick-synthesis area against the tile less its `tile_area_headroom_pct` headroom), waivers per thousand lines of RTL 5. Reads the latest fresh `npu-eda` run of each kind for the target G5 judges (the `pilot` tile of an open-shuttle pilot, else `production`). `python3 evals/score_phase3.py examples/*/ --out evals/reports/phase3/summary.md` (add `--json`) |
| `plugin/` | A `claude plugin eval` suite for PDF reading and the source pack: four cases (a datasheet from a URL, a local datasheet, `/npu:sources fetch`, an unrelated question) with free graders. Run `claude plugin eval . --scaffold --mocks off --allow-tools Bash WebFetch "mcp__plugin_npu_sources__*"` |
| `pdf_extraction.py` | Compares `npu-source`'s built-in PDF reader with poppler's `pdftotext -layout` on a folder of PDFs: token recall, precision, number recall, time, warnings. [reports/pdf-extraction/report.md](reports/pdf-extraction/report.md) has the results on 18 real datasheets |
| `score_quality.py` | Scores one example project in `examples/<name>/` against its market quality bar out of 100: gates 20, datasheet completeness 20, plausibility 25, document depth 10, evidence 10, trace 5, versioning 10 |

Each run folder is a complete Phase 1 project (`.npu/`, `docs/`, `CLAUDE.md`) plus the evaluator's files:

- `comparison.md`: the target spec sheet against the ground truth, one verdict per row
- `findings.md`: plugin defects found during the run, with severity, file and fix
- `rubric.toml`: 1–5 ratings for each skill and command the run used
- `score.json` and `score.md`: the scorer's output

## Commands

```bash
python3 evals/score_phase1.py evals/runs/round2/croc evals/socs/croc            # one run (add --json)
python3 evals/aggregate_phase1.py --runs evals/runs/round2 \
    --out evals/reports/phase1/summary-round2.md                               # one round
```

## Example quality

The examples in `examples/<name>/` are complete Phase 1 projects for scaled-down versions of real product classes. Each keeps its quality evidence in `quality/`:

- `quality-bar.toml` is written by a research agent from market datasheets and product pages. It lists the reference products, the parameters their datasheets state with typical ranges, and how deep each document should go. The example's author never sees it.
- `quality-review.md` is written by an independent reviewer. It gives one verdict per parameter (`in range`, `scaled`, `justified`, `unjustified`, `missing`, `n/a`) and a 1–5 rubric per document.
- `quality-score.json` and `quality-score.md` come from the scorer.

```bash
python3 evals/score_quality.py examples/edge-llm-m2 --write   # add --json to print JSON
```

Grades: 80 or more is datasheet-grade, 65 to 80 a usable draft, below 65 needs work. The reviewer's rubric mean is reported beside the score, not inside it.

How two components are measured:
- **Completeness** follows the reviewer's mapping of each bar parameter to SPEC rows when the review has one verdict per parameter, in bar order. Otherwise every word of one of the parameter's aliases must appear in a spec row. Disagreements between the two are listed, so the bar's aliases can be improved.
- **Evidence** is the share of numeric prose lines that carry an `[S#]`/`[A#]` tag or cite a trace ID. Standard names, qualification grades and version citations don't count as numbers.

The automated components (gates, depth, trace, versioning) reach full marks once a project passes G2. Totals therefore cluster high, and most of the difference between examples sits in plausibility and in the reviewer's weaknesses.

## Blind runs

Blind runs read only their own `brief.md`. They must not open `socs/README.md`, any `ground_truth.toml`, `skills/datasheet-mining/references/open-ip-landscape.md`, or earlier runs until their G2 is recorded.
