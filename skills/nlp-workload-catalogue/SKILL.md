---
name: nlp-workload-catalogue
description: Use when S1 needs the reference workloads a chip must run, when someone asks which models, sequence lengths, batch sizes, precisions or benchmarks to target, or how to measure TTFT, tokens/s, frames/s, inferences/s, tokens/J, speedup or accuracy loss, or when docs/product-research/concept/workload-catalogue.md is created or edited. Builds the contract Workload table (WL-NN IDs) for the workload classes the pursued ideas need (decoder LLMs, encoders, speech, vision, keyword spotting and audio, sensing and anomaly detection), tied to MLPerf Inference, MLPerf Client or MLPerf Tiny where they existed at the concept date, plus the pilot's bit-exact workload; for non-ML SoCs, a use-case catalogue led by the brief's own success criteria. Every target is tagged [S#] or [A#].
argument-hint: "[IDEA-NN or workload class]"
context: fork
background: false
paths:
  - docs/product-research/concept/workload-catalogue.md
---

# NLP workload catalogue

## Purpose

Fix the workloads that define "good" for the chip: which models, at which sequence lengths or input sizes, batch sizes and precisions, measured by which metrics, against which targets. S2 normalises competitor results to these rows, S3 turns them into `REQ-PERF` and `REQ-NUM` requirements, and S4 sizes the architecture from them.

When this skill runs forked it starts without the conversation, so it reads everything it needs from the files under Inputs.

**Other SoCs.** For a non-ML SoC, the workload catalogue becomes a use-case catalogue with the same table, and it leads with the brief's own success criteria (for example readability of the design, area, the security functions a certification needs, boot time) before generic benchmarks such as CoreMark: Workload is the use case, Model the algorithm or firmware kernel, Params the key or data size, Precision the word width, Seq in and Seq out the message sizes, Batch the concurrent sessions (reference section 10).

## Inputs

- `docs/product-research/concept/ideation.md`: `Pursue` ideas and their target users.
- `docs/product-research/concept/market-sizing.md` if present: the segments, so every segment has workloads.
- `npu-state show --json`: `profile`, `pdk`, `pilot` (the pilot workload must fit the shuttle tile or the FPGA board), `tile`, `business_model`, `automotive` and `as_of` (the concept date).
- Benchmark and model pages, read with WebFetch (MLPerf rounds change about twice a year; model cards change with new releases).
- Verified suite names, workload classes, model cards, metric definitions and sizing formulas: [references/mlperf-and-reference-models.md](references/mlperf-and-reference-models.md).
- Output skeleton: [templates/workload-catalogue.md](templates/workload-catalogue.md).

## Outputs

- `docs/product-research/concept/workload-catalogue.md`: the H1, then the document control table `| Document | Version | Status | Date | Owner |`, then sections in order: Scope, Workloads, Metric definitions, Benchmark alignment, Pilot workload, Sources, Assumptions, Revision history (`| Version | Date | Author | Change |`).
- The **Workload table** of contract §4, exact header and column order:

  `| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |`

  - `ID`: `WL-NN`, two digits, unique, never reused.
  - One row per (workload, metric) pair, so a workload with a speed target and an accuracy target has two rows.
  - `Seq in` and `Seq out` hold tokens for language models and the input and output size for other classes (an image resolution, an audio clip, one label).
  - Vision and camera rows: `Seq in` is the input resolution, `Batch` the number of streams, and `Metric` frames/s per stream, MP/s (width × height × frames/s × streams, from `normalize.py pixel-rate`) or encoder streams at a resolution and frame rate (reference section 13).
  - `Source`: the `[S#]`/`[A#]` tags behind the row; numeric cells also carry their own tag.
  - Use `n/a` for a column that does not apply (for example Seq out of an encoder); never leave a cell empty.

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. If it lies in the past, use only benchmarks, models and sources dated on or before it; if no benchmark suite existed then, say so in `## Benchmark alignment` and align with the models and datasets that published work of the time used. **Research budget.** If web calls are limited, fetch the benchmark rules and the model cards for the rows that drive decisions (the headline speed and accuracy rows) and record the rest as `[A#]` with the reason (for example "parameter count recalled, not re-read"). **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Pick the workload classes.** From the pursued ideas and segments, choose the classes the product needs: decoder LLM chat and summarisation (1–8B class), encoder NLP (classification, question answering, embeddings), speech recognition, translation, vision CNN or ViT (classification, detection), keyword spotting and audio events, and sensing or anomaly detection. Write in `## Scope` which classes are out and why.
3. **Add automotive workloads when `automotive` is true.** Add the functions the vehicle segment needs (driver-assistance vision, driver monitoring, in-cabin speech) and state their operating conditions: the AEC-Q100 temperature grade (Grade 1 covers -40 °C to 125 °C), worst-case rather than average latency for safety functions, and the ASIL each function carries into S3 (reference section 11).
4. **For a non-ML SoC, rank the brief's success criteria.** List the brief's own success criteria (for example readability of the design, minimal area, the security functions a certification needs, boot time, CoreMark performance). Where they conflict, rank them and give the reason (the brief's wording or the sponsor's stated priority). The top-ranked criterion decides instruction-set and feature choices: a lower-ranked one, such as CoreMark per MHz, may not add an extension or a block that the top-ranked one (such as minimal area or readability) argues against. Add a program size and memory footprint use case: the code and data size of the target software (boot code, firmware, test programs, course labs), measured from its build or estimated with a tagged basis, so on-chip memory is sized from it rather than guessed.
5. **Check the benchmarks** that existed at `as_of`: MLPerf Inference (edge and datacenter), MLPerf Client and MLPerf Tiny (URLs and the rounds last read in the reference). Record the round, task identifiers, datasets, quality targets and scenarios you align with, with retrieval dates. Mark anything you could not confirm `[unverified]` in prose and keep it out of targets.
6. **Pick reference models.** Prefer models that a benchmark uses (so S2 can compare published results), then the most used open model per class. Read each model card for parameter count, input limits and licence, and cite it as `[S#]`. Flag non-commercial licences in `## Scope`.
7. **Set the operating point** per row: precision (weights and activations), input and output size, batch. Edge, client and embedded rows normally use batch 1; reuse benchmark settings where a benchmark exists.
8. **Choose metrics and targets** per class (reference section 5): TTFT and decode tokens/s per user for LLMs; latency per query for encoders; real-time factor for speech; frames/s or inferences/s and latency for vision, keyword spotting and sensing; for a camera SoC, ISP and encoder throughput in MP/s plus encoder streams at a resolution and frame rate, and whole-SoC power at the reference use case (reference section 13); tokens/J or energy per inference where power matters; speedup over the host CPU when the product is an add-on accelerator; and accuracy relative to the full-precision reference. Targets are `[A#]` assumptions in S1; S2 replaces them with evidence from `docs/product-research/competition/benchmarks.md`. When products quote results on different model sizes, state a reference size (for example 3B-equivalent tokens/s) in `## Metric definitions`; S2 restates every result at that size with `normalize.py scale` (reference section 14).
9. **Add accuracy rows.** Every quantised workload gets an accuracy row (for example "at least 99% of the FP32 reference", the MLPerf quality-target style) so low-bit numerics cannot silently trade accuracy for speed.
10. **Add the pilot workload.** One row for the small model the pilot runs bit-exact against the golden model, sized to the shuttle tile's SRAM or the FPGA board (see `shuttle-selection`). Its metric is bit-exact agreement. With `pilot` `none`, say that no silicon or FPGA pilot runs it and keep the row for the golden-model check.
11. **Note feature pressure.** In `## Scope`, name the hardware feature each class stresses (non-GEMM operations and KV cache for LLMs, convolution data reuse for CNNs, always-on power for keyword spotting), so S4 can trade workloads against features.
12. **Sanity-check the numbers** with the sizing formulas in the reference (weight bytes, decode bandwidth bound, KV-cache size, operations per frame). If a target breaks a bound for any plausible memory or array, fix it or explain it.
13. **Write the file** from `${CLAUDE_SKILL_DIR}/templates/workload-catalogue.md`; fill the document control table (Document `{{DOC_PREFIX}}-PR-WORKLOAD-CATALOGUE` (replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`), Version `0.1`, Status `Draft`, today's date, Owner `product-manager`) and the matching first row of `## Revision history`, then `## Benchmark alignment` (row to benchmark task) and `## Metric definitions`. On every later change, bump the minor version and add a revision row; never set `Approved` or `1.0` yourself (the gate skill does that at G1). Delete every `EXAMPLE` line.

## Quality checks

```bash
npu-trace validate docs/product-research/concept/workload-catalogue.md
npu-gate check G1 --partial S1     # workloads_valid and no_placeholders must pass
grep -n "EXAMPLE" docs/product-research/concept/workload-catalogue.md   # must print nothing
```

Then check by reading:

- Every pursued idea and segment has at least one workload; every class left out is explained in `## Scope`.
- Every speed row has a matching accuracy row; every row names one metric.
- Every number carries a tag defined in `## Sources` or `## Assumptions`; benchmark names match the pages read, with the round stated; nothing is dated after `as_of`.
- No cell is empty or holds `TBD`, `TBC`, `TODO`, `XXX` or a lone `?`.
- The document control table and the revision history agree (`docs_versioned` in the partial G1 check); with `automotive` true, automotive workloads and their operating conditions are listed.

## Pitfalls

- **LLM by default.** Catalogue the classes the brief needs; a CNN accelerator or a keyword spotter has no TTFT row.
- **Anachronistic benchmarks.** With a past `as_of`, a suite released later cannot be the target; name what existed then.
- **Stale benchmark names.** MLPerf task names, models and rounds change; verify on the current page and state the round. Do not invent suffixes for task identifiers.
- **Edge LLM latency limits.** In the MLPerf Edge suite the LLM scenarios carry no TTFT or TPOT limit; the datacenter Server scenario does. Do not copy datacenter limits into edge targets as benchmark rules.
- **Peak TOPS as a target.** Targets are workload metrics, not peak TOPS.
- **Speed without accuracy.** INT4 or INT8 results without an accuracy row are not comparable.
- **Generic benchmarks first.** For a non-ML SoC, CoreMark-style scores follow the brief's own success criteria; they must not set the architecture on their own.
- **Licences.** Some reference models are research-only or non-commercial; fine for evaluation, a risk for a product demo.
- **Pilot overreach.** The pilot proves the architecture bit-exact on a small model, not production speed.

## References

- [references/mlperf-and-reference-models.md](references/mlperf-and-reference-models.md): workload classes and metrics, verified MLPerf Inference v6.1 edge tasks (including vision), MLPerf Client v2.5 and MLPerf Tiny (read 2026-12-13), model cards, sizing formulas, pilot workload guidance, use-case adaptation, vision and camera rows (section 13), model-size scaling (section 14).
- [templates/workload-catalogue.md](templates/workload-catalogue.md): output skeleton with example rows.
- Contract §3 (WL IDs) and §4 (Workload table): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
