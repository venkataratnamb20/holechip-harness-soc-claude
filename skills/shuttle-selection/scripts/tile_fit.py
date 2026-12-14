#!/usr/bin/env python3
"""Tile and slot fit for the shuttle-selection skill (contract update §7).

Reads a TOML file with the shuttle's tile geometry (for Tiny Tapeout Sky130,
about 167 x 108 um per tile and configurations 1x1 to 8x2; optional exact
block outlines per configuration), the planned placement utilisation, the
design's cell-area estimate and, in fixed mode, the fixed tile configuration
or area plus ranked ways to save area. Two modes follow the project's
``tile`` state field:

* ``estimate``: recommend the smallest configuration whose usable area
  (configuration area x utilisation) holds the cell area; when even the
  largest configuration is too small, give the number of shuttle slots it
  would take and rank the area-saving options against the single-slot gap.
* ``fixed``: compute the gap between the cell area and the fixed capacity
  (configuration or area, x utilisation, x slots) and rank the options by
  saving, with cumulative savings and the point where the gap closes.

Options may name an ``exclusive_group``: alternatives in one group (for
example two array sizes) are all listed, but only the largest saving of the
group counts towards the cumulative saving. Options marked ``selected = true``
are the chosen fit: the script subtracts their savings from the cell area and
reruns the fit, so one file holds the options and the confirmed choice.

The area of a WxH configuration is W x H single tiles unless
``[tile.outlines]`` gives the block outline of that configuration (a
multi-tile block also covers the channels between its tiles, so its outline
is slightly larger than W x H tiles). Every
number carries evidence tags (``S#`` or ``A#``; one tag or a list), and the
markdown output carries them through so it can be pasted into the
``## Shuttle options`` section of ``docs/product-research/concept/nre-cost-model.md``.

Usage::

    python3 tile_fit.py docs/product-research/concept/tile-fit.toml [--json] [--strict]

Exit codes follow contract §7: 0 success, 1 invalid inputs (or, with
``--strict``, a design that does not fit), 2 usage error.

Runtime dependencies: the Python >= 3.11 standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

TAG_RE = re.compile(r"[SA][1-9][0-9]*")
CONFIG_RE = re.compile(r"([1-9][0-9]*)x([1-9][0-9]*)")
MODES = ("estimate", "fixed")
EPSILON = 1e-12

Errors = tuple[str, ...]
Tags = tuple[str, ...]


class ModelError(Exception):
    """The tile-fit file parsed as TOML but breaks the rules.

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
    """The tile-fit file could not be read or is not valid TOML."""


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
class Option:
    """One way to save area.

    Attributes:
        name: Short description (for example "Halve the MAC array").
        saving: Estimated cell-area saving in mm².
        impact: What the saving costs (throughput, accuracy, scope), or ``None``.
        group: Exclusive group: at most one option of a group counts, or ``None``.
        selected: Whether the option is part of the chosen fit.
    """

    name: str
    saving: Tagged
    impact: str | None
    group: str | None = None
    selected: bool = False


@dataclass(frozen=True)
class Outline:
    """The block outline of one tile configuration.

    Attributes:
        config: ``WxH`` notation.
        width: Outline width in µm.
        height: Outline height in µm.
    """

    config: str
    width: Tagged
    height: Tagged


