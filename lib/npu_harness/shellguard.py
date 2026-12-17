r"""Heuristic analysis of Bash commands for the PreToolUse guard.

The Write/Edit guard cannot see files that Bash changes, so ``npu-guard
--hook`` also inspects ``Bash`` tool calls. :func:`analyse` is pure (no file
system access) and returns a :class:`ShellIntent`:

* ``writes``: paths the command may create, overwrite, move or delete, already
  joined with any directory the command ``cd``\ s into first;
* ``opaque``: program text the guard cannot follow (interpreter code, scripts,
  ``xargs`` input, paths built from unknown variables). The caller refuses the
  command when that text names a protected or frozen path;
* ``approvals``: commands a human must approve: ``npu-gate record``,
  ``npu-state eco open|close``, ``npu-state set`` and ``npu-state init
  --force``, however they are started.

How it works:

1. :func:`lex` tokenises like Bash: quotes, escapes, ``$'...'``, comments,
   operators, redirections with fd prefixes, here-documents (their bodies are
   data, not commands) and here-strings. Command substitutions ``$(...)``,
   backticks and process substitutions are collected and analysed as
   commands of their own, also inside double quotes and unquoted
   here-documents.
2. Simple commands are analysed in order. ``NAME=value``, ``export`` and
   ``declare`` set variables; ``$NAME``, ``${NAME}``, ``$PWD`` and ``$HOME``
   expand; ``cd``, ``pushd`` and ``popd`` move the working directory.
3. Wrappers are unwrapped (``sudo``, ``doas``, ``env`` with ``-C``/``-S``,
   ``timeout``, ``nice``, ``ionice``, ``nohup``, ``command``, ``exec``,
   ``time``, ``stdbuf``, ``xargs``, ``chronic``, ``setsid``, ``unbuffer``,
   ``flock``, ``watch``, ``su -c``, ``runuser``, ``script -c``, ``busybox``
   and shell keywords such as ``if`` or ``!``). ``bash|sh|zsh -c`` (any option
   cluster holding ``c``, such as ``-lc``), shells reading a here-document and
   ``eval`` are analysed recursively.
4. Each command maps to its effect: redirections; ``rm``, ``mv``, ``ln``,
   ``tee``, ``touch``, ``chmod``, editors and similar (every operand); ``cp``,
   ``install``, ``rsync`` and ``scp`` (destination only); ``sed -i`` and
   ``--in-place``, ``perl -i``, ``ruby -i``, ``awk -i inplace``; ``dd of=``,
   ``sort -o``, ``curl -o|-O``, ``wget``, ``tar`` extraction, ``unzip``,
   ``patch``, compressors; ``find -delete|-exec|-execdir|-fprint``;
   ``git checkout|restore|reset --hard|clean|stash|rm|mv|apply``.

Remaining limits (it is a guard rail, not a sandbox; the ``frozen_intact``
gate check catches what slips through): programs and scripts are judged only
by the paths their text names, so a path assembled at run time
(``os.path.join('docs', 'requirements')``) is missed and a program that only
*reads* a frozen file is refused; variables set by ``read`` or loops, and
``cd -``, are not followed; a bare ``.`` inside program text is not taken as
the project root; ``git switch|merge|pull|rebase`` and branch checkouts that
rewrite frozen files are allowed; aliases and shell functions are not
expanded.
"""

from __future__ import annotations

import codecs
import posixpath
import re
import warnings
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType

#: Deepest nesting of ``bash -c``/``eval``/substitutions that is analysed.
MAX_DEPTH = 8

_BLANKS = " \t\r"
_SEPARATORS = ("&&", "||", ";;&", ";;", ";&", "|&", ";", "|", "&", "(", ")")
_REDIRECTS = ("&>>", "&>", "<<<", "<<-", "<<", "<>", ">>", ">|", ">&", "<&", ">", "<")
_FD_PREFIX = re.compile(r"^(?:\d+|\{[A-Za-z_]\w*\})$")
_VARIABLE = re.compile(r"\$(?:\{([A-Za-z_]\w*)\}|([A-Za-z_]\w*))")
_ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)\+?=(.*)$", re.DOTALL)
_PYTHON = re.compile(r"^(?:python|pypy)(?:\d+(?:\.\d+)*)?$")
_LUA = re.compile(r"^lua(?:jit|\d+(?:\.\d+)*)?$")
_SED_WRITE = re.compile(r"(?:^|[;{}\n/])\s*(?:\$|\d+)?(?:,\s*(?:\$|\d+))?\s*[wW]\s*\S")
_AWK_WRITE = re.compile(r">|\||\bsystem\s*\(")


# ---------------------------------------------------------------- data types


@dataclass(frozen=True)
class Token:
    """One lexical token of a Bash command.

    Attributes:
        kind: ``"word"``, ``"op"`` (a separator such as ``;`` or a newline) or
            ``"redir"`` (a redirection operator such as ``>>``).
        text: The word after quote removal, or the operator.
        body: For the word after ``<<``/``<<-``/``<<<``: the here-document or
            here-string text fed to the command's standard input.
    """

    kind: str
    text: str
    body: str | None = None


@dataclass(frozen=True)
class Lexed:
    """Result of :func:`lex`.

    Attributes:
        tokens: Words, separators and redirection operators in order.
        substitutions: Bodies of ``$(...)``, backtick and process
            substitutions, outermost first, in order of appearance.
        balanced: False when a quote or substitution is never closed.
    """

    tokens: tuple[Token, ...]
    substitutions: tuple[str, ...]
    balanced: bool


@dataclass(frozen=True)
class Opaque:
    """Program text the analyser cannot follow.

    Attributes:
        label: What it is, for messages (``"a python3 program"``).
        text: The text to search for protected or frozen paths.
        cwd: Working directory relative to the shell's start directory
            (``""`` when unchanged).
    """

    label: str
    text: str
    cwd: str


@dataclass(frozen=True)
class ShellIntent:
    """What a Bash command may do that the guard cares about.

    Attributes:
        writes: Paths the command may write, move or delete.
        approvals: Why a human should approve the command.
        opaque: Program text that must not name a protected or frozen path.
    """

    writes: tuple[str, ...]
    approvals: tuple[str, ...]
    opaque: tuple[Opaque, ...] = ()


# --------------------------------------------------------------------- lexer


def _read_single(text: str, start: int) -> tuple[str, int, bool]:
    """Read a single-quoted string; ``start`` is just after the quote."""
    end = text.find("'", start)
    if end < 0:
        return text[start:], len(text), False
    return text[start:end], end + 1, True


