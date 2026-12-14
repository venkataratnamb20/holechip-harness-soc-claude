#!/usr/bin/env python3
"""Weighted scoring of shuttle, MPW or FPGA-board options for shuttle-selection.

Reads a TOML file of criteria (each with a tagged weight) and options (each
scored on every criterion, on a whole-number scale, with the tags behind the
scores). It checks that the weights sum to one, computes each option's
weighted total, ranks the eligible options, and names a primary and a backup,
so totals are never summed by hand::

    total(option) = sum over criteria of weight x score

Options that fail a hard constraint (for example a deadline before the
GDS-ready date) carry an ``excluded`` reason: they are scored but not ranked.
The output is a markdown block for the ``## Shuttle options`` section of
``docs/product-research/concept/nre-cost-model.md``; every number carries its evidence tags.

Usage::

    python3 score_options.py docs/product-research/concept/shuttle-scores.toml [--json]

Exit codes follow contract §7: 0 success, 1 invalid inputs, 2 usage error
(unreadable file or invalid TOML).

Runtime dependencies: the Python >= 3.11 standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TAG_RE = re.compile(r"[SA][1-9][0-9]*")
OPTION_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
DEFAULT_SCALE = (1, 5)
WEIGHT_TOLERANCE = 0.001
TIE_TOLERANCE = 1e-9

Errors = tuple[str, ...]
Tags = tuple[str, ...]


class ModelError(Exception):
    """The scoring file parsed as TOML but breaks the rules.

    Attributes:
        errors: Every problem found, so the user can fix them in one pass.
    """

    def __init__(self, errors: Errors) -> None:
        """Store the collected error messages.

        Args:
            errors: One human-readable message per problem.
        """
        super().__init__("; ".join(errors))
        self.errors = errors


class InputError(Exception):
    """The scoring file could not be read or is not valid TOML."""


@dataclass(frozen=True)
class Tagged:
    """A number with its evidence tags.

    Attributes:
        value: The number itself.
        tags: ``S#`` and ``A#`` tags without brackets, sorted and unique.
    """

    value: float
    tags: Tags


@dataclass(frozen=True)
class Criterion:
    """One scoring criterion.

    Attributes:
        name: Criterion name, as used in each option's ``scores`` table.
        weight: Fraction of the total; all weights sum to one.
    """

    name: str
    weight: Tagged


@dataclass(frozen=True)
class Option:
    """One option (shuttle run, MPW programme, FPGA board, ...).

    Attributes:
        id: Short id used as a column header (``A``, ``tt-ihp``).
        name: Human-readable name.
        scores: One whole-number score per criterion, in criterion order.
        tags: Tags behind the scores (usually an ``A#`` judgement).
        excluded: Reason the option fails a hard constraint, or ``None``.
    """

    id: str
    name: str
    scores: tuple[int, ...]
    tags: Tags
    excluded: str | None


@dataclass(frozen=True)
class Model:
    """A validated scoring file.

    Attributes:
        tags: ``(tag, description)`` pairs from the ``[tags]`` table.
        criteria: Criteria in file order.
        options: Options in file order.
        scale: ``(lowest, highest)`` allowed score.
    """

    tags: tuple[tuple[str, str], ...]
    criteria: tuple[Criterion, ...]
    options: tuple[Option, ...]
    scale: tuple[int, int]


@dataclass(frozen=True)
class OptionResult:
    """Weighted total of one option.

    Attributes:
        option: The option.
        total: Weighted total.
        tags: Tags behind the total (weights plus scores).
        rank: 1-based rank among eligible options, or ``None`` if excluded.
    """

    option: Option
    total: float
    tags: Tags
    rank: int | None


@dataclass(frozen=True)
class Ranking:
    """Outcome of the scoring.

    Attributes:
        results: One result per option, in file order.
        ranked: Eligible results, best first.
        primary: The best eligible option, or ``None``.
        backup: The second-best eligible option, or ``None``.
        margin: Primary total minus backup total, or ``None``.
        tie: Whether primary and backup have the same total.
    """

    results: tuple[OptionResult, ...]
    ranked: tuple[OptionResult, ...]
    primary: OptionResult | None
    backup: OptionResult | None
    margin: float | None
    tie: bool


# --- tags --------------------------------------------------------------------------


def tag_sort_key(tag: str) -> tuple[int, int]:
    """Sort key that puts sources before assumptions, then orders by number.

    Args:
        tag: A valid tag such as ``S2`` or ``A10``.

    Returns:
        ``(0 for S or 1 for A, number)``.
    """
    return (0 if tag[0] == "S" else 1, int(tag[1:]))


def merge_tags(*groups: Iterable[str]) -> Tags:
    """Merge tag groups into one sorted tuple without duplicates.

    Args:
        *groups: Any number of tag iterables.

    Returns:
        The union of all tags, sources first, each kind in numeric order.
    """
    return tuple(sorted({tag for group in groups for tag in group}, key=tag_sort_key))


def format_tags(tags: Iterable[str]) -> str:
    """Render tags in the bracketed document form, for example ``[S1][A2]``.

    Args:
        tags: Tags without brackets.

    Returns:
        The bracketed tags; an empty string for none.
    """
    return "".join(f"[{tag}]" for tag in tags)


# --- parsing -----------------------------------------------------------------------


def _check_tag(tag: object, where: str, defined: frozenset[str]) -> Errors:
    """Check that one tag is well formed and defined in ``[tags]``.

    Args:
        tag: The raw tag value.
        where: Location for error messages.
        defined: Tags defined in the ``[tags]`` table.

    Returns:
        Error messages; empty when the tag is fine.
    """
    if not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
        return (f"{where} must look like S1 or A1, got {tag!r}",)
    if tag not in defined:
        return (f"{where} {tag} is not defined in [tags]",)
    return ()


def parse_tags_field(raw: object, where: str, defined: frozenset[str]) -> tuple[Tags, Errors]:
    """Parse a ``tag`` field: one tag string or a non-empty list of tags.

    Args:
        raw: The raw ``tag`` value.
        where: Location for error messages (``...tag``).
        defined: Tags defined in the ``[tags]`` table.

    Returns:
        ``(sorted unique tags, ())`` on success, else ``((), errors)``.
    """
    is_list = isinstance(raw, list)
    items = raw if is_list else [raw]
    if not items:
        return (), (f"{where} must name at least one tag",)
    errors = tuple(
        error
        for index, item in enumerate(items, start=1)
        for error in _check_tag(item, f"{where}[{index}]" if is_list else where, defined)
    )
    return ((), errors) if errors else (merge_tags(items), ())


def _parse_weight(raw: object, where: str, defined: frozenset[str]) -> tuple[Tagged | None, Errors]:
    """Parse a tagged weight between 0 and 1.

    Args:
        raw: The raw ``{ value, tag }`` table.
        where: Location for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Tagged, ())`` on success, else ``(None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return None, (f'{where} must be a table like {{ value = 0.25, tag = "A1" }}',)
    value = raw.get("value")
    errors: Errors = ()
    number_ok = isinstance(value, int | float) and not isinstance(value, bool)
    # The range check also rejects NaN, infinity and integers too large for a float.
    if not number_ok or not 0 <= value <= 1:  # type: ignore[operator]
        errors += (f"{where}.value must be a number from 0 to 1, got {value!r}",)
    tags, tag_errors = parse_tags_field(raw.get("tag"), f"{where}.tag", defined)
    errors += tag_errors
    if errors:
        return None, errors
    return Tagged(float(value), tags), ()  # type: ignore[arg-type]


def _parse_tags(raw: object) -> tuple[tuple[tuple[str, str], ...], Errors]:
    """Parse the ``[tags]`` table of tag descriptions.

    Args:
        raw: The raw ``tags`` value (``None`` when absent).

    Returns:
        ``(pairs, errors)`` with valid ``(tag, description)`` pairs sorted.
    """
    if raw is None:
        return (), ()
    if not isinstance(raw, Mapping):
        return (), ('[tags] must be a table of TAG = "description"',)
    errors: Errors = ()
    pairs: list[tuple[str, str]] = []
    for key, text in raw.items():
        if not isinstance(key, str) or not TAG_RE.fullmatch(key):
            errors += (f"tags.{key} is not a valid tag name (use S1, A1, ...)",)
        elif not isinstance(text, str) or not text.strip():
            errors += (f"tags.{key} needs a non-empty description",)
        else:
            pairs.append((key, text))
    return tuple(sorted(pairs, key=lambda pair: tag_sort_key(pair[0]))), errors


def _parse_scale(raw: object) -> tuple[tuple[int, int], Errors]:
    """Parse ``meta.scale``: two whole numbers, low below high.

    Args:
        raw: The raw ``meta`` value (``None`` when absent).

    Returns:
        ``(scale, errors)``; the default 1 to 5 scale on error or absence.
    """
    if raw is None:
        return DEFAULT_SCALE, ()
    if not isinstance(raw, Mapping):
        return DEFAULT_SCALE, ("[meta] must be a table",)
    scale = raw.get("scale", list(DEFAULT_SCALE))
    valid = (
        isinstance(scale, list)
        and len(scale) == 2
        and all(isinstance(x, int) and not isinstance(x, bool) for x in scale)
        and scale[0] < scale[1]
    )
    if not valid:
        return DEFAULT_SCALE, (
            f"meta.scale must be two whole numbers [low, high] with low < high, got {scale!r}",
        )
    return (scale[0], scale[1]), ()


def _parse_criteria(raw: object, defined: frozenset[str]) -> tuple[tuple[Criterion, ...], Errors]:
    """Parse ``[[criterion]]`` tables and check that the weights sum to one.

    Args:
        raw: The raw ``criterion`` value.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(criteria, errors)``.
    """
    if not isinstance(raw, list) or not raw:
        return (), ("the scoring file needs at least one [[criterion]] table",)
    criteria: list[Criterion] = []
    errors: Errors = ()
    for index, item in enumerate(raw, start=1):
        where = f"criterion[{index}]"
        if not isinstance(item, Mapping):
            errors += (f"{where} must be a table",)
            continue
        name = item.get("name")
        name_ok = isinstance(name, str) and bool(name.strip())
        if not name_ok:
            errors += (f"{where}.name must be a non-empty string",)
        weight, weight_errors = _parse_weight(item.get("weight"), f"{where}.weight", defined)
        errors += weight_errors
        if name_ok and weight is not None:
            criteria.append(Criterion(name, weight))  # type: ignore[arg-type]
    names = [criterion.name for criterion in criteria]
    errors += tuple(
        f"duplicate criterion name {name!r}"
        for name in sorted({n for n in names if names.count(n) > 1})
    )
    if not errors:
        total = sum(criterion.weight.value for criterion in criteria)
        if abs(total - 1.0) > WEIGHT_TOLERANCE:
            errors += (f"criterion weights sum to {total:.3f}; they must sum to 1",)
    return tuple(criteria), errors


def _parse_scores(
    raw: object, where: str, names: Sequence[str], scale: tuple[int, int]
) -> tuple[tuple[int, ...], Errors]:
    """Parse one option's ``scores`` table against the criterion names.

    Args:
        raw: The raw ``scores`` table.
        where: Location prefix for error messages.
        names: Criterion names, in order.
        scale: ``(lowest, highest)`` allowed score.

    Returns:
        ``(scores in criterion order, errors)``.
    """
    if not isinstance(raw, Mapping):
        return (), (f"{where}.scores must be a table of criterion = score",)
    errors = tuple(f"{where}.scores lacks {name!r}" for name in names if name not in raw)
    errors += tuple(f"{where}.scores.{key} is not a criterion" for key in raw if key not in names)
    low, high = scale
    for name in names:
        value = raw.get(name)
        if name in raw and (
            isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high
        ):
            errors += (f"{where}.scores.{name} must be a whole number from {low} to {high}",)
    if errors:
        return (), errors
    return tuple(raw[name] for name in names), ()


def _parse_option(
    raw: object,
    index: int,
    names: Sequence[str],
    scale: tuple[int, int],
    defined: frozenset[str],
) -> tuple[Option | None, Errors]:
    """Parse one ``[[option]]`` table.

    Args:
        raw: The raw table.
        index: 1-based position, for error messages.
        names: Criterion names, in order.
        scale: ``(lowest, highest)`` allowed score.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Option, ())`` on success, else ``(None, errors)``.
    """
    where = f"option[{index}]"
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    errors: Errors = ()
    ident = raw.get("id")
    if not isinstance(ident, str) or not OPTION_ID_RE.fullmatch(ident):
        errors += (f"{where}.id must be a short id such as A or tt-ihp, got {ident!r}",)
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        errors += (f"{where}.name must be a non-empty string",)
    tags, tag_errors = parse_tags_field(raw.get("tag"), f"{where}.tag", defined)
    scores, score_errors = _parse_scores(raw.get("scores"), where, names, scale)
    excluded = raw.get("excluded")
    if excluded is not None and (not isinstance(excluded, str) or not excluded.strip()):
        errors += (f"{where}.excluded must be a non-empty reason",)
    errors += tag_errors + score_errors
    if errors:
        return None, errors
    return Option(ident, name, scores, tags, excluded), ()  # type: ignore[arg-type]


def parse_model(data: Mapping[str, Any]) -> Model:
    """Validate a decoded TOML document and build a :class:`Model`.

    Args:
        data: The decoded TOML document.

    Returns:
        The validated model.

    Raises:
        ModelError: With every problem found, when the document breaks a rule.
    """
    if not isinstance(data, Mapping):
        raise ModelError(("the scoring file must be a TOML table",))
    tags, errors = _parse_tags(data.get("tags"))
    defined = frozenset(tag for tag, _ in tags)
    scale, scale_errors = _parse_scale(data.get("meta"))
    criteria, criterion_errors = _parse_criteria(data.get("criterion"), defined)
    errors += scale_errors + criterion_errors
    raw_options = data.get("option")
    options: tuple[Option, ...] = ()
    if not isinstance(raw_options, list) or not raw_options:
        errors += ("the scoring file needs at least one [[option]] table",)
    else:
        names = [criterion.name for criterion in criteria]
        parsed = [
            _parse_option(item, i, names, scale, defined)
            for i, item in enumerate(raw_options, start=1)
        ]
        options = tuple(item for item, _ in parsed if item is not None)
        errors += tuple(error for _, item_errors in parsed for error in item_errors)
        ids = [item.id for item in options]
        errors += tuple(
            f"duplicate option id {i!r}" for i in sorted({i for i in ids if ids.count(i) > 1})
        )
    if errors:
        raise ModelError(errors)
    return Model(tags, criteria, options, scale)


# --- arithmetic --------------------------------------------------------------------


def weighted_total(option: Option, criteria: Sequence[Criterion]) -> float:
    """Compute one option's weighted total.

    Args:
        option: The option, with one score per criterion.
        criteria: The criteria, in the same order as the scores.

    Returns:
        The sum of weight times score.
    """
    return sum(c.weight.value * score for c, score in zip(criteria, option.scores, strict=True))


def evaluate(model: Model) -> Ranking:
    """Score every option and rank the eligible ones.

    Args:
        model: The validated model.

    Returns:
        Totals in file order, the ranking, primary, backup and margin.
    """
    weight_tags = merge_tags(*(c.weight.tags for c in model.criteria))
    totals = [
        (option, weighted_total(option, model.criteria), merge_tags(weight_tags, option.tags))
        for option in model.options
    ]
    eligible = sorted(
        (item for item in totals if item[0].excluded is None),
        key=lambda item: (-round(item[1], 9), item[0].id),
    )
    ranks = {item[0].id: rank for rank, item in enumerate(eligible, start=1)}
    results = tuple(OptionResult(o, total, tags, ranks.get(o.id)) for o, total, tags in totals)
    ranked = tuple(sorted((r for r in results if r.rank is not None), key=lambda r: r.rank))
    primary = ranked[0] if ranked else None
    backup = ranked[1] if len(ranked) > 1 else None
    margin = primary.total - backup.total if primary and backup else None
    tie = margin is not None and abs(margin) < TIE_TOLERANCE
    return Ranking(results, ranked, primary, backup, margin, tie)


def unused_tags(model: Model) -> Tags:
    """List tags defined in ``[tags]`` that no weight or score uses.

    Args:
        model: The validated model.

    Returns:
        Unused tags, sorted.
    """
    used = {t for c in model.criteria for t in c.weight.tags}
    used |= {t for option in model.options for t in option.tags}
    return merge_tags(tag for tag, _ in model.tags if tag not in used)


# --- rendering ---------------------------------------------------------------------


def _legend(model: Model) -> str:
    """Name each option id, with exclusion reasons.

    Args:
        model: The validated model.

    Returns:
        One ``Options: ...`` line; each entry carries the option's tags so
        numbers in names or reasons never stand untagged.
    """
    entries = [
        f"{o.id} = {o.name} {format_tags(o.tags)}"
        + (f" (excluded: {o.excluded})" if o.excluded else "")
        for o in model.options
    ]
    return "Options: " + "; ".join(entries) + "."


def _selection(ranking: Ranking) -> str:
    """Name the primary and backup options.

    Args:
        ranking: The scoring outcome.

    Returns:
        One ``Primary: ...`` line.
    """
    primary, backup = ranking.primary, ranking.backup
    if primary is None:
        return "No option is eligible: every option is excluded."
    if backup is None:
        return f"Primary: {primary.option.id}; no backup: add a second eligible option."
    tags = format_tags(merge_tags(primary.tags, backup.tags))
    if ranking.tie:
        return (
            f"Primary: {primary.option.id}; backup: {backup.option.id}; tie at "
            f"{primary.total:.2f} {tags}: break it on a named criterion and record why."
        )
    return (
        f"Primary: {primary.option.id}; backup: {backup.option.id}; "
        f"margin {ranking.margin:.2f} {tags}."
    )


def render_markdown(model: Model, ranking: Ranking, source_name: str) -> str:
    """Render the score table, ranking and selection as markdown.

    Args:
        model: The validated model.
        ranking: Its scoring outcome.
        source_name: File name of the inputs, for the provenance note.

    Returns:
        Markdown text for the ``## Shuttle options`` section.
    """
    ids = [o.id for o in model.options]
    weight_tags = merge_tags(*(c.weight.tags for c in model.criteria))
    weight_sum = sum(c.weight.value for c in model.criteria)
    rows = [
        f"| {c.name} | {c.weight.value:.2f} {format_tags(c.weight.tags)} | "
        + " | ".join(f"{o.scores[i]} {format_tags(o.tags)}" for o in model.options)
        + " |"
        for i, c in enumerate(model.criteria)
    ]
    totals = " | ".join(f"**{r.total:.2f}** {format_tags(r.tags)}" for r in ranking.results)
    lines = [
        f"<!-- Generated by score_options.py from {source_name}. Edit the TOML and re-run; "
        "do not hand-edit this block. -->",
        "",
        _legend(model),
        "",
        "| Criterion | Weight | " + " | ".join(ids) + " |",
        "| --- | --- | " + " | ".join("---" for _ in ids) + " |",
        *rows,
        f"| **Weighted total** | {weight_sum:.2f} {format_tags(weight_tags)} | {totals} |",
        "",
    ]
    if ranking.ranked:
        ranked = "; ".join(
            f"{r.rank}. {r.option.id}, {r.total:.2f} {format_tags(r.tags)}" for r in ranking.ranked
        )
        lines.append(f"Ranking: {ranked}.")
    excluded = [f"{o.id} ({o.excluded}) {format_tags(o.tags)}" for o in model.options if o.excluded]
    if excluded:
        lines.append(f"Excluded: {'; '.join(excluded)}.")
    lines.append(_selection(ranking))
    return "\n".join(lines) + "\n"


def ranking_to_dict(model: Model, ranking: Ranking) -> dict[str, Any]:
    """Convert the outcome to a JSON-ready dictionary.

    Args:
        model: The validated model.
        ranking: Its scoring outcome.

    Returns:
        Plain dictionaries, lists, strings, numbers and ``None``.
    """
    return {
        "scale": list(model.scale),
        "weight_sum": sum(c.weight.value for c in model.criteria),
        "options": [
            {
                "id": r.option.id,
                "name": r.option.name,
                "total": r.total,
                "rank": r.rank,
                "excluded": r.option.excluded,
                "tags": list(r.tags),
            }
            for r in ranking.results
        ],
        "primary": ranking.primary.option.id if ranking.primary else None,
        "backup": ranking.backup.option.id if ranking.backup else None,
        "margin": ranking.margin,
        "tie": ranking.tie,
        "unused_tags": list(unused_tags(model)),
    }


# --- I/O edge ----------------------------------------------------------------------


def read_model(path: Path) -> Model:
    """Read and validate a scoring file.

    Args:
        path: Path to the TOML file.

    Returns:
        The validated model.

    Raises:
        InputError: When the file cannot be read or is not valid TOML.
        ModelError: When the TOML breaks a rule.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc.strerror or exc}") from exc
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise InputError(f"invalid TOML in {path}: {exc}") from exc
    return parse_model(data)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser.

    Returns:
        The argument parser.
    """
    parser = argparse.ArgumentParser(
        prog="score_options.py",
        description="Weighted scoring of shuttle, MPW or FPGA-board options (TOML).",
    )
    parser.add_argument(
        "scores", help="scoring file, e.g. docs/product-research/concept/shuttle-scores.toml"
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments without the program name; ``None`` uses ``sys.argv``.

    Returns:
        The process exit code (0, 1 or 2).
    """
    args = build_parser().parse_args(argv)
    path = Path(args.scores)
    try:
        model = read_model(path)
    except InputError as exc:
        print(f"score_options: {exc}", file=sys.stderr)
        return 2
    except ModelError as exc:
        for error in exc.errors:
            print(f"score_options: error: {error}", file=sys.stderr)
        return 1
    ranking = evaluate(model)
    for tag in unused_tags(model):
        print(f"score_options: warning: unused tag {tag} in [tags]", file=sys.stderr)
    if args.json:
        print(json.dumps(ranking_to_dict(model, ranking), indent=2))
    else:
        print(render_markdown(model, ranking, path.name), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
