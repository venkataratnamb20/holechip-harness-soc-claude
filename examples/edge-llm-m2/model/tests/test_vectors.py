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
        """The first GELU vector covers all 256 INT8 inputs."""
        case = next(c for c in vectors.CASES if c.name == "gelu_i8")
        records, _ = vectors.generate(case, 2, 1)
        self.assertEqual(records[0]["in"]["x"], list(range(-128, 128)))

    def test_cases_cover_the_datapath(self) -> None:
        """Every operator the numerics table names has a case."""
        ops = {case.op for case in vectors.CASES}
        expected = {"GEMM", "requantize", "softmax", "RMSNorm", "LayerNorm", "GELU", "SiLU"}
        self.assertTrue(expected | {"RoPE"} <= ops)
        names = [case.name for case in vectors.CASES]
        self.assertEqual(len(names), len(set(names)))

    def test_project_cases(self) -> None:
        """The group-scaled W4A8 GEMM and the pilot GEMM have their own vectors."""
        names = {case.name for case in vectors.CASES}
        self.assertTrue({"gemm_w4a8_grouped", "gemm_w4a8_pilot"} <= names)

    def test_rope_vectors_use_the_llama32_3b_geometry(self) -> None:
        """RoPE vectors rotate 128-wide heads at base 500000 (Llama 3.2 3B)."""
        case = next(c for c in vectors.CASES if c.name == "rope_i8")
        records, _ = vectors.generate(case, 2, 1)
        self.assertEqual(records[0]["in"]["head_dim"], 128)
        self.assertEqual(records[0]["in"]["base"], 500000.0)
        self.assertEqual(len(records[0]["in"]["x"]), 128)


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
                self.assertEqual(set(row), MANIFEST_KEYS)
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
            self.assertIn("softmax_i8: 2 vectors, max error", stdout)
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