def _read_ansi(text: str, start: int) -> tuple[str, int, bool]:
    """Read and decode ``$'...'``; ``start`` is just after the quote."""
    index = start
    while index < len(text) and text[index] != "'":
        index += 2 if text[index] == "\\" else 1
    raw = text[start:index]
    try:
        # Unknown escapes such as "\}" raise a DeprecationWarning that would reach
        # the hook's stderr on every call; the decoded value is still usable.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            value = codecs.decode(raw.replace("\\'", "'"), "unicode_escape")
    except (UnicodeDecodeError, UnicodeEncodeError):
        value = raw
    return value, min(index + 1, len(text)), index < len(text)


def _read_backtick(text: str, start: int) -> tuple[str, int, bool]:
    """Read a backtick substitution; ``start`` is just after the backtick."""
    index = start
    while index < len(text) and text[index] != "`":
        index += 2 if text[index] == "\\" else 1
    if index >= len(text):
        return text[start:], len(text), False
    return text[start:index], index + 1, True


def _read_balanced(text: str, start: int) -> tuple[str, int, bool]:
    """Read up to the parenthesis closing ``$(`` or ``<(``; quotes are skipped."""
    depth = 1
    index = start
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == "'":
            _, index, closed = _read_single(text, index + 1)
        elif char == '"':
            _, index, closed = _read_double(text, index + 1, [])
        else:
            closed = True
            depth += char == "("
            depth -= char == ")"
            index += 1
            if depth == 0:
                return text[start : index - 1], index, True
        if not closed:
            break
    return text[start:], len(text), False


def _read_double(text: str, start: int, subs: list[str]) -> tuple[str, int, bool]:
    """Read a double-quoted string, collecting substitutions into ``subs``."""
    out: list[str] = []
    index = start
    while index < len(text):
        char = text[index]
        if char == '"':
            return "".join(out), index + 1, True
        if char == "\\" and index + 1 < len(text):
            following = text[index + 1]
            out.append("" if following == "\n" else following if following in '$`"\\' else "\\")
            index += 2 if following in '$`"\\\n' else 1
        elif text.startswith("$(", index) or char == "`":
            reader = _read_backtick if char == "`" else _read_balanced
            inner, end, closed = reader(text, index + (1 if char == "`" else 2))
            if not closed:
                return "".join(out) + text[index:], len(text), False
            subs.append(inner)
            out.append(text[index:end])
            index = end
        else:
            out.append(char)
            index += 1
    return "".join(out), len(text), False


def _body_substitutions(body: str) -> list[str]:
    """Return the substitutions Bash runs inside an unquoted here-document."""
    subs: list[str] = []
    _read_double(body.replace('"', " ") + '"', 0, subs)
    return subs


def _read_heredocs(
    text: str, start: int, delimiters: Iterable[tuple[str, bool]]
) -> tuple[int, list[str]]:
    """Read here-document bodies that start at ``start``, one per delimiter."""
    bodies: list[str] = []
    index = start
    for delimiter, strip_tabs in delimiters:
        lines: list[str] = []
        while index < len(text):
            newline = text.find("\n", index)
            end = len(text) if newline < 0 else newline
            line = text[index:end]
            index = end + 1
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                break
            lines.append(line + ("\n" if newline >= 0 else ""))
        bodies.append("".join(lines))
    return min(index, len(text)), bodies


def lex(text: str) -> Lexed:
    """Tokenise a Bash command.

    Args:
        text: Command text.

    Returns:
        The tokens, the substitution bodies found, and whether every quote and
        substitution was closed.
    """
    tokens: list[Token] = []
    subs: list[str] = []
    word: list[str] = []
    started = quoted = False
    operand: str | None = None
    pending: list[tuple[str, bool, int, bool]] = []
    balanced = True

    def end_word() -> None:
        nonlocal started, quoted, operand
        if not started:
            return
        value = "".join(word)
        if operand in ("<<", "<<-"):
            pending.append((value, operand == "<<-", len(tokens), quoted))
        tokens.append(Token("word", value, value if operand == "<<<" else None))
        word.clear()
        started = quoted = False
        operand = None

    def flush_heredocs(index: int) -> int:
        index, bodies = _read_heredocs(text, index, [(d, s) for d, s, _, _ in pending])
        for (delimiter, _, position, was_quoted), body in zip(pending, bodies, strict=True):
            tokens[position] = Token("word", delimiter, body)
            subs.extend([] if was_quoted else _body_substitutions(body))
        pending.clear()
        return index

    index = 0
    while index < len(text):
        char = text[index]
        if char == "\\":
            if text.startswith("\n", index + 1):
                index += 2
                continue
            word.append(text[index + 1 : index + 2] or "\\")
            started = quoted = True
            index += 2
        elif char in _BLANKS:
            end_word()
            index += 1
        elif char == "#" and not started:
            newline = text.find("\n", index)
            index = len(text) if newline < 0 else newline
        elif char == "\n":
            end_word()
            tokens.append(Token("op", "\n"))
            index = flush_heredocs(index + 1) if pending else index + 1
        elif text.startswith(("<(", ">("), index) and not started:
            inner, end, closed = _read_balanced(text, index + 2)
            subs.append(inner)
            balanced &= closed
            word.append(text[index:end])
            started = True
            index = end
        elif char in "<>" or text.startswith("&>", index):
            if started and _FD_PREFIX.match("".join(word)) and not quoted:
                word.clear()
                started = False
            end_word()
            operator = next(op for op in _REDIRECTS if text.startswith(op, index))
            tokens.append(Token("redir", operator))
            operand = operator
            index += len(operator)
        elif char in ";&|()":
            end_word()
            operator = next(op for op in _SEPARATORS if text.startswith(op, index))
            tokens.append(Token("op", operator))
            index += len(operator)
        elif text.startswith("$(", index) or char == "`":
            reader = _read_backtick if char == "`" else _read_balanced
            inner, end, closed = reader(text, index + (1 if char == "`" else 2))
            subs.append(inner)
            balanced &= closed
            word.append(text[index:end])
            started = True
            index = end
        elif text.startswith("${", index):
            close = text.find("}", index)
            end = len(text) if close < 0 else close + 1
            word.append(text[index:end])
            started = True
            index = end
        elif char in "'\"" or text.startswith("$'", index):
            if char == "$":
                value, index, closed = _read_ansi(text, index + 2)
            elif char == "'":
                value, index, closed = _read_single(text, index + 1)
            else:
                value, index, closed = _read_double(text, index + 1, subs)
            word.append(value)
            balanced &= closed
            started = quoted = True
        else:
            word.append(char)
            started = True
            index += 1
    end_word()
    if pending:
        flush_heredocs(len(text))
    return Lexed(tuple(tokens), tuple(subs), balanced)


