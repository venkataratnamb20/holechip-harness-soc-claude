"""Read and check ``eda/config.toml``: the EDA targets of a project (Phase 3 contract §5.2).

```toml
[tools]
home = "/opt/oss-cad-suite"        # optional; else $NPU_EDA_HOME, else PATH

[[target]]
name = "pilot"                     # unique; "pilot" for the open-shuttle tile
top = "tt_um_acme_npu"             # top module
sources = ["pilot/tt/src/*.v"]     # globs in order, project-relative
include_dirs = ["pilot/tt/src"]
defines = []                       # NAME or NAME=VALUE
language = "verilog"               # verilog | systemverilog
sdc = "constraints/sdc/pilot.sdc"
sim_dirs = ["pilot/tt/test"]       # cocotb make folders
liberty = ""                       # optional: a pinned liberty file for synth --liberty
pdk = "sky130A"                    # optional: sky130A, ihp-sg13g2, ihp-sg13cmos5l, gf180mcuD
macros = []                        # optional: declared hard macros (blackbox modules)
```

``pdk`` names the process of the target with the Tiny Tapeout GDS action's
names; ``npu-eda tt init`` sets it on the ``pilot`` target. ``synth`` uses it
for the area estimate and the tile size, ``tt check`` for the valid tiles and
``tt workflows`` for the action's ``pdk`` input. ``macros`` declares the hard
macros (SRAM, analog) the RTL instantiates as blackboxes: quick synthesis
lists every blackbox and fails only on undeclared ones. Every path is project-relative
(no absolute path, no ``..``, forward slashes), so a pinned liberty file is
copied into the project.

Parsing is pure (:func:`parse_config`, :func:`loads`); :func:`read_config`
and :func:`expand_sources` read the file system.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

#: The configuration file, project-relative.
CONFIG_PATH = "eda/config.toml"
LANGUAGES: tuple[str, ...] = ("verilog", "systemverilog")
#: The target ``npu-eda tt init`` adds and G5 judges for an open-shuttle pilot.
PILOT = "pilot"

_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
_DEFINE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:=.*)?$")
_INCLUDE = re.compile(r'`include\s+"([^"]+)"')
_TARGET_KEYS: tuple[str, ...] = (
    "name",
    "top",
    "sources",
    "include_dirs",
    "defines",
    "language",
    "sdc",
    "sim_dirs",
    "liberty",
    "pdk",
    "macros",
)
_LISTS = ("include_dirs", "sim_dirs")
_PATHS = ("sdc", "liberty")


class ConfigError(ValueError):
    """``eda/config.toml`` is missing or invalid.

    Attributes:
        problems: One message per problem.
    """

    def __init__(self, problems: Sequence[str]) -> None:
        """Build the error.

        Args:
            problems: One message per problem.
        """
        super().__init__("; ".join(problems))
        self.problems = tuple(problems)


@dataclass(frozen=True)
class Target:
    """One synthesis and simulation target.

    Attributes:
        name: Unique name (``pilot``, ``production`` …).
        top: Top module.
        sources: Source globs, project-relative, in order.
        include_dirs: Include folders.
        defines: ``NAME`` or ``NAME=VALUE`` macro definitions.
        language: ``verilog`` or ``systemverilog``.
        sdc: The target's SDC file, or an empty string.
        sim_dirs: cocotb make folders.
        liberty: A pinned liberty file, or an empty string.
        pdk: The process, Tiny Tapeout action name (``sky130A`` …) or empty.
        macros: Declared hard macros (module names synthesis may leave as blackboxes).
    """

    name: str
    top: str
    sources: tuple[str, ...]
    include_dirs: tuple[str, ...] = ()
    defines: tuple[str, ...] = ()
    language: str = "verilog"
    sdc: str = ""
    sim_dirs: tuple[str, ...] = ()
    liberty: str = ""
    pdk: str = ""
    macros: tuple[str, ...] = ()


@dataclass(frozen=True)
class EdaConfig:
    """The parsed configuration.

    Attributes:
        home: ``[tools] home``, or None.
        targets: The targets, in file order.
    """

    home: str | None
    targets: tuple[Target, ...]


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------


def path_problem(text: str) -> str | None:
    """Check a project-relative path or glob.

    Args:
        text: The path.

    Returns:
        Why it is not a project-relative POSIX path, or None.
    """
    if not text:
        return "is empty"
    if "\\" in text:
        return "must use forward slashes"
    if text.startswith("/"):
        return "must be project-relative, not absolute"
    if ".." in PurePosixPath(text).parts:
        return "must stay inside the project (no '..')"
    return None


def _strings(value: Any) -> bool:
    """Whether ``value`` is a list of strings."""
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _path_list(where: str, key: str, value: Any, required: bool) -> list[str]:
    """Problems of a list of project-relative paths."""
    if value is None and not required:
        return []
    if not _strings(value) or (required and not value):
        need = "a non-empty list" if required else "a list"
        return [f"{where}.{key} must be {need} of strings"]
    return [
        f"{where}.{key}: '{item}' {problem}"
        for item in value
        if (problem := path_problem(item)) is not None
    ]


def _name_problems(where: str, table: Mapping[str, Any]) -> list[str]:
    """Problems of ``name`` and ``top``."""
    found = []
    for key, pattern, what in (
        ("name", _NAME, "a letter, then letters, digits, '_' or '-'"),
        ("top", _IDENT, "a Verilog module name"),
    ):
        value = table.get(key)
        if value is None:
            found.append(f"{where}.{key} is required")
        elif not (isinstance(value, str) and pattern.match(value)):
            found.append(f"{where}.{key} '{value}' must be {what}")
    return found


def _scalar_problems(where: str, table: Mapping[str, Any]) -> list[str]:
    """Problems of ``macros``, ``defines``, ``language``, ``sdc``, ``liberty`` and ``pdk``."""
    found = []
    macros = table.get("macros", [])
    if not _strings(macros) or not all(_IDENT.match(name) for name in macros):
        found.append(f"{where}.macros must be a list of Verilog module names")
    defines = table.get("defines", [])
    if not _strings(defines):
        found.append(f"{where}.defines must be a list of strings")
    else:
        found += [
            f"{where}.defines: '{item}' must be NAME or NAME=VALUE"
            for item in defines
            if not _DEFINE.match(item)
        ]
    language = table.get("language", "verilog")
    if language not in LANGUAGES:
        found.append(f"{where}.language '{language}' must be one of: {', '.join(LANGUAGES)}")
    for key in (*_PATHS, "pdk"):
        value = table.get(key, "")
        if not isinstance(value, str):
            found.append(f"{where}.{key} must be a string")
        elif key in _PATHS and value and (problem := path_problem(value)):
            found.append(f"{where}.{key}: '{value}' {problem}")
    return found


def _target_problems(index: int, table: Any) -> list[str]:
    """Every problem of one ``[[target]]`` table."""
    where = f"target[{index}]"
    if not isinstance(table, dict):
        return [f"{where} must be a table"]
    found = [f"{where}: unknown key '{key}'" for key in table if key not in _TARGET_KEYS]
    found += _name_problems(where, table)
    found += _path_list(where, "sources", table.get("sources"), required=True)
    for key in _LISTS:
        found += _path_list(where, key, table.get(key), required=False)
    return found + _scalar_problems(where, table)


def _target(table: Mapping[str, Any]) -> Target:
    """Build a target from a checked table."""
    return Target(
        name=table["name"],
        top=table["top"],
        sources=tuple(table["sources"]),
        include_dirs=tuple(table.get("include_dirs", ())),
        defines=tuple(table.get("defines", ())),
        language=table.get("language", "verilog"),
        sdc=table.get("sdc", ""),
        sim_dirs=tuple(table.get("sim_dirs", ())),
        liberty=table.get("liberty", ""),
        pdk=table.get("pdk", ""),
        macros=tuple(table.get("macros", ())),
    )


def _tools_problems(data: Mapping[str, Any]) -> list[str]:
    """Problems of the optional ``[tools]`` table and of unknown tables."""
    found = [f"unknown table [{key}]" for key in data if key not in ("tools", "target")]
    tools = data.get("tools", {})
    if not isinstance(tools, dict):
        return [*found, "[tools] must be a table"]
    home = tools.get("home", "")
    if not isinstance(home, str):
        found.append("[tools].home must be a string (a folder holding bin/)")
    return found


def parse_config(data: Mapping[str, Any]) -> EdaConfig:
    """Check parsed TOML and build the configuration.

    Args:
        data: The parsed ``eda/config.toml``.

    Returns:
        The configuration.

    Raises:
        ConfigError: With every problem found.
    """
    tables = data.get("target")
    if not isinstance(tables, list) or not tables:
        raise ConfigError(["needs at least one [[target]] table"])
    problems = _tools_problems(data)
    for index, table in enumerate(tables):
        problems += _target_problems(index, table)
    seen: set[str] = set()
    for index, table in enumerate(tables):
        name = table.get("name") if isinstance(table, dict) else None
        if isinstance(name, str) and name in seen:
            problems.append(f"target[{index}].name '{name}' is used twice")
        seen.add(name if isinstance(name, str) else "")
    if problems:
        raise ConfigError(problems)
    tools = data.get("tools", {})
    return EdaConfig(tools.get("home") or None, tuple(_target(table) for table in tables))


def loads(text: str) -> EdaConfig:
    """Parse the text of ``eda/config.toml``.

    Args:
        text: TOML text.

    Returns:
        The configuration.

    Raises:
        ConfigError: When the TOML or the configuration is invalid.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError([f"{CONFIG_PATH} is not valid TOML: {exc}"]) from exc
    return parse_config(data)


