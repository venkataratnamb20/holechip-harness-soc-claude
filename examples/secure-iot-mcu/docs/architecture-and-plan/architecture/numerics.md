# Numerics: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-NUMERICS | 0.2 | Draft | 2026-12-17 | ml-numerics-engineer |

The number formats and error bounds of every SIM-1 datapath, each implemented bit-exactly by a golden function and measured in golden run RUN-ac1cffa268. SIM-1 has two reduced-precision datapaths, the INT8 NPU (REQ-NUM-001, ADR-0003) and the always-on audio front end; its crypto datapaths are exact, so for them this document is the datapath-width table the numerics skill prescribes for a non-ML SoC, with bound 0.

## 1. Number formats

- **NPU.** INT8 weights, symmetric per output channel; INT8 activations per tensor; INT32 accumulators; INT32 biases; per-channel requantisation with a 31-bit fixed-point multiplier and a right shift, rounded exactly as TensorFlow Lite Micro's default reference kernels round: gemmlowp's `SaturatingRoundingDoublingHighMul` (ties towards plus infinity) then `RoundingDivideByPOT` (ties away from zero) [S5][S6][S7], then the zero point and saturation; ReLU as a clamp at zero. Multipliers below one only (right shifts of 31 to 62); a layer whose factor is one or more runs on the CPU. Average pooling divides the window sum with TFLM's rounding (ties away from zero). Pilot and production use the same formats (ADR-0003, ADR-0001), so the 2x2 pilot proves the production datapath (REQ-PERF-007).
- **Audio front end.** 1-bit PDM at 800 kHz; a 4th-order CIC (26-bit integrators), a Q15 half-band FIR and a DC blocker with 8 extra state bits to INT16 PCM at 16 kHz; MFCCs as the MLPerf Tiny keyword-spotting features [S8][S9]: a Q20 Hann window keeping 8 fraction bits, a 512-point FFT on 34-bit values with Q20 twiddles, an integer square root, Q15 mel weights into a 56-bit accumulator, a Q12 base-2 logarithm (257-entry table, linear interpolation) and Q16 DCT coefficients, giving MFCCs in Q8; the INT8 model input is `requantize` of them.
- **AES and its modes.** Bytes in, bytes out; GF(2^8) arithmetic on an iterative 128-bit datapath in production and an 8-bit serial datapath on the pilot; keys of 128 and 256 bits; CBC and CTR chaining in the IV registers; GHASH as a GF(2^128) product, 8 bits of the operand per cycle (REQ-SEC-004). Exact.
- **SHA-256 and HMAC.** 32-bit unsigned words, addition modulo 2**32, 512-bit blocks (REQ-SEC-005). Exact.
- **P-256.** 256-bit unsigned integers modulo p or n, processed by the big-number engine's 256-bit datapath (REQ-SEC-006). Exact.
- **TRNG health tests.** 4-bit raw symbols; integer run and window counters (REQ-SEC-007). Exact.

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | exact integer MAC; dense layers and the classifier | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-PERF-002 |
| requantize | — | — | INT32 | INT8 | TFLM double rounding: gemmlowp high multiply then rounding shift, zero point, saturate | 0.76 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-SW-002 |
| convolution | INT8 | INT8 | INT32 | INT32 | exact integer MAC, stride, TensorFlow same or valid padding | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-001, REQ-PERF-001 |
| depthwise convolution | INT8 | INT8 | INT32 | INT32 | exact integer MAC, zero padding | 0 | abs | npu_golden.conv.depthwise_conv_i8 | REQ-NUM-001, REQ-PERF-001 |
| pointwise convolution layer | INT8 | INT8 | INT32 | INT8 | GEMM, INT32 bias, per-channel requantise, ReLU | 0.51 | lsb | npu_golden.conv.pointwise_layer_i8 | REQ-PERF-007, REQ-NUM-001 |
| average pooling | — | INT8 | INT32 | INT8 | window sum, division rounded half away (TFLM) | 0.5 | lsb | npu_golden.conv.avgpool_i8 | REQ-PERF-001, REQ-NUM-002 |
| keyword detection | — | INT8 | — | UINT8 | arg-max (lowest index on ties), threshold, class mask, M-of-N vote | 0 | abs | npu_golden.kws.kws_detect | REQ-PWR-003, REQ-PERF-001 |
| PDM decimation | — | UINT8 | INT32 | INT16 | CIC order 4 by 25, half-band FIR by 2, DC blocker | 3.2 | lsb | npu_golden.afe.pdm_decimate | REQ-IF-006, REQ-PWR-003 |
| MFCC | — | INT16 | INT64 | INT32 | Hann, 512-point FFT, magnitude, 40 mel bands, log, DCT-II; Q8 output | 0.02 | abs | npu_golden.afe.mfcc_frame | REQ-PWR-003, REQ-NUM-002 |
| AES encrypt | — | UINT8 | — | UINT8 | FIPS 197 cipher, S-box by GF(2^8) inverse | 0 | abs | npu_golden.aes.encrypt_block | REQ-SEC-004, REQ-PERF-008 |
| AES decrypt | — | UINT8 | — | UINT8 | FIPS 197 inverse cipher | 0 | abs | npu_golden.aes.decrypt_block | REQ-SEC-004 |
| AES-CBC encrypt | — | UINT8 | — | UINT8 | SP 800-38A CBC | 0 | abs | npu_golden.modes.cbc_encrypt | REQ-SEC-004 |
| AES-CBC decrypt | — | UINT8 | — | UINT8 | SP 800-38A CBC | 0 | abs | npu_golden.modes.cbc_decrypt | REQ-SEC-004 |
| AES-CTR | — | UINT8 | — | UINT8 | SP 800-38A CTR, 128-bit or 32-bit counter | 0 | abs | npu_golden.modes.ctr_crypt | REQ-SEC-004 |
| AES-GCM encrypt | — | UINT8 | — | UINT8 | SP 800-38D: GCTR and GHASH, 12- to 16-byte tag | 0 | abs | npu_golden.modes.gcm_encrypt | REQ-SEC-004 |
| AES-GCM decrypt | — | UINT8 | — | UINT8 | SP 800-38D, no plaintext released on a tag mismatch | 0 | abs | npu_golden.modes.gcm_decrypt | REQ-SEC-004 |
| AES-CCM encrypt | — | UINT8 | — | UINT8 | SP 800-38C CBC-MAC and CTR | 0 | abs | npu_golden.ccm.ccm_encrypt | REQ-SEC-004, REQ-PERF-005 |
| AES-CCM decrypt | — | UINT8 | — | UINT8 | SP 800-38C, no plaintext released on a tag mismatch | 0 | abs | npu_golden.ccm.ccm_decrypt | REQ-SEC-004, REQ-PERF-005 |
| SHA-256 | — | UINT8 | UINT32 | UINT8 | FIPS 180-4, 64 rounds per block | 0 | abs | npu_golden.sha256.sha256 | REQ-SEC-005, REQ-PERF-004 |
| HMAC-SHA-256 | — | UINT8 | UINT32 | UINT8 | FIPS 198-1 over SHA-256 | 0 | abs | npu_golden.sha256.hmac_sha256 | REQ-SEC-005 |
| ECDH P-256 | — | — | — | UINT8 | Montgomery ladder, Jacobian coordinates | 0 | abs | npu_golden.p256.ecdh | REQ-SEC-006, REQ-PERF-006 |
| ECDSA P-256 verify | — | UINT8 | — | — | u1 G + u2 Q, x mod n compared with r | 0 | abs | npu_golden.p256.ecdsa_verify | REQ-SEC-001, REQ-SEC-006 |
| ECDSA P-256 sign | — | UINT8 | — | — | k G, s = k^-1 (z + r d) mod n, with the nonce as input | 0 | abs | npu_golden.p256.ecdsa_sign | REQ-SEC-006 |
| TRNG health tests | — | UINT8 | — | UINT8 | SP 800-90B repetition count and adaptive proportion tests | 0 | abs | npu_golden.trng.health_tests | REQ-SEC-007 |

