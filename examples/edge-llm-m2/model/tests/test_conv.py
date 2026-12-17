"""Unit tests for npu_golden.conv: INT8 convolution with padding, stride and groups."""

from __future__ import annotations

import unittest

from npu_golden import conv, vectors


def _ones(c: int, h: int, w: int) -> list[list[list[int]]]:
    """A ``[c][h][w]`` tensor of ones."""
    return [[[1] * w for _ in range(h)] for _ in range(c)]


class OutputSizeTest(unittest.TestCase):
    """Window arithmetic shared with pooling."""

    def test_known_sizes(self) -> None:
        """Same padding keeps the size; stride 2 halves it."""
        self.assertEqual(conv.output_size(7, 3, 1, 1), 7)
        self.assertEqual(conv.output_size(8, 3, 2, 1), 4)
        self.assertEqual(conv.output_size(3, 3, 1, 0), 1)

    def test_rejects_bad_windows(self) -> None:
        """Non-positive stride or kernel, negative padding, a window wider than the input."""
        for args in ((3, 3, 0, 0), (3, 0, 1, 0), (3, 3, 1, -1), (2, 5, 1, 1)):
            with self.assertRaises(ValueError):
                conv.output_size(*args)


class Conv2dTest(unittest.TestCase):
    """conv2d_i8 against hand-computed sums and its reference."""

    def test_ones_count_the_window(self) -> None:
        """With all ones each output counts the real values its window covers."""
        out = conv.conv2d_i8(_ones(2, 3, 3), [_ones(2, 3, 3)], stride=1, padding=1)
        self.assertEqual(out[0], [[8, 12, 8], [12, 18, 12], [8, 12, 8]])

    def test_depthwise_keeps_channels_apart(self) -> None:
        """With groups = Cin, channel k reads only input channel k."""
        x = [[[1, 2], [3, 4]], [[10, 20], [30, 40]]]
        w = [[[[1, 1], [1, 1]]], [[[1, 0], [0, 1]]]]
        self.assertEqual(conv.conv2d_i8(x, w, groups=2), [[[10]], [[50]]])

    def test_extremes_fit_the_production_reduction(self) -> None:
        """A 3 x 3 x 512 reduction of -128 x -128 needs 28 bits, inside INT32."""
        x = [[[-128] * 3 for _ in range(3)] for _ in range(512)]
        w = [[[[-128] * 3 for _ in range(3)] for _ in range(512)]]
        self.assertEqual(conv.conv_reduction(x, w), 4608)
        self.assertEqual(conv.conv2d_i8(x, w), [[[4608 * 16384]]])

    def test_matches_the_reference(self) -> None:
        """The integer result equals the float reference on a strided, padded case."""
        x = [
            [[(i * 7 + j * 3 + c) % 255 - 128 for j in range(5)] for i in range(5)]
            for c in (0, 1, 2, 3)
        ]
        kernel = [[[(a - b) % 9 - 4 for b in range(3)] for a in range(3)] for _ in range(2)]
        w = [[[[v + k for v in row] for row in plane] for plane in kernel] for k in range(4)]
        got = conv.conv2d_i8(x, w, stride=2, padding=1, groups=2)
        self.assertEqual(
            [[[float(v) for v in r] for r in p] for p in got], conv.conv2d_ref(x, w, 2, 1, 2)
        )

    def test_accumulator_too_narrow(self) -> None:
        """A 16-bit accumulator cannot hold a 9-term INT8 reduction."""
        with self.assertRaises(OverflowError):
            conv.conv2d_i8(_ones(1, 3, 3), [_ones(1, 3, 3)], acc_bits=16)

    def test_rejects_bad_inputs(self) -> None:
        """Empty tensors, bad groups, ragged shapes and values outside INT8."""
        cases = (
            ([], [_ones(1, 1, 1)], 1),
            (_ones(3, 2, 2), [_ones(3, 1, 1)], 2),
            (_ones(2, 2, 2), [_ones(1, 1, 1)], 1),
            ([[[1, 2], [3]]], [_ones(1, 1, 1)], 1),
            (_ones(1, 2, 2), [[[[1, 1], [1]]]], 1),
            ([[[300]]], [_ones(1, 1, 1)], 1),
        )
        for x, w, groups in cases:
            with self.assertRaises(ValueError):
                conv.conv2d_i8(x, w, groups=groups)


class ProductionSizeTest(unittest.TestCase):
    """Convolution vectors state and reach the production reduction (template version 4)."""

    def test_first_vectors_reach_the_production_reduction(self) -> None:
        """Vector 0 reduces 3 x 3 x 512 = 4,608 terms; vector 1 is depthwise."""
        case = next(c for c in vectors.CASES if c.name == "conv2d_i8")
        records, worst = vectors.generate(case, 4, 1)
        self.assertIsNotNone(case.reduction)
        self.assertEqual(vectors.max_reduction(case, records), 4608)
        self.assertEqual(records[1]["in"]["groups"], len(records[1]["in"]["x"]))
        self.assertEqual(worst, 0.0)