def pick_target(config: EdaConfig, name: str | None) -> Target:
    """Return the target a command works on.

    Args:
        config: The configuration.
        name: ``--target``; None picks ``pilot`` when it exists, else the
            first target.

    Returns:
        The target.

    Raises:
        ConfigError: For an unknown name.
    """
    by_name = {target.name: target for target in config.targets}
    if name is None:
        return by_name.get(PILOT, config.targets[0])
    if name not in by_name:
        known = ", ".join(by_name)
        raise ConfigError([f"no target '{name}' in {CONFIG_PATH} (targets: {known})"])
    return by_name[name]


# --------------------------------------------------------------------------
# File system edge
# --------------------------------------------------------------------------


def read_config(root: Path) -> EdaConfig:
    """Read and check a project's ``eda/config.toml``.

    Args:
        root: Project root.

    Returns:
        The configuration.

    Raises:
        ConfigError: When the file is missing, unreadable or invalid.
    """
    path = root / CONFIG_PATH
    if not path.is_file():
        raise ConfigError([f"{CONFIG_PATH} is missing; add a [[target]] (npu-eda tt init does)"])
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError([f"cannot read {CONFIG_PATH}: {exc}"]) from exc
    return loads(text)


def expand_sources(root: Path, target: Target) -> tuple[str, ...]:
    """Expand a target's source globs into project-relative files.

    Args:
        root: Project root.
        target: The target.

    Returns:
        The files, in pattern order (sorted within a pattern), each once.

    Raises:
        ConfigError: When a pattern matches no file.
    """
    found: list[str] = []
    problems: list[str] = []
    for pattern in target.sources:
        matches = sorted(path.relative_to(root).as_posix() for path in root.glob(pattern))
        files = [rel for rel in matches if (root / rel).is_file()]
        if not files:
            problems.append(f"target {target.name}: sources pattern '{pattern}' matches no file")
        found += files
    if problems:
        raise ConfigError(problems)
    return tuple(dict.fromkeys(found))