Every Max error above is the function's manifest bound, and RUN-ac1cffa268 measured at or below it: 0 for the 19 exact functions; 0.461 LSB for requantize and 0.5018 LSB for the pointwise layer against 0.76 and 0.51 LSB; 0.5 LSB for average pooling (exact halves); 1.406 LSB for PDM decimation against 3.2 LSB; 0.006521 for MFCC against 0.02. The bounds are worst cases derived from the arithmetic [A1], not only measurements: requantize is 0.5 LSB plus 2**-(s − 30), at most 0.75 at the smallest right shift and 0.5078 for the DS-CNN's factors; the decimator's two roundings, doubled by the DC blocker, plus its state rounding stay under 3.1 LSB; the MFCC bound covers the measured worst case (pure tones and frames down to about −70 dBFS) with a factor of three. The crypto vectors start with published known answers (FIPS 197 B, SP 800-38A F.2.1 and F.5.1, the GCM specification's test case 4, SP 800-38C example 1, NIST CAVS ECC CDH P-256 COUNT 0, RFC 6979 A.2.5), and the project's tests add SP 800-38A F.2.5 and F.5.5, GCM test cases 1 to 3 and SP 800-38C example 2 (`golden-model.md`).

## 3. Accumulator widths

- A dot product of K INT8 × INT8 terms needs `required_acc_bits(K)` bits (`npu_golden.gemm`): 19 bits for the 3 × 3 depthwise filters (K = 9), 21 for the first DS-CNN convolution (K = 40), 22 for the pointwise layers and the classifier (K = 64), 25 for the autoencoder's 640-input layer (K = 640) [A2]. INT32 leaves at least 7 bits of headroom for the bias. The golden vectors exercise the extreme: 640 products of −128 × −128 give 10,485,760, a 25-bit signed sum, then rescaled by `requantize`'s first vector.
- Audio front end [A3]: the CIC's gain is 25^4 = 390,625 (19 bits) on ±1 inputs, so 26-bit registers hold it with wrap-free headroom; the FFT's 34-bit values hold 2^23 inputs (15 bits plus 8 fraction bits) grown by 2^9 over nine stages; squared magnitudes need 67 bits, held in the square-root unit's input register; the mel accumulator needs 56 bits.
- Datapath widths of the exact engines: AES state 128 bits (pilot 8 bits per cycle), SHA-256 state 256 bits in eight 32-bit words, P-256 operands 256 bits with 512-bit products in the big-number engine [S3].

