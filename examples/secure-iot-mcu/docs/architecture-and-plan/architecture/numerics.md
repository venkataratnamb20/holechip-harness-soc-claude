# Numerics: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-NUMERICS | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

The number formats and error bounds of every SIM-1 datapath, each implemented bit-exactly by a golden function and measured in golden run RUN-8c1ebd2bb6. SIM-1 has one reduced-precision engine, the INT8 NPU (REQ-NUM-001, ADR-0003); its crypto datapaths are exact, so for them this document is the datapath-width table the numerics skill prescribes for a non-ML SoC, with bound 0.

## 1. Number formats

- **NPU.** INT8 weights, symmetric per output channel; INT8 activations per tensor; INT32 accumulators; INT32 biases; per-channel requantisation to INT8 with a 31-bit fixed-point multiplier and a right shift, rounding half away from zero, then saturation; ReLU as a clamp at zero [S1][S2]. Pilot and production use the same formats (ADR-0003, ADR-0001), so the 2x2 pilot proves the production datapath (REQ-PERF-007).
- **AES and AES-CCM.** Bytes in, bytes out; GF(2^8) arithmetic on an iterative 128-bit datapath in production and an 8-bit serial datapath on the pilot; keys of 128 and 256 bits (REQ-SEC-004). Exact.
- **SHA-256 and HMAC.** 32-bit unsigned words, addition modulo 2**32, 512-bit blocks (REQ-SEC-005). Exact.
- **P-256.** 256-bit unsigned integers modulo p or n, processed by the big-number engine's 256-bit datapath (REQ-SEC-006). Exact.

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | exact integer MAC | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-PERF-003 |
| requantize | — | — | INT32 | INT8 | 31-bit multiplier and shift, round half away, saturate | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001 |
| depthwise convolution | INT8 | INT8 | INT32 | INT32 | exact integer MAC, zero padding | 0 | abs | npu_golden.conv.depthwise_conv_i8 | REQ-NUM-001, REQ-PERF-001 |
| pointwise layer | INT8 | INT8 | INT32 | INT8 | GEMM, INT32 bias, per-channel requantise, ReLU | 0.51 | lsb | npu_golden.conv.pointwise_layer_i8 | REQ-PERF-007, REQ-NUM-001 |
| AES encrypt | — | UINT8 | — | UINT8 | FIPS 197 cipher, S-box by GF(2^8) inverse | 0 | abs | npu_golden.aes.encrypt_block | REQ-SEC-004, REQ-PERF-008 |
| AES decrypt | — | UINT8 | — | UINT8 | FIPS 197 inverse cipher | 0 | abs | npu_golden.aes.decrypt_block | REQ-SEC-004 |
| AES-CCM | — | UINT8 | — | UINT8 | SP 800-38C CBC-MAC and CTR | 0 | abs | npu_golden.ccm.ccm_encrypt | REQ-SEC-004, REQ-PERF-005 |
| SHA-256 | — | UINT8 | UINT32 | UINT8 | FIPS 180-4, 64 rounds per block | 0 | abs | npu_golden.sha256.sha256 | REQ-SEC-005, REQ-PERF-004 |
| HMAC-SHA-256 | — | UINT8 | UINT32 | UINT8 | FIPS 198-1 over SHA-256 | 0 | abs | npu_golden.sha256.hmac_sha256 | REQ-SEC-005 |
| ECDH P-256 | — | — | — | UINT8 | Montgomery ladder, Jacobian coordinates | 0 | abs | npu_golden.p256.ecdh | REQ-SEC-006, REQ-PERF-006 |
| ECDSA P-256 verify | — | UINT8 | — | — | u1 G + u2 Q, x mod n compared with r | 0 | abs | npu_golden.p256.ecdsa_verify | REQ-SEC-001, REQ-SEC-006 |

Every Max error above is the function's manifest bound, and RUN-8c1ebd2bb6 measured at or below it: 0 for the nine exact functions, 0.461 LSB for requantize and 0.4994 LSB for the pointwise layer against 0.51 LSB. The rounding bound is half an LSB plus the multiplier's relative error of 2**-31 [S2][A1].

## 3. Accumulator widths

- A dot product of K INT8 x INT8 terms needs `required_acc_bits(K)` bits (`npu_golden.gemm`): 19 bits for the 3 x 3 depthwise filters (K = 9), 21 for the first DS-CNN convolution (K = 40), 22 for the pointwise layers and the classifier (K = 64), 25 for the autoencoder's 640-input layer (K = 640) [A2]. INT32 leaves at least 7 bits of headroom for the bias.
- Datapath widths of the exact engines: AES state 128 bits (pilot 8 bits per cycle), SHA-256 state 256 bits in eight 32-bit words, P-256 operands 256 bits with 512-bit products in the big-number engine [S3].

## 4. Model-level accuracy

- REQ-NUM-002 (at least 90 % top-1 on WL-02) and REQ-NUM-003 (AUC of at least 0.85 on WL-06) are the MLPerf Tiny quality targets, which its reference INT8 models are built to meet [S4]. SIM-1's integer datapath equals TensorFlow Lite Micro's INT8 arithmetic (per-channel weights, 31-bit multiplier, round half away) [A3], so the accuracy of an INT8 model on SIM-1 is the accuracy of the same model in that runtime.
- Acceptance: both models run bit-exactly against the golden functions on the FPGA prototype and reach their targets on the benchmark test sets (verification plan, S5).

## Sources

- [S1] ADR-0003 (`docs/decisions/ADR-0003-npu-numerics-int8.md`): INT8 weights and activations, 32-bit accumulation, per-channel requantisation.
- [S2] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877 (fixed-point multiplier and shift).
- [S3] lowRISC, OpenTitan OTBN introduction, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn` (256-bit wide data registers, 512-bit shift), accessed 2026-12-16; OpenTitan AES theory of operation, source pack `opentitan-aes` (128-bit datapath).
- [S4] Project file `docs/product-research/concept/workload-catalogue.md` (SECUREIOTMCU-PR-WORKLOAD-CATALOGUE), its S1: MLPerf Tiny quality targets of 90 % top-1 and 0.85 AUC.

## Assumptions

- [A1] Bounds of 0.51 LSB: half an LSB of output rounding plus 0.01 LSB of headroom for the 2**-31 multiplier error; measured worst cases on 50,000 and 20,000 random inputs were 0.499998 and 0.499989 LSB (`model/npu_golden/vectors.py`).
- [A2] Kernel sizes from the WL-01 and WL-04 layer shapes in `workload-analysis.md`.
- [A3] TensorFlow Lite Micro's INT8 reference kernels use the same per-channel fixed-point requantisation; to be confirmed by running the SDK's kernels against the golden vectors on the FPGA prototype.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First numerics for SIM-1: INT8 NPU path and exact crypto datapaths, bounds checked against RUN-8c1ebd2bb6 |
