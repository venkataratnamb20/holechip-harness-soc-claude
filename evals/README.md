# Evaluations

How Phase 1 of the `npu` plugin is evaluated on real open-source designs.

| Path | Contents |
| --- | --- |
| `socs/<soc-id>/` | The corpus: a blind concept `brief.md` and a sourced `ground_truth.toml` per design. [socs/README.md](socs/README.md) has the selection, the protocol and the scoring rules |
| `runs/round1/<soc-id>/` | Six Phase 1 projects (NVDLA nv_small, Gemmini, Coral NPU, VTA, OpenTitan Earl Grey, Croc) made with the plugin as first built |
| `runs/round2/<soc-id>/` | Two projects (Croc, Coral NPU) made with the updated plugin by runners who had not seen their ground truth |
| `reports/phase1/` | [report.md](reports/phase1/report.md) (the Phase 1 evaluation report), `audit.md` (independent audit and re-audit), `summary-round1.md`, `summary-round1-first-scorer.md` and `summary-round2.md` |
| `score_phase1.py` | Scores one run out of 100: gates 25, category coverage 10, accuracy 40, evidence 10, trace 15 |
| `aggregate_phase1.py` | Re-scores every run of one round and writes a summary with verdicts, findings and skill ratings |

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

Blind runs read only their own `brief.md`. They must not open `socs/README.md`, any `ground_truth.toml`, `skills/datasheet-mining/references/open-ip-landscape.md`, or earlier runs until their G2 is recorded.
