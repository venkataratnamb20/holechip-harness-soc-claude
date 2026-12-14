"""SessionStart hook that puts the plugin's CLIs on PATH.

claude.ai and Cowork refuse a plugin with a top-level ``bin/`` folder, which is
the folder Claude Code would otherwise add to the Bash tool's PATH. The CLIs
live in ``scripts/cli/`` instead, and this hook adds that folder to PATH by
writing an ``export`` line to ``CLAUDE_ENV_FILE``, the script Claude Code runs
before each Bash command. Outside Claude Code the variable is unset and the
hook does nothing; other tools get the CLIs from ``pip install``.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TextIO

CLI_SUBDIR = ("scripts", "cli")
_ESCAPED = '\\"$`'


def _escape(text: str) -> str:
    """Escape the characters that stay special inside Bash double quotes."""
    return "".join("\\" + ch if ch in _ESCAPED else ch for ch in text)


def path_line(folder: Path) -> str:
    """Return the Bash line that prepends ``folder`` to PATH.

    Args:
        folder: The directory to put first on PATH.

    Returns:
        ``export PATH="<folder>:$PATH"`` with the folder safely quoted.
    """
    return f'export PATH="{_escape(str(folder))}:$PATH"'


def cli_dir(env: Mapping[str, str], default_root: Path) -> Path:
    """Return the plugin's CLI folder.

    Args:
        env: Environment variables; ``CLAUDE_PLUGIN_ROOT`` wins when set.
        default_root: The plugin root the library was loaded from.

    Returns:
        ``<plugin root>/scripts/cli``.
    """
    root = env.get("CLAUDE_PLUGIN_ROOT", "").strip()
    return (Path(root) if root else default_root).joinpath(*CLI_SUBDIR)


def append_path(env_file: Path, folder: Path) -> bool:
    """Append the PATH line for ``folder`` to ``env_file`` unless it is there.

    Args:
        env_file: The file Claude Code runs before each Bash command.
        folder: The directory to put on PATH.

    Returns:
        True when the line was added, False when it was already present.

    Raises:
        OSError: If the file cannot be read or written.
    """
    line = path_line(folder)
    text = env_file.read_text(encoding="utf-8") if env_file.exists() else ""
    if line in text.splitlines():
        return False
    prefix = "" if not text or text.endswith("\n") else "\n"
    with env_file.open("a", encoding="utf-8") as handle:
        handle.write(f"{prefix}{line}\n")
    return True


def run_hook(env: Mapping[str, str], default_root: Path, err: TextIO) -> int:
    """Run the SessionStart PATH hook.

    Args:
        env: Environment variables (``CLAUDE_ENV_FILE``, ``CLAUDE_PLUGIN_ROOT``).
        default_root: The plugin root the library was loaded from.
        err: Where to warn when the file cannot be written.

    Returns:
        Always 0: a hook must never break a session.
    """
    target = env.get("CLAUDE_ENV_FILE", "").strip()
    if not target:
        return 0
    try:
        append_path(Path(target), cli_dir(env, default_root))
    except OSError as exc:
        err.write(f"npu-state env: cannot write {target}: {exc.strerror or exc}\n")
    return 0
