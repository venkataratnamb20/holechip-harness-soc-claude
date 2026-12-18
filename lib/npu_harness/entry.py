"""Console-script entry points for the eight ``npu-*`` commands.

The commands are ``npu-state``, ``npu-gate``, ``npu-trace``, ``npu-guard``,
``npu-source``, ``npu-perf``, ``npu-lint`` and ``npu-eda``.

``pip install`` of the repository puts these eight commands on PATH for any
tool (Claude Code, Codex, Cursor, Antigravity). The plugin's own launchers in
``scripts/cli/`` call the same functions. Like :mod:`npu_harness.launcher`, this
module must import on old Pythons, so each CLI module is loaded only after the
version check.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from importlib import import_module
from typing import Any, TextIO

from npu_harness.launcher import check_python

Main = Callable[[Any, Any], int]


def launch(
    load: Callable[[], Main],
    argv: Sequence[str] | None = None,
    version: Sequence[int] | None = None,
    streams: tuple[TextIO, TextIO, TextIO] | None = None,
) -> int:
    """Check the Python version, then load and run a CLI.

    Args:
        load: Returns the CLI's ``main(argv, io)``; called only on a new enough Python.
        argv: Arguments without the program name; None lets the CLI read ``sys.argv``.
        version: Python version (default: the running one).
        streams: stdin, stdout and stderr (default: the process streams).

    Returns:
        The CLI's exit code, or the early exit code on an old Python.
    """
    stdin, stdout, stderr = streams or (sys.stdin, sys.stdout, sys.stderr)
    args = list(sys.argv[1:] if argv is None else argv)
    early = check_python(tuple(version or sys.version_info), args, stdin, stdout, stderr)
    if early is not None:
        return early
    from npu_harness.cli_common import guarded

    return guarded(load(), None if argv is None else list(argv), None)


def _cli(module: str) -> Callable[[], Main]:
    """Return a loader for ``npu_harness.<module>.main``."""
    return lambda: import_module(f"npu_harness.{module}").main


def state() -> int:
    """Run ``npu-state``."""
    return launch(_cli("cli_state"))


def gate() -> int:
    """Run ``npu-gate``."""
    return launch(_cli("cli_gate"))


def trace() -> int:
    """Run ``npu-trace``."""
    return launch(_cli("cli_trace"))


def guard() -> int:
    """Run ``npu-guard``."""
    return launch(_cli("cli_guard"))


def source() -> int:
    """Run ``npu-source``."""
    return launch(_cli("cli_source"))


def perf() -> int:
    """Run ``npu-perf``."""
    return launch(_cli("cli_perf"))


def lint() -> int:
    """Run ``npu-lint``."""
    return launch(_cli("cli_lint"))


def eda() -> int:
    """Run ``npu-eda``."""
    return launch(_cli("cli_eda"))
