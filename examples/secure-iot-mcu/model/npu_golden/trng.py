"""Continuous health tests of the SIM-1 entropy source (TRNG.READ, MBX.RANDOM).

The TRNG's raw noise cannot have a golden output, but the health tests that
gate it are deterministic integer logic and must match RTL bit for bit: the
Repetition Count Test and the Adaptive Proportion Test of NIST SP 800-90B
sections 4.4.1 and 4.4.2 (REQ-SEC-007). The hardware runs both on every raw
sample and raises TRNG_ALERT on the first failure.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any


def rct_cutoff(min_entropy: float, alpha_exponent: int = 20) -> int:
    """Repetition Count Test cutoff ``C = 1 + ceil(alpha_exponent / H)`` (SP 800-90B 4.4.1).

    Args:
        min_entropy: Assessed min-entropy per sample, H > 0.
        alpha_exponent: False-positive probability ``2**-alpha_exponent``.

    Returns:
        The cutoff.

    Raises:
        ValueError: For a non-positive entropy or exponent.
    """
    if min_entropy <= 0 or alpha_exponent <= 0:
        raise ValueError("min_entropy and alpha_exponent must be > 0")
    return 1 + math.ceil(alpha_exponent / min_entropy)


def health_tests(
    samples: Sequence[int],
    rct_cut: int,
    apt_window: int,
    apt_cut: int,
) -> dict[str, Any]:
    """Run the Repetition Count and Adaptive Proportion tests over raw samples.

    Args:
        samples: Raw noise samples (non-negative integers, for example 4-bit symbols).
        rct_cut: Fail when one value repeats this many times in a row (>= 2).
        apt_window: APT window W; each window counts how often its first sample recurs.
        apt_cut: Fail when that count reaches this value (1 to W).

    Returns:
        ``{"rct_fail", "apt_fail"}`` (0 or 1), ``"rct_max"`` (the longest run)
        and ``"apt_max"`` (the largest count of a completed or partial window),
        and ``"first_fail"``, the index of the first failing sample or -1.

    Raises:
        ValueError: For negative samples or cutoffs out of range.
    """
    if rct_cut < 2 or apt_window < 2 or not 1 <= apt_cut <= apt_window:
        raise ValueError("need rct_cut >= 2, apt_window >= 2 and 1 <= apt_cut <= apt_window")
    if any(s < 0 for s in samples):
        raise ValueError("samples must be non-negative")
    run, rct_max, rct_fail = 0, 0, 0
    apt_ref, apt_count, apt_seen, apt_max, apt_fail = -1, 0, 0, 0, 0
    first_fail, previous = -1, None
    for index, sample in enumerate(samples):
        run = run + 1 if sample == previous else 1
        previous = sample
        rct_max = max(rct_max, run)
        if run >= rct_cut and not rct_fail:
            rct_fail = 1
            first_fail = index if first_fail < 0 else first_fail
        if apt_seen == 0:
            apt_ref, apt_count = sample, 1
        elif sample == apt_ref:
            apt_count += 1
        apt_seen += 1
        apt_max = max(apt_max, apt_count)
        if apt_count >= apt_cut and not apt_fail:
            apt_fail = 1
            first_fail = index if first_fail < 0 else first_fail
        if apt_seen == apt_window:
            apt_seen = 0
    return {
        "rct_fail": rct_fail,
        "apt_fail": apt_fail,
        "rct_max": rct_max,
        "apt_max": apt_max,
        "first_fail": first_fail,
    }


def health_tests_ref(
    samples: Sequence[int],
    rct_cut: int,
    apt_window: int,
    apt_cut: int,
) -> dict[str, Any]:
    """Reference of :func:`health_tests` written over slices instead of a running state.

    Args:
        samples: Raw samples.
        rct_cut: RCT cutoff.
        apt_window: APT window.
        apt_cut: APT cutoff.

    Returns:
        The same dictionary as :func:`health_tests`.
    """
    runs, fails = [], []
    for i in range(len(samples)):
        j = i
        while j > 0 and samples[j - 1] == samples[i]:
            j -= 1
        runs.append(i - j + 1)
    rct_hits = [i for i, r in enumerate(runs) if r >= rct_cut]
    counts = []
    for i in range(len(samples)):
        start = i - i % apt_window
        counts.append(samples[start : i + 1].count(samples[start]))
    apt_hits = [i for i, c in enumerate(counts) if c >= apt_cut]
    fails = sorted(rct_hits[:1] + apt_hits[:1])
    return {
        "rct_fail": int(bool(rct_hits)),
        "apt_fail": int(bool(apt_hits)),
        "rct_max": max(runs, default=0),
        "apt_max": max(counts, default=0),
        "first_fail": fails[0] if fails else -1,
    }
