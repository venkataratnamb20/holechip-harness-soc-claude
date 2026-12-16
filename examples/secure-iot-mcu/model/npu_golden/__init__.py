"""Bit-exact Python golden model of the SIM-1 datapaths (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 matrix products with INT32 accumulators (NPU MAC lanes).
    conv: depthwise convolution and the pointwise layer (bias, per-channel
        requantisation, ReLU) of the NPU; the WL-15 pilot layer.
    aes: AES-128/256 block encryption and decryption (FIPS 197).
    ccm: AES-CCM (NIST SP 800-38C), Bluetooth LE link encryption.
    sha256: SHA-256 and HMAC-SHA-256 (FIPS 180-4, FIPS 198-1).
    p256: NIST P-256 scalar multiplication, ECDH and ECDSA.
    vectors: deterministic test vectors and the vector manifest.

RTL, gate-level simulation and silicon must reproduce these functions bit for
bit; the references here only measure how far an implementation is from the
mathematical definition (exact for every crypto function).
"""

__version__ = "1.0.0"
