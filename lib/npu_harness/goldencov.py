"""Golden-model coverage at production sizes (Phase 2 contract §5.5).

Golden vectors that stop at toy sizes (GEMM reductions of 16, softmax rows of
32) say nothing about a datapath that runs 4,096-long attention rows or
8,192-long reductions: a UINT8 softmax loses all its probability mass there
while every element stays within one LSB of its tiny true value. This module
compares the largest dimension each golden function's vectors reach with the
production dimension the workloads of ``perf/model.toml`` imply or state, per
operator class. Everything here is pure; ``npu-perf golden`` and the G3 checks
call it.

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
``conv``    is ``conv``, ``conv1d``, ``conv2d``, ``conv3d``,          stated only: the reduction
            ``convolution``, ``convolutional``, ``depthwise``,    ``Cin × kh × kw`` (``kh ×
            ``pointwise`` (a 1 × 1 layer), or ``dwconv`` /        kw`` for a depthwise
            ``pwconv`` (an optional ``NxN`` or ``Nd`` suffix:     convolution)
            ``dwconv3x3``)
``gemm``    is ``gemm``, ``gemv``, ``matmul``, ``mmul``,            reduction ``K``:
            ``linear``, ``dense``, ``fc``, ``projection``,          ``max(hidden, ffn)``
            ``proj``, ``ffn`` or ``mlp``
=========== ===================================================== ==========================

Any other function (activations, pooling, requantisation, crypto) has no
production requirement here. ``decoder`` and ``encoder`` workloads imply the
dimensions in the last column (none for ``conv``); an ``ops`` workload
operator states its own in ``dims`` (``dims = { conv = 4608, gemm = 2048 }``,
contract §5.2), and the production dimension of a class is the largest of
all of them (:func:`production_dims`).

**Coverage.** A class is covered when at least one of its functions reaches
the production dimension, so a short-row variant (the template's UINT8
``softmax_i8``, which refuses rows over 127) beside a long-row one is not a
gap. A function's reach (:func:`reach`) is the larger of two figures of its
golden run entry:

* ``max_dim``: the largest list length at any nesting depth of any vector's
  ``in`` value (:func:`max_dim`). It sees a row length, a GEMM's ``K`` (the
  length of a row of ``a``) and a head dimension, but not the reduction of a
  convolution, which multiplies several axes (``Cin × kh × kw``) whose layout
  differs per project;
* ``reduction``: the longest dot product its vectors exercise, stated by the
  manifest entry (written by the generator from each vector's shape). The
  golden run refuses a ``reduction`` larger than :func:`max_elements` of the
  vectors (the scalars of the largest input argument), since a dot product of
  N terms reads N values of each operand.

An entry with neither (a golden run of engine version 1 has no ``max_dim``)
reaches 0.

**Probability outputs.** A function whose output rows are probabilities
(:func:`is_probability`: a word ending in ``softmax``, or ``sparsemax`` or
``entmax``, and no word ``log``) needs ``sum_error`` and ``sum_tolerance`` in
the manifest (:func:`missing_row_sums`).
"""

from __future__ import annotations

import ast
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from npu_harness import perfinputs as pi

#: Operator classes with a production dimension, in matching order (the keys
#: an ``ops`` operator's ``dims`` may use).
CLASSES: tuple[str, ...] = pi.DIMENSION_CLASSES
#: What the production dimension of each class is, for messages.
DIMENSIONS: Mapping[str, str] = MappingProxyType(
    {
        "softmax": "row length (the longest context)",
        "rope": "head dimension (head_dim)",
        "norm": "row length (hidden)",
        "conv": "reduction length (Cin x kh x kw)",
        "gemm": "reduction length K",
    }
)

