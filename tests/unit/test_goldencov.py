"""Tests for golden-model coverage at production sizes (npu_harness.goldencov, contract §5.5)."""

from __future__ import annotations

import dataclasses
import keyword

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import goldencov as gc
from npu_harness import perfinputs as pi
from tests.unit.test_perfmodel import ENCODER, OPS, TINY


@pytest.mark.parametrize(
    ("op", "function", "expected"),
    [
        ("softmax", "npu_golden.softmax.softmax_i8", "softmax"),
        ("softmax (long rows)", "npu_golden.softmax.softmax_i8_u16", "softmax"),
        ("attention scores", "", "softmax"),
        ("x", "pkg.attn.attn_row_u16", "softmax"),
        ("GEMM", "npu_golden.gemm.gemm_i8", "gemm"),
        ("GEMM (W4A8, group 32)", "npu_golden.gemm.gemm_w4a8_grouped", "gemm"),
        ("MatMul", "", "gemm"),
        ("Linear", "", "gemm"),
        ("FFN", "npu_golden.ffn.ffn_i8", "gemm"),
        ("RMSNorm", "npu_golden.norm.rmsnorm_i8", "norm"),
        ("LayerNorm", "npu_golden.norm.layernorm_i8", "norm"),
        ("layer norm", "", "norm"),
        ("RoPE", "npu_golden.rope.rope_i8", "rope"),
        ("rotary embedding", "", "rope"),
        ("GELU", "npu_golden.activation.gelu_i8", None),
        ("requantize", "npu_golden.gemm.requantize", None),
        ("AES-128 encrypt", "npu_golden.aes.aes_encrypt", None),
        ("conv2d", "npu_golden.conv.conv2d_i8", "conv"),
        ("convolution (pilot WL-12)", "npu_golden.conv.pilot_layer_i8", "conv"),
        ("depthwise convolution", "npu_golden.conv.depthwise_conv_i8", "conv"),
        ("conv layer", "npu_golden.conv.conv_layer_i8", "conv"),
        ("x", "pkg.cnn.dwconv3x3_i8", "conv"),
        ("x", "pkg.cnn.pwconv_i8", "conv"),
        ("max pool", "npu_golden.conv.maxpool2d_i8", None),
        ("convert", "npu_golden.quant.convert_fp16", None),
        ("conv as GEMM (im2col)", "", "conv"),
        # secure-iot R2-03: a 1x1 ("pointwise") layer is a convolution by its own name.
        ("pointwise layer", "npu_golden.conv.pointwise_layer_i8", "conv"),
        ("x", "pkg.cnn.pointwise_i8", "conv"),
        ("Pointwise", "", "conv"),
        ("pointwiseadd", "", None),
    ],
)
def test_op_class(op, function, expected):
    assert gc.op_class(op, function) == expected


@pytest.mark.parametrize(
    ("op", "function", "expected"),
    [
        ("softmax", "npu_golden.softmax.softmax_i8", True),
        ("softmax (long rows)", "npu_golden.softmax.softmax_i8_u16", True),
        ("sparsemax", "", True),
        ("log-softmax", "npu_golden.softmax.log_softmax_i8", False),
        ("attention", "npu_golden.attention.attention_i8", False),
        ("GEMM", "npu_golden.gemm.gemm_i8", False),
    ],
)
def test_is_probability(op, function, expected):
    assert gc.is_probability(op, function) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (3, 0),
        ("3243f6a8885a308d", 0),
        ([], 0),
        ([1, 2, 3], 3),
        ({"a": [[1] * 13], "b": [[1, 2, 3, 4]] * 13}, 13),
        ({"logits": [0] * 4096, "frac_bits": 3}, 4096),
        ({"x": {"y": [[0] * 5, [0] * 70]}}, 70),
        (None, 0),
    ],
)
def test_max_dim(value, expected):
    assert gc.max_dim(value) == expected


_json = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=4),
    lambda inner: st.lists(inner, max_size=6) | st.dictionaries(st.text(max_size=3), inner),
    max_leaves=20,
)


