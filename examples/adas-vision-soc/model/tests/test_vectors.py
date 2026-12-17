"""Unit tests for npu_golden.vectors: deterministic vectors and the manifest."""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import io
import json
import runpy
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from npu_golden import vectors

MANIFEST_KEYS = {"op", "function", "file", "sha256", "count", "max_error", "bound", "metric"}
#: Keys only some rows carry: the longest reduction of a convolution case.
OPTIONAL_KEYS = {"reduction"}


def _quiet(func, *args, **kwargs):
    """Call ``func`` with stdout and stderr captured; return (result, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        result = func(*args, **kwargs)
    return result, out.getvalue(), err.getvalue()


class GenerateTest(unittest.TestCase):
    """Per-function vector generation."""

    def test_every_case_meets_its_bound(self) -> None:
        """Each function's measured worst error is within its promised bound."""
        for case in vectors.CASES:
            records, worst = vectors.generate(case, 8, 1)
            self.assertEqual(len(records), 8, case.name)
            self.assertTrue(all(set(r) == {"in", "out"} for r in records), case.name)
            self.assertLessEqual(worst, case.bound, case.name)

    def test_generation_is_deterministic(self) -> None:
        """The same seed gives the same vectors; another seed differs."""
        case = vectors.CASES[0]
        first = vectors.render_jsonl(vectors.generate(case, 4, 7)[0])
        self.assertEqual(first, vectors.render_jsonl(vectors.generate(case, 4, 7)[0]))
        self.assertNotEqual(first, vectors.render_jsonl(vectors.generate(case, 4, 8)[0]))

    def test_activation_vectors_start_exhaustive(self) -> None:
        """The first SiLU vector covers all 256 INT8 inputs."""
        case = next(c for c in vectors.CASES if c.name == "silu_i8")
        records, _ = vectors.generate(case, 2, 1)
        self.assertEqual(records[0]["in"]["x"], list(range(-128, 128)))

    def test_cases_cover_the_datapath(self) -> None:
        """Every operator the numerics table names has a case."""
        ops = {case.op for case in vectors.CASES}
        expected = {
            "GEMM",
            "requantize",
            "convolution",
            "convolution (pilot WL-12)",
            "max pool",
            "average pool",
            "residual add",
            "concatenation",
            "arg-max",
            "nearest upsample",
            "ReLU",
            "SiLU",
            "sigmoid",
            "SECDED (72,64)",
        }
        self.assertEqual(ops, expected)
        names = [case.name for case in vectors.CASES]
        self.assertEqual(len(names), len(set(names)))


class ReductionTest(unittest.TestCase):
    """A case may state the longest dot product its vectors exercise (template version 4).

    A convolution reduces over Cin x kh x kw terms spread over several axes of
    its inputs, which no single list length shows; its case gives a
    ``reduction(inputs)`` function, and the manifest records the largest value
    as ``reduction`` for ``npu-perf golden`` to compare with the production
    size.
    """

    def test_a_stated_reduction_is_the_largest_over_the_vectors(self) -> None:
        """The manifest's ``reduction`` is the case's largest reduction; None without one."""
        case = dataclasses.replace(
            vectors.CASES[0], name="reduced", reduction=lambda inputs: 3 + len(str(inputs)) % 2
        )
        records, _ = vectors.generate(case, 4, 1)
        expected = max(3 + len(str(r["in"])) % 2 for r in records)
        self.assertEqual(vectors.max_reduction(case, records), expected)
        self.assertIsNone(vectors.max_reduction(vectors.CASES[0], records))

    def test_the_manifest_carries_the_reduction(self) -> None:
        """Only a case with a reduction function writes the ``reduction`` key."""
        case = dataclasses.replace(vectors.CASES[0], name="reduced", reduction=lambda _: 9)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vectors"
            (entry,) = vectors.write_vectors(out, "model/vectors", 2, 1, (case,))
            (row,) = tomllib.loads((out / "manifest.toml").read_text(encoding="utf-8"))["vector"]
        self.assertEqual(entry.reduction, 9)
        self.assertEqual(row["reduction"], 9)
        self.assertNotIn(
            "reduction", vectors.render_manifest([dataclasses.replace(entry, reduction=None)], 1, 2)
        )

    def test_every_convolution_states_its_reduction(self) -> None:
        """Both convolution cases have a reduction function (G3 golden_coverage)."""
        for name in ("conv2d_i8", "pilot_layer_i8"):
            case = next(c for c in vectors.CASES if c.name == name)
            self.assertIsNotNone(case.reduction, name)