@dataclass(frozen=True)
class Model:
    """A validated tile-fit file.

    Attributes:
        mode: ``estimate`` or ``fixed``.
        utilisation: Planned placement utilisation (fraction of a tile's area).
        tags: ``(tag, description)`` pairs from ``[tags]``.
        tile_width: Single-tile width in µm.
        tile_height: Single-tile height in µm.
        configs: Allowed configurations (``WxH``), in file order.
        cell_area: The design's cell area estimate in mm².
        fixed_tiles: Fixed configuration, or ``None``.
        fixed_area: Fixed area in mm², or ``None``.
        slots: Shuttle slots in fixed mode.
        options: Area-saving options, in file order.
        outlines: Block outlines that replace W x H tiles for their configuration.
    """

    mode: str
    utilisation: Tagged
    tags: tuple[tuple[str, str], ...]
    tile_width: Tagged
    tile_height: Tagged
    configs: tuple[str, ...]
    cell_area: Tagged
    fixed_tiles: str | None = None
    fixed_area: Tagged | None = None
    slots: int = 1
    options: tuple[Option, ...] = ()
    outlines: tuple[Outline, ...] = ()

    @property
    def tile_area(self) -> float:
        """Single-tile area in mm²."""
        return self.tile_width.value * self.tile_height.value / 1e6

    @property
    def tile_tags(self) -> Tags:
        """Tags behind the tile geometry."""
        return merge_tags(self.tile_width.tags, self.tile_height.tags)

    def config_area(self, config: str) -> tuple[float, Tags]:
        """Area of one configuration and the tags behind it.

        Args:
            config: A configuration from ``configs``.

        Returns:
            ``(area in mm², tags)``: the block outline when one is given,
            else W x H single tiles.
        """
        outline = next((o for o in self.outlines if o.config == config), None)
        if outline is None:
            return tile_count(config) * self.tile_area, self.tile_tags
        area = outline.width.value * outline.height.value / 1e6
        return area, merge_tags(outline.width.tags, outline.height.tags)


@dataclass(frozen=True)
class ConfigRow:
    """Area of one tile configuration.

    Attributes:
        config: ``WxH`` notation.
        tiles: Number of single tiles.
        area: Configuration area in mm².
        usable: Area times utilisation, in mm².
        fits: Whether ``usable`` holds the cell area.
        tags: Tags behind ``area`` (tile size or block outline).
    """

    config: str
    tiles: int
    area: float
    usable: float
    fits: bool
    tags: Tags = ()


@dataclass(frozen=True)
class OptionRow:
    """One ranked option.

    Attributes:
        option: The option.
        cumulative: Counted savings of this and all higher-ranked options, in mm².
        tags: Tags behind ``cumulative``.
        closes: ``Yes`` where the gap closes, ``No`` before, ``Not needed``
            after, ``Alternative (group G)`` for an option whose exclusive
            group already counted a larger saving.
        counted: Whether the saving counts towards ``cumulative``.
    """

    option: Option
    cumulative: float
    tags: Tags
    closes: str
    counted: bool = True


@dataclass(frozen=True)
class SelectedFit:
    """The fit after the savings of the options marked ``selected = true``.

    Attributes:
        names: Selected option names, in file order.
        cell_area: Cell area after the selected savings (never below 0).
        model: The model with that cell area and no options.
        result: The fit of ``model``.
    """

    names: tuple[str, ...]
    cell_area: Tagged
    model: Model
    result: Result


@dataclass(frozen=True)
class Result:
    """Outcome of a tile-fit run.

    Attributes:
        rows: Configurations sorted by area.
        recommended: The chosen configuration (estimate) or the fixed one.
        slots: Slots recommended (estimate) or fixed.
        fits: Whether the design fits in ``slots`` without savings.
        fill: Cell area divided by the usable capacity.
        headroom: Usable capacity minus cell area when it fits, else 0.
        gap: Cell area minus the single-slot (estimate) or fixed capacity, at least 0.
        capacity: Usable capacity the gap is measured against, in mm².
        capacity_tags: Tags behind ``capacity``.
        options: Ranked options with cumulative savings.
        closed: Whether the options close the gap.
        remaining: Gap left after every counted option, at least 0.
        selected: The fit after the selected options, or ``None`` when no
            option is selected.
    """

    rows: tuple[ConfigRow, ...]
    recommended: str | None
    slots: int
    fits: bool
    fill: float
    headroom: float
    gap: float
    capacity: float
    capacity_tags: Tags
    options: tuple[OptionRow, ...]
    closed: bool
    remaining: float
    selected: SelectedFit | None = None


# --- tags and formatting -----------------------------------------------------------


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


def area_text(value: float) -> str:
    """Format an area in mm² with four decimals.

    Args:
        value: Area in mm².

    Returns:
        For example ``0.0180 mm2``.
    """
    return f"{value:.4f} mm2"


def percent(value: float) -> str:
    """Format a fraction as a percentage with up to four significant digits.

    Args:
        value: A fraction, for example ``0.6``.

    Returns:
        For example ``60%``.
    """
    return f"{value * 100:.4g}%"


