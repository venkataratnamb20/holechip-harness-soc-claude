# Competitive brief: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-COMPETITIVE-BRIEF | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: client-npu-ip · Segment: client laptop and desktop SoCs (licensable NPU IP) · MVP scale: one core of 4,096 INT8 MACs, 10.24 TOPS INT8, about a fifth of Intel NPU 4 and AMD XDNA 2 [S4]

## Landscape

- Fifteen products are in `competitors.md` [S1]: eight integrated client NPUs that licensees' SoCs are compared with (Intel NPU 4 and 5, AMD XDNA 2 in Ryzen AI 300 and 400, Qualcomm Snapdragon X and X2 Elite, Apple M5, the CIX P1's NPU) and seven licensable NPU IP lines (Arm Ethos-U85, Cadence Neo, MIPS ARC NPX6, Ceva NeuPro-M, VeriSilicon, Quadric Chimera, Expedera Origin). The scorecard compares eight of them with `OURS` [S2].
- On adjusted totals Intel NPU 4 leads (5.32), then Snapdragon X2 Elite (4.83), then MIPS ARC NPX6 and Quadric Chimera (4.76 each); `OURS` ranks eighth of nine at 3.44, ahead only of Arm Ethos-U85 (3.31) [S2][A1]. On raw totals `OURS` is also eighth (4.92), so the low rank is not an artefact of the evidence discount [S2].
- The licensable competitors that matter most for client SoCs are Quadric, whose first licensee products ship in laptops in 2026 [S6], and the scalable IP lines of MIPS, Cadence and Ceva, which reach 80 TOPS or more per core [S1]. Arm Ethos-U85 stops at 4 TOPS [S1].
- No licensable IP vendor publishes an LLM or ResNet-50 result on a stated configuration, NPU power, or area [S3]; the only comparable workload results are from the integrated NPUs (BM-01 to BM-06) [S3].

## Positioning