def _read_text(path: Path) -> str:
    """Read a source file leniently; an unreadable file has no includes."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def included_files(root: Path, target: Target, sources: Sequence[str]) -> tuple[str, ...]:
    """Find the files the sources pull in with `` `include "name" ``, recursively.

    A name is looked up next to the including file, then in each include
    folder, then at the project root; the first existing file wins.

    Args:
        root: Project root.
        target: The target (its include folders).
        sources: Its expanded sources.

    Returns:
        The included files, project-relative, in discovery order, without the
        sources themselves; names found nowhere are left out (the tool
        reports them).
    """
    seen = set(sources)
    found: list[str] = []
    queue = list(sources)
    while queue:
        rel = queue.pop(0)
        folders = (PurePosixPath(rel).parent.as_posix(), *target.include_dirs, "")
        for name in _INCLUDE.findall(_read_text(root / rel)):
            candidates = (PurePosixPath(folder, name).as_posix() for folder in folders)
            hit = next((c for c in candidates if (root / c).is_file()), None)
            if hit is not None and hit not in seen:
                seen.add(hit)
                found.append(hit)
                queue.append(hit)
    return tuple(found)


# --------------------------------------------------------------------------
# Writing
# --------------------------------------------------------------------------


def _toml_string(text: str) -> str:
    """Quote a TOML basic string."""
    out = []
    for char in text:
        if char in '"\\':
            out.append("\\" + char)
        elif (ord(char) < 0x20 and char != "\t") or ord(char) == 0x7F:
            out.append(f"\\u{ord(char):04x}")
        else:
            out.append(char)
    return '"' + "".join(out) + '"'


def toml_value(value: str | Sequence[str]) -> str:
    """Render a string or a list of strings as TOML.

    Args:
        value: The value.

    Returns:
        TOML text.
    """
    if isinstance(value, str):
        return _toml_string(value)
    return "[" + ", ".join(_toml_string(item) for item in value) + "]"


def target_toml(target: Target) -> str:
    """Render one ``[[target]]`` table.

    Args:
        target: The target.

    Returns:
        TOML text ending with a newline.
    """
    lines = ["[[target]]"]
    for key in _TARGET_KEYS:
        lines.append(f"{key} = {toml_value(getattr(target, key))}")
    return "\n".join(lines) + "\n"


def add_target(text: str | None, target: Target) -> str:
    """Append a target to the text of ``eda/config.toml``.

    Args:
        text: The current text, or None when the file does not exist.
        target: The target to add.

    Returns:
        The new text.
    """
    current = (text or "").rstrip("\n")
    block = target_toml(target)
    return f"{current}\n\n{block}" if current else block
