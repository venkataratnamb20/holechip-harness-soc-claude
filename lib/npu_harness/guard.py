"""Frozen-path guard: glob matching, ECO coverage and path normalisation.

After a gate passes, ``npu-gate record`` appends the gate's freeze globs to
``state.json``. The PreToolUse hook (``npu-guard --hook``) then denies a
``Write`` or ``Edit`` to a frozen path unless an *open* ECO lists it.

Glob rules (anchored at the project root, POSIX separators):

* ``*`` matches any run of characters except ``/``; ``?`` one such character;
* ``[abc]`` and ``[!abc]`` are character classes (an unclosed ``[`` is literal);
* a ``**`` path segment matches zero or more whole directories, and a trailing
  ``/**`` matches everything below the directory (not the directory itself).

Frozen, protected and ECO globs are compared case-insensitively (both sides
casefolded), so ``DOCS/requirements/srs.md`` is caught on case-insensitive
file systems too. :func:`glob_match` itself stays case-sensitive.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterable, Mapping
from functools import lru_cache
from typing import Any


def _translate_segment(segment: str) -> str:
    """Translate one path segment of a glob to a regular expression."""
    out: list[str] = []
    index = 0
    while index < len(segment):
        char = segment[index]
        if char == "*":
            out.append("[^/]*")
            while index + 1 < len(segment) and segment[index + 1] == "*":
                index += 1
        elif char == "?":
            out.append("[^/]")
        elif char == "[" and "]" in segment[index + 1 :]:
            end = segment.index("]", index + 1)
            body = segment[index + 1 : end]
            negate = body.startswith("!")
            body = re.escape(body[1:] if negate else body)
            out.append(f"[^/{body}]" if negate else f"[{body}]")
            index = end
        else:
            out.append(re.escape(char))
        index += 1
    return "".join(out)


@lru_cache(maxsize=256)
def _compile(pattern: str) -> re.Pattern[str]:
    """Compile a glob into an anchored regular expression."""
    parts = pattern.split("/")
    regex: list[str] = []
    for index, part in enumerate(parts):
        last = index == len(parts) - 1
        if part == "**":
            regex.append(".+" if last else "(?:[^/]+/)*")
        else:
            regex.append(_translate_segment(part) + ("" if last else "/"))
    return re.compile("^" + "".join(regex) + "$")


def glob_match(pattern: str, path: str) -> bool:
    """Return True when a project-relative path matches a glob.

    Args:
        pattern: Glob relative to the project root, for example
            ``docs/requirements/**``.
        path: Normalised project-relative path with POSIX separators.

    Returns:
        Whether the whole path matches.
    """
    return bool(_compile(pattern).match(path))


def relative_to_root(file_path: str, root: str) -> str | None:
    """Make a tool's file path relative to the project root.

    Both paths are normalised lexically (no file-system access). A relative
    ``file_path`` is taken relative to ``root``.

    Args:
        file_path: Path from the hook's ``tool_input.file_path``.
        root: Absolute project root.

    Returns:
        The POSIX relative path, or None when the path is empty, is the root
        itself, or lies outside the project.
    """
    if not file_path:
        return None
    clean_root = posixpath.normpath(root.replace("\\", "/"))
    target = file_path.replace("\\", "/")
    target = posixpath.normpath(posixpath.join(clean_root, target))
    if not target.startswith(clean_root.rstrip("/") + "/"):
        return None
    return target[len(clean_root.rstrip("/")) + 1 :]


def frozen_match(rel_path: str, frozen: Iterable[str]) -> str | None:
    """Return the first frozen glob that matches a path.

    Args:
        rel_path: Project-relative path.
        frozen: Frozen globs from ``state.json``.

    Returns:
        The matching glob, or None. The comparison ignores case.
    """
    folded = rel_path.casefold()
    return next((glob for glob in frozen if glob_match(glob.casefold(), folded)), None)


def eco_cover(rel_path: str, ecos: Iterable[Mapping[str, Any]]) -> str | None:
    """Return the ID of an open ECO whose paths cover a path.

    Args:
        rel_path: Project-relative path.
        ecos: ECO entries from ``state.json``; each path may be a glob.

    Returns:
        The ECO ID, or None when no open ECO covers the path.
    """
    for eco in ecos:
        if eco.get("status") == "open" and frozen_match(rel_path, eco.get("paths", ())):
            return str(eco.get("id"))
    return None


#: Paths only the npu CLIs may write: the project state, gate records, ECO
#: files and the project's gate configuration.
PROTECTED: tuple[str, ...] = (".npu/**", "config/gates.toml")
PROTECTED_REASON = (
    "{path} is project state: it changes only through npu-state and npu-gate, never by editing. "
    "Do not work around this; ask the user what they want to change."
)
_WILDCARDS = frozenset("*?[")


def is_protected(rel_path: str) -> bool:
    """Return True for ``.npu`` (and everything in it) and ``config/gates.toml``.

    Args:
        rel_path: Project-relative path.

    Returns:
        Whether only the npu CLIs may write the path.
    """
    return rel_path.casefold() == ".npu" or frozen_match(rel_path, PROTECTED) is not None


def static_prefix(glob: str) -> str:
    """Return the leading path segments of a glob that hold no wildcard.

    Args:
        glob: A project-relative glob.

    Returns:
        The fixed directory (or file) part; ``""`` when the glob starts with a
        wildcard.
    """
    fixed: list[str] = []
    for part in glob.split("/"):
        if _WILDCARDS & set(part):
            break
        fixed.append(part)
    return "/".join(fixed)


def _frozen_reason(rel_path: str, glob: str) -> str:
    """Explain a frozen-path denial without inviting Claude to self-approve."""
    return (
        f"{rel_path} is frozen by '{glob}' after a passed gate. Do not edit it or work around "
        "the freeze: ask the user to approve an engineering change order (ECO) for this path, "
        "and retry only after they have opened it."
    )


def decide(rel_path: str | None, state: Mapping[str, Any]) -> str | None:
    """Decide whether a Write or Edit must be denied.

    Args:
        rel_path: Project-relative path, or None for a path outside the
            project (never blocked).
        state: Parsed ``state.json`` data (uses ``frozen`` and ``eco``).

    Returns:
        A denial reason, or None when the edit is allowed. Protected paths
        (see :data:`PROTECTED`) are always denied; frozen paths are denied
        unless an open ECO covers them.
    """
    if rel_path is None:
        return None
    if is_protected(rel_path):
        return PROTECTED_REASON.format(path=rel_path)
    glob = frozen_match(rel_path, state.get("frozen", ()))
    if glob is None or eco_cover(rel_path, state.get("eco", ())):
        return None
    return _frozen_reason(rel_path, glob)


_ROOT_REASON = (
    "{path} is {what}: it holds the npu project state (.npu) and its frozen files. Do not "
    "delete, move or rewrite it; ask the user what they want to change."
)


def locate(target: str, root: str) -> str | None:
    """Place an absolute path relative to the project root, lexically.

    Args:
        target: Absolute path.
        root: Absolute project root.

    Returns:
        The project-relative path for a path inside the project, ``"."`` for
        the root itself, ``".."`` for a directory that contains the root, or
        None for an unrelated path.
    """
    clean_root = posixpath.normpath(root.replace("\\", "/")).rstrip("/")
    clean = posixpath.normpath(target.replace("\\", "/")).rstrip("/")
    if clean == clean_root:
        return "."
    if clean_root.startswith(clean + "/"):
        return ".."
    if clean.startswith(clean_root + "/"):
        return clean[len(clean_root) + 1 :]
    return None


def _guarded_globs(state: Mapping[str, Any]) -> tuple[str, ...]:
    """Return the protected globs followed by the frozen ones."""
    frozen = state.get("frozen", ())
    return (*PROTECTED, *(g for g in frozen if isinstance(g, str)))


def _prefixes(state: Mapping[str, Any]) -> tuple[str, ...]:
    """Return the non-empty casefolded static prefixes of guarded globs."""
    found = (static_prefix(glob).casefold() for glob in _guarded_globs(state))
    return tuple(dict.fromkeys(prefix for prefix in found if prefix))


def decide_shell_target(rel_path: str | None, state: Mapping[str, Any]) -> str | None:
    """Decide whether a Bash command may write, move or delete a path.

    Like :func:`decide`, but a directory that contains protected or frozen
    files is refused too, because ``rm -r`` or ``mv`` on it changes them; so
    are the project root (``"."``) and any directory holding it (``".."``),
    as :func:`locate` reports them.

    Args:
        rel_path: Project-relative path, ``"."``, ``".."``, or None for a path
            outside the project.
        state: Parsed ``state.json`` data.

    Returns:
        A denial reason, or None when the command may touch the path.
    """
    if rel_path in (".", ".."):
        what = "the project root" if rel_path == "." else "a folder that holds the project"
        return _ROOT_REASON.format(path="This path", what=what)
    direct = decide(rel_path, state)
    if direct is not None or rel_path is None:
        return direct
    folded = rel_path.casefold()
    for glob in _guarded_globs(state):
        prefix = static_prefix(glob)
        if prefix.casefold() == folded or prefix.casefold().startswith(folded + "/"):
            if glob in PROTECTED:
                return PROTECTED_REASON.format(path=f"{rel_path} (holds {prefix})")
            return _frozen_reason(f"{rel_path} (holds {prefix})", glob)
    return None


#: Characters that end a path-like word in program text.
_PATH_WORD = re.compile(r"[^\s'\"`;|&()<>{}\[\],=:\\]+")


def path_words(text: str) -> tuple[str, ...]:
    """Split program text into path-like words.

    Args:
        text: Interpreter code, script arguments or a whole command.

    Returns:
        Runs of characters between quotes, brackets, operators, ``=``, ``:``,
        backslashes and white space, in order.
    """
    return tuple(match.group(0) for match in _PATH_WORD.finditer(text))


def mention_keys(state: Mapping[str, Any], cwd_rel: str) -> tuple[str, ...]:
    """Return casefolded substrings that show program text names a guarded path.

    Args:
        state: Parsed ``state.json`` data.
        cwd_rel: The program's working directory relative to the project root
            (``""`` or ``"."`` for the root).

    Returns:
        The static prefixes of the protected and frozen globs, then the same
        prefixes written relative to ``cwd_rel``.
    """
    prefixes = _prefixes(state)
    base = cwd_rel.casefold().strip("/")
    relative = (posixpath.relpath(prefix, base) for prefix in prefixes if base not in ("", "."))
    extra = (key for key in relative if key not in (".", "") and key not in prefixes)
    return tuple(dict.fromkeys((*prefixes, *extra)))


def inside_guarded(cwd_rel: str, state: Mapping[str, Any]) -> bool:
    """Return True when a directory lies inside a protected or frozen tree.

    Args:
        cwd_rel: Project-relative directory.
        state: Parsed ``state.json`` data.

    Returns:
        Whether every relative path used there is guarded.
    """
    folded = cwd_rel.casefold().strip("/")
    if folded in ("", "."):
        return False
    return any(folded == p or folded.startswith(p + "/") for p in _prefixes(state))
