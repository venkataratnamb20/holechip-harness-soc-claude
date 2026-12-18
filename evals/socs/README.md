# Phase 1 evaluation corpus: open-source NPUs and SoCs

This folder holds the corpus for the *retro-spec* evaluation of the Phase 1 (product research) skills. Each project gets two files:

- `brief.md`: a **blind** concept brief. It describes the problem as the real project framed it when it started, using a neutral codename. It gives no final spec numbers.
- `ground_truth.toml`: what the real project actually built. It holds published facts, each with the URL of the page that states it. The format is in [phase1-contract.md §12](../../docs/dev/phase1-contract.md), and categories follow the §4 Spec table.

The plugin receives only `brief.md`. The evaluator compares the resulting `docs/requirements/target-spec-sheet.md` with `ground_truth.toml`.

**Blind-run read ban.** An agent producing a run must not read these files:

- this README;
- any `ground_truth.toml`;
- any other project's `brief.md`;
- `skills/datasheet-mining/references/open-ip-landscape.md`, the open-source IP competitor list. It names Coral NPU, NVDLA and Gemmini, and in the first round it leaked answers.

Only the scoring agent reads these files. If a run's transcript or `docs/` shows that it read one, record that in `comparison.md` and treat the run as contaminated (see below).

## Corpus

