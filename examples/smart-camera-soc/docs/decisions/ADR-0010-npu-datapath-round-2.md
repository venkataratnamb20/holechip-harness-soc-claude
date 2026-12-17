# ADR-0010: NPU datapath: weight-stationary array, unsigned operand modes, no weight compression

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, with the ml-numerics-engineer, the compiler-engineer and the rtl-designer; to be accepted by the user at G3
- Stage: S4
- Related: REQ-NUM-001, REQ-NUM-002, REQ-SW-002, REQ-PERF-001, REQ-PERF-002, REQ-AREA-001, CAND-02, DP-02, RISK-017, RISK-019, RISK-022, ADR-0004, ADR-0006

## Context

The independent architecture review of 2026-12-16 found four gaps in CAND-02's datapath [S1]:

- the softmax of the C2PSA attention block was UINT8 over rows of 400 tokens, whose output LSB (1/256) is coarser than the 1/800 that a 400-long row needs, and the attention-value product then multiplied UINT8 probabilities that no golden function defined [S1][S3];
- YOLO11n's first layer reads the scaler's UINT8 RGB image, which the INT8-only array could not take without an undocumented offset correction;
- weight decompression was a feature of the DMA without a format, a golden function or a VP row;
- the logic budget gave the array 500 gate equivalents (GE) per MAC, against 600 µm² per MAC in the area model, a contradiction; the pilot's own budget is 625 GE per MAC for a simpler output-stationary PE [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A. Keep the first draft | UINT8 softmax, INT8-only array, weight decompression, run-time weight- or output-stationary PE | No rework | Breaks the 1/(2n) rule at 400 tokens; first layer and attention-value product undefined; logic budget inconsistent | [S1] |
| B. UINT16 softmax, UINT8 operand mode, weight-stationary PE | `softmax_i8_u16` for the attention rows; a 9-bit activation input on each PE so UINT8 pixels and UINT8 bytes of UINT16 probabilities multiply exactly; partial sums of 22 bits inside the array and INT32 accumulation in 32 lanes at its foot; no weight decompression | Every data-transforming mode has a golden function; the PE stays close to the pilot's 625 GE | The pilot's output-stationary dataflow is not the production dataflow | [S2][S3] |
| C. As B with offset correction instead of a UINT8 mode | Subtract 128 from unsigned operands and correct with column sums | INT8-only PE | The attention-value correction needs run-time column sums of V on the vector unit; two more passes per head | [S3] |

## Decision

We choose option B:

- **Softmax.** The C2PSA attention softmax is `softmax_i8_u16` (UINT16, rows up to 32,767); the distribution focal loss keeps the UINT8 `softmax_i8` (16-bin rows) [S3].
- **Operand modes.** The array multiplies INT8 or UINT8 activations by INT8 weights. The attention-value product runs as two UINT8 passes, the high and low bytes of each UINT16 probability, combined as `(high << 8) + low` in the post-processing unit's 40-bit register (`gemm_u16i8`). YOLO11n's layer 0 takes the UINT8 image directly (`conv2d_u8i8`) [S3].
- **Weight-stationary only.** The production PE holds a double-buffered INT8 weight and adds 32 products into a 22-bit partial sum; 32 INT32 accumulator lanes at the array's foot add the row tiles of longer reductions. About 650 GE per PE, the pilot's 625 GE plus the double-buffered weight [S2][A1].
- **No weight decompression.** YOLO11n's 2.6 MB of weights are 52 of the NPU's 450 MB/s [S4]; a decoder would save a few per cent of the NPU's traffic for a format, a golden function and verification. `LOAD` copies plain data.
- **Smaller units sized from the layer count.** The post-processing unit has 16 requantisation lanes, not 32: YOLO11n's finished outputs leave the array at 4.64 per cycle on average, and only 36,192 of 3,554,176 array cycles are in layers that produce more than 16 per cycle (import run RUN-c42e428a2f). The vector unit has 32 INT8 lanes (256-bit SIMD), not 64: WL-01 and WL-03 need 0.8 and 3.0 GOPS of vector work [S4].

## Consequences

- Positive: the numerics table, the ISA and the golden model agree on every data-transforming mode; the golden vectors reach the production sizes (golden run RUN-05fb406876); the NPU's logic re-derives at about 1,020 kGE from consistent GE and area figures (SMARTCAMERASOC-AP-BLOCK-BUDGET).
- Negative and accepted trade-offs: the pilot proves the multiplier, the requantisation and the control but not the weight-stationary dataflow; a layer whose outputs exceed 16 per cycle (YOLO11n's layer 0 and two 1 x 1 layers) is throttled by the post-processing unit, about 1 % of the array's cycles (RUN-c42e428a2f); the attention-value product takes two array passes.
- Follow-ups: the S6 RTL of the PE with its 9-bit activation input; the cycle-level check of the post-processing throttle and the vector unit in S7 (RISK-017); the logic tree's thin headroom (RISK-022).
- How to revisit: a 22 nm synthesis that puts the PE above 700 GE [A1], or a compiler study that wants output-stationary tiles for small layers.

## Assumptions

- [A1] The PE estimate adds 6 flops (the second weight register and the wider partial-sum register) to the pilot's 625 GE per MAC, about 30 GE at about 5 GE per flop; Low confidence until S6 synthesis.

## Sources

- [S1] Independent architecture review of this project, 2026-12-16, kept in the plugin repository at `evals/reports/phase2/architecture-review/smart-camera-soc.md`: findings G3-H7, G3-H10, G3-H11, G3-H12 and G4-H1.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): pilot MAC array 10 kGE for 16 MACs, assumption A2.
- [S3] Project files `docs/architecture-and-plan/architecture/numerics.md` (SMARTCAMERASOC-AP-NUMERICS) and `isa.md` (SMARTCAMERASOC-AP-ISA).
- [S4] Project file `docs/architecture-and-plan/architecture/workload-analysis.md` (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS): WL-01 2.6 MB of weights and 22.5 MB per frame; vector-unit work 0.04 GOP per WL-01 frame and 0.1 GOP per WL-03 frame.
