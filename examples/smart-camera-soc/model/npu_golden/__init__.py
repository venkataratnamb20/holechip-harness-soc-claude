"""Bit-exact Python golden model of the SCS-1 NPU datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 matrix products with checked INT32 accumulators.
    conv: standard and depthwise convolutions, per-channel requantisation,
        the fused WL-14 pilot layer and max pooling.
    softmax: integer softmax over INT8 logits with a base-2 exponent table.
    activation: SiLU, hardswish and sigmoid as 256-entry INT8 lookup tables.
    vectors: deterministic test vectors and the vector manifest.

RTL, gate-level simulation and silicon must reproduce these functions bit for
bit; the float references here only measure how far the integer datapath is
from real arithmetic.
"""

__version__ = "1.0.0"