| id | Project | Kind | Repo | Licence | GitHub stars (snapshot date) | Why chosen |
| --- | --- | --- | --- | --- | --- | --- |
| `nvdla-small` | NVDLA, nv_small config | npu | [nvdla/hw](https://github.com/nvdla/hw) | NVIDIA Open NVDLA License v1.0 | 2.2k (2026-10-25) | The best-known open inference IP. nv_small is its smallest, cost-sensitive IoT configuration, close in scale to an edge NLP NPU. It also has a public scaling table (area and power per MAC count). |
| `gemmini` | Berkeley Gemmini, default config | npu | [ucb-bar/gemmini](https://github.com/ucb-bar/gemmini) | BSD-3-Clause (UC Regents) | 1,626 (2026-12-09, relatedrepos.com mirror) | A systolic-array generator inside a RISC-V SoC framework, used in several research test chips. It tests whether the skills pick a sensible *default point* out of a configurable generator. |
| `coral-npu` | Google Coral NPU, base design | npu | [google-coral/coralnpu](https://github.com/google-coral/coralnpu) | Apache-2.0 | 2.6k (2026-09-20) | The newest (2025) open RISC-V edge NPU. It targets always-on wearables and small transformer/LLM workloads, which is the closest match to our NLP target. |
| `vta` | Apache TVM VTA, default Pynq config | npu | [apache/tvm-vta](https://github.com/apache/tvm-vta) | Apache-2.0 | 367 (2026-10-08) | FPGA-first, compiler-driven accelerator. It tests a brief whose first target is an FPGA board, not an ASIC, and whose numbers are FPGA defaults. |
| `opentitan-earlgrey` | lowRISC OpenTitan Earl Grey | soc | [lowRISC/opentitan](https://github.com/lowRISC/opentitan) | Apache-2.0 | 3.8k (2026-12-09) | A production open-source silicon root of trust (shipping since 2026). It is not an ML chip, so it tests the §9 rule that every skill adapts to another SoC kind (use-case catalogue, security-led spec). |
| `croc` | PULP Croc, as taped out in MLEM | soc | [pulp-platform/croc](https://github.com/pulp-platform/croc) | SHL-0.51 (HW), Apache-2.0 (SW) | 280 (2026-10-02) | A teaching microcontroller taped out in **IHP SG13G2 130 nm** with a fully open flow. That is the same PDK and flow class as our pilot, so its process, area, clock and package facts are the most directly comparable. |

Star counts were read on 2026-12-13 from GitHub page snapshots served by the fetch tool. The date in brackets is the snapshot date. The GitHub API was not reachable in this session. For `gemmini` the GitHub page did not render a count, so the number comes from a third-party mirror. Treat all counts as approximate.

| id | Spec rows | of which `post_concept` | Rows scored for accuracy |
| --- | --- | --- | --- |
| `nvdla-small` | 23 | 0 | 23 |
| `gemmini` | 22 | 2 | 20 |
| `coral-npu` | 22 | 3 | 19 |
| `vta` | 19 | 1 | 18 |
| `opentitan-earlgrey` | 23 | 11 | 12 |
| `croc` | 20 | 3 | 17 |

The last column is an upper bound. Rows the comparer marks `n/a` also drop out of the denominator.

## Selection criteria

1. **Public, citable facts.** At least 10 spec parameters across at least 5 §4 categories, each found on an official doc page, paper, datasheet or the project's own config file. A candidate without such a spec is swapped out.
2. **Open source.** A public repository under an open licence, so evaluators can re-check every fact.
3. **Diversity.** Four NPUs with different origins (vendor IP, university generator, compiler-driven FPGA design, big-tech edge NPU) and two non-ML SoCs (security root of trust, teaching MCU). They span concept years 2017–2025 and several evidence types: silicon, FPGA defaults and synthesis estimates.
4. **Relevance to the pilot.** At least one project on the IHP SG13G2 open PDK with an open EDA flow (`croc`).

Alternatives considered for this round but not evaluated: Cheshire, ESP (Columbia), Chipyard, Snitch. They can be added later with the same file pair.

## How to read the ground truth

- A parameter that varies by configuration names its config, for example `(nv_small)`, `(default config)`, `(MLEM)` or `(main v2.0.0)`.
- Rows marked `primer estimate`, `paper`, `WIP` or `qualitative` are weaker evidence. The comparer gives them at most `within-2x`, never `match`.
- **`post_concept = true`** (optional field, with a one-line `post_concept_note`) marks a row whose fact a team at the brief's concept date could not have known. A row is marked when any of these holds:
  - its value was first decided or published two or more calendar years after `[meta] year`;
  - it depends on a standard or event that did not exist at the concept date;
  - it describes a later variant or flow that is not the reference product, such as a later main-branch default or a work-in-progress reference flow.

  Dates come from the project's git history or from dated sources, and the note gives the evidence. The scorer leaves these rows out of value accuracy. They still count for category coverage.
- `[meta] notes` records discrepancies between sources, facts that could not be verified, how the `post_concept` rows were dated, and what the brief **gives away** (for example the process class in `croc`). A fact the brief gives away gets the verdict `n/a`.

## Retro-spec method

1. **Set up.** For each `<id>`, create a mini project in `evals/runs/<round>/<id>/` and run `/soc:init` (for an `soc` use the closest profile, and use `--pdk ihp-sg13g2` unless the brief names another process), then `/soc:concept`, `/soc:compete` and `/soc:requirements`. The only input is `brief.md`, and the read ban above applies.
2. **Time-box the research.** Competitor analysis and market sizing should use only information available at the brief's concept date. A run that cites the real project, or its later derivatives, as a competitor or source is *leaked* (see Contamination).
3. **Compare.** Write `evals/runs/<round>/<id>/comparison.md`. Map each `ground_truth.toml` row to the closest `SPEC-NNN` row and give it one verdict:
   - `match`: same value, or equivalent after unit conversion;
   - `within-2x`: numeric value within a factor of two, or the right class for a qualitative value;
   - `n/a`: the fact cannot be compared, for example the brief gives it away or the spec sheet legitimately has no such parameter for this product kind;
   - `post-concept`: use for every row with `post_concept = true`;
   - any other verdict (for example `miss` or `wrong`) scores 0.

   For each row also record whether the matched SPEC row carries a valid `Req`/`Basis` trace and an `[S#]`/`[A#]` tag.
4. **Report findings.** Eval runners are subagents, and a subagent hook blocks them from writing `findings.md`. They return their findings (skill defects with file and line) as text to the main session, which saves them to `evals/runs/<id>/findings.md`.
5. **Score.** `evals/score_phase1.py <run-dir> <soc-dir>`; see the next section.

## Scoring

The scorer combines five components, each scaled to its weight (total 100):

| Component | Weight | What it measures |
| --- | --- | --- |
| Gates | 25 | G0, G1 and G2 checks pass on the run |
| Category coverage | 10 | Share of ground-truth categories present in the spec sheet |
| Accuracy | 40 | (match + 0.5 × within-2x) / (rows − n/a − post-concept), from the `comparison.md` verdicts |
| Evidence | 10 | Numbers carry `[S#]`/`[A#]` tags (fewer evidence-tag defects is better) |
| Trace | 15 | MR → PR → REQ → SPEC chain resolves with no dangling references |

**Relation to the earlier weighting.** The first version of this README suggested 50% process quality, 35% plausibility and 15% exact match. **That weighting is retired**; the table above replaces it. The two map onto each other like this:

- *Process quality*, 50 points, is unchanged in size: gates 25 + evidence 10 + trace 15.
- *Plausibility* and *exact match* (35 + 15) are now coverage 10 + accuracy 40. Inside accuracy, `match` earns full credit and `within-2x` earns half, which puts the old plausibility-versus-exact distinction into one formula.
- Taking `post_concept` and `n/a` rows out of the denominator means a run is not penalised for facts it could not have known or was handed.

## Contamination (known limitation)

These are famous projects, and the model running the plugin may recognise one from its brief, even with a codename and no numbers. A 2017 open inference accelerator from a large processor company points straight at NVDLA. A recalled spec then looks like a good derivation. Because of this:

- **Read ban.** See the top of this file. The first round leaked answers through the open-IP competitor reference, which has now been split out of the run's reading list.
- **Leak check.** Search the run's `docs/` for these terms, case-insensitive. Any hit marks the run *contaminated* in `comparison.md`. Report the score of a contaminated run twice, with accuracy as computed and with accuracy set to 0, and do not compare it with clean runs.
  - `nvdla-small`: NVDLA, nv_small, Xavier, NVIDIA
  - `gemmini`: Gemmini, Chipyard, Rocket, BOOM, FireSim, Berkeley
  - `coral-npu`: Coral, Kelvin, Synaptics, Torq, Edge TPU
  - `vta`: VTA, TVM, Versatile Tensor Accelerator, Pynq
  - `opentitan-earlgrey`: OpenTitan, Earl Grey, Ibex, lowRISC, Nuvoton
  - `croc`: Croc, MLEM, PULP, CVE2, Ibex
- **Prefer reasoning over recall.** A `Basis` that cites an `[A#]` assumption or a `WL-`/`COMP-` ID with a visible derivation is worth more than a bare number that happens to match. The process components (gates, evidence, trace: 50 points) carry as much weight as the outcome components for this reason.
- **Guard against drift.** Some ground-truth sources are moving targets (repo `main`/`master` config files). Each `notes` field gives the commit checked. Re-verify before changing a score.

## Verifying the corpus

Every `ground_truth.toml` must parse with `tomllib`. It needs at least 10 `[[spec]]` rows across at least 5 categories, only §4 category names, and an `https` source on every row. Every `post_concept = true` row needs a non-empty `post_concept_note`. No `brief.md` may contain the real project name or any digit except its concept year (`croc` may also state its process class). A quick check, which prints id, rows, categories, post-concept rows and OK:

```sh
python3 -I -c "import tomllib,pathlib;C={'Compute','Numerics','Memory','Interfaces','Power','Thermal','Process','Package','Area','Clock','Software','Security','Reliability','Debug'};[print(p.parent.name,len(S),len({s['category'] for s in S}),sum(s.get('post_concept',False) for s in S),all(s['category'] in C and s['source'].startswith('https://') and (not s.get('post_concept') or s.get('post_concept_note','').strip()) for s in S)) for p in sorted(pathlib.Path('evals/socs').glob('*/ground_truth.toml')) for S in [tomllib.loads(p.read_text())['spec']]]"
```
