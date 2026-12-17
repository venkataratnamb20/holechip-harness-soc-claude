"""Unit tests for npu_golden.vectors: deterministic vectors and the manifest."""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import importlib
import io
import json
import pkgutil
import runpy
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from npu_golden import vectors

MANIFEST_KEYS = {"op", "function", "file", "sha256", "count", "max_error", "bound", "metric"}
#: Optional keys of a case with a row-sum check (a row of probabilities sums to one).
SUM_KEYS = {"sum_error", "sum_tolerance"}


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

    def test_cases_cover_the_datapath(self) -> None:
        """Every datapath module has a case, and every case names a function of it.

        Derived from the package, so it holds after the operators change (a
        crypto or DSP SoC replaces the modules and their cases together).
        Operator-specific vector checks live in the operator's own test file.
        """
        package = importlib.import_module("npu_golden")
        modules = {m.name for m in pkgutil.iter_modules(package.__path__)} - {"vectors"}
        covered = set()
        for case in vectors.CASES:
            module_name, _, function = case.function.rpartition(".")
            self.assertTrue(callable(getattr(importlib.import_module(module_name), function)))
            self.assertTrue(case.op, case.name)
            covered.add(module_name.removeprefix("npu_golden."))
        self.assertEqual(modules - covered, set())
        names = [case.name for case in vectors.CASES]
        self.assertEqual(len(names), len(set(names)))


class ProjectCaseTest(unittest.TestCase):
    """SCS-1 specific vectors: exhaustive tables and the full pilot shape."""

    def test_activation_vectors_start_exhaustive(self) -> None:
        """The first SiLU vector covers all 256 INT8 inputs."""
        case = next(c for c in vectors.CASES if c.name == "silu_i8")
        records, _ = vectors.generate(case, 2, 1)
        self.assertEqual(records[0]["in"]["x"], list(range(-128, 128)))

    def test_pilot_layer_vector_is_full_size(self) -> None:
        """The first conv-layer vector is the WL-14 pilot shape (16 x 16 x 8 to 16 x 16 x 16)."""
        case = next(c for c in vectors.CASES if c.name == "conv_layer_i8")
        records, _ = vectors.generate(case, 1, 1)
        x, out = records[0]["in"]["x"], records[0]["out"]
        self.assertEqual((len(x), len(x[0]), len(x[0][0])), (16, 16, 8))
        self.assertEqual((len(out), len(out[0]), len(out[0][0])), (16, 16, 16))
        self.assertEqual(records[0]["in"]["acc_bits"], 24)
        self.assertEqual(case.reduction(records[0]["in"]), 72)

    def test_production_sizes_follow_the_workloads(self) -> None:
        """LONG_ROWS, LONG_K and LONG_CONV are the reductions perf/model.toml states."""
        self.assertEqual(vectors.LONG_ROWS, (400,))
        self.assertEqual(vectors.LONG_K, (2048, 400))
        self.assertEqual(vectors.LONG_CONV, (4608, 2304))


class RowSumTest(unittest.TestCase):
    """Cases whose output rows must sum to one carry a row-sum check."""

    def test_row_sum_cases_meet_their_tolerance(self) -> None:
        """Every row-wise case's worst row-sum error is within its stated tolerance."""
        for case in vectors.CASES:
            records, _ = vectors.generate(case, 3, 1)
            worst = vectors.row_sum_worst(case, records)
            if case.row_sum is None:
                self.assertIsNone(worst, case.name)
            else:
                self.assertIsNotNone(case.sum_tolerance, case.name)
                self.assertLessEqual(worst, case.sum_tolerance, case.name)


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
            summed = {c.function for c in vectors.CASES if c.row_sum is not None}
            reduced = {c.function for c in vectors.CASES if c.reduction is not None}
            for row in rows:
                expected = MANIFEST_KEYS | (SUM_KEYS if row["function"] in summed else set())
                expected |= {"reduction"} if row["function"] in reduced else set()
                self.assertEqual(set(row), expected)
                if row["function"] in summed:
                    self.assertLessEqual(row["sum_error"], row["sum_tolerance"])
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
            self.assertIn(f"{vectors.CASES[0].name}: 2 vectors, max error", stdout)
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
        tight = dataclasses.replace(vectors.CASES[0], bound=-1.0)
        with tempfile.TemporaryDirectory() as tmp:
            code, _, stderr = _quiet(vectors.main, ["--out", tmp, "--count", "1"], cases=(tight,))
        self.assertEqual(code, 1)
        self.assertIn(f"{tight.name}: max error", stderr)
        self.assertIn("exceeds its bound", stderr)

    def test_main_fails_when_a_row_sum_exceeds_its_tolerance(self) -> None:
        """A row-sum error above the stated tolerance makes the run exit 1."""
        summed = dataclasses.replace(vectors.CASES[0], row_sum=lambda _out: 0.25, sum_tolerance=0.5)
        loose = dataclasses.replace(summed, sum_tolerance=0.125)
        with tempfile.TemporaryDirectory() as tmp:
            code, stdout, _ = _quiet(vectors.main, ["--out", tmp, "--count", "1"], cases=(summed,))
            self.assertEqual(code, 0)
            self.assertIn("row sum error 0.25 (tolerance 0.5)", stdout)
            manifest = tomllib.loads((Path(tmp) / "manifest.toml").read_text(encoding="utf-8"))
            self.assertEqual(
                (manifest["vector"][0]["sum_error"], manifest["vector"][0]["sum_tolerance"]),
                (0.25, 0.5),
            )
            code, _, stderr = _quiet(vectors.main, ["--out", tmp, "--count", "1"], cases=(loose,))
        self.assertEqual(code, 1)
        self.assertIn("row sum error 0.25 exceeds its tolerance 0.125", stderr)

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
