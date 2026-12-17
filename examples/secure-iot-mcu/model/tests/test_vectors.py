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


def _case(name: str) -> vectors.Case:
    """The case with this file stem."""
    return next(c for c in vectors.CASES if c.name == name)


class GenerateTest(unittest.TestCase):
    """Per-function vector generation (small vectors; production sizes below)."""

    def test_every_case_meets_its_bound(self) -> None:
        """Each function's measured worst error on random vectors is within its bound."""
        for case in vectors.CASES:
            records, worst = vectors.generate(case, 4, 1, small=True)
            self.assertEqual(len(records), 4, case.name)
            self.assertTrue(all(set(r) == {"in", "out"} for r in records), case.name)
            self.assertLessEqual(worst, case.bound, case.name)

    def test_generation_is_deterministic(self) -> None:
        """The same seed gives the same vectors; another seed differs."""
        case = vectors.CASES[0]
        first = vectors.render_jsonl(vectors.generate(case, 4, 7, small=True)[0])
        self.assertEqual(first, vectors.render_jsonl(vectors.generate(case, 4, 7, small=True)[0]))
        self.assertNotEqual(
            first, vectors.render_jsonl(vectors.generate(case, 4, 8, small=True)[0])
        )

    def test_cases_cover_the_datapath(self) -> None:
        """Every operator the numerics table names has a case, once."""
        ops = {case.op for case in vectors.CASES}
        expected = {
            "GEMM",
            "requantize",
            "convolution",
            "depthwise convolution",
            "pointwise convolution layer",
            "average pooling",
            "keyword detection",
            "PDM decimation",
            "MFCC",
            "AES encrypt",
            "AES decrypt",
            "AES-CBC encrypt",
            "AES-CBC decrypt",
            "AES-CTR",
            "AES-GCM encrypt",
            "AES-GCM decrypt",
            "AES-CCM encrypt",
            "AES-CCM decrypt",
            "SHA-256",
            "HMAC-SHA-256",
            "ECDH P-256",
            "ECDSA P-256 verify",
            "ECDSA P-256 sign",
            "TRNG health tests",
        }
        self.assertEqual(ops, expected)
        names = [case.name for case in vectors.CASES]
        self.assertEqual(len(names), len(set(names)))

    def test_ecdsa_vectors_mix_valid_and_tampered(self) -> None:
        """Even vectors verify, odd vectors carry a tampered digest."""
        records, worst = vectors.generate(_case("ecdsa_verify_p256"), 4, 1)
        self.assertEqual([r["out"] for r in records], [True, False, True, False])
        self.assertEqual(worst, 0.0)


class KnownAnswerTest(unittest.TestCase):
    """The first vector of each crypto case is a published known answer."""

    def _first(self, name: str) -> dict:
        records, worst = vectors.generate(_case(name), 1, 1)
        self.assertEqual(worst, 0.0, name)
        return records[0]

    def test_aes_fips_197(self) -> None:
        """FIPS 197 appendix B."""
        record = self._first("aes_encrypt")
        self.assertEqual(record["in"]["key"], "2b7e151628aed2a6abf7158809cf4f3c")
        self.assertEqual(record["out"], "3925841d02dc09fbdc118597196a0b32")

    def test_sp800_38a(self) -> None:
        """F.2.1 CBC-AES128 and F.5.1 CTR-AES128, first block."""
        self.assertTrue(
            self._first("cbc_encrypt")["out"].startswith("7649abac8119b246cee98e9b12e9197d")
        )
        self.assertTrue(
            self._first("ctr_crypt")["out"].startswith("874d6191b620e3261bef6864990db6ce")
        )

    def test_gcm_case_4(self) -> None:
        """GCM test case 4 tag."""
        self.assertTrue(
            self._first("gcm_encrypt")["out"].endswith("5bc94fbc3221a5db94fae95ae7121a47")
        )
        self.assertEqual(len(self._first("gcm_decrypt")["out"]), 120)

    def test_sp800_38c_and_cavs_and_rfc6979(self) -> None:
        """SP 800-38C example 1, CAVS CDH P-256 COUNT 0, RFC 6979 A.2.5."""
        self.assertEqual(self._first("ccm_encrypt")["out"], "7162015b4dac255d")
        self.assertEqual(self._first("ccm_decrypt")["out"], "20212223")
        self.assertTrue(self._first("ecdh_p256")["out"].startswith("46fc62106420ff01"))
        r, _ = self._first("ecdsa_sign_p256")["out"]
        self.assertTrue(r.startswith("efd48b2aacb6a8fd"))


