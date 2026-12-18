---
name: benchmark-normalization
description: Use when MLPerf results or vendor performance claims (tokens/s, TTFT, TOPS, inferences/s, power) must be compared with each other or with our target - S2 competitor analysis under /soc:compete, writing or updating docs/product-research/competition/benchmarks.md, or whenever a benchmark number is about to be quoted. Puts each result on a fixed basis (model, sequence lengths, precision, accuracy target, scenario, SLO), derives tokens/s, TTFT, tokens/J, TOPS/W, inferences/s/W, per-mm2 and per-dollar figures and utilisation, and marks what cannot be compared.
paths: "docs/product-research/competition/benchmarks.md"
---

# Benchmark normalization

## Purpose

Put every performance number in S2 on one stated basis so the scorecard compares like with like. Keep the raw result as published, add a normalized value only when the inputs allow it, and say plainly when a claim cannot be compared. The competitor scorecard scores performance and efficiency from the Normalized column; the requirements stage (S3) later sets `REQ-PERF` targets against the same basis.

Adaptation for a non-ML SoC (for example a secure microcontroller): keep the same table; the basis becomes CoreMark/MHz, crypto throughput (for example AES-GCM MB/s), sleep current (µA) and wake latency at a stated clock and supply; these units are in the script's vocabulary, and any other unit is declared in `## Assumptions` (the lint accepts it with a warning). Vision/CNN and always-on tiny ML products use frames/s, inferences/s/W and µJ/inference (`uJ/inference`) on MLPerf Inference vision tasks or MLPerf Tiny.

## Inputs

| Input | What you take from it |
| --- | --- |
| `docs/product-research/concept/workload-catalogue.md` | `WL-` rows: model, parameters, precision, sequence in/out, batch, metric, target |
| `docs/product-research/concept/mrd.md` | Segment and the SLOs the buyer cares about (TTFT, tokens/s, frames/s, power) |
| `docs/product-research/competition/competitors.md` | `COMP-` IDs, peak TOPS, power basis and sources |
| `npu-state show --json` | `profile` and `as_of`: in as-of mode only results and suites published by `as_of` count; "no public benchmark existed" is a valid finding |
| MLPerf result pages and rules | Audited results and the suite definitions (see References) |
| Vendor briefs, press releases, papers | Claims, with their stated conditions |
| `${CLAUDE_SKILL_DIR}/references/mlperf-suites.md` | Suites, tasks, scenarios and how to read a result row |
| `${CLAUDE_SKILL_DIR}/references/metrics.md` | Metric definitions, formulas and worked examples |

## Outputs

`docs/product-research/competition/benchmarks.md`, built from `${CLAUDE_SKILL_DIR}/templates/benchmarks.md`, with:

1. The H1, then the document control table `| Document | Version | Status | Date | Owner |` (ID such as `EDGELLMM2-PR-BENCHMARKS`), a line with project, segment and as-of date, and `## Method`. The file ends with `## Revision history` (`| Version | Date | Author | Change |`).
2. `## Normalisation basis`: one row per suite or basis, naming model, sequence lengths, precision, accuracy target, scenarios and SLO, each with a source tag or `WL-` ID.
3. The Benchmark machine table with the exact contract header (contract §4):

   | ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

   - ID: `BM-NN` (the contract fixes no prefix for benchmark rows; this skill uses `BM-`).
   - Product: a `COMP-` ID from `competitors.md`, `OURS` for a modelled target, or `BASELINE` / `BASELINE-<slug>` for a reference the brief measures against (for example a host CPU); speedup rows put the ratio in Normalized with unit `x`.
   - Scenario: `SingleStream`, `MultiStream`, `Offline`, `Server`, `Interactive`, `Streaming` (MLPerf Tiny streaming wakeword), or `n/a` when a claim or suite names none. MLPerf Inference rows must name one; MLPerf Client, Mobile and Tiny rows may be `n/a`.
   - Result and Unit: as published; bounds keep their sign (`>10`, `<1`).
   - Normalized and Normalized unit: the value on the basis, tagged `[A#]` naming its inputs, or `n/a` / `n/a`.
4. `## Not comparable yet`: claims that sit outside every basis, and why.
5. `## Sources` and `## Assumptions`.

## Procedure

