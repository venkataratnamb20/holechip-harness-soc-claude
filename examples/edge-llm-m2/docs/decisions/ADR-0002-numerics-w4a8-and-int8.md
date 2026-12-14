# ADR-0002: Numerics: 4-bit group-wise weights with 8-bit activations, and INT8

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer; accepted by the example's product owner
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-008, REQ-PERF-002, WL-03, WL-06

## Context

Decode of 1-3B models is memory-bound: the bytes of weights read per token set the speed [A1]. The accuracy targets are at least 97% (3B) and 95% (1B) of the BF16 MMLU score (WL-03, WL-06). Meta's quantised Llama 3.2 releases use 4-bit group-wise weights (group size 32) with 8-bit per-token dynamic activations and keep 97.8% (3B, SpinQuant: 62 against 63.4) and 95.9% (1B, SpinQuant: 47.3 against 49.3) of the BF16 MMLU score [S1][S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | W4A8 (4-bit group-wise weights, 8-bit activations) for LLMs, INT8 for vision | Halves weight bytes against INT8, so the decode bound doubles; published accuracy meets WL-03 and WL-06 | Group scales and 4-bit unpacking add datapath | [S1][S2] |
| B | INT8 weights and activations everywhere | Simplest datapath; best accuracy | 3B model about 3.2 GB of weights: decode bound about 10.6 tokens/s at 34.1 GB/s, too close to the 8 tokens/s target, and less room in 4 GB | [A1] |
| C | W4A4 or lower | Fewer bytes, more TOPS on paper | No published accuracy on the reference models in the pages read; risk to WL-03 | [S1] |

## Decision

We choose option A, because it is the only option with published accuracy that meets WL-03 and WL-06 and a decode bound (about 14 tokens/s on the 3B model) comfortably above the 8 tokens/s target [S1][A1]. W4A8 MACs run at twice the INT8 rate by splitting each 8 x 8 multiplier into two 4 x 8 products, so the 20.48 TOPS W4A8 figure counts W4A8 operations, not W4A4.

## Consequences

- Positive: decode bound and capacity fit the MVP memory; the pilot proves the same W4A8 datapath at small scale (REQ-NUM-008).
- Negative and accepted trade-offs: the datasheet's 4-bit TOPS figure is W4A8 and is not directly comparable with vendors that quote W4A4 INT4 TOPS (Hailo-10H quotes 40 TOPS INT4 without stating the activation width).
- Follow-ups: REQ-NUM-001 to REQ-NUM-003 and REQ-NUM-008; the S4 numerics model confirms the 8-bit KV cache.
- How to revisit: published accuracy for W4A4 on the reference models, or a WL-03 miss in the S4 numerics model.

## Assumptions

- [A1] Arithmetic: 34.1 GB/s ÷ 2.435 GB (4-bit file) ≈ 14 tokens/s; 3.21B parameters at 8 bits ≈ 3.2 GB → about 10.6 tokens/s.

## Sources

- [S1] Meta, Llama 3.2 1B model card, read 2026-12-14: 4-bit group-wise weights (group size 32), 8-bit per-token dynamic activations; SpinQuant file 2,435 MB for 3B. https://huggingface.co/meta-llama/Llama-3.2-1B
- [S2] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU BF16 63.4 and SpinQuant 62 (3B); 49.3 and 47.3 (1B). https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
