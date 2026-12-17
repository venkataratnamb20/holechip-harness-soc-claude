# ADR-0011: Requantisation bit-exact with TensorFlow Lite Micro's reference kernels

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, ml-numerics-engineer; to be accepted by the example's product owner at G3
- Stage: S4 (rework after the independent architecture review)
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-SW-002, REQ-PERF-007, ADR-0003, BLK-npu, BLK-afe, BLK-pilot-mac

## Context

ADR-0003 fixed INT8 weights and activations, 32-bit accumulation and per-channel requantisation, without fixing the rounding. Golden model v1 rounded once, ties away from zero. TensorFlow Lite Micro rescales with `MultiplyByQuantizedMultiplier`: by default gemmlowp's rounding doubling high multiply and a rounding shift (two roundings); single rounding only when built with `TFLITE_SINGLE_ROUNDING`, and then ties go towards plus infinity [S1][S2]; CMSIS-NN's `arm_nn_requantize` follows the same switch [S3]. Version 1 matched neither. The requirements' accuracies rest on the MLPerf Tiny INT8 models in that runtime (91.6 % top-1 against 90 %, AUC 0.86 against 0.85 [S4]), and the anomaly-detection margin is 0.01 AUC.

## Options

| Option | Summary | For | Against |
| --- | --- | --- | --- |
| A | Hardware rounds as TFLM's default build (two roundings) | Bit-exact with the default runtime and CMSIS-NN; the published accuracies carry over; the SDK compares the NPU with the reference kernels word for word | Up to 0.75 LSB of error at a right shift of one (0.5078 at the DS-CNN's factors) |
| B | Hardware rounds once, ties towards plus infinity (TFLM single-rounding build) | 0.5 LSB everywhere | The SDK must ship a single-rounding TFLM build for every comparison and accuracy run; the published results were not made with it |
| C | Keep version 1 (one rounding, ties away) | — | Matches no runtime; the accuracy targets rest on an argument, not a result |

## Decision

We choose A: `npu_golden.quant.requantize` implements gemmlowp's two steps exactly, the NPU, the audio front end's output stage and the pilot slice use it, and factors of one or more (left shifts) go to the CPU. Average pooling rounds as TFLM's reference kernel. The golden run RUN-ac1cffa268 measures 0.461 LSB on requantisation vectors and 0.5018 LSB on the WL-15 layer, within bounds of 0.76 and 0.51.

## Consequences

- An INT8 model on SIM-1 produces the logits of the reference runtime, so REQ-NUM-002 and REQ-NUM-003 rest on the cited results, verified again on the FPGA prototype (VP-007, VP-008).
- The pilot proves the same rounding on silicon (REQ-PERF-007).
- The NPU's requantiser needs a 32 × 31-bit multiply and two rounding adders per lane group; ADR-0003's area estimate already includes the multiply.

## Sources

- [S1] TensorFlow, `tensorflow/lite/kernels/internal/common.cc`, https://raw.githubusercontent.com/tensorflow/tensorflow/master/tensorflow/lite/kernels/internal/common.cc, source pack `tflite-common-cc`, accessed 2026-12-17.
- [S2] Google, gemmlowp `fixedpoint/fixedpoint.h`, https://raw.githubusercontent.com/google/gemmlowp/master/fixedpoint/fixedpoint.h, source pack `gemmlowp-fixedpoint`, accessed 2026-12-17.
- [S3] Arm, CMSIS-NN `Include/arm_nnsupportfunctions.h`, https://raw.githubusercontent.com/ARM-software/CMSIS-NN/main/Include/arm_nnsupportfunctions.h, source pack `cmsis-nn-support-functions`, accessed 2026-12-17.
- [S4] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597, https://ar5iv.arxiv.org/html/2106.07597, sections 4.3 and 4.4, read on the web on 2026-12-17; not pinned.