## 4. Model-level accuracy

- **Cited INT8 results.** The MLPerf Tiny reference models, quantised to INT8 for TensorFlow Lite Micro, reach 91.6 % top-1 on the full keyword-spotting test set against the 90 % target of REQ-NUM-002, and an AUC of 0.86 on ToyADMOS toy car against the 0.85 of REQ-NUM-003 (0.88 before quantisation) [S4]. The anomaly-detection margin is thin, so SIM-1 must not lose accuracy against that runtime.
- **Bit-exact with that runtime.** Every NPU operator reproduces TensorFlow Lite Micro's default reference arithmetic bit for bit: exact INT32 sums, the double-rounding requantisation of `MultiplyByQuantizedMultiplier` [S5][S6] (CMSIS-NN's `arm_nn_requantize` rounds the same way unless built with single rounding [S7]), the reference average pool's rounding and saturation. The golden functions are written from those definitions and tested against hand-computed gemmlowp cases (`model/tests/test_quant.py`); version 0.1 rounded once, ties away from zero, which matches neither the default nor the single-rounding build of TFLM. So an INT8 model on SIM-1's NPU produces the same logits as the runtime whose accuracy [S4] reports.
- **The keyword decision.** The reference models end in softmax; SIM-1 takes the arg-max of the logits instead, which equals the arg-max of the exact probabilities (softmax is monotonic) and can differ from the arg-max of TFLM's INT8 softmax only where that output saturates two classes to the same code. The M-of-N vote filters single-frame false wakes in streaming use; REQ-NUM-002 is a test-set accuracy and does not depend on it.
- **The front end.** The reference keyword model was trained on TensorFlow's floating-point MFCCs (30 ms Hann frames, 20 ms hop, 512-point FFT, magnitude, 40 mel bands from 20 Hz to 4 kHz, `ln(x + 1e-6)`, 10 DCT coefficients) [S8][S9]. SIM-1's integer MFCCs stay within 0.02 of them (measured 0.006521, RUN-ac1cffa268), well under half an INT8 input step for any input scale above 0.04, so the features the NPU sees differ from TFLM's only where a value lies within 0.02 of a rounding boundary. The anomaly-detection features (128 log-mel bands of the ADC signal) are prepared by core firmware in floating point in the Run state (5 µJ per inference in the S3 budget, `performance-model.md`), as in the reference.
- **Acceptance.** Both INT8 models run bit-exactly against the golden functions on the FPGA prototype and reach their targets on the benchmark test sets with features from the hardware front end (VP-007, VP-008).

## Sources