1. **Fix the basis.** From the `WL-` rows, write the project basis row (model, in/out lengths or input resolution, precision, batch, SLO). Pick the MLPerf suite that matches the product: Inference Edge for edge accelerators and IP (LLM tasks, and vision tasks such as ResNet50 and YOLO11l), Client for PC NPUs, Mobile for phone SoCs, MLPerf Tiny for microcontroller-class and always-on ML (`embedded` profile), Datacenter only for the datacenter profile. Re-check the current round, task list and model names on mlcommons.org before you write them; they change every round [S1] [S2] [S3] [S6]. In as-of mode use the suite and round that existed on `as_of`, or none.
2. **Collect results.** For each `COMP-` product: MLPerf rows first (closed division, Available category preferred), then vendor documents that state conditions, then bare claims, then third-party measurements. Record what each source states, nothing more.
3. **Record raw rows.** One `BM-NN` row per product, benchmark, model, precision and scenario. Copy Result and Unit exactly; keep bounds. Canonicalise the scenario name: `python3 "${CLAUDE_SKILL_DIR}/scripts/normalize.py" lint` reports names it does not know.
4. **Convert units** with `python3 "${CLAUDE_SKILL_DIR}/scripts/normalize.py" convert 2500 mW W` (power, energy, time, TOPS, bandwidth, area, current, frequency, frames/s, µJ/inference, MP/s). For camera and ISP claims ("4K30", "5MP@30", "2 × 1080p30"), `normalize.py pixel-rate --width W --height H --fps F [--streams N]` gives MP/s; the unit `streams` counts encoder streams.
5. **Derive metrics** with `python3 "${CLAUDE_SKILL_DIR}/scripts/normalize.py" derive --result <value> --unit <unit> [--watts W] [--area-mm2 A] [--price-usd P] [--peak-tops T] [--params-b N] [--baseline B] [--clock-mhz F]`:

   | Metric | Formula | Needs |
   | --- | --- | --- |
   | tokens/s | as published (decode, per user unless the source says system) | — |
   | TTFT | as published, in s or ms | — |
   | tokens/J | tokens/s ÷ W at that workload | power measured during the run, else tag `[A#]` and lower confidence |
   | TOPS/W | TOPS ÷ W | same precision for both |
   | inferences/s/W | inferences/s ÷ W | power at that workload |
   | per mm², per dollar | value ÷ die area, value ÷ unit price | a cited area or price |
   | utilisation | achieved ÷ peak; achieved TOPS ≈ tokens/s × 2 × parameters for decode [S5] | peak at the same precision |
   | frames/s, inferences/s/W | as published; ÷ W at that workload | power at that workload |
   | µJ/inference | W × latency ÷ batch (MLPerf Tiny reports energy directly) | power during the run |
   | speedup (`x`) | result ÷ baseline (baseline ÷ result for latency) | a `BASELINE` row on the same basis |
   | CoreMark/MHz, CoreMark/mW | score ÷ clock, score ÷ mW | stated clock and power |
   | MP/s, MP/s/W | pixel rate (`pixel-rate`); ÷ W at that use case | resolution, frame rate, streams; power for the whole SoC |

6. **Sanity-check claims** against the decode bandwidth bound: `python3 "${CLAUDE_SKILL_DIR}/scripts/normalize.py" ceiling --bandwidth-gb-s <B> --params-b <N> --bits <b>`. A decode claim above the ceiling needs an explanation (batching, speculative decoding, a smaller model) or goes to Not comparable yet. Utilisation above 1 means the inputs are inconsistent.
7. **Decide comparability.** Same model, lengths, precision, accuracy target and scenario: comparable, Normalized filled. Anything else: Normalized `n/a`, or a scaled value with an `[A#]` that states the scaling and Confidence Low. For results on another model size, `normalize.py scale --result R --unit tokens/s --from-size 8 --to-size 3 [--from-bits 4 --to-bits 4]` restates them at the catalogue's reference size (for example 3B-equivalent tokens/s; GOPs per frame as the size for vision); it is first order (reference `metrics.md`, model-size scaling).
8. **Set confidence.** High = MLPerf-audited or a datasheet that states the conditions; Medium = vendor claim without conditions; Low = third party or estimate. Lower one level when Normalized combines figures measured under different conditions (for example typical power with a separate throughput claim).
9. **Write and version** the basis table, rows, Not comparable yet, Sources and Assumptions. Fill the document control table (Version `0.1`, Status `Draft` on first write); on every later revision bump the minor version (`0.2`, `0.3` …), update Date, and add a matching row to `## Revision history`. The gate sets `1.0` and `Approved`. Then run the Quality checks.
10. **Report back:** rows by confidence, which products have no comparable result, and the claims that failed the sanity check.

