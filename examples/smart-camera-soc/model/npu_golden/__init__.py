"""Bit-exact Python golden model of the SCS-1 NPU datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 matrix products with checked INT32 accumulators, and
        UINT16 x INT8 attention-value products in two UINT8 passes.
    conv: standard, UINT8-image (first layer), INT16-activation and depthwise
        convolutions, per-channel requantisation, the fused WL-14 pilot layer
        and max pooling.
    eltwise: the vector unit's element-wise add and multiply, nearest
        upsampling, channel concatenation and global average pooling.
    softmax: integer softmax over INT8 logits with a base-2 exponent table,
        UINT8 (rows up to 127) or UINT16 (rows up to 32767) probabilities.
    activation: SiLU, hardswish and sigmoid as 256-entry INT8 lookup tables.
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
