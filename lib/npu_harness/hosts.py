"""Hook payloads and replies for each agent host: Claude Code, Codex, Cursor, Antigravity.

The freeze guard runs as a pre-tool hook in four tools, and each speaks its
own JSON. This module reduces a payload to a :class:`ToolCall` (a shell
command, or the files a tool would change) and writes the guard's decision
back in the host's format.

* **Claude Code**: ``PreToolUse`` with ``tool_name`` (``Bash``, ``Write``,
  ``Edit``, ``NotebookEdit``) and ``tool_input``; replies use
  ``hookSpecificOutput.permissionDecision``; no output allows.
* **Codex**: the same shape, plus ``turn_id``; file edits arrive as
  ``apply_patch`` with the patch in ``tool_input.command``. Codex does not
  support ``ask`` yet, so an ask is turned into a deny that tells the agent
  to get the user's approval.
* **Cursor**: ``beforeShellExecution`` (``command``) and ``preToolUse``
  (``tool_name`` ``Write``/``Delete``/``Shell`` with ``tool_input``); replies
  carry ``permission`` (``allow``/``deny``/``ask``). Empty output from a
  permission hook blocks, so allow is explicit.
* **Antigravity**: ``toolCall`` with ``name`` (``run_command``,
  ``write_file``, ``edit_file`` …) and camel-cased ``args``; replies carry
  ``decision``, which is required, so allow is explicit.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from npu_harness import hookio

Verdict = tuple[str, str] | None

_CURSOR_EVENTS = frozenset({"beforeShellExecution", "preToolUse"})
_PATCH_FILE = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$")
_CURSOR_PATH_KEYS = ("file_path", "path", "target_file", "filePath")
_AGY_PATH_KEYS = ("Path", "TargetFile", "AbsolutePath", "FilePath")
_AGY_FILE_TOOLS = frozenset(
    {
        "write_file",
        "edit_file",
        "write_to_file",
        "replace_file_content",
        "multi_replace_file_content",
        "delete_file",
    }
)
_CODEX_ASK = (
    "Codex hooks cannot ask the user, so this was not run. Show the user the command and "
    "the reason, and run it only after they approve: "
)


@dataclass(frozen=True)
class ToolCall:
    """What a tool call would do, whichever host sent it.

    Attributes:
        host: ``claude``, ``codex``, ``cursor`` or ``antigravity``.
        command: The shell command, when the call runs one.
        paths: The files the call would change.
    """

    host: str
    command: str | None
    paths: tuple[str, ...]


def detect(payload: Mapping[str, Any]) -> str:
    """Return the host that sent a hook payload.

    Args:
        payload: Parsed hook input.

    Returns:
        ``antigravity`` (a ``toolCall`` object), ``cursor`` (a lower-camel
        Cursor event), ``codex`` (a ``turn_id`` or an ``apply_patch`` call) or
        ``claude``.
    """
    if isinstance(payload.get("toolCall"), dict):
        return "antigravity"
    if payload.get("hook_event_name") in _CURSOR_EVENTS:
        return "cursor"
    if "turn_id" in payload or payload.get("tool_name") == "apply_patch":
        return "codex"
    return "claude"


def patch_paths(patch: str) -> tuple[str, ...]:
    """Return the files an ``apply_patch`` patch adds, updates, deletes or moves to.

    Args:
        patch: The patch text.

    Returns:
        The file paths named in its headers, in order.
    """
    return tuple(m.group(1) for line in patch.splitlines() if (m := _PATCH_FILE.match(line)))


def _text(value: Any) -> str | None:
    """Return a value when it is a string."""
    return value if isinstance(value, str) else None


def _first(source: Mapping[str, Any], keys: tuple[str, ...]) -> tuple[str, ...]:
    """Return the first string value among ``keys``, as a one-item tuple."""
    found = next((v for k in keys if (v := _text(source.get(k))) is not None), None)
    return (found,) if found is not None else ()


def _claude_like(payload: Mapping[str, Any], host: str) -> ToolCall:
    """Normalise a Claude Code or Codex ``PreToolUse`` payload."""
    raw = payload.get("tool_input")
    tool_input = raw if isinstance(raw, dict) else {}
    tool = payload.get("tool_name")
    command = _text(tool_input.get("command"))
    if tool == "Bash":
        return ToolCall(host, command, ())
    if tool == "apply_patch":
        return ToolCall(host, None, patch_paths(command or ""))
    path = tool_input.get("file_path", tool_input.get("notebook_path"))
    return ToolCall(host, None, (path,) if isinstance(path, str) else ())


def _cursor(payload: Mapping[str, Any]) -> ToolCall:
    """Normalise a Cursor ``beforeShellExecution`` or ``preToolUse`` payload."""
    if payload.get("hook_event_name") == "beforeShellExecution":
        return ToolCall("cursor", _text(payload.get("command")), ())
    raw = payload.get("tool_input")
    tool_input = raw if isinstance(raw, dict) else {}
    tool = payload.get("tool_name")
    if tool == "Shell":
        return ToolCall("cursor", _text(tool_input.get("command")), ())
    if tool in ("Write", "Delete"):
        return ToolCall("cursor", None, _first(tool_input, _CURSOR_PATH_KEYS))
    return ToolCall("cursor", None, ())


def _antigravity(payload: Mapping[str, Any]) -> ToolCall:
    """Normalise an Antigravity ``PreToolUse`` payload."""
    call = payload["toolCall"]
    raw = call.get("args")
    args = raw if isinstance(raw, dict) else {}
    name = call.get("name")
    if name == "run_command":
        return ToolCall("antigravity", _text(args.get("CommandLine")), ())
    if name in _AGY_FILE_TOOLS:
        return ToolCall("antigravity", None, _first(args, _AGY_PATH_KEYS))
    return ToolCall("antigravity", None, ())


def normalise(payload: Mapping[str, Any]) -> ToolCall:
    """Reduce a pre-tool hook payload to what the guard checks.

    Args:
        payload: Parsed hook input from any supported host.

    Returns:
        The host, the shell command (if any) and the files the call changes.
    """
    host = detect(payload)
    if host == "antigravity":
        return _antigravity(payload)
    if host == "cursor":
        return _cursor(payload)
    return _claude_like(payload, host)


def _dump(data: Mapping[str, Any]) -> str:
    """Serialise a reply compactly."""
    return json.dumps(data, ensure_ascii=False)


def reply(host: str, verdict: Verdict) -> str:
    """Write the guard's decision in the host's reply format.

    Args:
        host: The host from :func:`detect`.
        verdict: ``("deny", reason)``, ``("ask", reason)`` or None to allow.

    Returns:
        The JSON text to print; empty when the host treats silence as allow.
    """
    if host == "cursor":
        if verdict is None:
            return _dump({"permission": "allow"})
        kind, reason = verdict
        return _dump({"permission": kind, "user_message": reason, "agent_message": reason})
    if host == "antigravity":
        if verdict is None:
            return _dump({"decision": "allow"})
        kind, reason = verdict
        return _dump({"decision": kind, "reason": reason})
    if verdict is None:
        return ""
    kind, reason = verdict
    if kind == "ask" and host == "codex":
        return hookio.deny_output(_CODEX_ASK + reason)
    return hookio.deny_output(reason) if kind == "deny" else hookio.ask_output(reason)
