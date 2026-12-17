# Golden model: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-GOLDEN-MODEL | 0.2 | Draft | 2026-12-17 | ml-numerics-engineer |

The executable definition of every SIM-1 datapath the RTL must match bit for bit: the NPU's INT8 MAC, convolution, pooling, requantisation and keyword-decision path, the always-on audio front end's PDM decimation and MFCC, and the secure subsystem's AES with its CBC, CTR, GCM and CCM modes, SHA-256, HMAC-SHA-256, P-256 ECDH and ECDSA, and the TRNG health tests. Package `npu_golden` in `model/`, standard library only, template version 4, verified by golden run RUN-ac1cffa268.

## 1. Purpose

- The S7 block benches, S9 gate-level simulation, the FPGA prototype and S14 silicon tests replay `model/vectors/*.jsonl` and must reproduce every output exactly.
- Every data-transforming command of `isa.md` names a Numerics row whose golden function is here (`isa_numerics_mapped`), so no engine mode is left without a reference: NPU.CONV2D, NPU.DWCONV, NPU.PWCONV, NPU.FC, NPU.AVGPOOL, NPU.DETECT, AFE.START, every AES.CRYPT mode, the hash, the big-number engine's programs, the mailbox's CCM, signing, verification and key wrapping, and the TRNG.
- The pilot's two bit-exact workloads are covered: WL-15 by `npu_golden.conv.pointwise_layer_i8` (REQ-PERF-007) and WL-16 by `npu_golden.aes.encrypt_block` (REQ-PERF-008).
- The model started from the plugin's transformer template; following the skill's rule for other SoCs, the transformer operators were removed, `quant`, `gemm` and the vector machinery kept, and the SoC's own datapaths added. It now matches the plugin's current template version (`__template_version__` in `model/npu_golden/__init__.py`, golden run RUN-ac1cffa268): production-size first vectors and stated convolution reductions.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM | INT8 matrices | INT32 matrix |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift, zero point | INT8 (TFLM double rounding) |
| `npu_golden.conv.conv2d_i8` | convolution | INT8 tensor, INT8 kh × kw × Cin × Cout filters, stride, padding | INT32 tensor |
| `npu_golden.conv.depthwise_conv_i8` | depthwise convolution | INT8 tensor, INT8 k × k filters | INT32 tensor |
| `npu_golden.conv.pointwise_layer_i8` | pointwise convolution layer | INT8 activations and weights, INT32 bias, per-channel multipliers and shifts | INT8 (ReLU) |
| `npu_golden.conv.avgpool_i8` | average pooling | INT8 tensor | INT8 per channel |
| `npu_golden.kws.kws_detect` | keyword detection | INT8 logits, threshold, class mask, vote history, M, N | class, score, hit, history, wake |
| `npu_golden.afe.pdm_decimate` | PDM decimation | packed PDM bits at 800 kHz | INT16 PCM at 16 kHz |
| `npu_golden.afe.mfcc_frame` | MFCC | 480 INT16 samples | 10 MFCCs in Q8 |
| `npu_golden.aes.encrypt_block` | AES encrypt | 16- or 32-byte key, 16-byte block | 16-byte block |
| `npu_golden.aes.decrypt_block` | AES decrypt | 16- or 32-byte key, 16-byte block | 16-byte block |
| `npu_golden.modes.cbc_encrypt` | AES-CBC encrypt | key, IV, whole blocks | ciphertext |
| `npu_golden.modes.cbc_decrypt` | AES-CBC decrypt | key, IV, whole blocks | plaintext |
| `npu_golden.modes.ctr_crypt` | AES-CTR | key, counter block, data, counter width | data XOR keystream |
| `npu_golden.modes.gcm_encrypt` | AES-GCM encrypt | key, IV, associated data, plaintext, tag length | ciphertext and tag |
| `npu_golden.modes.gcm_decrypt` | AES-GCM decrypt | key, IV, associated data, ciphertext, tag | plaintext or none |
| `npu_golden.ccm.ccm_encrypt` | AES-CCM encrypt | key, nonce, associated data, payload, tag length | ciphertext and tag |
| `npu_golden.ccm.ccm_decrypt` | AES-CCM decrypt | key, nonce, associated data, ciphertext and tag, tag length | plaintext or none |
| `npu_golden.sha256.sha256` | SHA-256 | bytes | 32 bytes |
| `npu_golden.sha256.hmac_sha256` | HMAC-SHA-256 | key, bytes | 32 bytes |
| `npu_golden.p256.ecdh` | ECDH P-256 | private scalar, peer point | 32-byte shared x |
| `npu_golden.p256.ecdsa_verify` | ECDSA P-256 verify | public point, digest, r, s | true or false |
| `npu_golden.p256.ecdsa_sign` | ECDSA P-256 sign | private scalar, digest, nonce | r, s |
| `npu_golden.trng.health_tests` | TRNG health tests | raw symbols, cutoffs, window | fail flags, longest run, largest count, first failure |

Helpers: `quant.saturating_rounding_doubling_high_mul`, `quant.rounding_divide_by_pot`, `quant.requantize_error_bound`, `modes.gf128_mul`, `modes.ghash`, `afe.halfband_q15`, `afe.mel_weights`, `afe.log2_q12`, `trng.rct_cutoff`, `aes.expand_key`, `ccm.block_operations`, `sha256.compress`, `p256.scalar_mult`, `p256.public_key`. Each module has an independent `*_ref` implementation: float arithmetic for the NPU functions, an exact rational filter for the decimator, TensorFlow's floating-point MFCC from a direct DFT, a textbook AES on a state matrix, a polynomial-basis GHASH and an integer counter for the modes, `hashlib` and `hmac`, affine double-and-add for P-256, slice-based health tests.

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run from the project root, never with `model/` as the working directory, so no cache folders appear under the frozen path.

