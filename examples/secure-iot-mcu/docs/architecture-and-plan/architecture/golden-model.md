# Golden model: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-GOLDEN | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

The executable definition of every SIM-1 datapath the RTL must match bit for bit: the NPU's INT8 MAC, convolution and requantisation path, and the secure subsystem's AES, AES-CCM, SHA-256, HMAC-SHA-256 and P-256 functions. Package `npu_golden` in `model/`, standard library only, verified by golden run RUN-8c1ebd2bb6.

## 1. Purpose

- The S7 block benches, S9 gate-level simulation, the FPGA prototype and S14 silicon tests replay `model/vectors/*.jsonl` and must reproduce every output exactly.
- The pilot's two bit-exact workloads are covered: WL-15 by `npu_golden.conv.pointwise_layer_i8` (REQ-PERF-007) and WL-16 by `npu_golden.aes.encrypt_block` (REQ-PERF-008).
- The model started from the plugin's transformer template; following the skill's rule for other SoCs, the transformer operators (softmax, norms, GELU, SiLU, RoPE) and the INT4 helpers were removed, `quant` and `gemm` were kept, and the SoC's own datapaths were added.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM | INT8 matrices | INT32 matrix |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.conv.depthwise_conv_i8` | depthwise convolution | INT8 tensor, INT8 k x k filters | INT32 tensor |
| `npu_golden.conv.pointwise_layer_i8` | pointwise layer | INT8 activations and weights, INT32 bias, per-channel multipliers and shifts | INT8 (ReLU) |
| `npu_golden.aes.encrypt_block` | AES encrypt | 16- or 32-byte key, 16-byte block | 16-byte block |
| `npu_golden.aes.decrypt_block` | AES decrypt | 16- or 32-byte key, 16-byte block | 16-byte block |
| `npu_golden.ccm.ccm_encrypt` | AES-CCM | key, nonce, associated data, payload, tag length | ciphertext and tag |
| `npu_golden.sha256.sha256` | SHA-256 | bytes | 32 bytes |
| `npu_golden.sha256.hmac_sha256` | HMAC-SHA-256 | key, bytes | 32 bytes |
| `npu_golden.p256.ecdh` | ECDH P-256 | private scalar, peer point | 32-byte shared x |
| `npu_golden.p256.ecdsa_verify` | ECDSA P-256 verify | public point, digest, r, s | true or false |

Helpers: `aes.expand_key`, `ccm.ccm_decrypt`, `ccm.block_operations`, `sha256.compress`, `sha256.blocks`, `p256.scalar_mult` (Montgomery ladder in Jacobian coordinates), `p256.public_key`, `p256.ecdsa_sign`. Each module has an independent `*_ref` implementation (float arithmetic for the NPU functions, a textbook AES on a state matrix, `hashlib` and `hmac`, affine double-and-add for P-256).

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run from the project root, never with `model/` as the working directory, so no cache folders appear under the frozen path.

## 4. Vectors

- One JSON-lines file per function in `model/vectors/`, seeded per function with seed 2026 [A1]; byte strings and 256-bit integers as hexadecimal strings; `manifest.toml` records each file's SHA-256, count, measured error and bound.
- Anchors: the first AES vector is the FIPS 197 appendix B example [S1]; the tests also check FIPS 197 appendix C.1 and C.3 [S1], the SP 800-38C example 1 for CCM [S2], the FIPS 180-4 "abc" digest and derived constants [S3], and the P-256 base point and order [S4]. The first CCM vector is a full 251-byte Bluetooth LE payload (WL-09); odd ECDSA vectors carry a tampered digest.
- The worst errors of the two rounding functions were also measured on larger samples (`vectors.py` docstring): requantize and the pointwise layer stay under 0.5 LSB plus the multiplier's 2**-31 relative error [A2].

## 5. Golden run

RUN-8c1ebd2bb6 (golden, ok): 73 tests passed under pytest, none failed or skipped; 64 vectors per function; every function exact (error 0, metric `abs`) except requantize (measured 0.461 LSB) and the pointwise layer (measured 0.4994 LSB), both within their 0.51 LSB bound.

## 6. Changes after G3

`model/**` freezes at G3. A change to a function, a test or a vector needs an ECO the user approves, a regenerated manifest, a new golden run and the new run ID here and in `numerics.md`.

## Sources

- [S1] NIST FIPS 197-upd1, "Advanced Encryption Standard (AES)", updated 2023-05-09, https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.197-upd1.pdf (appendix B example read on the web 2026-12-16; appendix C vectors from the original 2001 edition, https://csrc.nist.gov/pubs/fips/197/final).
- [S2] NIST SP 800-38C, "Recommendation for block cipher modes of operation: the CCM mode for authentication and confidentiality", https://csrc.nist.gov/pubs/sp/800/38/c/upd1/final, appendix C.1.
- [S3] NIST FIPS 180-4, "Secure Hash Standard", https://csrc.nist.gov/pubs/fips/180-4/upd1/final, and FIPS 198-1 (HMAC), https://csrc.nist.gov/pubs/fips/198-1/final.
- [S4] NIST SP 800-186, "Recommendations for discrete logarithm-based cryptography: elliptic curve domain parameters", https://csrc.nist.gov/pubs/sp/800/186/final (P-256 parameters).

## Assumptions

- [A1] 64 vectors per function and seed 2026 are the template defaults; enough to anchor each function with its edge cases, while the RTL benches add their own random stimulus compared against the functions themselves.
- [A2] Bounds of 0.51 LSB keep 0.01 LSB of headroom over the half-LSB rounding limit, as in the template's requantisation case.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | Golden model v1 for SIM-1: NPU INT8 path and secure-subsystem crypto functions; golden run RUN-8c1ebd2bb6 |
