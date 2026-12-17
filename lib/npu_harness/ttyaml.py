r"""A restricted YAML reader and writer for Tiny Tapeout's ``info.yaml`` (standard library only).

Tiny Tapeout reads ``info.yaml`` with PyYAML (``yaml.safe_load``). The
harness must read and edit it without third-party packages, so this module
implements the part of YAML that the file uses, with PyYAML's YAML 1.1
meaning, and refuses the rest with the line number:

* block mappings and block sequences (two-space indentation is usual; any
  consistent indentation works), a sequence at its parent key's indentation,
  compact ``- key: value`` items;
* scalars: plain (``null``/``~``, YAML 1.1 booleans such as ``true``, ``yes``,
  ``off``, decimal and ``0x`` integers, floats such as ``1.5``, ``1.0e+3``,
  ``.inf``, ``.nan``, else a string), single-quoted and double-quoted strings
  with escapes;
* flow forms: ``[]``, ``{}`` and a one-line list of scalars ``[a, "b", 3]``;
* comments (whole-line and trailing), and a leading ``---``.

Refused: anchors, aliases, tags, block scalars (``|``, ``>``), complex keys,
flow mappings with content, nested flow, multi-line scalars, directives,
further documents, tabs in indentation, duplicate keys, and plain scalars
whose YAML 1.1 meaning is easy to misread (``010`` octal, ``1:30``
sexagesimal, ``0b1``, unquoted dates): quote them.

:func:`dump` writes plain YAML that PyYAML reads back to the same value
(strings always double-quoted). :func:`set_value` changes one inline scalar
in place, keeping every other line, comments and alignment as they were.

Example:
    >>> load('project:\n  tiles: "1x1"   # size\n  clock_hz: 0\n')
    {'project': {'tiles': '1x1', 'clock_hz': 0}}
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

#: A key path: mapping keys and list indexes.
KeyPath = tuple[Any, ...]

_NULL = frozenset({"", "~", "null", "Null", "NULL"})
_TRUE = frozenset({"yes", "Yes", "YES", "true", "True", "TRUE", "on", "On", "ON"})
_FALSE = frozenset({"no", "No", "NO", "false", "False", "FALSE", "off", "Off", "OFF"})
_DECIMAL = re.compile(r"^[-+]?(?:0|[1-9][0-9_]*)$")
_HEX = re.compile(r"^[-+]?0x[0-9a-fA-F_]+$")
_FLOAT = re.compile(r"^(?:[-+]?[0-9][0-9_]*\.[0-9_]*|\.[0-9][0-9_]*)(?:[eE][-+][0-9]+)?$")
_INF = re.compile(r"^([-+]?)\.(?:inf|Inf|INF)$")
_NAN = re.compile(r"^\.(?:nan|NaN|NAN)$")
_AMBIGUOUS = re.compile(r"^(?:[-+]?[0-9][0-9_:]*|[-+]?0b[01_]+|\d{4}-\d\d?-\d\d?(?:[Tt ].*)?)$")
_PLAIN_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_\[\].-]*$")
_RESERVED = frozenset(",]}@`%")
_ESCAPES = {
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
    '"': '"',
    "/": "/",
    "\\": "\\",
    "N": "\x85",
    "_": "\xa0",
    "L": "\u2028",
    "P": "\u2029",
}
_HEX_ESCAPES = {"x": 2, "u": 4, "U": 8}


class YamlError(ValueError):
    """The text is not YAML this reader supports.

    Attributes:
        line: 1-based line of the problem (0: the whole text).
    """

    def __init__(self, line: int, message: str) -> None:
        """Build the error.

        Args:
            line: 1-based line.
            message: What is wrong.
        """
        super().__init__(f"line {line}: {message}")
        self.line = line


@dataclass(frozen=True)
class _Line:
    """One content line: comment removed, trailing space dropped, columns kept."""

    number: int
    indent: int
    text: str

    @property
    def body(self) -> str:
        """The text after the indentation."""
        return self.text[self.indent :]


# --------------------------------------------------------------------------
# Lines and comments
# --------------------------------------------------------------------------


def _strip_comment(raw: str) -> str:
    """Drop a ``#`` comment that starts a line or follows a space, outside quotes."""
    quote = ""
    for index, char in enumerate(raw):
        if quote:
            if char == "\\" and quote == '"':
                continue
            if char == quote and not (quote == '"' and _escaped(raw, index)):
                quote = ""
        elif char in "'\"" and (index == 0 or raw[index - 1] in " \t[,:-"):
            quote = char
        elif char == "#" and (index == 0 or raw[index - 1] in " \t"):
            return raw[:index]
    return raw


