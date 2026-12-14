"""Tool doctor and ``config/toolchain.lock`` (S0 harness setup).

``npu-state doctor`` checks Python >= 3.11 and git (required) and the open
tools the later stages use, chosen by the project's pilot (:data:`TOOL_PROFILES`):

* ``asic-shuttle`` (pilot ``open-shuttle``, ``commercial-shuttle`` or ``none``):
  docker, verilator, yosys, klayout, openroad;
* ``fpga`` (pilot ``fpga``): docker, verilator, yosys, nextpnr-ecp5,
  nextpnr-ice40, openFPGALoader, icepack.

Every tool but git is optional (a warning when missing). ``--write-lock``
records what it found, and the profile, in ``config/toolchain.lock``, which
gate G0's ``toolchain_lock`` check reads back.

Probing is dependency-injected: :func:`probe_tools` takes ``which`` and
``run`` functions, so tests never depend on the tools installed on the host.
"""

from __future__ import annotations

import json
import re
import subprocess
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from types import MappingProxyType
from typing import Any

MIN_PYTHON = (3, 11)
_VERSION = re.compile(r"\d+(?:\.\d+)+")


@dataclass(frozen=True)
class ToolSpec:
    """A tool the doctor looks for.

    Attributes:
        name: Executable name.
        required: Whether a missing tool fails the doctor.
        args: Arguments that print the version.
    """

    name: str
    required: bool
    args: tuple[str, ...]


@dataclass(frozen=True)
class ToolStatus:
    """What the doctor found for one tool.

    Attributes:
        name: Tool name.
        required: Whether the tool is required.
        found: Whether it is installed.
        version: Parsed version text (empty when unknown).
        path: Executable path (empty when missing).
    """

    name: str
    required: bool
    found: bool
    version: str
    path: str


_COMMON: tuple[ToolSpec, ...] = (
    ToolSpec("git", True, ("--version",)),
    ToolSpec("docker", False, ("--version",)),
    ToolSpec("verilator", False, ("--version",)),
    ToolSpec("yosys", False, ("-V",)),
)

#: Tools probed per pilot profile.
TOOL_PROFILES: Mapping[str, tuple[ToolSpec, ...]] = MappingProxyType(
    {
        "asic-shuttle": (
            *_COMMON,
            ToolSpec("klayout", False, ("-v",)),
            ToolSpec("openroad", False, ("-version",)),
        ),
        "fpga": (
            *_COMMON,
            ToolSpec("nextpnr-ecp5", False, ("--version",)),
            ToolSpec("nextpnr-ice40", False, ("--version",)),
            ToolSpec("openFPGALoader", False, ("--Version",)),
            ToolSpec("icepack", False, ("-h",)),
        ),
    }
)

#: The default (ASIC shuttle) tool list.
TOOLS: tuple[ToolSpec, ...] = TOOL_PROFILES["asic-shuttle"]


def tool_profile(pilot: str) -> str:
    """Return the tool profile for a pilot kind.

    Args:
        pilot: ``open-shuttle``, ``fpga``, ``commercial-shuttle`` or ``none``.

    Returns:
        ``fpga`` for an FPGA pilot, else ``asic-shuttle``.
    """
    return "fpga" if pilot == "fpga" else "asic-shuttle"


def parse_version(text: str) -> str:
    """Extract a dotted version number from tool output.

    Args:
        text: Output of a ``--version`` style command.

    Returns:
        The first dotted number, else the first output line, else ``""``.
    """
    match = _VERSION.search(text)
    if match:
        return match.group(0)
    lines = text.strip().splitlines()
    return lines[0].strip() if lines else ""


def version_tuple(version: str) -> tuple[int, ...]:
    """Convert ``"3.11.4"`` to ``(3, 11, 4)``.

    Args:
        version: Version text.

    Returns:
        The numeric parts of its first dotted number; ``()`` if there is none.
    """
    match = _VERSION.search(version)
    return tuple(int(part) for part in match.group(0).split(".")) if match else ()


