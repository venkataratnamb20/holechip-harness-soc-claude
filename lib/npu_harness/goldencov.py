"""Golden-model coverage at production sizes (Phase 2 contract §5.5).

Golden vectors that stop at toy sizes (GEMM reductions of 16, softmax rows of
32) say nothing about a datapath that runs 4,096-long attention rows or
8,192-long reductions: a UINT8 softmax loses all its probability mass there
while every element stays within one LSB of its tiny true value. This module
compares the largest dimension each golden function's vectors reach with the
production dimension the workloads of ``perf/model.toml`` imply, per operator
class. Everything here is pure; ``npu-perf golden`` and the G3 checks call it.

**Operator classes.** A golden function belongs to a class by the words of
its manifest ``op`` and the last part of its dotted ``function`` name
(lower-cased, split on anything that is not a letter or digit), first match
in this order:

=========== ===================================================== ==========================
Class       A word that                                           Production dimension
=========== ===================================================== ==========================
``softmax`` ends in ``softmax``; is ``sparsemax``, ``entmax``,     longest context:
            ``attention`` or ``attn``                              ``seq_in + seq_out``
                                                                  (decoder), ``seq_in``
                                                                  (encoder)
``rope``    is ``rope`` or ``rotary``                               ``head_dim``
``norm``    is or ends in ``norm``; is ``normalization`` or      ``hidden``
            ``normalisation``
``gemm``    is ``gemm``, ``gemv``, ``matmul``, ``mmul``,            reduction ``K``:
            ``linear``, ``dense``, ``fc``, ``projection``,          ``max(hidden, ffn)``
            ``proj``, ``ffn`` or ``mlp``
=========== ===================================================== ==========================

Any other function (activations, requantisation, convolutions, crypto) has
no production requirement here, and only ``decoder`` and ``encoder``
workloads imply one: ``ops`` workloads state no dimensions.

**Coverage.** A class is covered when at least one of its functions reaches
the production dimension, so a short-row variant (the template's UINT8
``softmax_i8``, which refuses rows over 127) beside a long-row one is not a
gap. A function's reach is its golden run entry's ``max_dim``: the largest
list length at any nesting depth of any vector's ``in`` value (:func:`max_dim`);
an entry without ``max_dim`` (a golden run of engine version 1) reaches 0.

**Probability outputs.** A function whose output rows are probabilities
(:func:`is_probability`: a word ending in ``softmax``, or ``sparsemax`` or
``entmax``, and no word ``log``) needs ``sum_error`` and ``sum_tolerance`` in
the manifest (:func:`missing_row_sums`).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from npu_harness import perfinputs as pi

#: Operator classes with a production dimension, in matching order.
CLASSES: tuple[str, ...] = ("softmax", "rope", "norm", "gemm")
#: What the production dimension of each class is, for messages.
DIMENSIONS: Mapping[str, str] = MappingProxyType(
    {
        "softmax": "row length (the longest context)",
        "rope": "head dimension (head_dim)",
        "norm": "row length (hidden)",
        "gemm": "reduction length K (max of hidden and ffn)",
    }
)

_WORD = re.compile(r"[a-z0-9]+")
_GEMM_WORDS = frozenset(
    {"gemm", "gemv", "matmul", "mmul", "linear", "dense", "fc", "projection", "proj", "ffn", "mlp"}
)
_PROBABILITY_ENDS = ("softmax", "sparsemax", "entmax")


@dataclass(frozen=True)
class SizeGap:
    """An operator class whose golden vectors stop short of the production size.

    Attributes:
        op_class: ``softmax``, ``rope``, ``norm`` or ``gemm``.
        required: The production dimension ``perf/model.toml`` implies.
        reached: The largest ``max_dim`` among the class's functions.
        functions: The class's golden functions, in run order.
    """

    op_class: str
    required: int
    reached: int
    functions: tuple[str, ...]


def _words(op: str, function: str) -> tuple[str, ...]:
    """The lower-case words of an op name and the last part of a dotted function name."""
    last = function.rsplit(".", 1)[-1]
    return tuple(_WORD.findall(f"{op} {last}".lower()))


def op_class(op: str, function: str = "") -> str | None:
    """Return the operator class of a golden function.

    Args:
        op: The manifest ``op`` (for example ``softmax (long rows)``).
        function: The dotted function name (only its last part is read).

    Returns:
        ``softmax``, ``rope``, ``norm``, ``gemm`` or None (see the module
        docstring for the words each class matches).
    """
    words = _words(op, function)
    tests = (
        ("softmax", lambda w: w.endswith(_PROBABILITY_ENDS) or w in ("attention", "attn")),
        ("rope", lambda w: w in ("rope", "rotary")),
        ("norm", lambda w: w.endswith("norm") or w in ("normalization", "normalisation")),
        ("gemm", lambda w: w in _GEMM_WORDS),
    )
    return next((name for name, test in tests if any(test(w) for w in words)), None)


def is_probability(op: str, function: str = "") -> bool:
    """Return True when a golden function's output rows are probabilities.

    Args:
        op: The manifest ``op``.
        function: The dotted function name.

    Returns:
        Whether a word ends in ``softmax`` (or is ``sparsemax`` / ``entmax``)
        and no word is ``log`` (log-probabilities do not sum to 1).
    """
    words = _words(op, function)
    return "log" not in words and any(w.endswith(_PROBABILITY_ENDS) for w in words)


def max_dim(value: Any) -> int:
    """Return the largest list length at any nesting depth of a JSON value.

    Args:
        value: A parsed JSON value (a vector's ``in``).

    Returns:
        For a list, the larger of its length and its items' dimensions; for an
        object, the largest of its values'; 0 for a scalar or a string.
    """
    if isinstance(value, list):
        return max((len(value), *(max_dim(item) for item in value)))
    if isinstance(value, dict):
        return max((0, *(max_dim(item) for item in value.values())))
    return 0


def production_dims(model: pi.Model) -> dict[str, int]:
    """Derive the production dimension of each operator class from the workloads.

    Args:
        model: Parsed ``perf/model.toml``.

    Returns:
        Class to dimension over every ``decoder`` and ``encoder`` workload:
        ``softmax`` the longest context (``seq_in + seq_out`` for a decoder,
        ``seq_in`` for an encoder), ``gemm`` the largest of ``hidden`` and
        ``ffn``, ``norm`` the largest ``hidden``, ``rope`` the largest
        ``head_dim``. Empty without a transformer workload.
    """
    transformers = [w for w in model.workloads if w.kind in ("decoder", "encoder")]
    if not transformers:
        return {}
    return {
        "softmax": max(w.seq_in + (w.seq_out if w.kind == "decoder" else 0) for w in transformers),
        "gemm": max(max(w.hidden, w.ffn) for w in transformers),
        "norm": max(w.hidden for w in transformers),
        "rope": max(w.head_dim for w in transformers),
    }


def _reach(entry: Mapping[str, Any]) -> int:
    """A golden run entry's ``max_dim`` (0 when absent or not an integer)."""
    value = entry.get("max_dim")
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def size_gaps(
    functions: Sequence[Mapping[str, Any]], dims: Mapping[str, int]
) -> tuple[SizeGap, ...]:
    """List the operator classes whose golden vectors stop short of production size.

    Args:
        functions: The ``functions`` of a golden run (``op``, ``function``,
            ``max_dim``).
        dims: Production dimension per class (:func:`production_dims`).

    Returns:
        One gap per class (in :data:`CLASSES` order) that has a production
        dimension and at least one function, and none of whose functions
        reaches it. A class without functions is not a size gap.
    """
    gaps = []
    for name in CLASSES:
        members = [
            f
            for f in functions
            if op_class(str(f.get("op", "")), str(f.get("function", ""))) == name
        ]
        if name not in dims or not members:
            continue
        reached = max(_reach(f) for f in members)
        if reached < dims[name]:
            names = tuple(str(f.get("function")) for f in members)
            gaps.append(SizeGap(name, dims[name], reached, names))
    return tuple(gaps)


def missing_row_sums(functions: Sequence[Mapping[str, Any]]) -> tuple[str, ...]:
    """List the probability-output functions without a row-sum check.

    Args:
        functions: The ``functions`` of a golden run (or manifest entries).

    Returns:
        The function names of :func:`is_probability` entries that have no
        ``sum_error`` (and so no ``sum_tolerance``), in order.
    """
    return tuple(
        str(f.get("function"))
        for f in functions
        if is_probability(str(f.get("op", "")), str(f.get("function", "")))
        and f.get("sum_error") is None
    )