class ProductionSizeTest(unittest.TestCase):
    """The first vectors reach the production sizes perf/model.toml states (template v3 and v4)."""

    def test_gemm_reaches_the_long_reductions(self) -> None:
        """K = 640 and 128, and the all -128 extreme at K = 640 (a 24-bit sum)."""
        records, _ = vectors.generate(_case("gemm_i8"), 3, 1)
        self.assertEqual([len(r["in"]["a"][0]) for r in records], [640, 128, 640])
        self.assertEqual(records[2]["out"], [[640 * 16384, 640 * 16384]])

    def test_convolutions_state_production_reductions(self) -> None:
        """First layer 40 (10 x 4 x 1), depthwise 9, pointwise 64; shapes of WL-01 and WL-15."""
        conv2d, _ = vectors.generate(_case("conv2d_i8"), 1, 1)
        self.assertEqual(vectors.max_reduction(_case("conv2d_i8"), conv2d), 40)
        out = conv2d[0]["out"]
        self.assertEqual((len(out), len(out[0]), len(out[0][0])), (25, 5, 64))
        depthwise, _ = vectors.generate(_case("depthwise_conv_i8"), 1, 1)
        self.assertEqual(vectors.max_reduction(_case("depthwise_conv_i8"), depthwise), 9)
        pointwise, worst = vectors.generate(_case("pointwise_layer_i8"), 1, 1)
        self.assertEqual(vectors.max_reduction(_case("pointwise_layer_i8"), pointwise), 64)
        self.assertEqual(len(pointwise[0]["out"]), 125)
        self.assertLessEqual(worst, 0.51)

    def test_requantize_starts_at_a_24_bit_accumulator(self) -> None:
        """Vector 0 rescales the largest K = 640 sum."""
        records, worst = vectors.generate(_case("requantize"), 1, 1)
        self.assertEqual(records[0]["in"]["acc"], -10_485_760)
        self.assertLessEqual(worst, 0.76)


class ReductionTest(unittest.TestCase):
    """A case may state the longest dot product its vectors exercise (template version 4)."""

    def test_a_stated_reduction_is_the_largest_over_the_vectors(self) -> None:
        """The manifest's ``reduction`` is the case's largest reduction; None without one."""
        case = dataclasses.replace(
            vectors.CASES[0], name="reduced", reduction=lambda inputs: 3 + len(str(inputs)) % 2
        )
        records, _ = vectors.generate(case, 4, 1, small=True)
        expected = max(3 + len(str(r["in"])) % 2 for r in records)
        self.assertEqual(vectors.max_reduction(case, records), expected)
        self.assertIsNone(vectors.max_reduction(vectors.CASES[0], records))

    def test_the_manifest_carries_the_reduction(self) -> None:
        """Only a case with a reduction function writes the ``reduction`` key."""
        case = dataclasses.replace(vectors.CASES[0], name="reduced", reduction=lambda _: 9)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vectors"
            (entry,) = vectors.write_vectors(out, "model/vectors", 2, 1, (case,), small=True)
            (row,) = tomllib.loads((out / "manifest.toml").read_text(encoding="utf-8"))["vector"]
        self.assertEqual(entry.reduction, 9)
        self.assertEqual(row["reduction"], 9)
        self.assertNotIn(
            "reduction", vectors.render_manifest([dataclasses.replace(entry, reduction=None)], 1, 2)
        )

    def test_row_sums_are_rendered_when_present(self) -> None:
        """A row-sum check (none in SIM-1) would add sum_error and sum_tolerance."""
        case = dataclasses.replace(
            vectors.CASES[0], name="summed", row_sum=lambda _: 0.25, sum_tolerance=0.5
        )
        records, _ = vectors.generate(case, 2, 1, small=True)
        self.assertEqual(vectors.row_sum_worst(case, records), 0.25)
        self.assertIsNone(vectors.row_sum_worst(vectors.CASES[0], records))
        entry = vectors.Entry("x", "f", "p", "h", 1, 0.0, 0.0, "abs", 0.25, 0.5)
        self.assertIn("sum_tolerance = 0.5", vectors.render_manifest([entry], 1, 1))


class WriteTest(unittest.TestCase):
    """Files on disk and the manifest."""

    def test_writes_files_and_manifest(self) -> None:
        """One JSONL file per case and a manifest with matching hashes."""
        reduced = {c.function for c in vectors.CASES if c.reduction is not None}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vectors"
            entries = vectors.write_vectors(out, "model/vectors", count=2, seed=5, small=True)
            manifest = tomllib.loads((out / "manifest.toml").read_text(encoding="utf-8"))
            rows = manifest["vector"]
            self.assertEqual(len(rows), len(vectors.CASES))
            self.assertEqual(len(entries), len(vectors.CASES))
            for row in rows:
                expected = MANIFEST_KEYS | ({"reduction"} if row["function"] in reduced else set())
                self.assertEqual(set(row), expected)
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
        cases = vectors.CASES[:3]
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a", Path(tmp) / "b"
            vectors.write_vectors(first, "model/vectors", 2, 3, cases, small=True)
            vectors.write_vectors(second, "model/vectors", 2, 3, cases, small=True)
            self.assertEqual(
                (first / "manifest.toml").read_bytes(), (second / "manifest.toml").read_bytes()
            )


class MainTest(unittest.TestCase):
    """The command line."""

    def test_main_writes_and_reports(self) -> None:
        """Exit 0 and one summary line per function."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vec"
            code, stdout, _ = _quiet(vectors.main, ["--out", str(out), "--count", "1", "--small"])
            self.assertEqual(code, 0)
            self.assertIn("gemm_i8: 1 vectors, max error", stdout)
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
        tight = dataclasses.replace(vectors.CASES[1], bound=-1.0)
        with tempfile.TemporaryDirectory() as tmp:
            code, _, stderr = _quiet(
                vectors.main, ["--out", tmp, "--count", "1", "--small"], cases=(tight,)
            )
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
            saved = sys.argv
            sys.argv = ["vectors", "--out", tmp, "--count", "1", "--small"]
            try:
                with self.assertRaises(SystemExit) as raised:
                    _quiet(runpy.run_path, vectors.__file__, run_name="__main__")
            finally:
                sys.argv = saved
        self.assertEqual(raised.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