## Quality checks

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/normalize.py" lint docs/product-research/competition/benchmarks.md   # reads as_of from .npu/state.json; --as-of overrides
npu-trace validate docs/product-research/competition/benchmarks.md
npu-gate check G1    # read the competitors_valid line: it covers the Competitor and Benchmark tables
```

`normalize.py lint` exits 1 on errors: bad or duplicate `BM-` ID, Product not a `COMP-` ID, `OURS` or `BASELINE`, blank cell, placeholder or template sample text (`(EXAMPLE)`, `<...>`), unknown scenario, MLPerf Inference row without a scenario, non-numeric Result or Normalized, Normalized without a unit, Source that is neither a URL nor `[S#]` (`OURS` rows may cite `WL-`, `MR-` or `ADR-` IDs), `[S#]`/`[A#]` not listed in Sources or Assumptions, bad Confidence. It warns when a bound is marked High, a Normalized value has no tag, a unit is neither in the vocabulary nor declared in `## Assumptions` (an item that mentions "unit" and back-ticks it), or, with an as-of date, a source postdates `as_of` (project files under `docs/` never count; access dates are not publication dates; undated sources get one summary warning, except a source item that says `undated` where the date would go, which records that the page carries no date).

Also confirm by reading:

- [ ] Every Normalized value's `[A#]` names the inputs and their sources.
- [ ] No row compares different precisions or models without saying so.
- [ ] Power-based metrics say whether power is chip, module or wall (MLPerf measures whole-system AC wall power [S1]).

## Pitfalls

- **Batch hides latency.** Offline throughput uses large batches; it says nothing about per-user tokens/s or TTFT. Compare SingleStream with SingleStream.
- **System versus per-user tokens/s.** Server and Offline report system throughput; a single-user claim is per user. Say which.
- **Prefill versus decode.** "Tokens/s" may include prompt tokens; prefer output tokens/s after the first token, as MLPerf Client reports it [S3].
- **Precision drift.** An INT4 result against an FP16 accuracy target is a different benchmark; record precision per row.
- **Accuracy targets.** A fast result that misses the accuracy target is not comparable; MLPerf rows meet theirs by rule [S2].
- **Typical power.** Dividing a throughput claim by a typical-power figure gives an indicative tokens/J at best; tag and discount it.
- **Preview and RDI results** are not shipping systems; note the category [S4].
- **Open division** results may change the model; do not mix them with closed results [S4].

## References

- [S1] MLCommons, "MLPerf Inference: Edge" results page (v6.1 round; power reporting), https://mlcommons.org/benchmarks/inference-edge/ (accessed 2026-12-13)
- [S2] MLCommons, MLPerf inference rules (edge benchmarks, scenarios, latency constraints), https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc (accessed 2026-12-13)
- [S3] MLCommons, "MLPerf Client" benchmark page (v2.5), https://mlcommons.org/benchmarks/client/ (accessed 2026-12-13)
- [S4] MLCommons, submission rules (divisions; Available, Preview and RDI categories), https://github.com/mlcommons/policies/blob/master/submission_rules.adoc (accessed 2026-12-13)
- [S5] Kaplan et al., "Scaling Laws for Neural Language Models", arXiv:2001.08361, section 2.1, https://arxiv.org/abs/2001.08361
- [S6] MLCommons, "MLPerf Tiny" benchmark page (v1.4 results; tasks, single-stream, offline and streaming modes), https://mlcommons.org/benchmarks/inference-tiny/ (accessed 2026-12-14)
- Long guidance: `${CLAUDE_SKILL_DIR}/references/mlperf-suites.md`, `${CLAUDE_SKILL_DIR}/references/metrics.md`.
- Interface contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` (sections 2, 4 and 9).
