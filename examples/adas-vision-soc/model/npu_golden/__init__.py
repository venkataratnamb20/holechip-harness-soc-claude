"""Bit-exact Python golden model of the AVS-1 CNN datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 matrix products with checked accumulator widths, and the
        fold-by-fold accumulation of long reductions.
    conv: INT8 convolution, padded max pooling, average pooling and the WL-12
        pilot layer.
    elementwise: residual add, requantising concatenation, arg-max,
        nearest-neighbour upsampling and the Focus-stem mapping.
    activation: SiLU and sigmoid lookup tables, exact ReLU.
    secded: the (72,64) Hsiao SECDED code of the buffers.
    vectors: deterministic test vectors and the vector manifest.

RTL, gate-level simulation and silicon must reproduce these functions bit for
bit; the float references here only measure how far the integer datapath is
from real arithmetic.

``__template_version__`` is the version of the plugin template this package was
copied from or last migrated to; ``npu-perf golden`` warns when it is older than
the plugin's (the python-golden-model skill's "Template versions" section says
what each version changed and how to migrate). Raise it only after doing a
version's migration steps.
"""

__version__ = "1.1.0"
__template_version__ = 4