def split_commands(tokens: Iterable[Token]) -> tuple[tuple[Token, ...], ...]:
    """Split tokens into simple commands, keeping redirections inside them.

    Args:
        tokens: Output of :func:`lex`.

    Returns:
        Non-empty simple commands in order.
    """
    commands: list[tuple[Token, ...]] = []
    current: list[Token] = []
    for token in tokens:
        if token.kind == "op":
            commands.extend([tuple(current)] if current else [])
            current = []
        else:
            current.append(token)
    commands.extend([tuple(current)] if current else [])
    return tuple(commands)


# ----------------------------------------------------------- small helpers


@dataclass(frozen=True)
class _Env:
    """Shell state threaded through a command list.

    Attributes:
        variables: Variables with a known value.
        cwd: Working directory relative to the start directory.
        stack: ``pushd`` directory stack.
    """

    variables: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    cwd: str = ""
    stack: tuple[str, ...] = ()


@dataclass(frozen=True)
class _Effect:
    """What one simple command does, before joining with the working directory.

    Attributes:
        targets: Paths it may write.
        opaque: ``(label, text)`` pairs of program text it runs.
        approvals: Reasons a human must approve it.
        inner: Command strings it runs through a shell.
        commands: Word lists it runs directly (``find -exec``).
    """

    targets: tuple[str, ...] = ()
    opaque: tuple[tuple[str, str], ...] = ()
    approvals: tuple[str, ...] = ()
    inner: tuple[str, ...] = ()
    commands: tuple[tuple[str, ...], ...] = ()


_NOTHING = _Effect()


def _join(cwd: str, path: str) -> str:
    """Join a path with a relative working directory (lexically, keeping ``..``)."""
    if not cwd or not path or path.startswith(("/", "~")):
        return path
    parts = [part for part in f"{cwd}/{path}".split("/") if part not in ("", ".")]
    return ("/" if cwd.startswith("/") else "") + "/".join(parts) or "."


def _expand(word: str, env: _Env) -> str:
    """Expand ``$NAME`` and ``${NAME}`` when the value is known."""

    def value(match: re.Match[str]) -> str:
        name = match.group(1) or match.group(2)
        known = {"PWD": ".", "HOME": "~"}.get(name, env.variables.get(name))
        return match.group(0) if known is None else known

    return _VARIABLE.sub(value, word) if "$" in word else word


def _unresolved(word: str) -> bool:
    """Return True when a word still holds a variable or substitution."""
    return "$" in word or "`" in word


def _options(
    args: tuple[str, ...],
    takes: str = "",
    long_takes: frozenset[str] = frozenset(),
    optional: str = "",
    stop: bool = False,
) -> tuple[tuple[tuple[str, str | None], ...], tuple[str, ...]]:
    """Parse getopt-style options.

    Args:
        args: Arguments after the command name.
        takes: Short options that take a value (attached or the next word).
        long_takes: Long options that take a value (``=value`` or next word).
        optional: Short options whose value, if any, is attached.
        stop: Stop at the first operand (the rest are operands), as wrappers do.

    Returns:
        ``(name, value)`` pairs and the operands in order.
    """
    options: list[tuple[str, str | None]] = []
    operands: list[str] = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            operands.extend(args[index + 1 :])
            break
        if arg.startswith("--"):
            name, equals, value = arg.partition("=")
            if not equals and name in long_takes and index + 1 < len(args):
                index += 1
                value, equals = args[index], "="
            options.append((name, value if equals else None))
        elif arg.startswith("-") and len(arg) > 1:
            for position in range(1, len(arg)):
                letter, rest = arg[position], arg[position + 1 :]
                if letter in optional:
                    options.append(("-" + letter, rest))
                    break
                if letter in takes:
                    if not rest and index + 1 < len(args):
                        index += 1
                        rest = args[index]
                    options.append(("-" + letter, rest))
                    break
                options.append(("-" + letter, None))
        elif stop:
            operands.extend(args[index:])
            break
        else:
            operands.append(arg)
        index += 1
    return tuple(options), tuple(operands)


def _values(options: Iterable[tuple[str, str | None]], *names: str) -> tuple[str, ...]:
    """Return the values given for any of the option names."""
    return tuple(value for name, value in options if name in names and value)


def _names(options: Iterable[tuple[str, str | None]]) -> frozenset[str]:
    """Return the option names that were given."""
    return frozenset(name for name, _ in options)


def _article(name: str) -> str:
    """Return ``a NAME`` or ``an NAME``."""
    return f"{'an' if name[:1] in 'aeiou' else 'a'} {name}"


def _url_name(url: str) -> str:
    """Return the file name a downloader saves a URL under."""
    path = url.split("://", 1)[-1].partition("/")[2]
    return posixpath.basename(path.split("?")[0].split("#")[0]) or "index.html"


# --------------------------------------------------------------- approvals

_GATE_RECORD = "npu-gate record changes a gate decision; the user must approve it"
_ECO = "npu-state eco {action} changes what is frozen; the user must approve it"
_INIT_FORCE = "npu-state init --force overwrites the project state; the user must approve it"
_SET = "npu-state set changes the project's fixed choices (PDK, pilot); the user must approve it"
_AS_OF = (
    "npu-state {command} changes a stage's as-of date, the cutoff its sources are judged by; "
    "the user must approve it"
)
_NPU_MODULES = MappingProxyType(
    {"npu_harness.cli_gate": "npu-gate", "npu_harness.cli_state": "npu-state"}
)
# A stage date as `npu-state as-of STAGE DATE` takes it: YYYY-MM-DD or `today`.
_DATE_WORD = re.compile(r"\d{4}-\d{2}-\d{2}|today")


def _has_option(args: tuple[str, ...], option: str) -> bool:
    """Tell whether ``args`` give ``option``, as argparse would read it.

    argparse accepts any unique prefix of a long option (``--forc`` for
    ``--force``) and an ``=value`` suffix, so a guard that only looks for the
    full spelling can be walked around. A prefix of at least three characters
    (``--`` and one letter) counts; an ambiguous prefix makes argparse refuse
    the command, so treating it as the option is safe.

    Args:
        args: The command's arguments.
        option: The full long option, for example ``--force``.

    Returns:
        True when any argument names ``option`` or a prefix of it.
    """
    return any(
        len(word) >= 3 and option.startswith(word)
        for word in (arg.split("=", 1)[0] for arg in args)
        if word.startswith("--")
    )


