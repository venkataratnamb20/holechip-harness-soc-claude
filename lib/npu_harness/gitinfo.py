"""Git facts for gate records: the commit, uncommitted documents and annotated tags.

``npu-gate record`` stores ``git: {"commit", "dirty"}`` in a gate record when
the project is inside a git work tree, warns when product-research documents
have uncommitted changes, and tags the commit ``npu/<project>/<gate>`` (a
re-decided gate gets ``-r<N>``). This module is the I/O edge for git: every
function takes an injectable ``run`` so tests can fake git where a real
repository is impractical.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: Runs ``git ARGS`` in a folder and returns ``(exit code, stdout + stderr)``.
Runner = Callable[[Sequence[str], Path], tuple[int, str]]


@dataclass(frozen=True)
class GitInfo:
    """What git says about the project when a gate is decided.

    Attributes:
        commit: The full SHA of HEAD.
        dirty: Whether the watched documents have uncommitted changes.
        changed: The watched paths with uncommitted changes (as git prints them).
    """

    commit: str
    dirty: bool
    changed: tuple[str, ...]


def run_git(args: Sequence[str], cwd: Path) -> tuple[int, str]:
    """Run git.

    Args:
        args: Arguments after ``git``.
        cwd: Folder to run in.

    Returns:
        The exit code and combined output; ``(127, reason)`` when git cannot
        run.
    """
    try:
        done = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, str(exc)
    return done.returncode, done.stdout + done.stderr


def inspect(root: Path, watched: Iterable[str], run: Runner = run_git) -> GitInfo | None:
    """Read HEAD and the uncommitted changes under the watched folders.

    Args:
        root: Project root.
        watched: Folders (project-relative) whose uncommitted changes matter.
        run: Git runner.

    Returns:
        The facts, or None outside a git work tree or before the first commit.
    """
    code, out = run(("rev-parse", "--is-inside-work-tree"), root)
    if code != 0 or out.strip() != "true":
        return None
    code, out = run(("rev-parse", "HEAD"), root)
    if code != 0:
        return None
    code, status = run(("status", "--porcelain", "--untracked-files=all", "--", *watched), root)
    lines = status.splitlines() if code == 0 else []
    changed = tuple(sorted(line[3:] for line in lines if len(line) > 3))
    return GitInfo(out.strip(), bool(changed), changed)


def to_record(info: GitInfo) -> dict[str, Any]:
    """Return the ``git`` field of a gate record.

    Args:
        info: Git facts.

    Returns:
        ``{"commit": sha, "dirty": bool}``.
    """
    return {"commit": info.commit, "dirty": info.dirty}


def _exists(root: Path, name: str, run: Runner) -> bool:
    """Return True when a tag of that name exists."""
    return run(("rev-parse", "-q", "--verify", f"refs/tags/{name}"), root)[0] == 0


def free_tag(root: Path, base: str, reopened: bool, run: Runner = run_git) -> str:
    """Return the tag name to create for a gate decision.

    Args:
        root: Project root.
        base: ``npu/<project>/<gate>``.
        reopened: True when the gate was re-decided with ``--reopen``.
        run: Git runner.

    Returns:
        ``base`` for a first decision when it is free, else ``base-r<N>`` with
        the smallest free ``N`` from 1.
    """
    if not reopened and not _exists(root, base, run):
        return base
    number = 1
    while _exists(root, f"{base}-r{number}", run):
        number += 1
    return f"{base}-r{number}"


def create_tag(root: Path, name: str, message: str, run: Runner = run_git) -> str | None:
    """Create an annotated tag on HEAD.

    Args:
        root: Project root.
        name: Tag name.
        message: Tag message.
        run: Git runner.

    Returns:
        The name, or None when git refused (an existing tag, an invalid name
        or no committer identity).
    """
    code, _ = run(("tag", "-a", name, "-m", message, "HEAD"), root)
    return name if code == 0 else None
