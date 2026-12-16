---
name: memory-hierarchy-sizing
description: Use when S4 must size the memory levels of a candidate - on-chip SRAM capacity and banking, what each level holds, the KV-cache budget, DRAM type, width and bandwidth, weight compression - and write the Memory table of docs/architecture-and-plan/architecture/architecture-spec.md and the sram_kb and dram_gbps of each design point; or when someone asks how much SRAM or bandwidth decode needs or where the KV cache lives.
when_to_use: Trigger phrases include "memory hierarchy", "SRAM size", "KV cache", "DRAM bandwidth", "LPDDR", "weight compression", "on-chip buffer", "bytes per token".
paths:
  - docs/architecture-and-plan/architecture/architecture-spec.md
---

# Memory-hierarchy sizing (S4)

## Purpose

Size the memory levels so the selected architecture can feed its compute: what lives in registers, in on-chip SRAM and in external DRAM, how big each level is, and how much bandwidth each must deliver. For language-model decode, the external bandwidth and the bytes moved per token set the throughput, so this skill decides the most important number of the architecture. Results go into each design point (`sram_kb`, `dram_gbps` in `perf/arch.toml`) and into the Memory table of `architecture-spec.md`. Owner: `performance-modeler`; the chief architect owns the spec (contract §8).

**Other SoCs:** the same table sizes a microcontroller's TCMs, caches, SRAM and flash or an external memory interface; the bandwidth need comes from the use case's bytes per second instead of bytes per token.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk`, `tile`, `profile`.
- `docs/architecture-and-plan/architecture/workload-analysis.md`: MB per token or per inference and the KV-cache traffic per phase.
- Frozen, read only: `docs/product-research/requirements/srs.md` (`REQ-MEM-` capacity and bandwidth, `REQ-PERF-` decode targets), `docs/product-research/requirements/ppa-budget.md` (SRAM capacity and DRAM bandwidth trees), `docs/product-research/requirements/interfaces.md` (memory interface).
- `docs/architecture-and-plan/architecture/sota-survey.md`: on-chip memory of the reference architectures and the `memory` techniques.
- Memory-device data (LPDDR, HBM or SRAM-macro datasheets, JEDEC standards), pinned with `npu-source`.

## Outputs

- `sram_kb` and `dram_gbps` of every `[[point]]` in `perf/arch.toml` (contract §5.3).
- The Memory table in `docs/architecture-and-plan/architecture/architecture-spec.md` (contract §4.1), exact header:

```text
| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
```

| Column | Rule |
| --- | --- |
| `Level` | `L0`, `L1`, `L2`, `DRAM`, `host` or the project's name for the level |
| `Block` | The `BLK-` ID that owns the level, `—` for off-chip memory |
| `Size (KB)`, `Bandwidth (GB/s)` | Numbers; the selected design point's values for SRAM and DRAM |
| `Holds` | What the level stores: weights, activations, KV-cache window, partial sums |
| `Req` | The `REQ-MEM-` (and other) IDs the level serves |

## Procedure

1. **Read the state and the traffic.** Run `npu-state show --json`. From the workload run, take MB per decode token, MB per prefill and the KV-cache share of each.
2. **Set the DRAM bandwidth from the decode target.** Bandwidth needed ≈ MB per token × target tokens per second ÷ 1000 (GB/s), plus the KV-cache growth over the context. Divide by the sustained efficiency of the memory controller (an assumption until measured) to get the interface peak. Compare with the memory types the interface requirement allows and the survey's references; each candidate's `dram_gbps` is one of these options.
3. **Cut bytes per token before buying bandwidth.** Lower weight precision (`weight_bits`), weight compression decompressed in the DMA, KV-cache precision (`kv_bits`) and grouped-query attention all reduce MB per token; each is a `TECH-` row or a numerics decision. Record which a candidate uses; rerun `npu-perf workload` when `perf/model.toml` changes.
4. **Size the SRAM.** The on-chip level must hold: the weight tiles in flight for the array (double-buffered), the activations of one layer at the prefill length, the KV-cache window the scheduler keeps on chip, and the partial sums. Sum them per candidate with the arithmetic shown in architecture-spec.md; round up to the macro sizes the PDK offers. Check the result against the PPA budget's SRAM capacity tree and area.
5. **Decide residency.** For a small model or a shuttle pilot, all weights may fit on chip: then DRAM traffic per token drops to the KV cache and the phase may become compute-bound. Model it as its own design point.
6. **Size the SRAM bandwidth.** The array's operand demand at the design clock (bytes per cycle × clock) sets the on-chip bandwidth and the banking; state it in the Memory table.
7. **Write the design points and the table.** Put each candidate's `sram_kb` and `dram_gbps` into `perf/arch.toml`; after the selection, fill the Memory table with the selected point's values, each row with its `Req`.

## Quality checks

```bash
npu-perf sweep --no-record
npu-trace validate docs/architecture-and-plan/architecture/architecture-spec.md
npu-gate check G3
```

- G3 `arch_spec_valid` checks the Memory table rules and that every `Block` is a defined `BLK-`.
- `allocation_complete` needs every `Must` `REQ-MEM-` cited in a Req cell of a Block, Memory or KPI row.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; run-derived numbers cite their `RUN-` ID. Cite another document by its document ID or a row ID, not by version.
- **Peak bandwidth as sustained.** Refresh, bank conflicts and bus turnaround make sustained DRAM bandwidth lower than the interface peak; carry the efficiency as an assumption.
- **SRAM sized for one layer only.** Double buffering and the KV-cache window are the usual surprises; list every holder.
- **The KV cache at the prompt length.** The cache grows with every generated token; size for the longest context a requirement names.
- **Forgetting the pins.** A wider DRAM interface costs PHY area, pins and package; note it for the selection's area and package criteria.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1 (Memory table), §5.3.
- JEDEC, LPDDR5/5X standard JESD209-5: https://www.jedec.org/standards-documents/docs/jesd209-5c
- W. Kwon et al., "Efficient memory management for large language model serving with PagedAttention", SOSP 2023 (KV-cache sizing): https://arxiv.org/abs/2309.06180
- J. Lin et al., "AWQ: activation-aware weight quantization for LLM compression and acceleration" (weight precision and bytes per token): https://arxiv.org/abs/2306.00978
- R. Pope et al., "Efficiently scaling transformer inference", MLSys 2023: https://arxiv.org/abs/2211.05102