def _npu_approval(name: str, args: tuple[str, ...]) -> tuple[str, ...]:
    """Return why an npu command needs a human."""
    if name == "npu-gate" and args[:1] == ("record",):
        return (_GATE_RECORD,)
    if name == "npu-state" and args[:1] == ("eco",) and args[1:2] in (("open",), ("close",)):
        return (_ECO.format(action=args[1]),)
    if name == "npu-state" and args[:1] == ("init",) and _has_option(args, "--force"):
        return (_INIT_FORCE,)
    if name == "npu-state" and args[:1] == ("set",):
        return (_SET,)
    if name == "npu-state" and args[:1] == ("as-of",):
        # Showing the dates is free; recording or clearing one needs a human.
        changes = _has_option(args, "--clear") or any(_DATE_WORD.fullmatch(a) for a in args)
        return (_AS_OF.format(command="as-of"),) if changes else ()
    if name == "npu-state" and args[:1] == ("begin",) and _has_option(args, "--as-of"):
        return (_AS_OF.format(command="begin --as-of"),)
    return ()


def _arg(word: str) -> re.Pattern[str]:
    """Match ``word`` as a separate argument in shell or program text."""
    return re.compile(rf"(?:^|[\s'\"\[,(]){re.escape(word)}(?=$|[\s'\"\],)])")


_TEXT_APPROVALS: tuple[tuple[re.Pattern[str], tuple[re.Pattern[str], ...], str], ...] = (
    (re.compile(r"npu-gate|cli_gate"), (_arg("record"),), _GATE_RECORD),
    (re.compile(r"npu-state|cli_state"), (_arg("eco"), _arg("open")), _ECO.format(action="open")),
    (re.compile(r"npu-state|cli_state"), (_arg("eco"), _arg("close")), _ECO.format(action="close")),
    (re.compile(r"npu-state|cli_state"), (_arg("init"), _arg("--force")), _INIT_FORCE),
    (re.compile(r"npu-state|cli_state"), (_arg("set"),), _SET),
    (
        re.compile(r"npu-state|cli_state"),
        (
            _arg("as-of"),
            # a date, `today` or --clear (any prefix argparse accepts) as its own word
            re.compile(
                r"(?:^|[\s'\"\[,(])(?:\d{4}-\d{2}-\d{2}|today|--c(?:l(?:e(?:a(?:r)?)?)?)?)"
                r"(?=$|[\s'\"\],)])"
            ),
        ),
        _AS_OF.format(command="as-of"),
    ),
    (
        re.compile(r"npu-state|cli_state"),
        (
            _arg("begin"),
            # --as-of, or any prefix of it argparse accepts, with or without =value
            re.compile(r"(?:^|[\s'\"\[,(])--a(?:s(?:-(?:o(?:f)?)?)?)?(?=$|[\s'\"\],)=])"),
        ),
        _AS_OF.format(command="begin --as-of"),
    ),
)


def text_approvals(text: str) -> tuple[str, ...]:
    """Return approvals for program text that may run an npu command.

    Args:
        text: Program or command text that the analyser cannot follow.

    Returns:
        Approval reasons for every gated npu action the text mentions.
    """
    return tuple(
        reason
        for tool, words, reason in _TEXT_APPROVALS
        if tool.search(text) and all(pattern.search(text) for pattern in words)
    )


# --------------------------------------------------------------- wrappers


@dataclass(frozen=True)
class _Unwrapped:
    """A command with its wrappers removed.

    Attributes:
        words: The wrapped command and its arguments.
        chdir: Directory the wrapper runs it in (``env -C``).
        targets: Files the wrappers themselves write (``time -o``).
        inner: Command strings the wrappers run through a shell.
        via_xargs: True when ``xargs`` adds operands from its input.
    """

    words: tuple[str, ...]
    chdir: str = ""
    targets: tuple[str, ...] = ()
    inner: tuple[str, ...] = ()
    via_xargs: bool = False


@dataclass(frozen=True)
class _Wrapper:
    """How to skip a wrapper's own options.

    Attributes:
        takes: Short options that take a value.
        long_takes: Long options that take a value.
        skip: Operands to skip before the wrapped command.
        optional: Short options with an optional attached value.
    """

    takes: str = ""
    long_takes: frozenset[str] = frozenset()
    skip: int = 0
    optional: str = ""


_WRAPPERS: Mapping[str, _Wrapper] = MappingProxyType(
    {
        "sudo": _Wrapper(
            "ugphCDrtUT",
            frozenset({"--user", "--group", "--host", "--prompt", "--chdir", "--role", "--type"}),
        ),
        "doas": _Wrapper("uC"),
        "env": _Wrapper("uCS", frozenset({"--unset", "--chdir", "--split-string"})),
        "timeout": _Wrapper("sk", frozenset({"--signal", "--kill-after"}), skip=1),
        "nice": _Wrapper("n", frozenset({"--adjustment"})),
        "ionice": _Wrapper("cnp", frozenset({"--class", "--classdata", "--pid"})),
        "exec": _Wrapper("a"),
        "time": _Wrapper("of", frozenset({"--output", "--format"})),
        "stdbuf": _Wrapper("ioe", frozenset({"--input", "--output", "--error"})),
        "xargs": _Wrapper(
            "adEILnPs",
            frozenset({"--arg-file", "--delimiter", "--replace", "--max-args", "--max-procs"}),
            optional="ile",
        ),
        "flock": _Wrapper("wEc", frozenset({"--timeout", "--conflict-exit-code", "--command"})),
        "watch": _Wrapper("nd", frozenset({"--interval"})),
        **{name: _Wrapper() for name in ("nohup", "command", "builtin", "chronic", "unbuffer")},
        **{name: _Wrapper() for name in ("setsid", "busybox", "nocache", "caffeinate")},
    }
)
_KEYWORDS = frozenset({"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!"})
_KEYWORDS = _KEYWORDS | {"{", "}", "esac", "coproc", "function"}
_RUN_AS = frozenset({"su", "runuser", "script"})


def _run_as(name: str, args: tuple[str, ...]) -> _Unwrapped:
    """Unwrap ``su``/``runuser``/``script``: their ``-c`` string or ``--`` command."""
    takes = "cuglsPfEIOBTm" if name == "script" else "cugsw"
    options, operands = _options(args, takes, frozenset({"--command", "--user", "--group"}))
    commands = _values(options, "-c", "--command")
    if commands:
        return _Unwrapped((), inner=commands)
    return _Unwrapped(operands if name == "runuser" else ())


