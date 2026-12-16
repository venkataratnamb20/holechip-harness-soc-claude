"""Bit-exact Python golden model of the NPU datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 and packed INT4-weight matrix products with INT32 accumulators.
    softmax: integer softmax over INT8 logits with a base-2 exponent table,
        UINT8 (rows up to 127) or UINT16 (long rows) probabilities.
    norm: integer RMSNorm and LayerNorm using integer square roots.
    activation: GELU and SiLU as 256-entry INT8 lookup tables.
    rope: rotary position embedding with a fixed-point cos/sin table.
    vectors: deterministic test vectors and the vector manifest.

RTL, gate-level simulation and silicon must reproduce these functions bit for
bit; the float references here only measure how far the integer datapath is
from real arithmetic.
"""

__version__ = "1.1.0"
