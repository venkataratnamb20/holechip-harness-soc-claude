# Comparison with ground truth: gemmini (Project Heron)

Run: `evals/runs/round1/gemmini` (G0, G1, G2 recorded in auto mode on 2026-12-14). Ground truth: `evals/socs/gemmini/ground_truth.toml` (Gemmini default configuration, read only after G2 was recorded).

**Contamination warning.** The evaluator recognised the brief as Berkeley's Gemmini at the start of the run (findings.md, F-01). The design numbers were derived from arithmetic in `srs.md` section 4 and `ppa-budget.md`, but the exact hits on 16x16, 256 KiB in 4 banks, 64 KiB, a 4-entry TLB and a 128-bit DMA bus are unlikely to be independent of that recognition. Treat the "match" count as an upper bound on what the skills alone would produce.

| GT category | GT parameter | GT value + unit | Our SPEC row | Our value | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | Systolic array size | 16 x 16 PEs | SPEC-001 | 16 x 16, 256 MACs/cycle | match | Sized as smallest power-of-two array meeting the WL-01 speedup floor (likely recognition-assisted) |
| Compute | Dataflow | OS and WS, selectable at run time | SPEC-007 | WS and OS, selected per operation | match | Came from MR-012 (brief names "dataflow" as a DSE axis) |
| Compute | ResNet50 throughput at 1 GHz | 22.8 frames/s | none (SRS section 4 sizing only) | about 31 frames/s estimate, not a SPEC row | missing | The estimate exists in the SRS sizing but no REQ carries it, and the spec sheet may not add numbers |
| Compute | ResNet50 speedup over in-order Rocket | 2670 x | SPEC-003 | >= 100 x (Min) | off | Floor 27x below actual; host baseline assumed 0.25 MAC/cycle, far too generous for a scalar in-order core |
| Numerics | Input type | SInt(8) | SPEC-008 | INT8 inputs and weights | match | Period-standard INT8 (ADR-0002) |
| Numerics | Accumulator type | SInt(32) | SPEC-008 | INT32 accumulation | match | Same row |
| Numerics | Spatial-array output type | SInt(20) | none | — | missing | Internal datapath width is not prompted by any S3 skill (arguably S4) |
| Numerics | Accumulator read-out scaling | float32 scale, cast to int8, optional ReLU/ReLU6 | SPEC-009 | per-layer scaling to INT8, ReLU, max-pool | match | Partial: scale format (float32) and ReLU6 not specified; max-pool extra |
| Memory | Scratchpad capacity | 256 KiB | SPEC-011 | 256 KiB | match | Tile double-buffering arithmetic rounded up (likely recognition-assisted) |
| Memory | Scratchpad banks | 4 banks | SPEC-011 | 4 banks | match | Same row |
| Memory | Accumulator capacity | 64 KiB | SPEC-012 | 64 KiB of 32-bit entries | match | 1024 rows x 16 columns x 4 B |
| Memory | Accumulator banks | 2 banks | none | — | missing | SPEC-012 gives entry width, not banking |
| Memory | TLB entries | 4 entries | SPEC-017 | 4 entries + host page-table walker | match | Judgement value (likely recognition-assisted) |
| Interfaces | DMA bus width | 128 bits | SPEC-016 | 128-bit coherent system-bus master | match | 16 INT8 values per beat |
| Interfaces | Host attachment | RoCC port of a Rocket or BOOM tile | SPEC-015 | custom instructions on the tightly coupled coprocessor port | match | Given by the brief |
| Clock | Clock of evaluated design | 1 GHz | SPEC-018 | 1 GHz typical | match | Matched to a 16 nm-class host tile |
| Area | Accelerator + one Rocket core (22FFL) | 1,029,000 µm² (1.03 mm²) | SPEC-019 / SPEC-502 | <= 1.5 mm² accelerator; <= 2.0 mm² with host share | within 2x | Caps, not estimates; GT includes a core and still sits under our accelerator-only cap |
| Area | Spatial array area | 116,000 µm² (0.116 mm²) | none (ppa-budget leaf) | 0.25 mm² | off | 2.2x high; ppa-budget has no per-MAC area anchor, so 1,000 µm² per PE was guessed |
| Area | SRAM share of accelerator area | 67.1 % | none (ppa-budget leaves) | 56 % of allocated area (0.60 of 1.08 mm²) | within 2x | Budget split, not a SPEC row |
| Process | Process for paper synthesis | Intel 22FFL | SPEC-501 | lab 16 nm-class FinFET | within 2x | Same FinFET class; foundry not named |
| Process | Processes of fabricated chips | TSMC 16 nm FinFET and Intel 22FFL | SPEC-501 | lab 16 nm-class FinFET via university MPW | match | ADR-0001; harness PDK flag (`ihp-sg13g2`) could not express it |
| Software | Software stack | ONNX Runtime port, C library gemmini.h, bare-metal tests | SPEC-022, SPEC-023 | ONNX import with offload; C library with matmul/conv + raw instructions | match | Given by the brief |

**Counts (22 GT rows):** match 14, within 2x 3, off 2, missing 3, n/a 0.

## Which skill caused each miss

- **ResNet50 frames/s missing (Compute)** — `target-spec-sheet` ("never introduce a new number here") plus `system-requirements-spec`: the throughput estimate lived only in SRS prose (section 4), not in a REQ row, so it could not reach the spec sheet. `nlp-workload-catalogue` steered the WL rows to a host-relative speedup (the brief's metric) and gives no prompt to also state absolute throughput at a clock.
- **Speedup off by 27x (Compute)** — `nlp-workload-catalogue` and `system-requirements-spec`: no guidance or reference for host-CPU baselines (the references cover LLM tokens/s only), so the host rate was a loose [A] guess; the target is a floor, so the miss is conservative.
- **SInt(20) output type, accumulator banks (Numerics, Memory)** — `target-spec-sheet`/`ppa-budget`: the parameter maps prompt for formats and capacities but not internal datapath widths or banking; arguably an S4 item.
- **PE-array area 2.2x high (Area)** — `ppa-budget`: no area-per-MAC or SRAM-density anchors for any node; leaf estimates are unanchored `[A#]` guesses.
- **Process** — `init`/`npu-state init`: the PDK enum allows only open PDKs, so the real choice lives in ADR-0001 and the spec row, while `.npu/state.json` stays wrong.