def _unwrap(words: tuple[str, ...]) -> _Unwrapped:
    """Remove leading assignments, keywords and wrapper commands."""
    chdir = ""
    targets: tuple[str, ...] = ()
    via_xargs = False
    while words:
        name, args = posixpath.basename(words[0]), words[1:]
        if _ASSIGNMENT.match(words[0]) or words[0] in _KEYWORDS:
            words = args
            continue
        if name in _RUN_AS:
            found = _run_as(name, args)
            return replace(found, chdir=chdir, targets=targets)
        spec = _WRAPPERS.get(name)
        if spec is None:
            break
        options, rest = _options(args, spec.takes, spec.long_takes, spec.optional, stop=True)
        if name == "command" and _names(options) & {"-v", "-V"}:
            return _Unwrapped((), chdir, targets)
        if name == "sudo" and _names(options) & {"-e", "--edit"}:
            return _Unwrapped(("sudoedit", *rest), chdir, targets)
        if name == "flock":
            late, command = _options(rest[1:], "c", frozenset({"--command"}), stop=True)
            inner = _values(options + late, "-c", "--command") or (" ".join(command),)
            return _Unwrapped((), chdir, targets + rest[:1], inner, via_xargs)
        if name == "watch":
            return _Unwrapped((), chdir, targets, (" ".join(rest),), via_xargs)
        split = _values(options, "-S", "--split-string")
        folders = _values(options, "-C", "--chdir")
        chdir = _join(chdir, folders[-1]) if folders else chdir
        targets += _values(options, "-o", "--output") if name == "time" else ()
        via_xargs |= name == "xargs"
        words = (
            tuple(t.text for t in lex(split[0]).tokens if t.kind == "word") + rest
            if split
            else rest[spec.skip :]
        )
    return _Unwrapped(words, chdir, targets, (), via_xargs)


# ---------------------------------------------------------- command effects

_EVERY_OPERAND = frozenset(
    {
        *("rm", "rmdir", "unlink", "truncate", "tee", "touch", "chmod", "chown", "chgrp"),
        *("chattr", "setfacl", "shred", "wipe", "srm", "mkdir", "mkfifo", "mknod", "mv", "ln"),
        *("link", "sponge", "sudoedit", "vi", "vim", "nvim", "ex", "ed", "nano"),
        *("pico", "emacs", "joe", "micro", "mcedit"),
    }
)
_DESTINATION = MappingProxyType(
    {"cp": "tS", "install": "tSmog", "rsync": "eTfB", "scp": "PioFclSJ"}
)
_COMPRESSORS = frozenset(
    {"gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz", "lzma", "unlzma", "zstd", "unzstd"}
)
_SHELLS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "mksh", "ash", "fish"})
_READ_ONLY = frozenset(
    {
        *("grep", "egrep", "fgrep", "rg", "cat", "ls", "wc", "head", "tail", "echo", "printf"),
        *("file", "stat", "du", "md5sum", "sha1sum", "sha256sum", "diff", "cmp", "basename"),
        *("dirname", "realpath", "readlink", "test", "[", "true", "false", "npu-trace"),
    }
)