def _escaped(text: str, index: int) -> bool:
    """Whether the character at ``index`` follows an odd number of backslashes."""
    count = 0
    while index - count - 1 >= 0 and text[index - count - 1] == "\\":
        count += 1
    return count % 2 == 1


def _lines(text: str) -> list[_Line]:
    """Split a document into content lines, refusing what is not supported."""
    found: list[_Line] = []
    for number, raw in enumerate(text.split("\n"), start=1):
        raw = raw.removesuffix("\r")
        lead = raw[: len(raw) - len(raw.lstrip(" \t"))]
        if "\t" in lead and raw.strip():
            raise YamlError(number, "tabs are not allowed in indentation")
        content = _strip_comment(raw).rstrip()
        if not content.strip():
            continue
        if content.startswith("%"):
            raise YamlError(number, "directives are not supported")
        if content in ("---", "...") or content.startswith(("--- ", "... ")):
            if content == "---" and not found:
                continue
            raise YamlError(number, "document markers other than a leading --- are not supported")
        found.append(_Line(number, len(content) - len(content.lstrip(" ")), content))
    return found


# --------------------------------------------------------------------------
# Scalars
# --------------------------------------------------------------------------


def _double(text: str, number: int) -> tuple[str, int]:
    """Read a double-quoted string at the start of ``text``; return it and its length."""
    out: list[str] = []
    index = 1
    while index < len(text):
        char = text[index]
        if char == '"':
            return "".join(out), index + 1
        if char != "\\":
            out.append(char)
            index += 1
            continue
        code = text[index + 1 : index + 2]
        if code in _ESCAPES:
            out.append(_ESCAPES[code])
            index += 2
            continue
        width = _HEX_ESCAPES.get(code, 0)
        digits = text[index + 2 : index + 2 + width]
        if not width or len(digits) != width or not re.fullmatch(r"[0-9a-fA-F]+", digits):
            raise YamlError(number, f"unknown escape '\\{code}' in a double-quoted string")
        out.append(chr(int(digits, 16)))
        index += 2 + width
    raise YamlError(number, "unterminated quoted string")


def _single(text: str, number: int) -> tuple[str, int]:
    """Read a single-quoted string at the start of ``text``; return it and its length."""
    out: list[str] = []
    index = 1
    while index < len(text):
        if text[index] == "'":
            if text[index + 1 : index + 2] == "'":
                out.append("'")
                index += 2
                continue
            return "".join(out), index + 1
        out.append(text[index])
        index += 1
    raise YamlError(number, "unterminated quoted string")


def _quoted(text: str, number: int) -> tuple[str, int]:
    """Read a quoted string of either kind at the start of ``text``."""
    return _double(text, number) if text[0] == '"' else _single(text, number)


def _plain(text: str, number: int) -> Any:
    """Resolve a plain scalar the way PyYAML (YAML 1.1) does."""
    if text in _NULL:
        return None
    if text in _TRUE or text in _FALSE:
        return text in _TRUE
    if _DECIMAL.match(text):
        return int(text.replace("_", ""))
    if _HEX.match(text):
        sign = -1 if text.startswith("-") else 1
        return sign * int(text.lstrip("+-")[2:].replace("_", ""), 16)
    if _FLOAT.match(text):
        return float(text.replace("_", ""))
    if inf := _INF.match(text):
        return -math.inf if inf.group(1) == "-" else math.inf
    if _NAN.match(text):
        return math.nan
    if _AMBIGUOUS.match(text):
        raise YamlError(number, f"ambiguous number or date '{text}': quote it")
    if ": " in text:
        raise YamlError(number, "': ' in a plain scalar: quote the value")
    return text


