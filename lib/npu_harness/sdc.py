"""Read Synopsys Design Constraints (SDC) files: clocks, I/O delays and path exceptions.

SDC is Tcl. This module reads the subset the G5 check ``sdc_valid`` and the
post-write hook 14 (``npu-lint`` on ``constraints/sdc/*.sdc``) judge, without
running Tcl (Phase 3 contract §6 and §11):

* ``create_clock -name N -period P [get_ports ...]`` (:class:`Clock`; a clock
  without ``-name`` takes the name of its first source object, as in Tcl);
* ``set_input_delay`` and ``set_output_delay`` (:class:`Delay`: the clock, the
  delay value and the port patterns);
* the path exceptions ``set_false_path``, ``set_multicycle_path`` and
  ``set_max_delay`` (:class:`PathException`), each justified by a comment that
  says ``reason: <text>`` or cites a ``WAIV-NNN`` waiver, on the command's own
  line (``;# reason: ...`` or a ``#`` word after the arguments) or on a
  full-line comment directly above it;
* ``set_clock_groups`` (:class:`ClockGroups`), read but not judged;
* comments, ``;`` command separators, backslash line continuations, braces,
  brackets and double quotes.

Every other command is kept in :attr:`Sdc.commands` and otherwise ignored.
Malformed input never raises: :attr:`Sdc.problems` lists unbalanced brackets
or braces and clocks without a name or a numeric period.

API: :func:`parse`, then :func:`clock_problems` (clocks against the Clock
table), :func:`unknown_clocks`, :func:`unjustified` (exceptions without a
reason), :func:`covered` and :func:`port_matches` (I/O delay coverage),
:func:`clock_ports` and :func:`period_ns`. Everything here is pure.
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

#: Path exceptions that need a reason or a waiver (Phase 3 contract §6).
EXCEPTIONS: tuple[str, ...] = ("set_false_path", "set_multicycle_path", "set_max_delay")
#: Relative tolerance of a clock period against the Clock table's frequency.
PERIOD_TOLERANCE = 0.005
_DELAYS = {"set_input_delay": "input", "set_output_delay": "output"}
#: Options of create_clock and the delay commands that take a value.
_VALUED = frozenset({"-name", "-period", "-waveform", "-comment", "-clock", "-reference_pin"})
_WAIVER = re.compile(r"(?<![\w-])WAIV-\d{3,}(?![\w-])")
_REASON = re.compile(r"\breason\s*:\s*(.*)$", re.IGNORECASE)
_INDEX = re.compile(r"\[[^\]]*\]$")
_OPENERS = {"{": "}", "[": "]"}


@dataclass(frozen=True)
class Command:
    """One SDC command.

    Attributes:
        name: The command word, for example ``create_clock``.
        words: Its arguments, with braces and brackets kept.
        line: 1-based line where the command starts.
        text: The command as written (continuations joined).
        comment: The comment on its line (after ``;#`` or a ``#`` word), or ``""``.
        above: The full-line comment directly above it, or ``""``.
    """

    name: str
    words: tuple[str, ...]
    line: int
    text: str
    comment: str = ""
    above: str = ""


@dataclass(frozen=True)
class Clock:
    """A ``create_clock`` command.

    Attributes:
        name: ``-name``, else the first source object, else None.
        period: ``-period`` in ns, or None when missing or not a number.
        ports: The source objects (``[get_ports clk]`` gives ``clk``); none
            for a virtual clock.
        line: 1-based line.
    """

    name: str | None
    period: float | None
    ports: tuple[str, ...]
    line: int


@dataclass(frozen=True)
class Delay:
    """A ``set_input_delay`` or ``set_output_delay`` command.

    Attributes:
        kind: ``input`` or ``output``.
        clock: The ``-clock`` name, or None.
        value: The delay in ns, or None.
        ports: Port patterns (``ui_in[*]``; ``*`` for ``all_inputs`` or
            ``all_outputs``).
        line: 1-based line.
    """

    kind: str
    clock: str | None
    value: float | None
    ports: tuple[str, ...]
    line: int


@dataclass(frozen=True)
class PathException:
    """A path exception (``set_false_path``, ``set_multicycle_path``, ``set_max_delay``).

    Attributes:
        command: The command name.
        line: 1-based line.
        reason: The text after ``reason:`` in its comment, or ``""``.
        waivers: ``WAIV-`` IDs its comment cites.
    """

    command: str
    line: int
    reason: str
    waivers: tuple[str, ...]

    @property
    def justified(self) -> bool:
        """True when the exception gives a reason or cites a waiver."""
        return bool(self.reason or self.waivers)


@dataclass(frozen=True)
class ClockGroups:
    """A ``set_clock_groups`` command.

    Attributes:
        groups: The clock names of each ``-group``.
        line: 1-based line.
    """

    groups: tuple[tuple[str, ...], ...]
    line: int


@dataclass(frozen=True)
class Sdc:
    """A parsed SDC file.

    Attributes:
        commands: Every command, in file order.
        clocks: The ``create_clock`` commands.
        delays: The I/O delay commands.
        exceptions: The path exceptions.
        clock_groups: The ``set_clock_groups`` commands.
        problems: ``line N: ...`` messages for what could not be read, in
            line order.
    """

    commands: tuple[Command, ...]
    clocks: tuple[Clock, ...]
    delays: tuple[Delay, ...]
    exceptions: tuple[PathException, ...]
    clock_groups: tuple[ClockGroups, ...]
    problems: tuple[str, ...]


# --------------------------------------------------------------------------
# Lexing
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class _Segment:
    """A command or a full-line comment found by :func:`_segments`."""

    text: str
    line: int
    comment: str
    is_comment: bool
    balanced: bool = True


def _read_comment(text: str, start: int) -> int:
    """Return the index of the newline (or the end) that ends a comment at ``start``."""
    end = text.find("\n", start)
    return len(text) if end < 0 else end


def _scan_command(text: str, start: int) -> tuple[str, str, int, bool]:
    """Read one command from ``start``.

    Returns:
        ``(command text, inline comment, index after it, balanced)``. The
        command ends at a newline or ``;`` outside braces, brackets and
        quotes; a ``#`` that begins a word there starts a comment that runs to
        the end of the line. A backslash before a newline joins the lines.
    """
    out: list[str] = []
    closers: list[str] = []
    quoted = False
    index = start
    while index < len(text):
        char = text[index]
        if char == "\\" and index + 1 < len(text):
            out.append(" " if text[index + 1] == "\n" else text[index : index + 2])
            index += 2
            continue
        depth0 = not closers and not quoted
        if depth0 and char in "\n;":
            comment = ""
            after = index + 1
            if char == ";":
                rest = after + len(text[after:]) - len(text[after:].lstrip(" \t"))
                if rest < len(text) and text[rest] == "#":
                    after = _read_comment(text, rest)
                    comment = text[rest + 1 : after]
            return "".join(out), comment.strip(), after, True
        if depth0 and char == "#" and (not out or out[-1][-1:] in (" ", "\t")):
            end = _read_comment(text, index)
            return "".join(out), text[index + 1 : end].strip(), end, True
        if char == '"' and not closers:
            quoted = not quoted
        elif not quoted and char in _OPENERS:
            closers.append(_OPENERS[char])
        elif not quoted and closers and char == closers[-1]:
            closers.pop()
        out.append(char)
        index += 1
    return "".join(out), "", index, not closers and not quoted


def _segments(text: str) -> list[_Segment]:
    """Split SDC text into commands and full-line comments, with their lines."""
    found: list[_Segment] = []
    index = 0
    while index < len(text):
        char = text[index]
        if char in " \t\r\n;":
            index += 1
            continue
        line = text.count("\n", 0, index) + 1
        if char == "#":
            end = _read_comment(text, index)
            found.append(_Segment("", line, text[index + 1 : end].strip(), True))
            index = end
            continue
        command, comment, index, balanced = _scan_command(text, index)
        found.append(_Segment(command.strip(), line, comment, False, balanced))
    return found


def _words(text: str) -> tuple[str, ...]:
    """Split a command into words at whitespace outside braces, brackets and quotes."""
    words: list[str] = []
    current: list[str] = []
    closers: list[str] = []
    quoted = False
    for char in text:
        if char in " \t\r\n" and not closers and not quoted:
            if current:
                words.append("".join(current))
                current = []
            continue
        if char == '"' and not closers:
            quoted = not quoted
        elif not quoted and char in _OPENERS:
            closers.append(_OPENERS[char])
        elif not quoted and closers and char == closers[-1]:
            closers.pop()
        current.append(char)
    if current:
        words.append("".join(current))
    return tuple(words)


def _unwrap(word: str) -> str:
    """Remove one pair of outer braces or double quotes."""
    if len(word) >= 2 and (word[0], word[-1]) in (("{", "}"), ('"', '"')):
        return word[1:-1]
    return word


def _objects(word: str) -> tuple[str, ...]:
    """Return the object names a word stands for.

    ``[get_ports {a b}]`` gives ``a`` and ``b`` (options such as ``-quiet``
    dropped); ``[all_inputs]`` and ``[all_outputs]`` give ``*``; a braced list
    gives its items; any other word is itself.
    """
    if word.startswith("[") and word.endswith("]"):
        inner = _words(word[1:-1])
        if inner and inner[0] in ("all_inputs", "all_outputs"):
            return ("*",)
        items = (item for part in inner[1:] if not part.startswith("-") for item in _split(part))
        return tuple(items)
    return _split(word)


def _split(word: str) -> tuple[str, ...]:
    """Split a braced or quoted list into its items; a plain word is one item."""
    return tuple(_unwrap(word).split())


def _number(word: str | None) -> float | None:
    """Parse a number, or return None."""
    try:
        return float(word) if word is not None else None
    except ValueError:
        return None


def _options(words: tuple[str, ...]) -> tuple[dict[str, str], list[str]]:
    """Separate a command's valued options from its positional words (flags are dropped)."""
    options: dict[str, str] = {}
    positional: list[str] = []
    index = 0
    while index < len(words):
        word = words[index]
        if word in _VALUED and index + 1 < len(words):
            options[word] = words[index + 1]
            index += 2
            continue
        if not (word.startswith("-") and _number(word) is None):
            positional.append(word)
        index += 1
    return options, positional


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------


def _clock(command: Command) -> tuple[Clock, list[str]]:
    """Read a ``create_clock`` command and its problems."""
    options, positional = _options(command.words)
    ports = tuple(name for word in positional for name in _objects(word))
    named = options.get("-name")
    name = _unwrap(named) if named is not None else (ports[0] if ports else None)
    period = _number(options.get("-period"))
    problems = []
    if name is None:
        problems.append(f"line {command.line}: create_clock has no -name and no source port")
    elif period is None:
        problems.append(f"line {command.line}: create_clock {name} has no numeric -period")
    return Clock(name, period, ports, command.line), problems


def _delay(command: Command) -> Delay:
    """Read a ``set_input_delay`` or ``set_output_delay`` command."""
    options, positional = _options(command.words)
    clock = options.get("-clock")
    clocks = _objects(clock) if clock is not None else ()
    value = next((v for v in map(_number, positional) if v is not None), None)
    ports = tuple(name for word in positional if _number(word) is None for name in _objects(word))
    return Delay(_DELAYS[command.name], clocks[0] if clocks else None, value, ports, command.line)


def _justification(comment: str) -> tuple[str, tuple[str, ...]]:
    """Return the reason and the waiver IDs a comment gives."""
    reason = _REASON.search(comment)
    return (reason.group(1).strip() if reason else ""), tuple(_WAIVER.findall(comment))


def _exception(command: Command) -> PathException:
    """Read a path exception and its justification (inline comment first, then above)."""
    inline, above = _justification(command.comment), _justification(command.above)
    reason = inline[0] or above[0]
    waivers = tuple(dict.fromkeys((*inline[1], *above[1])))
    return PathException(command.name, command.line, reason, waivers)


def _groups(command: Command) -> ClockGroups:
    """Read the ``-group`` lists of a ``set_clock_groups`` command."""
    words = command.words
    groups = tuple(
        _objects(words[index + 1]) for index, word in enumerate(words[:-1]) if word == "-group"
    )
    return ClockGroups(groups, command.line)


def _commands(text: str) -> tuple[tuple[Command, ...], list[str]]:
    """Return the commands of a file (with the comment directly above each) and lex problems."""
    commands: list[Command] = []
    problems: list[str] = []
    previous: _Segment | None = None
    for segment in _segments(text):
        if not segment.is_comment:
            above = previous.comment if previous and previous.is_comment else ""
            touching = previous is not None and previous.line == segment.line - 1
            words = _words(segment.text)
            commands.append(
                Command(
                    words[0],
                    words[1:],
                    segment.line,
                    segment.text,
                    segment.comment,
                    above if touching else "",
                )
            )
            if not segment.balanced:
                problems.append(f"line {segment.line}: unbalanced brackets or braces")
        previous = segment
    return tuple(commands), problems


def parse(text: str) -> Sdc:
    """Parse an SDC file.

    Args:
        text: The file's text.

    Returns:
        The commands, clocks, I/O delays, path exceptions, clock groups and
        problems; never raises.
    """
    commands, problems = _commands(text)
    clocks: list[Clock] = []
    for command in (c for c in commands if c.name == "create_clock"):
        clock, found = _clock(command)
        clocks.append(clock)
        problems += found
    return Sdc(
        commands,
        tuple(clocks),
        tuple(_delay(c) for c in commands if c.name in _DELAYS),
        tuple(_exception(c) for c in commands if c.name in EXCEPTIONS),
        tuple(_groups(c) for c in commands if c.name == "set_clock_groups"),
        tuple(sorted(problems, key=_line_of)),
    )


def _line_of(problem: str) -> int:
    """Return the line number a ``line N: ...`` problem names."""
    return int(problem.split(":", 1)[0].removeprefix("line "))


# --------------------------------------------------------------------------
# Queries
# --------------------------------------------------------------------------


def period_ns(mhz: float) -> float:
    """Return the clock period in ns of a frequency in MHz.

    Args:
        mhz: Frequency in MHz (> 0).

    Returns:
        ``1000 / mhz``.
    """
    return 1000.0 / mhz


def clock_problems(found: Sdc, wanted: Mapping[str, float]) -> tuple[str, ...]:
    """Check the clocks an SDC file must define against the Clock table.

    Args:
        found: The parsed file.
        wanted: Clock name to frequency in MHz (Clock-table rows).

    Returns:
        One message per clock that has no ``create_clock -name <Clock>`` or
        whose ``-period`` differs from ``1000 / MHz`` by more than 0.5 %. The
        last ``create_clock`` of a name counts (a later one replaces it, as in
        Tcl).
    """
    by_name = {clock.name: clock for clock in found.clocks}
    problems: list[str] = []
    for name, mhz in wanted.items():
        clock = by_name.get(name)
        expected = period_ns(mhz)
        if clock is None:
            problems.append(f"{name} ({mhz:g} MHz) has no create_clock -name {name}")
        elif clock.period is None:
            problems.append(f"{name}: create_clock has no numeric -period")
        elif abs(clock.period - expected) > PERIOD_TOLERANCE * expected:
            problems.append(
                f"{name}: -period {clock.period:g} ns but the Clock table's {mhz:g} MHz needs "
                f"{expected:.4g} ns (±0.5 %)"
            )
    return tuple(problems)


def unknown_clocks(found: Sdc, names: Iterable[str]) -> tuple[str, ...]:
    """Return the clocks an SDC file creates that are not in a list of names.

    Args:
        found: The parsed file.
        names: Known clock names (the Clock table's).

    Returns:
        The unknown clock names, in file order, without duplicates.
    """
    known = set(names)
    created = (clock.name for clock in found.clocks if clock.name is not None)
    return tuple(dict.fromkeys(name for name in created if name not in known))


def unjustified(found: Sdc) -> tuple[str, ...]:
    """Return the path exceptions that give no reason and cite no waiver.

    Args:
        found: The parsed file.

    Returns:
        ``line N: <command> has no '# reason: ...' or '# WAIV-NNN' comment``
        per exception.
    """
    return tuple(
        f"line {e.line}: {e.command} has no '# reason: ...' or '# WAIV-NNN' comment"
        for e in found.exceptions
        if not e.justified
    )


def port_matches(pattern: str, port: str) -> bool:
    """Tell whether a ``get_ports`` pattern covers a top-level port.

    A trailing bit index or range (``ui_in[*]``, ``ui_in[3]``) is dropped, so a
    pattern on any bit covers the whole bus; the rest is a glob.

    Args:
        pattern: A port pattern from an SDC command.
        port: A port name of the top module.

    Returns:
        Whether the pattern names the port.
    """
    return fnmatch.fnmatchcase(port, _INDEX.sub("", pattern))


def covered(found: Sdc, kind: str) -> tuple[str, ...]:
    """Return the port patterns with an I/O delay of a kind.

    Args:
        found: The parsed file.
        kind: ``input`` or ``output``.

    Returns:
        The patterns, in file order, without duplicates.
    """
    return tuple(dict.fromkeys(p for d in found.delays if d.kind == kind for p in d.ports))


def clock_ports(found: Sdc) -> tuple[str, ...]:
    """Return the source objects of every ``create_clock`` (the clock ports).

    Args:
        found: The parsed file.

    Returns:
        The objects, in file order, without duplicates.
    """
    return tuple(dict.fromkeys(port for clock in found.clocks for port in clock.ports))
