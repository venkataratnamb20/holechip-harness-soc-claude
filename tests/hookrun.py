"""Subprocess helpers for running the ``bin/`` launchers and configured hooks."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin"
HOOKS = json.loads((ROOT / "hooks" / "hooks.json").read_text())


def clean_env(project: Path | None = None) -> dict[str, str]:
    """Return os.environ without CLAUDE_* variables, plus the plugin and project roots."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
    env["CLAUDE_PLUGIN_ROOT"] = str(ROOT)
    if project is not None:
        env["CLAUDE_PROJECT_DIR"] = str(project)
    return env


def run_bin(name: str, *args: str, stdin: str = "", project: Path | None = None, cwd=None):
    """Run a bin/ launcher as a subprocess."""
    return subprocess.run(
        [str(BIN / name), *args],
        input=stdin,
        capture_output=True,
        text=True,
        env=clean_env(project),
        cwd=cwd or ROOT,
        timeout=60,
        check=False,
    )


def hook_command(event: str) -> list[str]:
    """Return the configured command for an event, with the plugin root expanded."""
    command = HOOKS["hooks"][event][0]["hooks"][0]["command"]
    return shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT)))


def run_hook(event: str, payload: dict | str, project: Path | None = None):
    """Run the command hooks.json registers for an event, feeding it JSON on stdin."""
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        hook_command(event),
        input=stdin,
        capture_output=True,
        text=True,
        env=clean_env(project),
        cwd=ROOT,
        timeout=60,
        check=False,
    )
