"""A small JSON Schema (draft 2020-12) subset validator, standard library only.

The plugin ships JSON Schemas in ``schemas/`` for documentation and for
validating ``.npu/state.json`` and gate records. The full specification is not
needed, so this module implements the keywords those schemas use:

``type`` (string or list), ``enum``, ``const``, ``pattern``, ``minLength``,
``minimum``, ``maximum``, ``required``, ``properties``, ``patternProperties``,
``additionalProperties`` (boolean or schema), ``items``, ``minItems`` and local
``$ref`` pointers of the form ``#/$defs/<name>``.

Errors are returned as strings that start with a JSONPath-like location, for
example ``$.gates.G1.status: 'done' is not one of [...]``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

Schema = Mapping[str, Any]


class SchemaError(ValueError):
    """Raised for a schema feature this subset does not support."""


def _is_type(value: Any, name: str) -> bool:
    """Return True when ``value`` has the JSON type ``name``."""
    checks: dict[str, Callable[[Any], bool]] = {
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, int | float) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
    }
    check = checks.get(name)
    return bool(check and check(value))


def _resolve(sch: Schema, root: Schema) -> Schema:
    """Follow a local ``$ref`` (``#/$defs/...``) to its target schema."""
    ref = sch.get("$ref")
    if ref is None:
        return sch
    if not ref.startswith("#/"):
        raise SchemaError(f"only local $ref pointers are supported, got {ref!r}")
    target: Any = root
    for part in ref[2:].split("/"):
        target = target[part]
    return _resolve(target, root)


def _check_type(value: Any, sch: Schema, where: str) -> tuple[str, ...]:
    """Validate the ``type`` keyword."""
    if "type" not in sch:
        return ()
    names = sch["type"] if isinstance(sch["type"], list) else [sch["type"]]
    if any(_is_type(value, name) for name in names):
        return ()
    return (f"{where}: expected {' or '.join(names)}",)


def _check_scalar(value: Any, sch: Schema, where: str) -> tuple[str, ...]:
    """Validate ``enum``, ``const``, string and number keywords."""
    errors: list[str] = []
    if "enum" in sch and value not in sch["enum"]:
        errors.append(f"{where}: {value!r} is not one of {sch['enum']!r}")
    if "const" in sch and value != sch["const"]:
        errors.append(f"{where}: expected {sch['const']!r}")
    if isinstance(value, str):
        if "pattern" in sch and not re.search(sch["pattern"], value):
            errors.append(f"{where}: {value!r} does not match {sch['pattern']}")
        if "minLength" in sch and len(value) < sch["minLength"]:
            errors.append(f"{where}: expected at least {sch['minLength']} characters")
    if _is_type(value, "number"):
        if "minimum" in sch and value < sch["minimum"]:
            errors.append(f"{where}: {value} is below the minimum {sch['minimum']}")
        if "maximum" in sch and value > sch["maximum"]:
            errors.append(f"{where}: {value} is above the maximum {sch['maximum']}")
    return tuple(errors)


def _check_object(value: Any, sch: Schema, root: Schema, where: str) -> tuple[str, ...]:
    """Validate the object keywords."""
    if not isinstance(value, dict):
        return ()
    errors = [
        f"{where}: missing required property '{name}'"
        for name in sch.get("required", ())
        if name not in value
    ]
    properties = sch.get("properties", {})
    patterns = sch.get("patternProperties", {})
    additional = sch.get("additionalProperties", True)
    for key, item in value.items():
        path = f"{where}.{key}"
        matched = [p for p in patterns if re.search(p, key)]
        if key in properties:
            errors.extend(_validate(item, properties[key], root, path))
        for pattern in matched:
            errors.extend(_validate(item, patterns[pattern], root, path))
        if key in properties or matched:
            continue
        if additional is False:
            errors.append(f"{where}: unexpected property '{key}'")
        elif isinstance(additional, dict):
            errors.extend(_validate(item, additional, root, path))
    return tuple(errors)


def _check_array(value: Any, sch: Schema, root: Schema, where: str) -> tuple[str, ...]:
    """Validate the array keywords."""
    if not isinstance(value, list):
        return ()
    errors: list[str] = []
    if "minItems" in sch and len(value) < sch["minItems"]:
        errors.append(f"{where}: expected at least {sch['minItems']} items")
    if "items" in sch:
        for index, item in enumerate(value):
            errors.extend(_validate(item, sch["items"], root, f"{where}[{index}]"))
    return tuple(errors)


def _validate(value: Any, sch: Schema, root: Schema, where: str) -> tuple[str, ...]:
    """Validate ``value`` against ``sch``, resolving refs against ``root``."""
    resolved = _resolve(sch, root)
    type_errors = _check_type(value, resolved, where)
    if type_errors:
        return type_errors
    return (
        _check_scalar(value, resolved, where)
        + _check_object(value, resolved, root, where)
        + _check_array(value, resolved, root, where)
    )


def validate(value: Any, sch: Schema) -> tuple[str, ...]:
    """Validate a JSON value against a schema.

    Args:
        value: Parsed JSON data.
        sch: The schema; ``$ref`` pointers resolve against it.

    Returns:
        Error messages; empty when the value is valid.

    Raises:
        SchemaError: If the schema uses a non-local ``$ref``.
    """
    return _validate(value, sch, sch, "$")


def load_schema(name: str, plugin_root: Path) -> dict[str, Any]:
    """Read ``schemas/<name>.schema.json`` from the plugin root.

    Args:
        name: Schema name, for example ``"state"``.
        plugin_root: Plugin root directory.

    Returns:
        The parsed schema.
    """
    path = plugin_root / "schemas" / f"{name}.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))