def _flow_items(text: str, number: int) -> list[Any]:
    """Read a one-line flow sequence of scalars: ``[a, "b", 3]``."""
    if not text.endswith("]"):
        raise YamlError(number, "unterminated flow sequence")
    inner = text[1:-1].strip()
    items: list[Any] = []
    while inner:
        if inner[0] in "[{":
            raise YamlError(number, "nested flow collections are not supported")
        if inner[0] in "'\"":
            value, size = _quoted(inner, number)
            items.append(value)
            inner = inner[size:].lstrip()
        else:
            cut = inner.find(",")
            part = inner if cut < 0 else inner[:cut]
            items.append(_plain(part.strip(), number))
            inner = "" if cut < 0 else inner[cut:]
        inner = inner.removeprefix(",").lstrip()
    return items


def scalar(text: str, number: int = 0) -> Any:
    """Read one inline value: a quoted or plain scalar, or a supported flow form.

    Args:
        text: The value text (comment already removed).
        number: Line number for errors.

    Returns:
        The value.

    Raises:
        YamlError: For unsupported or invalid text.
    """
    first = text[:1]
    if first in ("'", '"'):
        value, size = _quoted(text, number)
        if text[size:].strip():
            raise YamlError(number, "text after a quoted string")
        return value
    if first == "[":
        return _flow_items(text, number)
    if first == "{":
        if re.fullmatch(r"\{\s*\}", text):
            return {}
        raise YamlError(number, "flow mappings with content are not supported")
    if first in "|>":
        raise YamlError(number, "block scalars (| and >) are not supported: use a quoted string")
    if first in "&*":
        raise YamlError(number, "anchors and aliases are not supported")
    if first == "!":
        raise YamlError(number, "tags are not supported")
    if first in _RESERVED:
        raise YamlError(number, f"reserved character '{first}' starts a plain scalar")
    return _plain(text, number)


# --------------------------------------------------------------------------
# Blocks
# --------------------------------------------------------------------------


def _is_item(body: str) -> bool:
    """Whether a line body starts a sequence item."""
    return body == "-" or body.startswith("- ")


def _is_entry(body: str) -> bool:
    """Whether a body (after ``- ``) starts a mapping entry rather than a scalar."""
    if body[:1] in ("'", '"'):
        try:
            _, size = _quoted(body, 0)
        except YamlError:
            return False
        rest = body[size:]
        return rest == ":" or rest.startswith(": ")
    return ": " in body or body.endswith(":")


def _split_key(line: _Line) -> tuple[Any, int] | None:
    """Return the key of a mapping entry and the column after ``:``, or None."""
    body = line.body
    if body.startswith(("? ", "?")) and (body == "?" or body[1] == " "):
        raise YamlError(line.number, "complex keys (?) are not supported")
    if body[:1] in ("'", '"'):
        key, size = _quoted(body, line.number)
        rest = body[size:]
        if not (rest == ":" or rest.startswith(": ")):
            raise YamlError(line.number, "expected ':' after a quoted key")
        return key, line.indent + size + 1
    cut = body.find(": ")
    cut = len(body) - 1 if cut < 0 and body.endswith(":") else cut
    if cut <= 0:
        return None
    return scalar(body[:cut].rstrip(), line.number), line.indent + cut + 1


def _value_span(line: _Line, column: int) -> tuple[int, int]:
    """Columns of the inline value after a key's ``:``."""
    start = column + len(line.text[column:]) - len(line.text[column:].lstrip(" "))
    return start, len(line.text)