- [S1] ADR-0003 (`docs/decisions/ADR-0003-npu-numerics-int8.md`): INT8 weights and activations, 32-bit accumulation, per-channel requantisation.
- [S2] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877 (fixed-point multiplier and shift).
- [S3] lowRISC, OpenTitan OTBN introduction, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn` (256-bit wide data registers, 512-bit shift), accessed 2026-12-16; OpenTitan AES theory of operation, source pack `opentitan-aes` (128-bit datapath).
- [S4] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597, https://ar5iv.arxiv.org/html/2106.07597, sections 4.3 and 4.4 (keyword spotting: quantised model 91.6 % on the full test set, quality target 90 %; anomaly detection: AUC 0.88 in FP32 and 0.86 after quantisation, target 0.85), read on the web on 2026-12-17 (stored copy of 2026-12-15); not pinned, because arxiv.org is refused by this environment's proxy. Medium confidence.
- [S5] TensorFlow, `tensorflow/lite/kernels/internal/common.cc`, https://raw.githubusercontent.com/tensorflow/tensorflow/master/tensorflow/lite/kernels/internal/common.cc, source pack `tflite-common-cc` (`MultiplyByQuantizedMultiplier`: single rounding only under `TFLITE_SINGLE_ROUNDING`; otherwise `RoundingDivideByPOT(SaturatingRoundingDoublingHighMul(...))`), accessed 2026-12-17.
- [S6] Google, gemmlowp `fixedpoint/fixedpoint.h`, https://raw.githubusercontent.com/google/gemmlowp/master/fixedpoint/fixedpoint.h, source pack `gemmlowp-fixedpoint` (`SaturatingRoundingDoublingHighMul` nudge and truncation; `RoundingDivideByPOT` threshold), accessed 2026-12-17.
- [S7] Arm, CMSIS-NN `Include/arm_nnsupportfunctions.h`, https://raw.githubusercontent.com/ARM-software/CMSIS-NN/main/Include/arm_nnsupportfunctions.h, source pack `cmsis-nn-support-functions` (`arm_nn_requantize`, `CMSIS_NN_USE_SINGLE_ROUNDING`), accessed 2026-12-17.
- [S8] MLCommons, MLPerf Tiny keyword-spotting `get_dataset.py`, https://raw.githubusercontent.com/mlcommons/tiny/master/benchmark/training/keyword_spotting/get_dataset.py, source pack `mlperf-tiny-kws-get-dataset` (`tf.signal.stft` with a Hann window, magnitude, `linear_to_mel_weight_matrix` with 40 bins from 20 Hz to 4,000 Hz, `log(mel + 1e-6)`, `mfccs_from_log_mel_spectrograms`), accessed 2026-12-17.
- [S9] MLCommons, MLPerf Tiny keyword-spotting `kws_util.py`, https://raw.githubusercontent.com/mlcommons/tiny/master/benchmark/training/keyword_spotting/kws_util.py, source pack `mlperf-tiny-kws-util` (16 kHz, 30 ms window, 20 ms stride, 10 DCT coefficients), accessed 2026-12-17.

## Assumptions

- [A1] Bounds: requantize, `requantize_error_bound` in `npu_golden.quant` (0.5 output LSB from the shift, 2**-(s − 30) from the high multiply, plus the multiplier's relative error of 2**-31), 0.76 LSB with headroom; the pointwise layer's factors (10**-3.5 to 10**-2) have right shifts of 6 or more, 0.5078 LSB, bound 0.51; average pooling 0.5 LSB (rounding of an exact mean); PDM decimation 0.5 LSB after the CIC shift through FIR taps summing to about 1.1, 0.5 after the FIR, both at most doubled by the DC blocker, plus 0.5 of state and 0.5 of output rounding, under 3.1 LSB, bound 3.2; MFCC from the measurement with headroom.
- [A2] Kernel sizes from the WL-01 and WL-04 layer shapes in `workload-analysis.md`.
- [A3] Front-end word lengths from the bit growth of each stage of `npu_golden.afe` (CIC gain = ratio^order, FFT growth of one bit per radix-2 stage, squared magnitude twice the value's width); the golden tests exercise full-scale inputs (RUN-ac1cffa268).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First numerics for SIM-1: INT8 NPU path and exact crypto datapaths, bounds checked against the engine-version-1 golden run (superseded) |
| 0.2 | 2026-12-17 | ml-numerics-engineer | RUN-ac1cffa268: requantisation changed to TFLM's default double rounding (bit-exact with the reference runtime); new rows for the first-layer convolution, average pooling, keyword detection, PDM decimation, MFCC, AES-CBC, CTR and GCM, CCM decrypt, ECDSA sign and the TRNG health tests; cited INT8 accuracies; front-end error against the MLPerf Tiny features |
