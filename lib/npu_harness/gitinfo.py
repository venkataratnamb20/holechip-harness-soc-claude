"""Git facts for gate records: the commit, uncommitted documents and annotated tags.

``npu-gate record`` stores ``git: {"commit", "dirty"}`` in a gate record when
the project is inside a git work tree, warns when product-research documents
have uncommitted changes, and tags the commit ``npu/<project>/<gate>`` (a
re-decided gate gets ``-r<N>``).

A project can sit inside a larger repository (``examples/<name>/`` of the
plugin, or several projects sharing a repo). Then HEAD may be another
project's commit, so the record stores, and the tag points at, the latest
commit that touched the project folder (``git rev-list -1 HEAD -- .`` run in
the project), and ``dirty`` looks only at the project's own documents.

This module is the I/O edge for git: every function takes an injectable
``run`` so tests can fake git where a real repository is impractical.
"""

from __future__ import annotations

import os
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
        commit: The commit the record stores and the tag points at: HEAD, or
            for a nested project the latest commit that touched the project
            folder (``""`` when no commit touches it yet).
        dirty: Whether the watched documents have uncommitted changes.
        changed: The watched paths with uncommitted changes (as git prints
            them, relative to the work tree's top level).
        head: The full SHA of HEAD (``""`` when not read).
        nested: True when the project root is not the work tree's top level.
        path: The project root relative to the top level (``""`` at the top).
    """

    commit: str
    dirty: bool
    changed: tuple[str, ...]
    head: str = ""
    nested: bool = False
    path: str = ""

    @property
    def behind_head(self) -> bool:
        """True when the recorded commit is not HEAD (a nested project's own commit)."""
        return self.commit != (self.head or self.commit)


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


def _below(root: Path, top: str) -> str:
    """Return the project root relative to the work tree's top level (``""`` at the top)."""
    relative = os.path.relpath(os.path.realpath(root), os.path.realpath(top))
    return "" if relative == "." or relative.startswith("..") else Path(relative).as_posix()


def inspect(root: Path, watched: Iterable[str], run: Runner = run_git) -> GitInfo | None:
    """Read the commit to record and the uncommitted changes under the watched folders.

    Args:
        root: Project root.
        watched: Folders (project-relative) whose uncommitted changes matter;
            git reads the pathspecs from the project root, so they never
            reach outside the project.
        run: Git runner.

    Returns:
        The facts, or None outside a git work tree or before the first commit.
        For a project nested below the top level, ``commit`` is the latest
        commit that touched the project folder, not HEAD.
    """
    code, out = run(("rev-parse", "--is-inside-work-tree"), root)
    if code != 0 or out.strip() != "true":
        return None
    code, out = run(("rev-parse", "HEAD"), root)
    if code != 0:
        return None
    head = out.strip()
    code, top = run(("rev-parse", "--show-toplevel"), root)
    path = _below(root, top.strip()) if code == 0 and top.strip() else ""
    commit = head
    if path:
        code, out = run(("rev-list", "-1", "HEAD", "--", "."), root)
        commit = out.strip() if code == 0 else ""
    code, status = run(("status", "--porcelain", "--untracked-files=all", "--", *watched), root)
    lines = status.splitlines() if code == 0 else []
    changed = tuple(sorted(line[3:] for line in lines if len(line) > 3))
    return GitInfo(commit, bool(changed), changed, head, bool(path), path)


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


def create_tag(
    root: Path, name: str, message: str, target: str = "HEAD", run: Runner = run_git
) -> str | None:
    """Create an annotated tag.

    Args:
        root: Project root.
        name: Tag name.
        message: Tag message.
        target: The commit to tag (HEAD by default; the recorded commit of a
            nested project).
        run: Git runner.

    Returns:
        The name, or None when git refused (an existing tag, an invalid name
        or no committer identity).
    """
    code, _ = run(("tag", "-a", name, "-m", message, target), root)
    return name if code == 0 else None