@given(value=_json, extra=_json)
def test_max_dim_is_monotonic(value, extra):
    """Wrapping or growing a list never lowers the largest dimension."""
    assert gc.max_dim([value]) >= max(1, gc.max_dim(value))
    if isinstance(value, list):
        assert gc.max_dim([*value, extra]) >= gc.max_dim(value)
        assert gc.max_dim(value) >= len(value)
    assert gc.max_dim({"in": value, "more": extra}) == max(gc.max_dim(value), gc.max_dim(extra))


def test_production_dims_from_the_workloads():
    # TINY: decoder, hidden 4, ffn 8, head_dim 2, context 3 + 2; ENCODER: seq_in 3.
    assert gc.production_dims(pi.Model((TINY, ENCODER))) == {
        "softmax": 5,
        "gemm": 8,
        "norm": 4,
        "rope": 2,
    }
    wide = dataclasses.replace(ENCODER, hidden=16, heads=2, head_dim=8, seq_in=40)
    assert gc.production_dims(pi.Model((TINY, wide))) == {
        "softmax": 40,
        "gemm": 16,
        "norm": 16,
        "rope": 8,
    }
    assert gc.production_dims(pi.Model((OPS,))) == {}


def test_production_dims_take_the_largest_of_derived_and_stated():
    conv = dataclasses.replace(OPS.ops[0], dims=(("conv", 4608), ("gemm", 2048)))
    stated = dataclasses.replace(
        OPS, ops=(conv, dataclasses.replace(OPS.ops[1], dims=(("conv", 72),)))
    )
    assert gc.production_dims(pi.Model((stated,))) == {"conv": 4608, "gemm": 2048}
    # TINY implies gemm 8; the stated 2048 is larger, the stated norm 3 smaller than 4.
    small = dataclasses.replace(OPS, ops=(dataclasses.replace(conv, dims=(("norm", 3),)),))
    assert gc.production_dims(pi.Model((TINY, stated, small))) == {
        "softmax": 5,
        "gemm": 2048,
        "norm": 4,
        "rope": 2,
        "conv": 4608,
    }


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (3, 1),
        ("3243f6a8", 1),
        ([], 0),
        ([[1, 2], [3]], 3),
        ({"w": [[[1] * 3] * 3] * 8, "x": [1] * 50, "stride": 2}, 72),
        ({"a": {"b": [1, 2], "c": 3}}, 3),
        (None, 1),
    ],
)
def test_max_elements(value, expected):
    """The largest number of scalars in one input argument (a reduction reads that many)."""
    assert gc.max_elements(value) == expected


@given(value=_json, extra=_json, n=st.integers(1, 4))
def test_max_elements_adds_up(value, extra, n):
    """Scalars add up inside an argument; arguments are compared, never added."""
    one = gc.max_elements({"x": value})
    assert gc.max_elements({"x": [value] * n}) == n * one
    assert gc.max_elements({"x": [value, extra]}) >= one
    other = gc.max_elements({"y": extra})
    assert gc.max_elements({"x": value, "y": extra}) == max(one, other)


FUNCTIONS = [
    {"op": "softmax", "function": "npu_golden.softmax.softmax_i8", "max_dim": 32},
    {
        "op": "softmax (long rows)",
        "function": "npu_golden.softmax.softmax_i8_u16",
        "max_dim": 4096,
        "sum_error": 0.0,
        "sum_tolerance": 0.1,
    },
    {"op": "GEMM", "function": "npu_golden.gemm.gemm_i8", "max_dim": 16},
    {"op": "GEMM", "function": "npu_golden.gemm.gemm_w4a8"},
    {"op": "RMSNorm", "function": "npu_golden.norm.rmsnorm_i8", "max_dim": 4096},
    {"op": "GELU", "function": "npu_golden.activation.gelu_i8", "max_dim": 256},
]


def test_size_gaps_are_per_op_class():
    dims = {"softmax": 4096, "gemm": 8192, "norm": 3072, "rope": 128}
    assert gc.size_gaps(FUNCTIONS, dims) == (
        gc.SizeGap("gemm", 8192, 16, ("npu_golden.gemm.gemm_i8", "npu_golden.gemm.gemm_w4a8")),
    )
    # No RoPE function: no size gap (whether one is needed is the ISA's question).
    assert gc.size_gaps(FUNCTIONS, {"softmax": 8192}) == (
        gc.SizeGap(
            "softmax",
            8192,
            4096,
            ("npu_golden.softmax.softmax_i8", "npu_golden.softmax.softmax_i8_u16"),
        ),
    )
    assert gc.size_gaps(FUNCTIONS, {}) == ()
    assert gc.size_gaps([], {"gemm": 8}) == ()


