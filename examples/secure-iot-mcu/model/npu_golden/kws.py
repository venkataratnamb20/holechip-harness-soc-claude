"""Keyword decision of the SIM-1 NPU (NPU.DETECT), the end of the Listening loop.

In the Listening power state the application core is off (SECUREIOTMCU-PR-
POWER-STATES), so the NPU itself turns the classifier's INT8 logits into a
wake decision: the arg-max over the enabled classes (lowest index on a tie,
as ``numpy.argmax`` and TFLM's ``ArgMax`` choose), a threshold on its logit,
and an M-of-N vote over the last N inferences held in a shift register.
Because softmax is monotonic, the arg-max of the logits equals the arg-max of
the probabilities, so no softmax is needed on the wake path. Everything is
exact integer logic.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

#: The vote window the hardware's history register holds.
MAX_WINDOW = 16


def kws_detect(
    logits: Sequence[int],
    threshold: int,
    class_mask: int,
    history: int,
    hits_required: int,
    window: int,
) -> dict[str, Any]:
    """Decide one inference's keyword vote and the wake request.

    Args:
        logits: INT8 classifier outputs, one per class (at most 32 classes).
        threshold: INT8 logit a winning class must reach (``>=``).
        class_mask: Bit ``i`` set when class ``i`` is a wake keyword.
        history: Vote bits of earlier inferences, newest in bit 0.
        hits_required: Votes needed within the window (1 to ``window``).
        window: Inferences the vote looks back over, 1 to :data:`MAX_WINDOW`.

    Returns:
        ``{"class": arg-max index, "score": its logit, "hit": 0 or 1,
        "history": the updated history, "detect": 0 or 1}``. ``hit`` is 1
        when the arg-max class is enabled and reaches the threshold; ``detect``
        is 1 when the window holds at least ``hits_required`` hits.

    Raises:
        ValueError: For empty or out-of-range inputs.
    """
    if not 1 <= len(logits) <= 32:
        raise ValueError("between 1 and 32 logits are supported")
    if any(not -128 <= v <= 127 for v in [*logits, threshold]):
        raise ValueError("logits and the threshold must be INT8")
    if not 1 <= window <= MAX_WINDOW or not 1 <= hits_required <= window:
        raise ValueError("need 1 <= hits_required <= window <= 16")
    if class_mask < 0 or history < 0:
        raise ValueError("the class mask and the history are unsigned bit fields")
    best = max(range(len(logits)), key=lambda i: (logits[i], -i))
    score = logits[best]
    hit = int(bool(class_mask >> best & 1) and score >= threshold)
    mask = (1 << window) - 1
    updated = ((history << 1) | hit) & mask
    return {
        "class": best,
        "score": score,
        "hit": hit,
        "history": updated,
        "detect": int(bin(updated).count("1") >= hits_required),
    }


def kws_detect_ref(
    logits: Sequence[int],
    threshold: int,
    class_mask: int,
    history: int,
    hits_required: int,
    window: int,
) -> dict[str, Any]:
    """Reference of :func:`kws_detect` written from the definition, list by list.

    Args:
        logits: Classifier outputs.
        threshold: Logit threshold.
        class_mask: Enabled classes.
        history: Earlier votes, newest in bit 0.
        hits_required: Votes needed.
        window: Inferences in the vote.

    Returns:
        The same dictionary as :func:`kws_detect`.
    """
    top = max(logits)
    best = logits.index(top)
    hit = 1 if (class_mask & (1 << best)) and top >= threshold else 0
    votes = [hit] + [(history >> i) & 1 for i in range(window - 1)]
    updated = sum(bit << i for i, bit in enumerate(votes))
    return {
        "class": best,
        "score": top,
        "hit": hit,
        "history": updated,
        "detect": 1 if sum(votes) >= hits_required else 0,
    }
