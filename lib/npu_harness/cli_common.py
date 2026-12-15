"""Shared plumbing for the ``npu-*`` command-line tools.

Every CLI ``main`` takes ``argv`` and an optional :class:`Io` bundle (streams,
environment, working directory, clock, plugin root) so tests can run the CLIs
in-process without touching the real process state. Conventions from the
contract (section 7):

* ``--project-dir DIR`` defaults to ``$CLAUDE_PROJECT_DIR``, then the hook
  payload's ``cwd``, then the working directory;
* exit 0 on success, 1 on a failed check or refused action, 2 on a usage
  error (argparse's own exit code);
* ``--hook`` modes never fail a session: problems go to stderr and the exit
  code is 0.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

from npu_harness import guard, hookio
from npu_harness.state import format_timestamp


def find_plugin_root(module_file: Path) -> Path:
    """Return the folder that holds ``config/gates.toml`` and ``schemas/``.

    In the plugin or a source checkout, ``lib/npu_harness/`` sits two levels
    below that folder. After ``pip install`` the two are shipped inside the
    package as ``npu_harness/_data/`` (see ``setup.py``).

    Args:
        module_file: The path of a module inside the ``npu_harness`` package.

    Returns:
        The plugin root.
    """
    package = module_file.resolve().parent
    checkout = package.parents[1]
    return checkout if (checkout / "config" / "gates.toml").is_file() else package / "_data"


#: The plugin root (``schemas/`` and ``config/gates.toml``).
PLUGIN_ROOT = find_plugin_root(Path(__file__))
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class Io:
    """Everything a CLI reads from or writes to the outside world.

    Attributes:
        stdin: Input stream (hook JSON).
        stdout: Output stream.
        stderr: Error stream.
        env: Environment variables.
        cwd: Working directory.
        now: Clock returning an ISO-8601 UTC time stamp.
        plugin_root: Plugin root (``schemas/`` and ``config/gates.toml``).
    """

    stdin: TextIO
    stdout: TextIO
    stderr: TextIO
    env: Mapping[str, str]
    cwd: str
    now: Callable[[], str]
    plugin_root: Path


def utc_now() -> str:
    """Return the current UTC time as ``YYYY-MM-DDTHH:MM:SSZ``."""
    return format_timestamp(dt.datetime.now(dt.UTC))


def default_io() -> Io:
    """Build the real-process :class:`Io`."""
    return Io(sys.stdin, sys.stdout, sys.stderr, os.environ, os.getcwd(), utc_now, PLUGIN_ROOT)


def iso_date(text: str) -> str:
    """Validate a calendar date written ``YYYY-MM-DD``.

    Args:
        text: A date option value (``--as-of``, ``--date``).

    Returns:
        The date text.

    Raises:
        argparse.ArgumentTypeError: For anything that is not a real date.
    """
    try:
        valid = bool(_DATE.match(text)) and bool(dt.date.fromisoformat(text))
    except ValueError:
        valid = False
    if not valid:
        raise argparse.ArgumentTypeError(f"invalid date '{text}': use YYYY-MM-DD")
    return text


def add_project_dir(parser: argparse.ArgumentParser) -> None:
    """Add the shared ``--project-dir`` option.

    Args:
        parser: A parser or subparser.
    """
    parser.add_argument(
        "--project-dir",
        default=None,
        help="chip project root (default: $CLAUDE_PROJECT_DIR, else the current directory)",
    )


def parse_args(
    parser: argparse.ArgumentParser, argv: Sequence[str] | None, io: Io
) -> argparse.Namespace | int:
    """Parse arguments, turning argparse exits into return codes.

    Args:
        parser: The parser.
        argv: Arguments (``sys.argv[1:]`` when None).
        io: I/O bundle; usage errors go to its stderr.

    Returns:
        The namespace, or the exit code (0 for ``--help``, 2 for usage errors).
    """
    saved = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = io.stdout, io.stderr
    try:
        return parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    finally:
        sys.stdout, sys.stderr = saved


def project_dir(explicit: str | None, io: Io, payload: Mapping[str, Any] | None = None) -> Path:
    """Resolve the project root for a command.

    Args:
        explicit: The ``--project-dir`` value.
        io: I/O bundle (environment and working directory).
        payload: Hook input, when in hook mode.

    Returns:
        The project root. When neither ``--project-dir`` nor
        ``$CLAUDE_PROJECT_DIR`` is given, the nearest folder at or above the
        chosen directory that holds ``.npu/state.json`` wins, so a shell
        working in ``docs/requirements`` still finds its project.
    """
    chosen = hookio.resolve_project_dir(explicit, io.env, payload or {}, io.cwd)
    if explicit or io.env.get("CLAUDE_PROJECT_DIR"):
        return chosen
    return next(
        (
            folder
            for folder in (chosen, *chosen.parents)
            if (folder / ".npu" / "state.json").is_file()
        ),
        chosen,
    )


def emit(io: Io, text: str) -> None:
    """Write a line to stdout.

    Args:
        io: I/O bundle.
        text: Text without a trailing newline.
    """
    io.stdout.write(text + "\n")


def warn(io: Io, text: str) -> None:
    """Write a line to stderr.

    Args:
        io: I/O bundle.
        text: Text without a trailing newline.
    """
    io.stderr.write(text + "\n")


def relative_path(path: str, root: Path) -> str | None:
    """Return a tool or hook path relative to the project root.

    Symbolic links are resolved on both sides (for example ``/tmp`` versus
    ``/private/tmp`` on macOS) before the lexical comparison.

    Args:
        path: Absolute path, or a path relative to ``root``.
        root: Project root.

    Returns:
        The relative POSIX path, or None for an empty path or a path outside
        the project.
    """
    if not path:
        return None
    real_root = os.path.realpath(root)
    target = path if os.path.isabs(path) else os.path.join(real_root, path)
    return guard.relative_to_root(os.path.realpath(target), real_root)


def relative_paths(path: str, root: Path, base: Path | None = None) -> tuple[str, ...]:
    """Return every project-relative form of a path: lexical and symlink-resolved.

    The guard checks both, so a frozen folder that is a symbolic link to a
    folder outside the project is still protected by its in-project name.

    Args:
        path: Absolute path, or a path relative to ``base``.
        root: Project root.
        base: Directory a relative ``path`` starts from (default ``root``),
            for example the shell's working directory.

    Returns:
        The distinct relative POSIX paths; empty for an empty path or a path
        outside the project under both readings.
    """
    if not path:
        return ()
    joined = path if os.path.isabs(path) else os.path.join(base or root, path)
    lexical = guard.relative_to_root(
        os.path.normpath(os.path.abspath(joined)), os.path.normpath(os.path.abspath(root))
    )
    resolved = guard.relative_to_root(os.path.realpath(joined), os.path.realpath(root))
    return tuple(dict.fromkeys(rel for rel in (lexical, resolved) if rel is not None))


def shell_paths(path: str, root: Path) -> tuple[str, ...]:
    """Place an absolute path for the Bash guard: lexical and symlink-resolved.

    Args:
        path: Absolute path.
        root: Project root.

    Returns:
        The distinct results of :func:`npu_harness.guard.locate` (a relative
        path, ``"."`` for the root, ``".."`` for a folder holding it); empty
        when the path is unrelated to the project under both readings.
    """
    lexical = guard.locate(os.path.normpath(path), os.path.normpath(os.path.abspath(root)))
    resolved = guard.locate(os.path.realpath(path), os.path.realpath(root))
    return tuple(dict.fromkeys(rel for rel in (lexical, resolved) if rel is not None))


#: Exit code after the reader of stdout went away (128 + SIGPIPE, as shells report).
BROKEN_PIPE_EXIT = 141


def silence_stdout() -> None:
    """Point stdout at the null device so Python's exit flush cannot fail again."""
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, sys.stdout.fileno())