Generated with `scorecard.py quadrant` from the scorecard (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Client NPU positioning
    x-axis Low Energy efficiency --> High Energy efficiency
    y-axis Low LLM performance --> High LLM performance
    quadrant-1 Strong on both
    quadrant-2 LLM performance only
    quadrant-3 Weak on both
    quadrant-4 Energy efficiency only
    COMP-intel-npu-4: [0.50, 0.73]
    COMP-amd-xdna-2: [0.50, 0.50]
    COMP-qualcomm-snapdragon-x2-elite: [0.30, 1.00]
    COMP-arm-ethos-u85: [0.50, 0.10]
    COMP-cadence-neo-npu: [0.40, 0.30]
    COMP-mips-arc-npx6: [0.50, 0.30]
    COMP-quadric-chimera-qc-perform: [0.30, 0.30]
    COMP-ceva-neupro-m: [0.50, 0.30]
    OURS: [0.40, 0.26]
```

No product publishes measured energy efficiency on a client workload, so the x axis separates products only by the strength of their claims [S2].

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| First mover in laptops | COMP-quadric-chimera-qc-perform | Licensee laptops ship in 2026; USD 15 M to 20 M licensing revenue in 2025 [S6] | Takes the same second-tier client SoC designs before CN-4K is released in 2028 [S4] |
| Wider configuration range | COMP-mips-arc-npx6, COMP-cadence-neo-npu, COMP-ceva-neupro-m | 1K to 96K MACs; up to 80 TOPS; 4 to 256 TOPS per core [S1] | Scores 9 to 10 against our 7 on IP deliverables, a 0.10-weight criterion [S2] |
| Software maturity of integrated NPUs | COMP-intel-npu-4, COMP-qualcomm-snapdragon-x2-elite | Windows NPU drivers listed by MLPerf Client; public model results (BM-01, BM-03, BM-04) [S1][S3] | Licensees' SoCs are judged against these on Windows features; our software is a plan (6 against 10) [S2] |
| Numerics breadth | COMP-cadence-neo-npu | INT4, INT8, INT16, FP16 and BF16 options [S1] | Leads our numerics score by 1 [S2] |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at one point or more) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | 0.20 | 2.6 | COMP-qualcomm-snapdragon-x2-elite | 10 | -7.4 | Gap (MVP scale) |
| Energy efficiency (tokens/J) | 0.20 | 4 | COMP-intel-npu-4 | 5 | -1 | Gap |
| Memory system (bandwidth, capacity, KV cache) | 0.10 | 5 | COMP-qualcomm-snapdragon-x2-elite | 10 | -5 | Gap |
| Numerics (INT4/INT8/FP8, accuracy retention) | 0.10 | 8 | COMP-cadence-neo-npu | 9 | -1 | Gap |
| Software and model coverage | 0.20 | 6 | COMP-intel-npu-4 | 10 | -4 | Gap |
| IP deliverables and configurability | 0.10 | 7 | COMP-mips-arc-npx6 | 10 | -3 | Gap |
| Cost, area and availability | 0.05 | 2 | COMP-intel-npu-4 | 10 | -8 | Gap (MVP scale) |
| Licence terms and openness | 0.05 | 6 | COMP-arm-ethos-u85 | 5 | +1 | Lead |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Decode on a small LLM, implied weight-read bandwidth | 12 tokens/s on Phi-4-mini, 22.8 GB/s (MR-003) | COMP-qualcomm-snapdragon-x2-elite | 22.196 tokens/s on Llama 3 8B, 88.8 GB/s | WL-01, BM-04, BM-13 [S3] |
| Time to first token, short prompt | 0.5 s at 128 tokens (MR-004) | Phi Silica on a 40+ TOPS NPU (baseline, not a COMP row) | 0.23 s | WL-02, BM-10, BM-14 [S3] |
| ResNet-50 throughput | 600 inferences/s Offline | COMP-qualcomm-snapdragon-x2-elite | 2,364 inferences/s SingleStream | WL-11, BM-06, BM-16 [S3] |

Relative to scorecard leaders only by subset: `OURS` leads Arm Ethos-U85 on numerics (+4), IP deliverables (+2), LLM performance (+1.6) and software (+1); it leads MIPS, Ceva, Intel NPU 4 and AMD XDNA 2 on numerics (+1 to +3) [S2].

### Deliberate MVP scaling

| Gap | Why it is deliberate | Normalised comparison |
| --- | --- | --- |
| LLM performance | One CN-4K core is a fifth of the leaders' peak TOPS by design; Copilot+ needs the four-core option [S4] | Per peak TOPS, the WL-01 target implies 2.23 GB/s per TOPS against 1.35 for Intel NPU 4 and 1.11 for X2 Elite [S2][A2]; decode is memory-bound, so this shows the core is not under-provisioned, not that it is faster |
| Cost, area and availability | The IP is released in 2028; the leaders ship now [S4] | n/a: a release date, not a scale |

Every other gap is real: software (-4), memory system (-5), IP deliverables (-3), numerics (-1) and efficiency (-1) are not explained by the MVP scale [S2].

## Recommended positioning

Position CN-4K as the entry client NPU IP for second-tier and new client SoC vendors: one core for basic AI PCs below 40 TOPS, with the Windows NPU driver and an ONNX Runtime path inside the deliverable and 4-bit-weight numerics native, licensed on terms sized for vendors shipping a few million units [S4]. It does not win on performance, configuration range or software maturity today; Quadric already ships in laptops [S6]. The position holds only if the Windows path (absent from every licensable competitor's published material [S1][S5]) is real by release, so the S4 plan must prove it on an FPGA prototype before any external claim.

## Differentiators for the MRD

Copy these into `## Differentiators` in `docs/product-research/concept/mrd.md` (product manager). The scorecard shows one lead over the best competitor (licence terms, +1); the other bullets rest on a lead over a named subset or on an axis outside the scorecard, as marked.

- **Windows-ready client NPU IP (axis outside the scorecard: ecosystem).** MLPerf Client lists NPU drivers only for Intel, AMD and Qualcomm [S5], and no licensable IP vendor in `competitors.md` documents a Windows NPU driver [S1]; CN-4K's deliverable includes the Windows and Linux drivers and an ONNX Runtime provider (MR-011). This is a target, not yet a lead: software scores 6, behind the integrated NPUs (9 to 10) and level with MIPS, Quadric and Ceva [S2].
- **Native 4-bit weights with 16-bit activations (lead over a named subset).** Numerics 8 against Arm Ethos-U85 4, Ceva 5, Intel NPU 4 6, AMD XDNA 2 7 and MIPS 7; level with Quadric and Snapdragon X2 Elite; one point behind Cadence Neo [S2]. It is the scheme Windows uses for Phi Silica (BM-10) [S3].
- **Licence terms for second-tier client SoC vendors (scorecard lead, +1 over every licensable competitor).** Terms sized for vendors shipping a few million units, with published pilot test vectors (WL-13), against licence terms that no competitor publishes [S2]; evidence is a target until the first licence is signed.
- **Entry-tier core that tiles to Copilot+ (lead over a named subset: Arm Ethos-U85, +2 on IP deliverables).** One core for basic AI PCs and four for 40.96 TOPS [S4]; MIPS, Cadence, Ceva and Quadric scale further, so this is a lead only over Arm's 4 TOPS ceiling [S1][S2].

## Sources

- [S1] Project file `docs/product-research/competition/competitors.md`, version 0.1: 15 products with sources and confidence.
- [S2] Project file `docs/product-research/competition/scorecard.md`, version 0.1: scores, weighted totals (raw and adjusted), gaps and the quadrant chart.
- [S3] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 to BM-16.
- [S4] Project file `docs/product-research/concept/mrd.md`, version 0.1: MVP scope (4,096 MACs, 10.24 TOPS INT8, four cores 40.96 TOPS) and MR-001 to MR-017; release year 2028 from `docs/product-research/concept/ideation.md`, version 0.1.
- [S5] MLCommons, MLPerf Client page, version 2.5, undated: NPU drivers listed for Intel, AMD (Ryzen AI) and Qualcomm (Snapdragon X Elite and X2 Elite). https://mlcommons.org/benchmarks/client/ (accessed 2026-12-14)
- [S6] TechCrunch via Yahoo Finance, "Quadric rides the shift from cloud AI to on-device inference", 2026-01-22: USD 15 M to 20 M licensing revenue in 2025; first licensee products ship in 2026, beginning with laptops. https://finance.yahoo.com/news/quadric-rides-shift-cloud-ai-120000845.html (accessed 2026-12-14)

## Assumptions

- [A1] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the competitor-scorecard skill's configurable default, as in the scorecard.
- [A2] Per-TOPS normalisation as in the scorecard's MVP comparison: 22.8 ÷ 10.24, 64.9 ÷ 48 and 88.8 ÷ 80 GB/s per TOPS.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: landscape, positioning chart, threats, gap tables, deliberate MVP scaling, positioning and four differentiators |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
