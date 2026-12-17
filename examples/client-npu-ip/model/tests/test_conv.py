"""Unit tests for npu_golden.conv: im2col lowering and depthwise convolution."""

from __future__ import annotations

import unittest

from npu_golden import conv, vectors


class Im2colTest(unittest.TestCase):
    """The im2col order the array controller reads."""

    def test_order_and_padding(self) -> None:
        """Rows are output pixels; inside a row: window row, window column, channel."""
        x = [[[1, 2], [3, 4]], [[5, 6], [7, 8]]]
        rows = conv.im2col(x, 2, 2, 1, 0)
        self.assertEqual(rows, [[1, 2, 3, 4, 5, 6, 7, 8]])
        padded = conv.im2col([[[9]]], 3, 3, 1, 1)
        self.assertEqual(padded, [[0, 0, 0, 0, 9, 0, 0, 0, 0]])

    def test_rejects_bad_shapes(self) -> None:
        """Empty or ragged inputs, windows that do not fit and bad strides are refused."""
        with self.assertRaisesRegex(ValueError, "non-empty"):
            conv.im2col([], 1, 1)
        with self.assertRaisesRegex(ValueError, "rectangular"):
            conv.im2col([[[1], [2]], [[3]]], 1, 1)
        with self.assertRaisesRegex(ValueError, "does not fit"):
            conv.im2col([[[1]]], 2, 2)
        with self.assertRaisesRegex(ValueError, "stride must be"):
            conv.im2col([[[1]]], 1, 1, 0)


class Conv2dTest(unittest.TestCase):
    """Dense convolution as im2col and an INT8 GEMM."""

    def test_matches_a_direct_sum(self) -> None:
        """A 3 x 3 x 2 input with a 2 x 2 x 2 x 1 kernel at stride 1."""
        x = [[[r + c, r - c] for c in range(3)] for r in range(3)]
        w = [[[[1], [2]], [[-1], [3]]], [[[2], [-2]], [[1], [1]]]]
        out = conv.conv2d_i8(x, w)
        direct = [
            [
                [
                    sum(
                        x[i + a][j + b][ch] * w[a][b][ch][0]
                        for a in range(2)
                        for b in range(2)
                        for ch in range(2)
                    )
                ]
                for j in range(2)
            ]
            for i in range(2)
        ]
        self.assertEqual(out, direct)
        self.assertEqual(conv.conv2d_ref(x, w), [[[float(v[0])] for v in row] for row in direct])

    def test_rejects_mismatched_weights(self) -> None:
        """The weight tensor must have Cin values per tap and Cout per vector."""
        x = [[[1, 2]]]
        with self.assertRaisesRegex(ValueError, "kh x kw x 2 x Cout"):
            conv.conv2d_i8(x, [[[[1]]]])
        with self.assertRaisesRegex(ValueError, "Cout values"):
            conv.conv2d_i8(x, [[[[1], [1, 2]]]])

    def test_first_vector_reaches_the_production_reduction(self) -> None:
        """Vector 0 reduces over 3 x 3 x 512 = 4608, ResNet-50's longest."""
        case = next(c for c in vectors.CASES if c.name == "conv2d_i8")
        records, worst = vectors.generate(case, 1, 1)
        self.assertEqual(vectors.max_reduction(case, records), 4608)
        self.assertEqual(worst, 0.0)


class DepthwiseTest(unittest.TestCase):
    """Depthwise convolution on the ELTWISE lanes."""

    def test_each_channel_uses_its_own_filter(self) -> None:
        """Two channels, a 1 x 1 kernel: channel c is scaled by w[0][0][c]."""
        x = [[[1, 2], [3, 4]]]
        self.assertEqual(conv.depthwise_conv2d_i8(x, [[[2, -1]]]), [[[2, -2], [6, -4]]])

    def test_rejects_bad_operands(self) -> None:
        """Weights must be kh x kw x C and operands INT8."""
        with self.assertRaisesRegex(ValueError, "kh x kw x 2"):
            conv.depthwise_conv2d_i8([[[1, 2]]], [[[1]]])
        with self.assertRaisesRegex(ValueError, "outside INT8"):
            conv.depthwise_conv2d_i8([[[300]]], [[[1]]])
