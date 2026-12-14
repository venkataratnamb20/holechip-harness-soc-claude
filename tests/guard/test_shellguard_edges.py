"""Deterministic edge cases for the Bash lexer in lib/npu_harness/shellguard.py.

These pin two paths the property tests reach only by chance: an unclosed
command substitution inside double quotes, and an ANSI-C ``$'...'`` string
with an unknown escape, which must not emit a DeprecationWarning (a hook's
stderr would show it on every call).
"""

from __future__ import annotations

import warnings

from npu_harness import shellguard


def test_unclosed_substitution_inside_double_quotes_is_kept_as_text() -> None:
    """An unclosed ``$(`` inside a double-quoted word is returned unclosed, not dropped."""
    word, end, closed = shellguard._read_double("a $(rm docs/x", 0, [])
    assert closed is False
    assert word == "a $(rm docs/x"
    assert end == len("a $(rm docs/x")


def test_unclosed_backtick_inside_double_quotes_is_kept_as_text() -> None:
    """An unclosed backtick inside a double-quoted word behaves the same way."""
    word, _, closed = shellguard._read_double("b `rm docs/x", 0, [])
    assert closed is False
    assert word.endswith("`rm docs/x")


def test_lexing_unclosed_quote_never_raises() -> None:
    """The public lexer survives the same input as a whole command."""
    assert shellguard.lex('echo "$(rm docs/requirements/srs.md') is not None


def test_ansi_c_string_with_unknown_escape_emits_no_warning() -> None:
    """An ANSI-C string with an unknown escape decodes without a DeprecationWarning."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        value, _, closed = shellguard._read_ansi("a\\}b'", 0)
    assert closed is True
    assert "b" in value
