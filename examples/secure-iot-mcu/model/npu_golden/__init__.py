"""Bit-exact Python golden model of the SIM-1 datapaths (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, and requantisation
        with TensorFlow Lite Micro's two roundings (gemmlowp).
    gemm: INT8 x INT8 matrix products with INT32 accumulators (NPU MAC lanes).
    conv: convolution, depthwise convolution, the pointwise layer (bias,
        per-channel requantisation, ReLU; the WL-15 pilot layer) and average
        pooling of the NPU.
    kws: the keyword decision (arg-max, threshold, M-of-N vote) that ends the
        Listening loop and raises the wake request.
    afe: the always-on audio front end: PDM decimation and MFCC features.
    aes: AES-128/256 block encryption and decryption (FIPS 197).
    modes: AES-CBC, AES-CTR and AES-GCM (NIST SP 800-38A, SP 800-38D).
    ccm: AES-CCM (NIST SP 800-38C), Bluetooth LE link encryption.
    sha256: SHA-256 and HMAC-SHA-256 (FIPS 180-4, FIPS 198-1).
    p256: NIST P-256 scalar multiplication, ECDH and ECDSA.
    trng: the entropy source's continuous health tests (NIST SP 800-90B).
    vectors: deterministic test vectors and the vector manifest.

RTL, gate-level simulation and silicon must reproduce these functions bit for
bit; the references here only measure how far an implementation is from the
mathematical definition (exact for every crypto function).

``__template_version__`` is the version of the plugin's golden-model template
this package was last migrated to (the python-golden-model skill's "Template
versions"): version 4 adds stated convolution reductions and production-size
vectors.
"""

__version__ = "2.0.0"
__template_version__ = 4
