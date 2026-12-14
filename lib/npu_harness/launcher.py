"""Old-Python guard for the ``scripts/cli/`` launchers.

The launchers import this module before anything else, so it must run on the
``python3`` that macOS and older Linux releases ship (3.7 and later): no
syntax or library features newer than that are used at run time.

Under Python older than 3.11 every hook would otherwise stop silently,
including the freeze guard. Instead a ``SessionStart`` hook prints a
``systemMessage`` that tells the user the npu hooks are inactive; other hook
modes exit 0 quietly (a hook must never break a session), and plain CLI use
exits 1 with a message.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any, TextIO

MIN_VERSION = (3, 11)


def _event(text: str) -> str:
    """Return the hook event name in a JSON payload, or ``""``."""
    try:
        data: Any = json.loads(text)
    except ValueError:
        return ""
    return str(data.get("hook_event_name", "")) if isinstance(data, dict) else ""


def check_python(
    version: Sequence[int], argv: Sequence[str], stdin: TextIO, stdout: TextIO, stderr: TextIO
) -> int | None:
    """Stop early when the interpreter is older than Python 3.11.

    Args:
        version: ``sys.version_info``.
        argv: Command-line arguments (without the program name).
        stdin: Input stream (read only in hook mode on an old Python).
        stdout: Output stream.
        stderr: Error stream.

    Returns:
        None when the interpreter is new enough; otherwise the exit code the
        launcher should use (0 in hook mode, 1 otherwise).
    """
    if tuple(version[:2]) >= MIN_VERSION:
        return None
    found = f"{version[0]}.{version[1]}"
    needed = f"{MIN_VERSION[0]}.{MIN_VERSION[1]}"
    if "--hook" not in argv:
        stderr.write(f"npu: needs Python >= {needed}, found {found}\n")
        return 1
    if _event(stdin.read()) == "SessionStart":
        message = (
            f"npu plugin hooks are inactive: python3 is {found}, the plugin needs Python "
            f"{needed} or later (the freeze guard and gate checks are off until it is installed)."
        )
        stdout.write(json.dumps({"systemMessage": message}) + "\n")
    return 0
