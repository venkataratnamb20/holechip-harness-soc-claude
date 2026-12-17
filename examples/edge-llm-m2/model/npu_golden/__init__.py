"""Bit-exact Python golden model of the edge-llm-m2 NPU datapath (standard library only).

Modules:
    quant: integer formats, exact rounding, quantisation, requantisation.
    gemm: INT8 x INT8 and packed INT4-weight matrix products with INT32
        accumulators, the group-scaled W4A8 product (group 32, UINT8 scales) and
        its scale encoding, and the pilot's 24-bit W4A8 product.
    conv: INT8 2-D convolution with zero padding, stride and groups (depthwise).
    softmax: integer softmax over INT8 logits with a base-2 exponent table:
        UINT8 (rows up to 127), UINT16 (long rows), the mass-preserving UINT16
        variant the SOFTMAX command computes, and the causal mask.
    norm: integer RMSNorm and LayerNorm using integer square roots.
    activation: GELU and SiLU as 256-entry INT8 lookup tables.
    eltwise: residual add with requantisation (EWADD) and the SwiGLU gate multiply.
    pool: max and average pooling.
    rope: rotary position embedding with a fixed-point cos/sin table.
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