def flush_stdout() -> None:
    """Flush the process's current stdout."""
    sys.stdout.flush()


def guarded(
    main: Callable[[Sequence[str] | None, Io | None], int],
    argv: Sequence[str] | None,
    io: Io | None,
    silence: Callable[[], None] = silence_stdout,
    flush: Callable[[], None] = flush_stdout,
) -> int:
    """Run a CLI ``main`` and exit quietly when stdout is closed early.

    ``npu-gate check G1 | head -1`` closes the pipe while the CLI still
    writes; that is not an error worth a traceback. Output to a pipe is
    buffered, so it often reaches the closed pipe only when stdout is
    flushed: the flush runs here, where the broken pipe is caught, instead
    of at interpreter exit (which would print a warning and exit 120).

    Args:
        main: A CLI entry point.
        argv: Its arguments.
        io: Its I/O bundle.
        silence: Called after a broken pipe (injectable for tests).
        flush: Flushes stdout after ``main`` returns (injectable for tests).

    Returns:
        The CLI's exit code, or :data:`BROKEN_PIPE_EXIT` (141) after a broken
        pipe, with nothing written to stderr.
    """
    try:
        code = main(argv, io)
        flush()
        return code
    except BrokenPipeError:
        silence()
        return BROKEN_PIPE_EXIT