## 4. Vectors

- One JSON-lines file per function in `model/vectors/`, seeded per function with seed 2026 [A1]; byte strings, PDM bit streams and 256-bit integers as hexadecimal strings; `manifest.toml` records each file's SHA-256, count, measured error, bound and, for the three convolutions, the longest reduction their vectors compute.
- **Production sizes.** The first vectors use the shapes `perf/model.toml` states (`dims`): GEMM at K = 640 and 128 and the all −128 extreme at K = 640; the WL-01 first convolution (49 × 10 × 1 input, 10 × 4 × 64 filters, stride 2, reduction 40); the 25 × 5 × 64 depthwise layer (reduction 9); the WL-15 pointwise layer, 125 positions by 64 to 64 channels (reduction 64); the 25 × 5 × 64 average pool and its extremes; a 30 ms frame of silence and a full-scale square wave; a 251-byte payload for CCM and GCM; a 1 KiB SHA-256 message. RUN-ac1cffa268 records reach 640 for GEMM and reductions 48, 9 and 64 for the three convolutions, so it reports no size gap against `perf/model.toml`.
- **Known answers.** The first crypto vectors are FIPS 197 appendix B [S1], SP 800-38A F.2.1 (CBC) and F.5.1 (CTR) [S2], the GCM specification's test case 4 [S3], SP 800-38C example 1 [S4], NIST CAVS ECC CDH P-256 COUNT 0 [S6] and RFC 6979 A.2.5 [S7]. The tests add FIPS 197 C.1 and C.3, SP 800-38A F.2.5 and F.5.5 (AES-256), GCM test cases 1 to 3, SP 800-38C example 2 (decryption) and the FIPS 180-4 "abc" digest [S5]. Every third GCM and CCM decryption vector carries a corrupted tag and must return none; odd ECDSA verification vectors carry a tampered digest.
- **Independent cross-check.** On 2026-12-17 the AES modes were also compared with OpenSSL (through the Python `cryptography` package, outside the project): 200 random cases each of CBC, CTR and GCM (12-, 16-, 8- and 60-byte IVs), all equal; the RFC 6979 signature verifies under OpenSSL [A2].

## 5. Golden run

RUN-ac1cffa268 (golden, ok, template version 4): 122 tests passed under pytest, none failed or skipped; 24 functions, 64 vectors each, every file matching the manifest. Measured worst errors: 0 for the 19 exact functions; requantize 0.461 LSB (bound 0.76), pointwise layer 0.5018 LSB (bound 0.51), average pooling 0.5 LSB (bound 0.5), PDM decimation 1.406 LSB (bound 3.2), MFCC 0.006521 (bound 0.02). No coverage warning.

## 6. Changes after G3

`model/**` freezes at G3. A change to a function, a test or a vector needs an ECO the user approves, a regenerated manifest, a new golden run and the new run ID here and in `numerics.md`.

## Sources

- [S1] NIST FIPS 197-upd1, "Advanced Encryption Standard (AES)", updated 2023-05-09, https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.197-upd1.pdf (appendix B example read on the web 2026-12-16; appendix C vectors from the original 2001 edition, https://csrc.nist.gov/pubs/fips/197/final).
- [S2] NIST SP 800-38A, "Recommendation for block cipher modes of operation: methods and techniques", 2001, https://csrc.nist.gov/pubs/sp/800/38/a/final, appendix F.2 (CBC) and F.5 (CTR).
- [S3] D. McGrew and J. Viega, "The Galois/Counter Mode of operation (GCM)", 2005, appendix B test cases 1 to 4, as used by NIST SP 800-38D, https://csrc.nist.gov/pubs/sp/800/38/d/final; not pinned (csrc.nist.gov is refused by this environment's proxy).
- [S4] NIST SP 800-38C, "Recommendation for block cipher modes of operation: the CCM mode for authentication and confidentiality", https://csrc.nist.gov/pubs/sp/800/38/c/upd1/final, appendix C.1 and C.2.
- [S5] NIST FIPS 180-4, "Secure Hash Standard", https://csrc.nist.gov/pubs/fips/180-4/upd1/final, and FIPS 198-1 (HMAC), https://csrc.nist.gov/pubs/fips/198-1/final.
- [S6] NIST CAVP, ECC CDH primitive test vectors (`ecccdhtestvectors`, P-256 COUNT 0), https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/component-testing; P-256 parameters from NIST SP 800-186, https://csrc.nist.gov/pubs/sp/800/186/final.
- [S7] T. Pornin, RFC 6979, "Deterministic usage of DSA and ECDSA", 2013, https://www.rfc-editor.org/rfc/rfc6979, appendix A.2.5 (P-256, SHA-256, message "sample").

## Assumptions

- [A1] 64 vectors per function and seed 2026 are the template defaults; enough to anchor each function with its production sizes, known answers and edge cases, while the RTL benches add their own random stimulus compared against the functions themselves.
- [A2] The OpenSSL comparison is evidence outside the project's tests (which stay standard-library only); it ran from a temporary folder and wrote nothing into the project.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | Golden model v1 for SIM-1: NPU INT8 path and secure-subsystem crypto functions; engine-version-1 run superseded |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Template version 4 (RUN-ac1cffa268): production-size first vectors and stated reductions; requantisation bit-exact with TFLM's double rounding; new functions for the first-layer convolution, average pooling, keyword detection, PDM decimation, MFCC, AES-CBC, CTR and GCM, CCM decryption, ECDSA signing and the TRNG health tests; NIST, GCM, CAVS and RFC 6979 known answers as first vectors; document ID corrected to the file name |