def run_command(argv: Sequence[str]) -> str:
    """Run a version command and return its combined output.

    Args:
        argv: Command and arguments.

    Returns:
        stdout plus stderr, or ``""`` when the command cannot run.
    """
    try:
        done = subprocess.run(list(argv), capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout + done.stderr


def probe_tools(
    which: Callable[[str], str | None],
    run: Callable[[Sequence[str]], str],
    python_version: str,
    python_path: str,
    profile: str = "asic-shuttle",
) -> tuple[ToolStatus, ...]:
    """Find each tool and its version.

    Args:
        which: Resolves an executable name to a path (``shutil.which``).
        run: Runs a command and returns its output (:func:`run_command`).
        python_version: The running interpreter's version.
        python_path: The running interpreter's path.
        profile: A :data:`TOOL_PROFILES` key.

    Returns:
        Python first, then the profile's tools in order.
    """
    statuses = [ToolStatus("python", True, True, python_version, python_path)]
    for spec in TOOL_PROFILES[profile]:
        path = which(spec.name)
        version = parse_version(run([path, *spec.args])) if path else ""
        statuses.append(ToolStatus(spec.name, spec.required, path is not None, version, path or ""))
    return tuple(statuses)


def _python_ok(version: str) -> bool:
    """Return True when a Python version meets the minimum."""
    return version_tuple(version)[:2] >= MIN_PYTHON


def evaluate(statuses: Sequence[ToolStatus]) -> tuple[bool, tuple[str, ...]]:
    """Judge the probe results.

    Args:
        statuses: Results of :func:`probe_tools`.

    Returns:
        ``(ok, lines)``: ok is False when a required tool is missing or Python
        is too old. Lines start with ``✓`` (fine), ``!`` (optional tool
        missing) or ``✗`` (failure).
    """
    lines: list[str] = []
    ok = True
    minimum = ".".join(map(str, MIN_PYTHON))
    for status in statuses:
        if status.name == "python" and not _python_ok(status.version):
            ok = False
            lines.append(f"✗ python {status.version}: need >= {minimum}")
        elif status.found:
            lines.append(f"✓ {status.name} {status.version}".rstrip())
        elif status.required:
            ok = False
            lines.append(f"✗ {status.name}: not found (required)")
        else:
            lines.append(f"! {status.name}: not found (optional, needed in later stages)")
    return ok, tuple(lines)


def render_lock(
    statuses: Sequence[ToolStatus], generated_at: str, profile: str = "asic-shuttle"
) -> str:
    """Render ``config/toolchain.lock`` as TOML.

    Args:
        statuses: Results of :func:`probe_tools`.
        generated_at: ISO-8601 time stamp.
        profile: The tool profile that was probed.

    Returns:
        The TOML text. Strings are written as JSON strings, which are valid
        TOML basic strings.
    """
    lines = [
        "# Generated by `npu-state doctor --write-lock`. Do not edit by hand.",
        "schema_version = 1",
        f"generated_at = {json.dumps(generated_at)}",
        f"profile = {json.dumps(profile)}",
    ]
    for status in statuses:
        lines += [
            "",
            f"[tools.{status.name}]",
            f"required = {str(status.required).lower()}",
            f"found = {str(status.found).lower()}",
            f"version = {json.dumps(status.version)}",
            f"path = {json.dumps(status.path)}",
        ]
    return "\n".join(lines) + "\n"


def _tool(tools: dict[str, Any], name: str) -> dict[str, Any]:
    """Return a tool table from a parsed lock, or an empty dict."""
    entry = tools.get(name)
    return entry if isinstance(entry, dict) else {}


def check_lock(text: str) -> tuple[bool, str]:
    """Check a ``toolchain.lock``: Python >= 3.11 and git were found.

    Args:
        text: Lock file text.

    Returns:
        ``(passed, detail)``.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return False, f"toolchain.lock is not valid TOML: {exc}"
    tools = data.get("tools")
    if not isinstance(tools, dict):
        return False, "toolchain.lock has no [tools] table; run `npu-state doctor --write-lock`"
    python = _tool(tools, "python")
    version = str(python.get("version", ""))
    if not python.get("found"):
        return False, "python not found in toolchain.lock"
    if not _python_ok(version):
        return False, f"python {version} < 3.11 in toolchain.lock"
    if not _tool(tools, "git").get("found"):
        return False, "git not found in toolchain.lock"
    return True, f"toolchain.lock OK: python {version}, git found"


def statuses_to_dicts(statuses: Sequence[ToolStatus]) -> list[dict[str, Any]]:
    """Convert probe results to JSON-ready dicts.

    Args:
        statuses: Results of :func:`probe_tools`.

    Returns:
        One dict per tool.
    """
    return [asdict(status) for status in statuses]