class _Parser:
    """Recursive-descent parser over content lines; records inline value spans."""

    def __init__(self, lines: list[_Line]) -> None:
        """Start on the lines of one document."""
        self.lines = lines
        self.spans: dict[KeyPath, tuple[int, int, int]] = {}

    def block(self, index: int, indent: int, path: KeyPath) -> tuple[Any, int]:
        """Parse the block starting at ``index`` with ``indent``."""
        if _is_item(self.lines[index].body):
            return self.sequence(index, indent, path)
        return self.mapping(index, indent, path)

    def nested(self, index: int, indent: int, path: KeyPath, items: bool) -> tuple[Any, int]:
        """Parse the value of an empty ``key:`` or ``-``: a deeper block, a sibling list or null."""
        if index < len(self.lines):
            following = self.lines[index]
            if following.indent > indent:
                return self.block(index, following.indent, path)
            if not items and following.indent == indent and _is_item(following.body):
                return self.sequence(index, indent, path)
        return None, index

    def sequence(self, index: int, indent: int, path: KeyPath) -> tuple[list[Any], int]:
        """Parse block sequence items at ``indent``."""
        items: list[Any] = []
        while index < len(self.lines) and self.lines[index].indent == indent:
            line = self.lines[index]
            if not _is_item(line.body):
                break
            here = (*path, len(items))
            rest = line.body[1:].lstrip(" ")
            if not rest:
                value, index = self.nested(index + 1, indent, here, items=True)
            elif _is_entry(rest):
                inner = len(line.text) - len(rest)
                self.lines[index] = _Line(line.number, inner, line.text)
                value, index = self.mapping(index, inner, here)
            else:
                value, index = scalar(rest, line.number), index + 1
            items.append(value)
        return items, index

    def mapping(self, index: int, indent: int, path: KeyPath) -> tuple[dict[Any, Any], int]:
        """Parse block mapping entries at ``indent``."""
        found: dict[Any, Any] = {}
        while index < len(self.lines) and self.lines[index].indent == indent:
            line = self.lines[index]
            split = None if _is_item(line.body) else _split_key(line)
            if split is None:
                raise YamlError(line.number, "expected a key ('key: value')")
            key, column = split
            if key in found:
                raise YamlError(line.number, f"duplicate key '{key}'")
            rest = line.text[column:].strip()
            if rest:
                found[key] = scalar(rest, line.number)
                start, end = _value_span(line, column)
                self.spans[(*path, key)] = (index, start, end)
                index += 1
            else:
                found[key], index = self.nested(index + 1, indent, (*path, key), items=False)
            if index < len(self.lines) and self.lines[index].indent > indent:
                raise YamlError(self.lines[index].number, "unexpected indentation")
        return found, index


def _parse(text: str) -> tuple[Any, _Parser]:
    """Parse a document; return its value and the parser (for value spans)."""
    lines = _lines(text)
    parser = _Parser(lines)
    if not lines:
        return None, parser
    first = lines[0]
    if len(lines) == 1 and not _is_item(first.body) and _split_key(first) is None:
        return scalar(first.body, first.number), parser
    value, index = parser.block(0, first.indent, ())
    if index < len(lines):
        line = lines[index]
        expected = "a list item" if isinstance(value, list) else "a key ('key: value')"
        if line.indent > first.indent:
            raise YamlError(line.number, "unexpected indentation")
        raise YamlError(line.number, f"expected {expected}")
    return value, parser


def load(text: str) -> Any:
    """Read a YAML document of the supported subset.

    Args:
        text: The document.

    Returns:
        The value: dicts, lists, strings, ints, floats, booleans and None
        (None for an empty document).

    Raises:
        YamlError: With the line of the first unsupported or invalid construct.
    """
    return _parse(text)[0]


# --------------------------------------------------------------------------
# Writing
# --------------------------------------------------------------------------


def _printable(char: str) -> bool:
    """Whether YAML may hold the character raw inside a double-quoted string."""
    code = ord(char)
    if code in (0x85, 0x2028, 0x2029, 0xFEFF):
        return False
    return (
        code == 0x09
        or 0x20 <= code <= 0x7E
        or 0xA0 <= code <= 0xD7FF
        or 0xE000 <= code <= 0xFFFD
        or code >= 0x10000
    )