def _every_operand(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """Commands that may change every operand (``rm``, ``mv``, ``tee``, editors)."""
    return _Effect(_options(args)[1])


def _destination(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """Copy-like commands: only the destination (or ``-t DIR``) changes."""
    options, operands = _options(args, _DESTINATION[name], frozenset({"--target-directory"}))
    named = _values(options, "-t", "--target-directory")
    if named:
        return _Effect(named)
    if name == "install" and "-d" in _names(options):
        return _Effect(operands)
    if name == "rsync" and "--remove-source-files" in _names(options):
        return _Effect(operands)
    return _Effect(operands[-1:] if len(operands) > 1 else ())


def _sed(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``sed``: files when editing in place; a script with ``w`` is opaque."""
    options, operands = _options(
        args, "efl", frozenset({"--expression", "--file", "--line-length"}), optional="i"
    )
    names = _names(options)
    scripts = _values(options, "-e", "--expression")
    has_script = bool(scripts) or bool(_values(options, "-f", "--file"))
    scripts = scripts if has_script else operands[:1]
    files = operands if has_script else operands[1:]
    in_place = "-i" in names or any(n.startswith("--in-place") for n in names)
    writing = tuple(script for script in scripts if _SED_WRITE.search(script))
    return _Effect(files if in_place else (), tuple(("a sed script", s) for s in writing))


def _awk(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``awk``: files with ``-i inplace``; a program that writes is opaque."""
    options, operands = _options(
        args,
        "fvFeiElo",
        frozenset({"--file", "--assign", "--field-separator", "--source", "--include", "--load"}),
    )
    programs = _values(options, "-e", "--source")
    has_program = bool(programs) or bool(_values(options, "-f", "--file"))
    programs = programs if has_program else operands[:1]
    files = operands if has_program else operands[1:]
    in_place = "inplace" in _values(options, "-i", "--include")
    writing = tuple(program for program in programs if _AWK_WRITE.search(program))
    return _Effect(
        files if in_place else (), tuple((_article(name) + " program", p) for p in writing)
    )


@dataclass(frozen=True)
class _Interpreter:
    """Command-line shape of a scripting language.

    Attributes:
        code: Short options whose value is program text.
        takes: Other short options that take a value.
        optional: Short options with an optional attached value.
        long_code: Long options whose value is program text.
        long_takes: Other long options that take a value.
        in_place: Short option that edits its file operands in place.
        stop: True when option parsing ends after the program text.
    """

    code: str = ""
    takes: str = ""
    optional: str = ""
    long_code: frozenset[str] = frozenset()
    long_takes: frozenset[str] = frozenset()
    in_place: str = ""
    stop: bool = False


_INTERPRETERS: Mapping[str, _Interpreter] = MappingProxyType(
    {
        "python": _Interpreter(code="cm", takes="WXQ", stop=True),
        "perl": _Interpreter(code="eE", takes="MmI", optional="il0xCdDV", in_place="i"),
        "ruby": _Interpreter(code="e", takes="IrEC", optional="iWTKx0F", in_place="i"),
        "node": _Interpreter(
            code="ep",
            takes="r",
            long_code=frozenset({"--eval", "--print"}),
            long_takes=frozenset({"--require", "--import", "--loader", "--input-type"}),
        ),
        "php": _Interpreter(code="rBRFE", takes="fdcz"),
        "lua": _Interpreter(code="e", takes="l"),
        "Rscript": _Interpreter(code="e"),
        "osascript": _Interpreter(code="e"),
        "bun": _Interpreter(code="e", long_code=frozenset({"--eval"})),
        "tclsh": _Interpreter(),
    }
)
_ALIASES = MappingProxyType({"nodejs": "node", "deno": "node", "wish": "tclsh"})


def _interpreter_kind(name: str) -> str | None:
    """Return the :data:`_INTERPRETERS` key for a command name."""
    if _PYTHON.match(name):
        return "python"
    if _LUA.match(name):
        return "lua"
    name = _ALIASES.get(name, name)
    return name if name in _INTERPRETERS else None


def _parse_program(
    spec: _Interpreter, args: tuple[str, ...]
) -> tuple[tuple[str, ...], tuple[str, ...], bool, bool]:
    """Split interpreter arguments into program text, operands and flags.

    Returns:
        ``(code, operands, in_place, is_module)``; ``code`` holds ``-c``/``-e``
        texts (or the module for ``python -m``).
    """
    code: list[str] = []
    operands: list[str] = []
    in_place = module = False
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("--", "-"):
            operands.extend(args[index + (arg == "--") :])
            break
        if arg.startswith("--"):
            name, equals, value = arg.partition("=")
            if name in spec.long_code | spec.long_takes and not equals and index + 1 < len(args):
                index += 1
                value = args[index]
            code.extend([value] if name in spec.long_code else [])
        elif arg.startswith("-") and len(arg) > 1:
            for position in range(1, len(arg)):
                letter, rest = arg[position], arg[position + 1 :]
                in_place |= letter == spec.in_place != ""
                if letter in spec.optional:
                    break
                if letter in spec.code + spec.takes:
                    if not rest and index + 1 < len(args):
                        index += 1
                        rest = args[index]
                    code.extend([rest] if letter in spec.code else [])
                    module |= letter == "m" and spec.stop
                    break
            if code and spec.stop:
                operands.extend(args[index + 1 :])
                break
        elif not code:
            operands.extend(args[index:])
            break
        else:
            operands.append(arg)
        index += 1
    return tuple(code), tuple(operands), in_place, module


def _program(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """Interpreters: program text and its operands are opaque."""
    kind = _interpreter_kind(name) or "tclsh"
    code, operands, in_place, module = _parse_program(_INTERPRETERS[kind], args)
    label = _article(name) + " program"
    if module:
        tool = _NPU_MODULES.get(code[0])
        if tool:
            return _Effect(approvals=_npu_approval(tool, operands))
        return _Effect(opaque=((label, " ".join((*code, *operands))),))
    if not code and operands[:1] != ("-",) and operands:
        tool = posixpath.basename(operands[0])
        if tool.startswith("npu-"):
            return _Effect(approvals=_npu_approval(tool, operands[1:]))
    program = code or (() if operands[:1] not in ((), ("-",)) else (stdin,) if stdin else ())
    if not program and not operands:
        return _NOTHING
    text = " ".join((*program, *(operands[1:] if operands[:1] == ("-",) else operands)))
    return _Effect(operands if in_place else (), ((label, text),), text_approvals(text))


def _shell(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """Shells: ``-c STRING`` and standard-input scripts are analysed as commands."""
    run_string = reads_stdin = False
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("--", "-"):
            index += 1
            break
        if arg in ("--rcfile", "--init-file") or arg[:1] in "-+" and arg[-1:] in "oO":
            index += 2 if arg[1:2] != "-" or arg in ("--rcfile", "--init-file") else 1
            continue
        if not arg.startswith(("-", "+")):
            break
        run_string |= arg[:1] == "-" and arg[1:2] != "-" and "c" in arg
        reads_stdin |= arg[:1] == "-" and arg[1:2] != "-" and "s" in arg
        index += 1
    operands = args[index:]
    if run_string:
        return _Effect(inner=operands[:1])
    if operands and not reads_stdin:
        return _Effect(opaque=((_article(name) + " script", " ".join(operands)),))
    return _Effect(inner=(stdin,) if stdin else ())


def _find(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``find``: start paths for ``-delete`` and writing ``-exec``; ``-fprint`` files."""
    index = 0
    while index < len(args) and (args[index] in ("-H", "-L", "-P") or args[index].startswith("-O")):
        index += 1
    starts: list[str] = []
    while index < len(args) and not args[index].startswith(("-", "(", "!", ")")):
        starts.append(args[index])
        index += 1
    starts = starts or ["."]
    targets: list[str] = []
    commands: list[tuple[str, ...]] = []
    while index < len(args):
        arg = args[index]
        if arg == "-delete":
            targets.extend(starts)
        elif arg in ("-exec", "-execdir", "-ok", "-okdir"):
            end = next((i for i in range(index + 1, len(args)) if args[i] in (";", "+")), None)
            words = args[index + 1 : end] if end is not None else ()
            commands.extend(tuple(w.replace("{}", s) for w in words) for s in starts if words)
            index = len(args) if end is None else end
        elif arg in ("-fprint", "-fprint0", "-fprintf", "-fls"):
            targets.extend(args[index + 1 : index + 2])
            index += 1
        index += 1
    return _Effect(tuple(targets), commands=tuple(commands))


_GIT_TAKES = MappingProxyType(
    {"checkout": "bBU", "restore": "s", "clean": "e", "reset": "", "rm": "", "mv": ""}
)


def _git(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``git``: commands that rewrite the work tree."""
    index = 0
    base = ""
    while index < len(args) and args[index].startswith("-"):
        takes_value = args[index] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace")
        if args[index] in ("-C", "--work-tree") and index + 1 < len(args):
            base = _join(base, args[index + 1])
        index += 2 if takes_value else 1
    if index >= len(args):
        return _NOTHING
    command, rest = args[index], args[index + 1 :]
    options, operands = _options(
        rest, _GIT_TAKES.get(command, ""), frozenset({"--source", "--exclude", "--orphan"})
    )
    names = _names(options)
    if command in ("checkout", "restore", "rm", "mv"):
        targets = operands
    elif command == "reset":
        targets = (".",) if names & {"--hard", "--merge", "--keep"} else ()
    elif command == "clean":
        targets = () if names & {"-n", "--dry-run"} else operands or (".",)
    elif command == "stash":
        reads = {"list", "show", "drop", "clear", "create", "store"}
        targets = () if operands[:1] and operands[0] in reads else (".",)
    elif command in ("apply", "am"):
        checks = {"--check", "--stat", "--numstat", "--summary", "--cached"}
        targets = () if names & checks else (".",)
    else:
        targets = ()
    return _Effect(tuple(_join(base, target) for target in targets))


def _tar(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``tar``: the extraction directory, or the archive it creates."""
    if args and not args[0].startswith("-"):
        args = ("-" + args[0], *args[1:])
    options, _ = _options(
        args, "fCbHKLNTgVIX", frozenset({"--file", "--directory", "--exclude", "--files-from"})
    )
    names = _names(options)
    if names & {"-x", "--extract", "--get"}:
        return _Effect(_values(options, "-C", "--directory") or (".",))
    creates = {"-c", "--create", "-r", "--append", "-u", "--update", "-A", "--delete"}
    files = _values(options, "-f", "--file")
    return _Effect(tuple(f for f in files if f != "-") if names & creates else ())


def _unzip(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``unzip``: the ``-d`` directory or the working directory."""
    options, _ = _options(args, "dxP")
    if _names(options) & {"-l", "-t", "-v", "-Z", "-p", "-z"}:
        return _NOTHING
    return _Effect(_values(options, "-d") or (".",))


def _patch(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``patch``: the named file, ``-o`` output, or the ``-d`` directory."""
    options, operands = _options(
        args, "pdoirBDFVYzg", frozenset({"--directory", "--output", "--input", "--strip"})
    )
    if _names(options) & {"--dry-run", "--check"}:
        return _NOTHING
    output = _values(options, "-o", "--output")
    folder = next(iter(_values(options, "-d", "--directory")), "")
    return _Effect(output or ((_join(folder, operands[0]),) if operands else (folder or ".",)))


_CURL_TAKES = "oDcdHXuAeFTxKbEmrwyYzCUPQt"
_CURL_LONG = frozenset(
    {
        *("--output", "--dump-header", "--cookie-jar", "--trace", "--trace-ascii", "--stderr"),
        *("--output-dir", "--data", "--header", "--request", "--user", "--user-agent"),
        *("--referer", "--form", "--upload-file", "--proxy", "--config", "--cookie", "--url"),
    }
)


def _curl(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``curl``: ``-o``, ``-D``, ``-c``, trace files and ``-O`` remote names."""
    options, operands = _options(args, _CURL_TAKES, _CURL_LONG)
    files = _values(
        options, "-o", "--output", "-D", "--dump-header", "-c", "--cookie-jar", "--trace"
    )
    files += _values(options, "--trace-ascii", "--stderr")
    remote = _names(options) & {"-O", "--remote-name", "--remote-name-all"}
    folder = next(iter(_values(options, "--output-dir")), "")
    named = tuple(_join(folder, _url_name(url)) for url in operands) if remote else ()
    return _Effect(tuple(f for f in files if f != "-") + named)


def _wget(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``wget``: ``-O``, log files, ``-P`` directory, or the URL's file name."""
    long_takes = frozenset(
        {"--output-document", "--output-file", "--append-output", "--directory-prefix"}
    )
    options, operands = _options(args, "OoaPeiUtTwQARlDXIB", long_takes)
    document = _values(options, "-O", "--output-document")
    logs = _values(options, "-o", "-a", "--output-file", "--append-output")
    folder = _values(options, "-P", "--directory-prefix")
    saved = document or folder or tuple(_url_name(url) for url in operands)
    return _Effect(tuple(f for f in saved + logs if f != "-"))


def _sort(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``sort -o FILE``."""
    options, _ = _options(args, "oktST", frozenset({"--output", "--key", "--field-separator"}))
    return _Effect(_values(options, "-o", "--output"))


def _dd(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``dd of=FILE``."""
    return _Effect(tuple(arg[3:] for arg in args if arg.startswith("of=")))


def _compressor(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``gzip`` and friends replace their operands unless writing to stdout."""
    options, operands = _options(args, "So", frozenset({"--suffix", "--output"}))
    keeps = {"-c", "--stdout", "--to-stdout", "-l", "--list", "-t", "--test"}
    return _NOTHING if _names(options) & keeps else _Effect(operands + _values(options, "-o"))


def _source(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``source``/``.`` run a script file in this shell."""
    return _Effect(opaque=(("a sourced script", " ".join(args)),)) if args else _NOTHING


def _eval(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """``eval`` runs its joined arguments as a command."""
    return _Effect(inner=(" ".join(args),)) if args else _NOTHING


def _npu(name: str, args: tuple[str, ...], stdin: str | None) -> _Effect:
    """Npu commands that change decisions need a human."""
    return _Effect(approvals=_npu_approval(name, args))


_Handler = Callable[[str, tuple[str, ...], "str | None"], _Effect]
_HANDLERS: Mapping[str, _Handler] = MappingProxyType(
    {
        **{name: _every_operand for name in _EVERY_OPERAND},
        **{name: _destination for name in _DESTINATION},
        **{name: _compressor for name in _COMPRESSORS},
        **{name: _shell for name in _SHELLS},
        **{name: _awk for name in ("awk", "gawk", "mawk", "nawk")},
        **{name: _npu for name in ("npu-gate", "npu-state")},
        "sed": _sed,
        "find": _find,
        "git": _git,
        "tar": _tar,
        "unzip": _unzip,
        "patch": _patch,
        "curl": _curl,
        "wget": _wget,
        "sort": _sort,
        "dd": _dd,
        "source": _source,
        ".": _source,
        "eval": _eval,
    }
)


def _handler(name: str) -> _Handler | None:
    """Return the effect handler for a command name."""
    found = _HANDLERS.get(name)
    return found or (_program if _interpreter_kind(name) else None)


# ------------------------------------------------------------- analysis


def _merge(parts: Iterable[ShellIntent]) -> ShellIntent:
    """Combine intents, keeping the first occurrence of each item."""
    items = tuple(parts)
    return ShellIntent(
        tuple(dict.fromkeys(w for part in items for w in part.writes)),
        tuple(dict.fromkeys(a for part in items for a in part.approvals)),
        tuple(dict.fromkeys(o for part in items for o in part.opaque)),
    )


def _set_variables(env: _Env, assignments: Iterable[str]) -> _Env:
    """Record ``NAME=value`` assignments, expanding each value in turn."""
    variables = dict(env.variables)
    for word in assignments:
        match = _ASSIGNMENT.match(word)
        if match:
            variables[match.group(1)] = _expand(match.group(2), replace(env, variables=variables))
    return replace(env, variables=MappingProxyType(variables))


def _forget(env: _Env, names: Iterable[str]) -> _Env:
    """Forget variables whose value the analyser cannot know."""
    variables = {k: v for k, v in env.variables.items() if k not in set(names)}
    return replace(env, variables=MappingProxyType(variables))


def _change_directory(name: str, args: tuple[str, ...], env: _Env) -> _Env:
    """Apply ``cd``, ``pushd`` or ``popd`` to the environment."""
    if name == "popd":
        return replace(env, cwd=env.stack[0], stack=env.stack[1:]) if env.stack else env
    operands = _options(args)[1]
    folder = operands[0] if operands else "~"
    if folder == "-":
        return env
    cwd = _join(env.cwd, folder) if env.cwd else folder
    stack = (env.cwd, *env.stack) if name == "pushd" else env.stack
    return replace(env, cwd=cwd, stack=stack)


def _environment(name: str, args: tuple[str, ...], env: _Env) -> _Env | None:
    """Return the new environment for builtins that change it, else None."""
    if name in ("cd", "pushd", "popd"):
        return _change_directory(name, args, env)
    if name in ("export", "declare", "typeset", "local", "readonly"):
        return _set_variables(env, args)
    if name in ("read", "unset"):
        return _forget(env, _options(args, "adnNptu")[1])
    if name in ("for", "select"):
        return _forget(env, args[:1])
    return None


def _command(
    words: tuple[str, ...], env: _Env, stdin: str | None, depth: int, whole: str
) -> tuple[ShellIntent, _Env]:
    """Analyse one simple command's words (after redirections were taken out)."""
    unwrapped = _unwrap(words)
    cwd = (
        _join(env.cwd, unwrapped.chdir)
        if unwrapped.chdir and env.cwd
        else unwrapped.chdir or env.cwd
    )
    inner_env = replace(env, cwd=cwd)
    parts = [ShellIntent(tuple(_join(cwd, t) for t in unwrapped.targets), ())]
    parts += [_analyse_text(text, inner_env, depth + 1, whole)[0] for text in unwrapped.inner]
    if not unwrapped.words:
        return _merge(parts), env
    name, args = posixpath.basename(unwrapped.words[0]), unwrapped.words[1:]
    changed = _environment(name, args, env)
    if changed is not None:
        return _merge(parts), changed
    if _unresolved(unwrapped.words[0]):
        label = "a command whose name is computed at run time"
        parts.append(ShellIntent((), text_approvals(whole), (Opaque(label, whole, cwd),)))
        return _merge(parts), env
    handler = _handler(name)
    effect = handler(name, args, stdin) if handler else _NOTHING
    parts.append(
        ShellIntent(
            tuple(_join(cwd, t) for t in effect.targets),
            effect.approvals,
            tuple(Opaque(label, text, cwd) for label, text in effect.opaque),
        )
    )
    parts += [_analyse_text(text, inner_env, depth + 1, whole)[0] for text in effect.inner]
    parts += [_command(c, inner_env, None, depth + 1, whole)[0] for c in effect.commands]
    if unwrapped.via_xargs and name not in _READ_ONLY:
        parts.append(ShellIntent((), (), (Opaque(f"xargs input passed to {name}", whole, cwd),)))
    return _merge(parts), env


def _redirections(tokens: tuple[Token, ...]) -> tuple[tuple[str, ...], tuple[str, ...], str | None]:
    """Split a simple command into redirection targets, words and stdin text."""
    targets: list[str] = []
    words: list[str] = []
    stdin: str | None = None
    index = 0
    while index < len(tokens):
        token = tokens[index]
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        if token.kind == "redir" and following is not None and following.kind == "word":
            index += 1
            duplicate = token.text in (">&", "<&") and (
                following.text.isdigit() or following.text == "-"
            )
            if token.text in ("<<", "<<-", "<<<"):
                stdin = following.body
            elif ">" in token.text and not duplicate:
                targets.append(following.text)
        elif token.kind == "word":
            words.append(token.text)
        index += 1
    return tuple(targets), tuple(words), stdin


def _simple(
    tokens: tuple[Token, ...], env: _Env, depth: int, whole: str
) -> tuple[ShellIntent, _Env]:
    """Analyse one simple command."""
    targets, words, stdin = _redirections(tokens)
    targets = tuple(_join(env.cwd, _expand(target, env)) for target in targets)
    computed = tuple(
        Opaque(f"a write to the computed path {target}", whole, env.cwd)
        for target in targets
        if _unresolved(target)
    )
    redirected = ShellIntent(targets, (), computed)
    if words and all(_ASSIGNMENT.match(word) for word in words):
        return redirected, _set_variables(env, words)
    intent, env_after = _command(tuple(_expand(w, env) for w in words), env, stdin, depth, whole)
    computed_writes = tuple(
        Opaque(f"a write to the computed path {target}", whole, env.cwd)
        for target in intent.writes
        if _unresolved(target)
    )
    return _merge([redirected, intent, ShellIntent((), (), computed_writes)]), env_after


def _analyse_text(text: str, env: _Env, depth: int, whole: str) -> tuple[ShellIntent, _Env]:
    """Analyse a command list, threading variables and the working directory."""
    if depth > MAX_DEPTH:
        return ShellIntent(
            (), text_approvals(whole), (Opaque("deeply nested commands", whole, env.cwd),)
        ), env
    lexed = lex(text)
    parts: list[ShellIntent] = []
    if not lexed.balanced:
        label = "a command with unbalanced quotes"
        parts.append(ShellIntent((), text_approvals(whole), (Opaque(label, whole, env.cwd),)))
    parts += [_analyse_text(sub, env, depth + 1, whole)[0] for sub in lexed.substitutions]
    for tokens in split_commands(lexed.tokens):
        intent, env = _simple(tokens, env, depth, whole)
        parts.append(intent)
    return _merge(parts), env


def analyse(command: str) -> ShellIntent:
    """Find the paths a Bash command may write and the approvals it needs.

    Args:
        command: Bash command text from ``tool_input.command``.

    Returns:
        The combined intent of every simple command, in order. Input nested
        too deeply for Python's recursion limit is returned as one opaque
        item covering the whole command.
    """
    try:
        return _analyse_text(command, _Env(), 0, command)[0]
    except RecursionError:
        label = "a command nested too deeply to analyse"
        return ShellIntent((), text_approvals(command), (Opaque(label, command, ""),))