_WORD = re.compile(r"[a-z0-9]+")
_CONV_WORD = re.compile(
    r"^(?:(?:dw|pw)?conv(?:\d+d|\d+x\d+)?|convolution|convolutional|depthwise|pointwise)$"
)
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
        ``softmax``, ``rope``, ``norm``, ``conv``, ``gemm`` or None (see the
        module docstring for the words each class matches).
    """
    words = _words(op, function)
    tests = (
        ("softmax", lambda w: w.endswith(_PROBABILITY_ENDS) or w in ("attention", "attn")),
        ("rope", lambda w: w in ("rope", "rotary")),
        ("norm", lambda w: w.endswith("norm") or w in ("normalization", "normalisation")),
        ("conv", lambda w: _CONV_WORD.match(w) is not None),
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


def _scalars(value: Any) -> int:
    """The number of scalars in a JSON value (a string or a scalar counts one)."""
    if isinstance(value, list):
        return sum(_scalars(item) for item in value)
    if isinstance(value, dict):
        return sum(_scalars(item) for item in value.values())
    return 1


def max_elements(value: Any) -> int:
    """Return the scalars of the largest argument of a vector's input.

    Args:
        value: A vector's ``in`` value: an object of named arguments, or one
            argument.

    Returns:
        For an object, the largest number of scalars in one of its values
        (nested lists and objects counted through); otherwise the scalars of
        the value itself. A dot product of N terms reads N values of each
        operand, so a stated ``reduction`` cannot exceed this.
    """
    if isinstance(value, dict):
        return max((0, *(_scalars(item) for item in value.values())))
    return _scalars(value)


def _transformer_dims(workloads: Sequence[pi.Workload]) -> dict[str, int]:
    """The dimensions the decoder and encoder workloads imply."""
    transformers = [w for w in workloads if w.kind in ("decoder", "encoder")]
    if not transformers:
        return {}
    return {
        "softmax": max(w.seq_in + (w.seq_out if w.kind == "decoder" else 0) for w in transformers),
        "gemm": max(max(w.hidden, w.ffn) for w in transformers),
        "norm": max(w.hidden for w in transformers),
        "rope": max(w.head_dim for w in transformers),
    }


def production_dims(model: pi.Model) -> dict[str, int]:
    """Derive the production dimension of each operator class from the workloads.

    Args:
        model: Parsed ``perf/model.toml``.

    Returns:
        Class to dimension: per class the largest of what the ``decoder`` and
        ``encoder`` workloads imply (``softmax`` the longest context,
        ``seq_in + seq_out`` for a decoder and ``seq_in`` for an encoder;
        ``gemm`` the largest of ``hidden`` and ``ffn``; ``norm`` the largest
        ``hidden``; ``rope`` the largest ``head_dim``) and what the operators
        of ``ops`` workloads state in their ``dims``. A class nobody implies
        or states is absent; empty for a model with neither.
    """
    dims = _transformer_dims(model.workloads)
    stated = (pair for workload in model.workloads for op in workload.ops for pair in op.dims)
    for name, dim in stated:
        dims[name] = max(dims.get(name, 0), dim)
    return dims


def _integer(value: Any) -> int:
    """A JSON integer, or 0 for anything else (a bool included)."""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def reach(entry: Mapping[str, Any]) -> int:
    """Return how far a golden function's vectors reach.

    Args:
        entry: A golden run ``functions`` entry.

    Returns:
        The larger of its ``max_dim`` and its stated ``reduction`` (each 0
        when absent or not an integer).
    """
    return max(_integer(entry.get("max_dim")), _integer(entry.get("reduction")))


def size_gaps(
    functions: Sequence[Mapping[str, Any]], dims: Mapping[str, int]
) -> tuple[SizeGap, ...]:
    """List the operator classes whose golden vectors stop short of production size.

    Args:
        functions: The ``functions`` of a golden run (``op``, ``function``,
            ``max_dim``, optionally ``reduction``).
        dims: Production dimension per class (:func:`production_dims`).

    Returns:
        One gap per class (in :data:`CLASSES` order) that has a production
        dimension and at least one function, and none of whose functions
        reaches it (:func:`reach`). A class without functions is not a size
        gap.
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
        reached = max(reach(f) for f in members)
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


# --------------------------------------------------------------------------
# Signatures: what a golden function reads (contract §4.1 "Operands", 0.7.0)
# --------------------------------------------------------------------------


def source_path(function: str) -> str | None:
    """Return the project file that defines a golden function.

    Args:
        function: The dotted name of a Numerics row's Golden cell, for example
            ``npu_golden.conv.conv2d_i8``.

    Returns:
        ``model/npu_golden/conv.py`` (the golden package lives in ``model/``);
        None for a name without a module part.
    """
    parts = function.split(".")
    if len(parts) < 2:
        return None
    return "model/" + "/".join(parts[:-1]) + ".py"


def parameters(source: str, name: str) -> tuple[str, ...] | None:
    """Read the parameter names of a top-level function from Python source.

    The source is parsed, never run. Positional-only, positional and
    keyword-only parameters are listed in order; ``*args`` and ``**kwargs``
    name no operand and are left out.

    Args:
        source: The text of a golden-model module.
        name: The function's name.

    Returns:
        The parameter names, or None when the text does not parse or defines
        no function of that name at module level.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name == name:
            found = (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
            return tuple(arg.arg for arg in found)
    return None


def carries(text: str, parameter: str) -> bool:
    """Tell whether a text names a parameter of a golden function.

    Both are read as lower-case words (runs of letters and digits, so ``_``
    and punctuation separate words): the parameter is named when its words
    appear in the text in order and next to each other. ``tag_len`` is named
    by ``tag len`` and ``TAG_LEN[3:0]``, ``x`` by ``src (x)`` but not by
    ``3x3``, and ``bias`` not by ``biases``.

    Args:
        text: An ISA Operands cell, or a line of ``## Operands not carried``.
        parameter: A parameter name.

    Returns:
        Whether the text names the parameter.
    """
    words = _WORD.findall(text.lower())
    wanted = _WORD.findall(parameter.lower())
    size = len(wanted)
    return bool(wanted) and any(
        words[start : start + size] == wanted for start in range(len(words) - size + 1)
    )