def test_missing_row_sums():
    assert gc.missing_row_sums(FUNCTIONS) == ("npu_golden.softmax.softmax_i8",)
    with_sums = [{**f, "sum_error": 0.0, "sum_tolerance": 1.0} for f in FUNCTIONS]
    assert gc.missing_row_sums(with_sums) == ()


def test_class_labels_cover_every_class():
    assert gc.CLASSES == pi.DIMENSION_CLASSES
    assert set(gc.DIMENSIONS) == set(gc.CLASSES) == {"softmax", "gemm", "norm", "rope", "conv"}


def test_a_stated_reduction_counts_as_reach():
    """A convolution reaches its stated reduction (Cin x kh x kw), not its list length."""
    functions = [
        {"op": "conv2d", "function": "npu_golden.conv.conv2d_i8", "max_dim": 7, "reduction": 4608},
        {"op": "conv layer", "function": "npu_golden.conv.conv_layer_i8", "max_dim": 16},
        {"op": "GEMM", "function": "npu_golden.gemm.gemm_i8", "max_dim": 16, "reduction": 8},
    ]
    assert gc.size_gaps(functions, {"conv": 4608, "gemm": 2048}) == (
        gc.SizeGap("gemm", 2048, 16, ("npu_golden.gemm.gemm_i8",)),
    )
    assert gc.reach(functions[0]) == 4608 and gc.reach(functions[2]) == 16
    assert gc.reach({"max_dim": True, "reduction": "x"}) == 0


# ---------------------------------------------------------------- signatures (0.7.0)


def test_source_path_of_a_golden_function():
    assert gc.source_path("npu_golden.conv.conv2d_i8") == "model/npu_golden/conv.py"
    assert gc.source_path("pkg.sub.mod.fn") == "model/pkg/sub/mod.py"
    assert gc.source_path("conv2d_i8") is None


def test_parameters_reads_every_named_parameter():
    source = (
        "import x\n\n"
        "def other(q):\n    return q\n\n"
        "def conv(x, weights, /, stride=1, *rest, pad: int = 0, **more):\n    return x\n\n"
        "async def later(a, b):\n    return a\n"
    )
    assert gc.parameters(source, "conv") == ("x", "weights", "stride", "pad")
    assert gc.parameters(source, "later") == ("a", "b")
    assert gc.parameters(source, "missing") is None
    assert gc.parameters("def conv(x,:\n", "conv") is None


def test_parameters_ignores_nested_functions():
    source = "def outer(a):\n    def inner(b):\n        return b\n    return inner\n"
    assert gc.parameters(source, "inner") is None


_NAME = st.from_regex(r"[a-z][a-z0-9]{0,6}(_[a-z0-9]{1,4}){0,2}", fullmatch=True).filter(
    lambda name: not keyword.iskeyword(name)
)


@given(st.lists(_NAME, min_size=0, max_size=6, unique=True))
def test_parameters_round_trip(names):
    source = f"def fn({', '.join(names)}):\n    return 0\n"
    assert gc.parameters(source, "fn") == tuple(names)


@given(st.lists(_NAME, min_size=1, max_size=6, unique=True), st.sampled_from([", ", "; ", " and "]))
def test_a_cell_listing_parameters_carries_each(names, joiner):
    cell = joiner.join(names)
    assert all(gc.carries(cell, name) for name in names)


@pytest.mark.parametrize(
    ("text", "parameter", "expected"),
    [
        ("src (x), dst", "x", True),
        ("3x3 window", "x", False),
        ("tag len", "tag_len", True),
        ("TAG_LEN[3:0]", "tag_len", True),
        ("len, tag", "tag_len", False),
        ("biases", "bias", False),
        ("", "bias", False),
        ("anything", "_", False),
    ],
)
def test_carries_matches_whole_word_sequences(text, parameter, expected):
    assert gc.carries(text, parameter) is expected