def tile_count(config: str) -> int:
    """Count the single tiles in a ``WxH`` configuration.

    Args:
        config: A valid configuration such as ``2x2``.

    Returns:
        ``W * H``.
    """
    width, height = (int(part) for part in config.split("x"))
    return width * height


# --- parsing -----------------------------------------------------------------------


def _number(raw: object, where: str) -> tuple[float | None, Errors]:
    """Convert a TOML value to a finite float.

    Args:
        raw: The raw TOML value.
        where: Dotted location for error messages.

    Returns:
        ``(value, ())`` on success, else ``(None, errors)``.
    """
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return None, (f"{where} must be a number",)
    try:
        value = float(raw)
    except OverflowError:
        return None, (f"{where} is too large to use",)
    if not math.isfinite(value):
        return None, (f"{where} must be finite",)
    return value, ()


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


def parse_tagged(
    raw: object,
    where: str,
    defined: frozenset[str],
    upper: float | None = None,
    positive: bool = False,
) -> tuple[Tagged | None, Errors]:
    """Parse ``{ value = ..., tag = "A1" }`` (or a tag list) into :class:`Tagged`.

    Args:
        raw: The raw TOML value.
        where: Dotted location for error messages.
        defined: Tags defined in the ``[tags]`` table.
        upper: Optional inclusive upper bound.
        positive: Require a value strictly greater than zero.

    Returns:
        ``(Tagged, ())`` on success, else ``(None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return None, (f'{where} must be a table like {{ value = 1.0, tag = "A1" }}',)
    value, errors = _number(raw.get("value"), f"{where}.value")
    if value is not None and positive and value <= 0:
        errors += (f"{where}.value must be > 0",)
    elif value is not None and value < 0:
        errors += (f"{where}.value must be >= 0",)
    if value is not None and upper is not None and value > upper:
        errors += (f"{where}.value must be <= {upper:g}",)
    tags, tag_errors = parse_tags_field(raw.get("tag"), f"{where}.tag", defined)
    errors += tag_errors
    if errors or value is None:
        return None, errors
    return Tagged(value, tags), ()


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


def _parse_meta(raw: object, defined: frozenset[str]) -> tuple[str, Tagged | None, Errors]:
    """Parse ``[meta]``: the mode and the planned utilisation.

    Args:
        raw: The raw ``meta`` value.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(mode, utilisation or None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return "estimate", None, ("[meta] must be a table",)
    mode = raw.get("mode", "estimate")
    errors: Errors = ()
    if mode not in MODES:
        errors += (f"meta.mode must be one of {', '.join(MODES)}; got {mode!r}",)
        mode = "estimate"
    utilisation, util_errors = parse_tagged(
        raw.get("utilisation"), "meta.utilisation", defined, upper=1.0, positive=True
    )
    return mode, utilisation, errors + util_errors


def _parse_configs(raw: object) -> tuple[tuple[str, ...], Errors]:
    """Parse ``tile.configs``: a non-empty list of unique ``WxH`` strings.

    Args:
        raw: The raw list.

    Returns:
        ``(configs, errors)``.
    """
    if not isinstance(raw, list) or not raw:
        return (), ("tile.configs must be a non-empty list of WxH strings such as 1x1",)
    errors = tuple(
        f"tile.configs[{i}] must look like 1x1 or 8x2, got {item!r}"
        for i, item in enumerate(raw, start=1)
        if not isinstance(item, str) or not CONFIG_RE.fullmatch(item)
    )
    if errors:
        return (), errors
    duplicates = sorted({c for c in raw if raw.count(c) > 1})
    errors = tuple(f"duplicate tile configuration {c!r}" for c in duplicates)
    return tuple(raw), errors


def _parse_outline(
    config: str, raw: object, configs: tuple[str, ...], defined: frozenset[str]
) -> tuple[Outline | None, Errors]:
    """Parse one ``[tile.outlines]`` entry: ``WxH = { width_um = ..., height_um = ... }``.

    Args:
        config: The configuration key.
        raw: Its raw value.
        configs: Allowed configurations.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(outline or None, errors)``.
    """
    where = f"tile.outlines.{config}"
    if config not in configs:
        return None, (f"{where}: {config!r} is not one of tile.configs",)
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table with width_um and height_um",)
    width, width_errors = parse_tagged(
        raw.get("width_um"), f"{where}.width_um", defined, positive=True
    )
    height, height_errors = parse_tagged(
        raw.get("height_um"), f"{where}.height_um", defined, positive=True
    )
    if width is None or height is None:
        return None, width_errors + height_errors
    return Outline(config, width, height), ()


def _parse_outlines(
    raw: object, configs: tuple[str, ...], defined: frozenset[str]
) -> tuple[tuple[Outline, ...], Errors]:
    """Parse the optional ``[tile.outlines]`` table of block outlines.

    Args:
        raw: The raw ``outlines`` value (``None`` when absent).
        configs: Allowed configurations.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(outlines, errors)``.
    """
    if raw is None:
        return (), ()
    if not isinstance(raw, Mapping):
        return (), ("tile.outlines must be a table of WxH = { width_um = ..., height_um = ... }",)
    parsed = [_parse_outline(key, item, configs, defined) for key, item in raw.items()]
    outlines = tuple(outline for outline, _ in parsed if outline is not None)
    return outlines, tuple(error for _, errors in parsed for error in errors)


def _parse_tile(
    raw: object, defined: frozenset[str]
) -> tuple[tuple[Tagged | None, Tagged | None, tuple[str, ...], tuple[Outline, ...]], Errors]:
    """Parse ``[tile]``: single-tile size, configurations and optional outlines.

    Args:
        raw: The raw ``tile`` value.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``((width, height, configs, outlines), errors)``.
    """
    if not isinstance(raw, Mapping):
        return (None, None, (), ()), ("[tile] must be a table",)
    width, width_errors = parse_tagged(raw.get("width_um"), "tile.width_um", defined, positive=True)
    height, height_errors = parse_tagged(
        raw.get("height_um"), "tile.height_um", defined, positive=True
    )
    configs, config_errors = _parse_configs(raw.get("configs"))
    outlines, outline_errors = _parse_outlines(raw.get("outlines"), configs, defined)
    errors = width_errors + height_errors + config_errors + outline_errors
    return (width, height, configs, outlines), errors


def _parse_design(raw: object, defined: frozenset[str]) -> tuple[Tagged | None, Errors]:
    """Parse ``[design]``: the cell-area estimate.

    Args:
        raw: The raw ``design`` value.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(cell area or None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return None, ("[design] must be a table",)
    return parse_tagged(raw.get("cell_area_mm2"), "design.cell_area_mm2", defined)


def _parse_fixed(
    raw: object, configs: tuple[str, ...], defined: frozenset[str]
) -> tuple[tuple[str | None, Tagged | None, int], Errors]:
    """Parse ``[fixed]``: one of ``tiles`` or ``area_mm2``, and optional ``slots``.

    Args:
        raw: The raw ``fixed`` value (``None`` when absent).
        configs: Allowed configurations.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``((tiles, area, slots), errors)``.
    """
    empty = (None, None, 1)
    if raw is None:
        return empty, ("fixed mode needs a [fixed] table with tiles or area_mm2",)
    if not isinstance(raw, Mapping):
        return empty, ("[fixed] must be a table",)
    if ("tiles" in raw) == ("area_mm2" in raw):
        return empty, ("[fixed] needs exactly one of tiles or area_mm2",)
    errors: Errors = ()
    slots = raw.get("slots", 1)
    if isinstance(slots, bool) or not isinstance(slots, int) or slots < 1:
        errors += ("fixed.slots must be a whole number >= 1",)
        slots = 1
    if "tiles" in raw:
        tiles = raw["tiles"]
        if tiles not in configs:
            return empty, errors + (f"fixed.tiles {tiles!r} is not one of tile.configs",)
        return (tiles, None, slots), errors
    area, area_errors = parse_tagged(raw["area_mm2"], "fixed.area_mm2", defined, positive=True)
    return (None, area, slots), errors + area_errors


def _parse_options(raw: object, defined: frozenset[str]) -> tuple[tuple[Option, ...], Errors]:
    """Parse the optional ``[[option]]`` list of area savings.

    Args:
        raw: The raw ``option`` value (``None`` when absent).
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(options, errors)``.
    """
    if raw is None:
        return (), ()
    if not isinstance(raw, list):
        return (), ("[[option]] must be a list of tables",)
    parsed = [_parse_option(item, index, defined) for index, item in enumerate(raw, start=1)]
    options = tuple(option for option, _ in parsed if option is not None)
    errors = tuple(error for _, item_errors in parsed for error in item_errors)
    names = [option.name for option in options]
    errors += tuple(
        f"duplicate option name {n!r}" for n in sorted({n for n in names if names.count(n) > 1})
    )
    chosen = [option.group for option in options if option.selected and option.group]
    errors += tuple(
        f"at most one selected option in exclusive_group {g!r}"
        for g in sorted({g for g in chosen if chosen.count(g) > 1})
    )
    return options, errors


def _parse_option(raw: object, index: int, defined: frozenset[str]) -> tuple[Option | None, Errors]:
    """Parse one ``[[option]]`` table.

    Args:
        raw: The raw table.
        index: 1-based position, for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Option, ())`` on success, else ``(None, errors)``.
    """
    where = f"option[{index}]"
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    errors: Errors = ()
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        errors += (f"{where}.name must be a non-empty string",)
    saving, saving_errors = parse_tagged(raw.get("saving_mm2"), f"{where}.saving_mm2", defined)
    impact = raw.get("impact")
    if impact is not None and not isinstance(impact, str):
        errors += (f"{where}.impact must be a string",)
    group = raw.get("exclusive_group")
    if "exclusive_group" in raw and (not isinstance(group, str) or not group.strip()):
        errors += (f"{where}.exclusive_group must be a non-empty string",)
    selected = raw.get("selected", False)
    if not isinstance(selected, bool):
        errors += (f"{where}.selected must be true or false",)
    errors += saving_errors
    if errors or saving is None:
        return None, errors
    return Option(name, saving, impact, group, selected), ()  # type: ignore[arg-type]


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
        raise ModelError(("the tile-fit file must be a TOML table",))
    tags, errors = _parse_tags(data.get("tags"))
    defined = frozenset(tag for tag, _ in tags)
    mode, utilisation, meta_errors = _parse_meta(data.get("meta"), defined)
    (width, height, configs, outlines), tile_errors = _parse_tile(data.get("tile"), defined)
    cell_area, design_errors = _parse_design(data.get("design"), defined)
    options, option_errors = _parse_options(data.get("option"), defined)
    errors += meta_errors + tile_errors + design_errors + option_errors
    (tiles, area, slots), fixed_errors = (
        _parse_fixed(data.get("fixed"), configs, defined)
        if mode == "fixed"
        else ((None, None, 1), ())
    )
    errors += fixed_errors
    if errors:
        raise ModelError(errors)
    return Model(
        mode,
        utilisation,  # type: ignore[arg-type]
        tags,
        width,  # type: ignore[arg-type]
        height,  # type: ignore[arg-type]
        configs,
        cell_area,  # type: ignore[arg-type]
        tiles,
        area,
        slots,
        options,
        outlines,
    )


# --- arithmetic --------------------------------------------------------------------


def config_rows(model: Model) -> tuple[ConfigRow, ...]:
    """Area and usable area of every configuration, sorted by area.

    Args:
        model: The validated model.

    Returns:
        Rows from the smallest configuration to the largest.
    """
    rows = []
    for config in model.configs:
        area, tags = model.config_area(config)
        usable = area * model.utilisation.value
        fits = usable >= model.cell_area.value - EPSILON
        rows.append(ConfigRow(config, tile_count(config), area, usable, fits, tags))
    return tuple(sorted(rows, key=lambda row: (row.area, row.config)))


def rank_options(model: Model, gap: float) -> tuple[tuple[OptionRow, ...], bool, float]:
    """Rank options by saving and mark where they close the gap.

    Only the first (largest) option of each exclusive group counts towards
    the cumulative saving; its alternatives are listed but not added.

    Args:
        model: The validated model.
        gap: Area to save, in mm² (0 when the design already fits).

    Returns:
        ``(rows, closed, remaining)``.
    """
    ordered = sorted(model.options, key=lambda o: (-o.saving.value, o.name))
    rows: list[OptionRow] = []
    cumulative, tags, closed = 0.0, (), gap <= EPSILON
    seen: set[str] = set()
    for option in ordered:
        if option.group is not None and option.group in seen:
            closes = f"Alternative (group {option.group})"
            rows.append(OptionRow(option, cumulative, tags, closes, counted=False))
            continue
        seen.update({option.group} if option.group is not None else set())
        cumulative += option.saving.value
        tags = merge_tags(tags, option.saving.tags)
        if closed:
            closes = "Not needed"
        elif cumulative >= gap - EPSILON:
            closes, closed = "Yes", True
        else:
            closes = "No"
        rows.append(OptionRow(option, cumulative, tags, closes))
    remaining = 0.0 if closed else gap - cumulative
    return tuple(rows), closed and gap > EPSILON, remaining


def selected_fit(model: Model) -> SelectedFit | None:
    """Rerun the fit with the savings of the options marked ``selected = true``.

    Args:
        model: The validated model.

    Returns:
        The fit after the selected savings, or ``None`` when no option is selected.
    """
    chosen = tuple(option for option in model.options if option.selected)
    if not chosen:
        return None
    saving = math.fsum(option.saving.value for option in chosen)
    cell = Tagged(
        max(0.0, model.cell_area.value - saving),
        merge_tags(model.cell_area.tags, *(option.saving.tags for option in chosen)),
    )
    after = replace(model, cell_area=cell, options=())
    return SelectedFit(tuple(option.name for option in chosen), cell, after, evaluate(after))


def evaluate(model: Model) -> Result:
    """Run the estimate or fixed-mode fit.

    Args:
        model: The validated model.

    Returns:
        The fit result.
    """
    rows = config_rows(model)
    cell = model.cell_area.value
    if model.mode == "estimate":
        fitting = next((row for row in rows if row.fits), None)
        chosen = fitting or rows[-1]
        recommended = chosen.config
        capacity = chosen.usable
        capacity_tags = merge_tags(chosen.tags, model.utilisation.tags)
        slots = 1 if fitting else math.ceil(round(cell / capacity, 9))
        fits = fitting is not None
        total = capacity * slots
    else:
        if model.fixed_tiles is not None:
            base, base_tags = model.config_area(model.fixed_tiles)
        else:
            base, base_tags = model.fixed_area.value, model.fixed_area.tags  # type: ignore[union-attr]
        recommended, slots = model.fixed_tiles, model.slots
        capacity = base * model.utilisation.value * slots
        capacity_tags = merge_tags(base_tags, model.utilisation.tags)
        fits = cell <= capacity + EPSILON
        total = capacity
    gap = 0.0 if fits else cell - capacity
    options, closed, remaining = rank_options(model, gap)
    return Result(
        rows=rows,
        recommended=recommended,
        slots=slots,
        fits=fits,
        fill=cell / total if total > 0 else 0.0,
        headroom=total - cell if fits else 0.0,
        gap=gap,
        capacity=capacity,
        capacity_tags=capacity_tags,
        options=options,
        closed=closed,
        remaining=max(0.0, remaining),
        selected=selected_fit(model),
    )


def unused_tags(model: Model) -> Tags:
    """List tags defined in ``[tags]`` that no number uses.

    Args:
        model: The validated model.

    Returns:
        Unused tags, sorted.
    """
    values = [model.utilisation, model.tile_width, model.tile_height, model.cell_area]
    values += [model.fixed_area] if model.fixed_area is not None else []
    values += [v for outline in model.outlines for v in (outline.width, outline.height)]
    values += [option.saving for option in model.options]
    used = {tag for value in values for tag in value.tags}
    return merge_tags(tag for tag, _ in model.tags if tag not in used)


# --- rendering ---------------------------------------------------------------------


def _plural(slots: int) -> str:
    """Return ``1 slot`` or ``N slots``.

    Args:
        slots: Number of slots.

    Returns:
        The phrase.
    """
    return f"{slots} slot" if slots == 1 else f"{slots} slots"


def _summary(model: Model, result: Result) -> str:
    """Render the recommendation (estimate) or the fixed-mode verdict.

    Args:
        model: The validated model.
        result: The fit result.

    Returns:
        One markdown paragraph.
    """
    all_tags = format_tags(merge_tags(result.capacity_tags, model.cell_area.tags))
    if model.mode == "estimate":
        head = f"Recommendation: {result.recommended} in {_plural(result.slots)}"
        if result.fits and result.slots == 1:
            return (
                f"{head}; fill {percent(result.fill)} {all_tags}; headroom "
                f"{area_text(result.headroom)} {all_tags}."
            )
        return (
            f"{head}; the design exceeds the largest configuration by {area_text(result.gap)} "
            f"{all_tags}; split it across slots, or reduce it with the options below and record "
            "the choice as an ADR."
        )
    target = (
        model.fixed_tiles
        if model.fixed_tiles
        else f"{area_text(model.fixed_area.value)} {format_tags(model.fixed_area.tags)}"  # type: ignore[union-attr]
    )
    head = (
        f"Fixed: {target} in {_plural(result.slots)}; capacity {area_text(result.capacity)} "
        f"{format_tags(result.capacity_tags)}; "
    )
    if result.fits:
        return head + f"Fits: headroom {area_text(result.headroom)} {all_tags}."
    return head + f"gap {area_text(result.gap)} {all_tags} (the design exceeds the fixed area)."


def _options_lines(result: Result) -> list[str]:
    """Render the ranked options table and the closing sentence.

    Args:
        result: The fit result.

    Returns:
        Markdown lines (possibly none).
    """
    lines: list[str] = []
    if result.options:
        lines += [
            "",
            "| Rank | Option | Saving | Cumulative | Closes gap | Impact |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for rank, row in enumerate(result.options, start=1):
            saving = row.option.saving
            group = f" (group {row.option.group})" if row.option.group else ""
            lines.append(
                f"| {rank} | {row.option.name}{group} | {area_text(saving.value)} "
                f"{format_tags(saving.tags)} | {area_text(row.cumulative)} "
                f"{format_tags(row.tags)} | {row.closes} | {row.option.impact or 'n/a'} |"
            )
    if result.gap <= EPSILON:
        return lines
    if not result.options:
        return lines + [
            "",
            "Not closed: no options listed; add ways to close the gap (reference section 7) "
            "and rerun.",
        ]
    if result.closed:
        last = next(i for i, row in enumerate(result.options, start=1) if row.closes == "Yes")
        chosen = "option 1 closes" if last == 1 else f"options 1 to {last} close"
        return lines + [
            "",
            f"By saving alone, {chosen} the gap. Choose by impact as well: mark the chosen "
            "options selected = true, rerun, and record the choice as an ADR.",
        ]
    tags = format_tags(result.options[-1].tags)
    return lines + [
        "",
        f"Not closed: the options leave {area_text(result.remaining)} {tags}; add slots, a "
        "larger configuration or pilot only the critical block, and record the choice as an ADR.",
    ]


def _selected_lines(model: Model, result: Result) -> list[str]:
    """Render the fit after the options marked ``selected = true``.

    Args:
        model: The validated model.
        result: The fit result.

    Returns:
        Markdown lines; none when no option is selected.
    """
    after = result.selected
    if after is None:
        return []
    cell = after.cell_area
    head = (
        f"Selected fit (options marked selected = true): {', '.join(after.names)}; cell area "
        f"{area_text(cell.value)} {format_tags(cell.tags)}; "
    )
    tags = format_tags(merge_tags(after.result.capacity_tags, cell.tags))
    if model.mode == "estimate":
        body = _summary(after.model, after.result)
    elif after.result.fits:
        body = f"fits: headroom {area_text(after.result.headroom)} {tags}."
    else:
        body = (
            f"still a gap of {area_text(after.result.gap)} {tags}; select more options or "
            "change the fixed size."
        )
    return ["", head + body]


def render_markdown(model: Model, result: Result, source_name: str) -> str:
    """Render the tile table, the verdict and the ranked options as markdown.

    Args:
        model: The validated model.
        result: The fit result.
        source_name: File name of the inputs, for the provenance note.

    Returns:
        Markdown text for the ``## Shuttle options`` section.
    """
    tile_tags = format_tags(model.tile_tags)
    util = model.utilisation.tags
    outline_note = (
        " Configurations with a block outline in [tile.outlines] use it instead of W x H tiles."
        if model.outlines
        else ""
    )
    lines = [
        f"<!-- Generated by tile_fit.py from {source_name}. Edit the TOML and re-run; "
        "do not hand-edit this block. -->",
        "",
        f"Tile: {model.tile_width.value:g} x {model.tile_height.value:g} um = "
        f"{area_text(model.tile_area)} per tile {tile_tags}; utilisation "
        f"{percent(model.utilisation.value)} {format_tags(model.utilisation.tags)}; cell area "
        f"{area_text(model.cell_area.value)} {format_tags(model.cell_area.tags)}.{outline_note}",
        "",
        "| Configuration | Tiles | Area | Usable at utilisation | Fits |",
        "| --- | --- | --- | --- | --- |",
        *(
            f"| {r.config} | {r.tiles} | {area_text(r.area)} {format_tags(r.tags)} | "
            f"{area_text(r.usable)} {format_tags(merge_tags(r.tags, util))} | "
            f"{'Yes' if r.fits else 'No'} |"
            for r in result.rows
        ),
        "",
        _summary(model, result),
        *_options_lines(result),
        *_selected_lines(model, result),
    ]
    return "\n".join(lines) + "\n"


def result_to_dict(model: Model, result: Result) -> dict[str, Any]:
    """Convert the outcome to a JSON-ready dictionary.

    Args:
        model: The validated model.
        result: The fit result.

    Returns:
        Plain dictionaries, lists, strings, numbers, booleans and ``None``.
    """
    after = result.selected
    selected = (
        None
        if after is None
        else {
            "names": list(after.names),
            "cell_area_mm2": after.cell_area.value,
            "recommended": after.result.recommended,
            "slots": after.result.slots,
            "fits": after.result.fits,
            "gap_mm2": after.result.gap,
            "headroom_mm2": after.result.headroom,
        }
    )
    return {
        "mode": model.mode,
        "tile_area_mm2": model.tile_area,
        "cell_area_mm2": model.cell_area.value,
        "configs": [
            {
                "config": r.config,
                "tiles": r.tiles,
                "area_mm2": r.area,
                "usable_mm2": r.usable,
                "fits": r.fits,
            }
            for r in result.rows
        ],
        "recommended": result.recommended,
        "slots": result.slots,
        "fits": result.fits,
        "fill": result.fill,
        "headroom_mm2": result.headroom,
        "capacity_mm2": result.capacity,
        "gap_mm2": result.gap,
        "options": [
            {
                "name": row.option.name,
                "saving_mm2": row.option.saving.value,
                "cumulative_mm2": row.cumulative,
                "closes": row.closes,
                "impact": row.option.impact,
                "group": row.option.group,
                "counted": row.counted,
                "selected": row.option.selected,
            }
            for row in result.options
        ],
        "closed": result.closed,
        "remaining_mm2": result.remaining,
        "selected": selected,
        "unused_tags": list(unused_tags(model)),
    }


# --- I/O edge ----------------------------------------------------------------------


def read_model(path: Path) -> Model:
    """Read and validate a tile-fit file.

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
        prog="tile_fit.py",
        description="Tile and slot fit (estimate or fixed mode) from a tagged TOML file.",
    )
    parser.add_argument(
        "inputs", help="tile-fit file, e.g. docs/product-research/concept/tile-fit.toml"
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when the design (after any selected options) does not fit in one slot",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments without the program name; ``None`` uses ``sys.argv``.

    Returns:
        The process exit code (0, 1 or 2).
    """
    args = build_parser().parse_args(argv)
    path = Path(args.inputs)
    try:
        model = read_model(path)
    except InputError as exc:
        print(f"tile_fit: {exc}", file=sys.stderr)
        return 2
    except ModelError as exc:
        for error in exc.errors:
            print(f"tile_fit: error: {error}", file=sys.stderr)
        return 1
    result = evaluate(model)
    for tag in unused_tags(model):
        print(f"tile_fit: warning: unused tag {tag} in [tags]", file=sys.stderr)
    if args.json:
        print(json.dumps(result_to_dict(model, result), indent=2))
    else:
        print(render_markdown(model, result, path.name), end="")
    final = result.selected.result if result.selected is not None else result
    return 1 if args.strict and not (final.fits and final.slots == 1) else 0


if __name__ == "__main__":
    raise SystemExit(main())
