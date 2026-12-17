"""Bit-exact Python golden model of the CN-4K datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, per-tensor and
        per-channel requantisation (INT8 or INT16 out of a 48-bit accumulator).
    gemm: INT8, W4A8, W4A16 (per-channel and group-scaled), 16-bit attention
        operands in four byte passes, and FP16 with binary32 accumulation.
    conv: dense convolution lowered to GEMM by im2col, and depthwise
        convolution on the element-wise lanes.
    softmax: integer softmax over INT8 logits (UINT8 rows up to 127, UINT16
        long rows) and over INT16 logits with a causal valid length.
    norm: integer RMSNorm (INT8 and INT16) and LayerNorm.
    activation: GELU, SiLU, sigmoid and tanh as INT8 tables; SiLU on INT16 by
        an interpolated table.
    rope: rotary position embedding, INT8 (Q1.14 table) and INT16 (Q2.30).
    eltwise: residual add and gated multiply with integer rescaling.
    pool: max and average pooling.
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

__version__ = "2.0.0"
__template_version__ = 4