def quote(text: str) -> str:
    """Write a double-quoted YAML string that PyYAML reads back unchanged.

    Args:
        text: Any string.

    Returns:
        The quoted form.
    """
    out = []
    for char in text:
        if char in '"\\':
            out.append("\\" + char)
        elif _printable(char):
            out.append(char)
        elif ord(char) <= 0xFF:
            out.append(f"\\x{ord(char):02x}")
        else:  # every character above U+FFFF is printable
            out.append(f"\\u{ord(char):04x}")
    return '"' + "".join(out) + '"'


def _float(value: float) -> str:
    """Write a float so that PyYAML's resolver reads it as a float."""
    if math.isnan(value):
        return ".nan"
    if math.isinf(value):
        return ".inf" if value > 0 else "-.inf"
    text = repr(value)
    if "." not in text:
        mantissa, _, exponent = text.partition("e")
        text = f"{mantissa}.0e{exponent}" if exponent else f"{mantissa}.0"
    return text


def dump_scalar(value: Any) -> str:
    """Write one scalar (or an empty list or mapping) inline.

    Args:
        value: None, a boolean, a number, a string, ``[]`` or ``{}``.

    Returns:
        The YAML text.

    Raises:
        YamlError: For a non-empty list or mapping.
    """
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _float(value)
    if isinstance(value, str):
        return quote(value)
    if value == [] or value == {}:
        return "[]" if isinstance(value, list) else "{}"
    raise YamlError(0, "a list or a mapping cannot be written inline")


def _key(key: Any) -> str:
    """Write a mapping key: plain when it reads back as the same string."""
    if isinstance(key, str):
        # A key that starts with a letter or '_' never resolves to a refused form.
        plain = bool(_PLAIN_KEY.match(key)) and _plain(key, 0) == key
        return key if plain else quote(key)
    return dump_scalar(key)


def _dump_lines(value: Any, indent: int) -> list[str]:
    """The block lines of a non-empty list or mapping at ``indent``."""
    pad = " " * indent
    lines: list[str] = []
    items = value.items() if isinstance(value, Mapping) else ((None, item) for item in value)
    for key, item in items:
        head = f"{pad}{_key(key)}:" if isinstance(value, Mapping) else f"{pad}-"
        if isinstance(item, (dict, list)) and item:
            if isinstance(value, Mapping) or isinstance(item, list):
                lines.append(head)
                lines += _dump_lines(item, indent + 2)
            else:
                inner = _dump_lines(item, indent + 2)
                lines.append(f"{head} {inner[0].lstrip()}")
                lines += inner[1:]
        else:
            lines.append(f"{head} {dump_scalar(item)}")
    return lines


def dump(value: Any) -> str:
    """Write a value as block YAML.

    Args:
        value: Dicts, lists, strings, ints, floats, booleans and None.

    Returns:
        YAML text ending with a newline; strings are double-quoted.
    """
    if isinstance(value, (dict, list)) and value:
        return "\n".join(_dump_lines(value, 0)) + "\n"
    return dump_scalar(value) + "\n"


def set_value(text: str, path: Sequence[Any], value: Any) -> str:
    """Change one inline scalar of a document, keeping everything else.

    Args:
        text: The document.
        path: Keys (and list indexes) of an entry written ``key: value`` on
            one line.
        value: The new scalar.

    Returns:
        The document with that value replaced; comments, spacing and the
        other lines are unchanged.

    Raises:
        YamlError: When the document is invalid, the entry has no inline
            value, or ``value`` is a list or mapping.
    """
    if isinstance(value, (list, dict)):
        raise YamlError(0, "set_value writes scalars; a list or a mapping needs dump")
    _, parser = _parse(text)
    span = parser.spans.get(tuple(path))
    if span is None:
        where = ".".join(str(part) for part in path)
        raise YamlError(0, f"no inline value at {where}")
    index, start, end = span
    number = parser.lines[index].number
    rows = text.split("\n")
    raw = rows[number - 1]
    rows[number - 1] = raw[:start] + dump_scalar(value) + raw[end:]
    return "\n".join(rows)
