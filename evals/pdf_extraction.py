#!/usr/bin/env python3
"""Compare npu-source's built-in PDF reader with poppler's pdftotext on a folder of PDFs.

Usage::

    python3 evals/pdf_extraction.py CORPUS [--out REPORT.md] [--json]

Every PDF under CORPUS (identical files once) is read by both engines through
:func:`npu_harness.sources.extract_text`; ``pdftotext -layout`` is the
reference, so poppler must be installed to run this evaluation (npu-source
itself never needs it). Text is split into whitespace tokens with surrounding
punctuation stripped. U+FFFD, which the built-in reader prints for a glyph the
PDF does not map, separates tokens (pdftotext prints a space or nothing there)
and is counted on its own.

Per file: token recall (reference tokens the reader also gives), precision
(reader tokens the reference also gives), number recall (recall over tokens
holding a digit) and the reader's time. Means cover the files that both
engines read and whose reference has at least 50 tokens.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, TextIO

_ROOT = Path(__file__).resolve().parents[1]
_LIB = str(_ROOT / "lib")
sys.path[:0] = [] if _LIB in sys.path else [_LIB]

from npu_harness import sources  # noqa: E402
from npu_harness.sources import Extracted, SourceError  # noqa: E402

MIN_TOKENS = 50
_PUNCTUATION = ".,;:()[]"
_TOKEN = re.compile(r"\S+")

Engine = Callable[[bytes], Extracted]


@dataclass(frozen=True)
class Result:
    """The comparison of one PDF.

    Attributes:
        name: File name.
        kilobytes: File size in KiB.
        pages: Pages the built-in reader returned.
        seconds: Time the built-in reader took.
        reference_tokens: Tokens in the reference text.
        recall: Share of reference tokens the reader also gives.
        precision: Share of reader tokens the reference also gives.
        number_recall: Recall over tokens that hold a digit.
        replaced: U+FFFD characters in the reader's text.
        warnings: The reader's warnings.
        error: Why an engine could not read the file ("" when both did).
    """

    name: str
    kilobytes: int
    pages: int
    seconds: float
    reference_tokens: int
    recall: float
    precision: float
    number_recall: float
    replaced: int
    warnings: tuple[str, ...]
    error: str = ""


def tokens(text: str) -> Counter[str]:
    """Split text into comparable tokens.

    Args:
        text: Extracted text.

    Returns:
        Token counts: whitespace-separated, outer punctuation stripped, U+FFFD
        read as a space and the micro sign (U+00B5) as Greek mu.
    """
    norm = text.replace("�", " ").replace("µ", "μ")
    words = (match.group().strip(_PUNCTUATION) for match in _TOKEN.finditer(norm))
    return Counter(word for word in words if word)


def numeric(counts: Counter[str]) -> Counter[str]:
    """Keep the tokens that hold a digit.

    Args:
        counts: From :func:`tokens`.

    Returns:
        The numeric tokens with their counts.
    """
    return Counter({word: n for word, n in counts.items() if any(c.isdigit() for c in word)})


def ratio(part: int, whole: int) -> float:
    """``part / whole``, or 0.0 when ``whole`` is 0."""
    return part / whole if whole else 0.0


def overlap(ours: Counter[str], ref: Counter[str]) -> tuple[float, float]:
    """Recall and precision of one token multiset against another.

    Args:
        ours: The reader's tokens.
        ref: The reference tokens.

    Returns:
        ``(recall, precision)``.
    """
    common = sum((ours & ref).values())
    return ratio(common, sum(ref.values())), ratio(common, sum(ours.values()))


def read(data: bytes) -> Extracted:
    """Read a PDF with the built-in reader."""
    return sources.extract_text(data, "pdf", "builtin")


def reference(data: bytes) -> Extracted:
    """Read a PDF with pdftotext -layout."""
    return sources.extract_text(data, "pdf", "pdftotext")


def _failed(path: Path, data: bytes, error: str) -> Result:
    """A result for a file an engine could not read."""
    return Result(path.name, len(data) // 1024, 0, 0.0, 0, 0.0, 0.0, 0.0, 0, (), error)


def compare(
    path: Path,
    *,
    read: Engine = read,
    reference: Engine = reference,
    clock: Callable[[], float] = time.perf_counter,
) -> Result:
    """Compare the two engines on one PDF.

    Args:
        path: The PDF.
        read: The engine under test (default: the built-in reader).
        reference: The reference engine (default: pdftotext).
        clock: Seconds counter for timing the reader.

    Returns:
        The comparison; an engine error gives a row with ``error`` set.
    """
    data = path.read_bytes()
    try:
        start = clock()
        ours = read(data)
        seconds = clock() - start
    except SourceError as error:
        return _failed(path, data, str(error))
    try:
        ref = reference(data)
    except SourceError as error:
        return _failed(path, data, f"reference: {error}")
    text = "\n".join(ours.pages)
    mine, theirs = tokens(text), tokens("\n".join(ref.pages))
    recall, precision = overlap(mine, theirs)
    number_recall, _ = overlap(numeric(mine), numeric(theirs))
    return Result(
        name=path.name,
        kilobytes=len(data) // 1024,
        pages=len(ours.pages),
        seconds=seconds,
        reference_tokens=sum(theirs.values()),
        recall=recall,
        precision=precision,
        number_recall=number_recall,
        replaced=text.count("�"),
        warnings=tuple(ours.warnings),
    )


def corpus(folder: Path) -> list[Path]:
    """The PDFs under a folder, sorted, identical files once.

    Args:
        folder: The corpus root.

    Returns:
        One path per distinct file (the first in sorted order).
    """
    seen: set[str] = set()
    found = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() == ".pdf":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest not in seen:
                seen.add(digest)
                found.append(path)
    return found


def summarize(results: Sequence[Result]) -> dict[str, Any]:
    """Aggregate the comparisons.

    Args:
        results: From :func:`compare`.

    Returns:
        File, page and measured counts; mean recall, precision and number
        recall over measured files; the slowest file; files with warnings or
        errors; and the total of U+FFFD characters.
    """
    measured = [r for r in results if not r.error and r.reference_tokens >= MIN_TOKENS]
    slowest = max(results, key=lambda r: r.seconds, default=None)

    def mean(values: list[float]) -> float:
        return fmean(values) if values else 0.0

    return {
        "files": len(results),
        "pages": sum(r.pages for r in results),
        "measured": len(measured),
        "recall": mean([r.recall for r in measured]),
        "precision": mean([r.precision for r in measured]),
        "number_recall": mean([r.number_recall for r in measured]),
        "slowest": slowest and {"name": slowest.name, "seconds": slowest.seconds},
        "warned": [r.name for r in results if r.warnings],
        "errors": [r.name for r in results if r.error],
        "replaced": sum(r.replaced for r in results),
    }


def _cell(result: Result, value: float) -> str:
    """A metric cell: three decimals, or ``error``."""
    return "error" if result.error else f"{value:.3f}"


def render(results: Sequence[Result], summary: dict[str, Any]) -> str:
    """Write the comparison as Markdown.

    Args:
        results: From :func:`compare`.
        summary: From :func:`summarize`.

    Returns:
        A summary line, one table row per file and the warnings and errors.
    """
    lines = [
        f"{summary['files']} files, {summary['pages']} pages; "
        f"{summary['measured']} with a text layer in both engines.",
        "",
        f"Mean token recall {summary['recall']:.3f}, precision {summary['precision']:.3f}, "
        f"number recall {summary['number_recall']:.3f}.",
        "",
        "| File | KB | Pages | Seconds | Reference tokens | Recall | Precision "
        "| Number recall | U+FFFD |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(
            f"| {r.name} | {r.kilobytes} | {r.pages} | {r.seconds:.1f} | {r.reference_tokens} "
            f"| {_cell(r, r.recall)} | {_cell(r, r.precision)} | {_cell(r, r.number_recall)} "
            f"| {r.replaced} |"
        )
    notes = [f"- {r.name}: {r.error}" for r in results if r.error]
    notes += [f"- {r.name}: {warning}" for r in results for warning in r.warnings]
    if notes:
        lines += ["", "Warnings and errors:", "", *notes]
    return "\n".join(lines) + "\n"


def main(
    argv: Sequence[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None
) -> int:
    """Run the comparison from the command line.

    Args:
        argv: Arguments without the program name.
        stdout: Output stream (default ``sys.stdout``).
        stderr: Error stream (default ``sys.stderr``).

    Returns:
        0 on success, 2 when pdftotext or the PDFs are missing.
    """
    out, err = stdout or sys.stdout, stderr or sys.stderr
    parser = argparse.ArgumentParser(prog="pdf_extraction", description=__doc__.splitlines()[0])
    parser.add_argument("corpus", type=Path, help="folder of PDFs (searched recursively)")
    parser.add_argument("--out", type=Path, help="also write the Markdown report here")
    parser.add_argument("--json", action="store_true", help="print rows and summary as JSON")
    args = parser.parse_args(argv)
    if not shutil.which("pdftotext"):
        err.write("pdf_extraction: pdftotext (poppler-utils) is the reference; install it\n")
        return 2
    paths = corpus(args.corpus)
    if not paths:
        err.write(f"pdf_extraction: no PDFs under {args.corpus}\n")
        return 2
    results = [compare(path, reference=reference) for path in paths]
    summary = summarize(results)
    report = render(results, summary)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    if args.json:
        out.write(json.dumps({"files": [asdict(r) for r in results], "summary": summary}) + "\n")
    else:
        out.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
