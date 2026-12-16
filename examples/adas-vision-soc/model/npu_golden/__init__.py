"""Bit-exact Python golden model of the AVS-1 CNN datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 matrix products with checked accumulator widths.
    conv: INT8 convolution, max pooling and the WL-12 pilot layer.
    activation: SiLU and sigmoid lookup tables, exact ReLU.
    secded: the (72,64) Hsiao SECDED code of the buffers.
    vectors: deterministic test vectors and the vector manifest.

RTL, gate-level simulation and silicon must reproduce these functions bit for
bit; the float references here only measure how far the integer datapath is
from real arithmetic.
"""

__version__ = "1.0.0"