class ProductionShapeTest(unittest.TestCase):
    """The first vectors use the production shapes of perf/model.toml (AVS-1)."""

    def test_convolution_reaches_4608_terms(self) -> None:
        """The first conv vectors reduce over 4608, 2304, 2048, 108 and 147 terms."""
        case = next(c for c in vectors.CASES if c.name == "conv2d_i8")
        records, worst = vectors.generate(case, len(vectors.CONV_SHAPES) + 1, 1)
        reductions = [case.reduction(r["in"]) for r in records[: len(vectors.CONV_SHAPES)]]
        self.assertEqual(reductions, [4608, 2304, 2048, 108, 147])
        self.assertEqual(vectors.max_reduction(case, records), 4608)
        bias = records[0]["in"]["bias"]
        self.assertEqual(records[0]["out"], [[[4608 * 16384 + b for b in bias]]])
        self.assertEqual(worst, 0.0)

    def test_pooling_and_argmax_reach_production_windows(self) -> None:
        """Max pooling covers 3x3/2/1 and the SPP windows; arg-max covers 72 x 201."""
        pool = next(c for c in vectors.CASES if c.name == "maxpool2d_i8")
        records, _ = vectors.generate(pool, len(vectors.POOL_SHAPES), 1)
        windows = [(r["in"]["size"], r["in"]["stride"], r["in"]["padding"]) for r in records]
        self.assertEqual(windows, [(3, 2, 1), (5, 1, 2), (9, 1, 4), (13, 1, 6), (2, 2, 0)])
        arg = next(c for c in vectors.CASES if c.name == "argmax_i8")
        records, _ = vectors.generate(arg, 1, 1)
        self.assertEqual((len(records[0]["in"]["x"]), len(records[0]["in"]["x"][0])), (72, 201))


class WriteTest(unittest.TestCase):
    """Files on disk and the manifest."""

    def test_writes_files_and_manifest(self) -> None:
        """One JSONL file per case and a manifest with matching hashes."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vectors"
            entries = vectors.write_vectors(out, "model/vectors", count=3, seed=5)
            manifest = tomllib.loads((out / "manifest.toml").read_text(encoding="utf-8"))
            rows = manifest["vector"]
            self.assertEqual(len(rows), len(vectors.CASES))
            self.assertEqual(len(entries), len(vectors.CASES))
            for row in rows:
                self.assertEqual(set(row) - OPTIONAL_KEYS, MANIFEST_KEYS)
                self.assertTrue(row["file"].startswith("model/vectors/"))
                data = (out / Path(row["file"]).name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"])
                self.assertEqual(len(data.decode().splitlines()), row["count"])
                self.assertIsInstance(row["max_error"], float)
                self.assertIsInstance(row["bound"], float)
                self.assertLessEqual(row["max_error"], row["bound"])
                self.assertIn(row["metric"], ("abs", "rel", "lsb", "ulp"))
                json.loads(data.decode().splitlines()[0])

    def test_manifest_is_reproducible(self) -> None:
        """Two runs with the same seed write byte-identical manifests."""
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a"
            second = Path(tmp) / "b"
            vectors.write_vectors(first, "model/vectors", count=2, seed=3)
            vectors.write_vectors(second, "model/vectors", count=2, seed=3)
            self.assertEqual(
                (first / "manifest.toml").read_bytes(), (second / "manifest.toml").read_bytes()
            )


class MainTest(unittest.TestCase):
    """The command line."""

    def test_main_writes_and_reports(self) -> None:
        """Exit 0 and one summary line per function."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vec"
            code, stdout, _ = _quiet(vectors.main, ["--out", str(out), "--count", "2"])
            self.assertEqual(code, 0)
            self.assertIn("pilot_layer_i8: 2 vectors, max error", stdout)
            self.assertIn("manifest.toml", stdout)
            manifest = tomllib.loads((out / "manifest.toml").read_text(encoding="utf-8"))
            self.assertTrue(manifest["vector"][0]["file"].startswith("model/vectors/"))

    def test_relative_out_becomes_the_prefix(self) -> None:
        """A relative --out is also the path written into the manifest."""
        self.assertEqual(vectors.default_prefix("model/vectors"), "model/vectors")
        self.assertEqual(vectors.default_prefix("build/vec/"), "build/vec")
        self.assertEqual(vectors.default_prefix("/abs/vec"), "model/vectors")

    def test_main_fails_when_a_bound_is_exceeded(self) -> None:
        """A function above its bound makes the run exit 1 with a message."""
        tight = dataclasses.replace(vectors.CASES[2], bound=-1.0)
        with tempfile.TemporaryDirectory() as tmp:
            code, _, stderr = _quiet(vectors.main, ["--out", tmp, "--count", "1"], cases=(tight,))
        self.assertEqual(code, 1)
        self.assertIn(f"{tight.name}: max error", stderr)
        self.assertIn("exceeds its bound", stderr)

    def test_main_rejects_a_bad_count(self) -> None:
        """A count below 1 is a usage error (exit 2)."""
        with self.assertRaises(SystemExit) as raised:
            _quiet(vectors.main, ["--count", "0"])
        self.assertEqual(raised.exception.code, 2)

    def test_runs_as_a_script(self) -> None:
        """``python -m npu_golden.vectors`` runs main and exits with its code."""
        with tempfile.TemporaryDirectory() as tmp:
            argv = ["vectors", "--out", tmp, "--count", "1"]
            saved = sys.argv
            sys.argv = argv
            try:
                with self.assertRaises(SystemExit) as raised:
                    _quiet(runpy.run_path, vectors.__file__, run_name="__main__")
            finally:
                sys.argv = saved
        self.assertEqual(raised.exception.code, 0)
