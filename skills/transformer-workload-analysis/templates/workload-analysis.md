# NX-1 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-WORKLOAD-ANALYSIS | 0.1 | Draft | 2026-12-16 | performance-modeler |

> Operations and external-memory traffic per operator and phase for every reference workload, computed by `npu-perf workload` from `perf/model.toml`. Every row and bullet marked EXAMPLE shows the format only: replace it with the project's own run and delete the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`. Do not type the numbers by hand: paste them from the run and cite its `RUN-` ID.

## 1. Method

- Workload shapes come from `perf/model.toml`; each workload's `source` cites the model card or the workload catalogue row (`WL-` ID): EXAMPLE: WL-01 from its model card [S1], WL-10 from explicit operator counts [A2].
- One MAC is two operations. GOP counts every operator, including softmax, norms, activations and RoPE; MB counts only traffic to and from external memory (weights once per phase pass, KV-cache reads and writes); activations stay on chip.
- Prefill covers the whole prompt with causal attention and the LM head on the last token. Decode is one generated token at the mean context length, prompt plus half the generated tokens: EXAMPLE: 576 [A1] tokens.
- Intensity is operations per byte: GOP divided by MB, scaled from giga and mega to units. A low intensity means the phase is limited by memory bandwidth on any realistic design point; `roofline.md` shows where each design point's ridge sits.

## 2. Operator table

### WL-01: EXAMPLE: 1B-class decoder, W4 A8, KV8

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | prefill | EXAMPLE: QKV projection | 103.1 | 50.33 | 2048 | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: attention | 17.21 | 8.389 | 2052 | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: softmax | 0.3362 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: output projection | 68.72 | 33.55 | 2048 | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: FFN | 824.6 | 402.7 | 2048 | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: norm | 0.1384 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: activation | 0.5369 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: RoPE | 0.06291 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: LM head | 0.5253 | 131.3 | 4 | RUN-1a2b3c4d5e |
| WL-01 | prefill | EXAMPLE: total | 1015 | 626.3 | 1621 | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: QKV projection | 0.2013 | 50.33 | 4 | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: attention | 0.0755 | 9.454 | 7.986 | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: softmax | 0.001475 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: output projection | 0.1342 | 33.55 | 4 | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: FFN | 1.611 | 402.7 | 4 | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: norm | 0.0002703 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: activation | 0.001049 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: RoPE | 0.0001229 | 0 | — | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: LM head | 0.5253 | 131.3 | 4 | RUN-1a2b3c4d5e |
| WL-01 | decode | EXAMPLE: total | 2.55 | 627.3 | 4.065 | RUN-1a2b3c4d5e |

### WL-10: EXAMPLE: keyword-spotting CNN, explicit operators

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-10 | single | EXAMPLE: conv stack | 3.9 | 25 | 156 | RUN-1a2b3c4d5e |
| WL-10 | single | EXAMPLE: total | 3.9 | 25 | 156 | RUN-1a2b3c4d5e |

## 3. Findings

- EXAMPLE: Decode reads every weight once per token, so its intensity (RUN-1a2b3c4d5e, WL-01 decode total) sits far below any design point's ridge: decode throughput is set by DRAM bandwidth, not by the MAC count.
- EXAMPLE: Prefill is compute-bound; the FFN carries most of its operations (RUN-1a2b3c4d5e, WL-01 prefill FFN row), so the MAC array and its utilisation set the time to first token.
- EXAMPLE: Softmax, norms, activations and RoPE add little to the operation count but sit on the critical path of every layer; size their engines for latency, not throughput (see `numerics.md`).
- EXAMPLE: The KV cache at the mean context adds a few percent to decode traffic (RUN-1a2b3c4d5e, WL-01 decode attention row) and grows with the context; long-context workloads need a KV-cache budget in `architecture-spec.md`.

## Not modelled

- EXAMPLE: WL-03 is an accuracy target for WL-02, not a separate load.
- EXAMPLE: WL-02, WL-04 to WL-09: modelled in the next revision once their model shapes are confirmed; their targets are not covered by any KPI until then.

## Sources

- [S1] EXAMPLE: Meta, Llama 3.2 model card (layers, width, heads, vocabulary), https://github.com/meta-llama/llama-models/blob/main/models/llama3_2/MODEL_CARD.md, accessed 2026-12-16.

## Assumptions

- [A1] EXAMPLE: Decode is modelled at the mean context of the WL-01 settings in the workload catalogue (prompt plus half the generated tokens); the worst case at the full context is checked in the KV-cache budget.
- [A2] EXAMPLE: WL-10 operator counts are taken from the reference network's published operation count, rounded; confirm against the exported graph.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: performance-modeler | EXAMPLE: First draft from the first workload run |
