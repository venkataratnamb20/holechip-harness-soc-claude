"""Claude Code hook I/O: read the event JSON from stdin and build replies.

Shapes follow the Claude Code hooks reference (https://code.claude.com/docs/en/hooks):

* every event's stdin carries ``session_id``, ``cwd`` and ``hook_event_name``;
  ``PreToolUse``/``PostToolUse`` add ``tool_name`` and ``tool_input`` (for
  ``Write`` and ``Edit``, ``tool_input.file_path`` is an absolute path);
  ``Stop`` adds ``stop_hook_active``; ``FileChanged`` adds ``file_path`` and
  ``event``;
* ``SessionStart`` adds context with ``hookSpecificOutput.additionalContext``
  and may register ``watchPaths`` (absolute paths) for ``FileChanged``;
* ``PreToolUse`` denies (or asks the user) with
  ``hookSpecificOutput.permissionDecision: "deny"`` (or ``"ask"``) and
  ``permissionDecisionReason``; ``Bash`` calls carry ``tool_input.command``;
* ``PostToolUse`` and ``Stop`` use top-level ``decision: "block"`` with a
  ``reason`` that Claude reads;
* ``FileChanged`` has no decision control or context injection; Claude Code
  reads only ``watchPaths`` and ``systemMessage`` from it.

Hooks must never crash a session, so parsing returns ``(payload, problem)``
instead of raising.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, TextIO

#: Upper bound for injected context; the docs cap additionalContext at 10k.
MAX_CONTEXT = 2000


def parse_hook_input(raw: str) -> tuple[dict[str, Any], str | None]:
    """Parse hook stdin text.

    Args:
        raw: The text read from stdin.

    Returns:
        ``(payload, None)`` on success, or ``({}, problem)`` when the input is
        empty, malformed or not a JSON object.
    """
    if not raw.strip():
        return {}, "empty hook input"
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {}, f"malformed hook JSON: {exc}"
    if not isinstance(data, dict):
        return {}, "hook input is not a JSON object"
    return data, None


def read_hook_input(stream: TextIO) -> tuple[dict[str, Any], str | None]:
    """Read and parse the hook JSON from a stream.

    Args:
        stream: Usually ``sys.stdin``.

    Returns:
        See :func:`parse_hook_input`; an unreadable stream is a problem too.
    """
    try:
        raw = stream.read()
    except (OSError, ValueError) as exc:
        return {}, f"cannot read hook input: {exc}"
    return parse_hook_input(raw)


def tool_file_path(payload: Mapping[str, Any]) -> str | None:
    """Return the file a tool call edits.

    Args:
        payload: Parsed hook input.

    Returns:
        ``tool_input.file_path`` (Write, Edit) or ``tool_input.notebook_path``
        (NotebookEdit) when it is a string, else None.
    """
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    path = tool_input.get("file_path", tool_input.get("notebook_path"))
    return path if isinstance(path, str) else None


def resolve_project_dir(
    explicit: str | None,
    env: Mapping[str, str],
    payload: Mapping[str, Any],
    cwd: str,
) -> Path:
    """Pick the project root.

    Precedence: ``--project-dir``, then ``$CLAUDE_PROJECT_DIR``, then the hook
    payload's ``cwd``, then the process working directory.

    Args:
        explicit: The ``--project-dir`` argument, if given.
        env: Environment variables.
        payload: Parsed hook input (empty outside hook mode).
        cwd: Current working directory.

    Returns:
        The project root path.
    """
    if explicit:
        return Path(explicit)
    if env.get("CLAUDE_PROJECT_DIR"):
        return Path(env["CLAUDE_PROJECT_DIR"])
    payload_cwd = payload.get("cwd")
    if isinstance(payload_cwd, str) and payload_cwd:
        return Path(payload_cwd)
    return Path(cwd)


def _dump(data: Mapping[str, Any]) -> str:
    """Serialise hook output compactly."""
    return json.dumps(data, ensure_ascii=False)


def context_output(event: str, context: str, watch_paths: Sequence[str] = ()) -> str:
    """Build a context-injection reply (SessionStart).

    Args:
        event: The hook event name, for example ``"SessionStart"``.
        context: Text added to Claude's context.
        watch_paths: Absolute paths to watch for FileChanged events.

    Returns:
        The JSON text.
    """
    specific: dict[str, Any] = {"hookEventName": event, "additionalContext": context}
    if watch_paths:
        specific["watchPaths"] = list(watch_paths)
    return _dump({"hookSpecificOutput": specific})


def deny_output(reason: str) -> str:
    """Build a PreToolUse denial.

    Args:
        reason: Why the tool call is denied; shown to Claude.

    Returns:
        The JSON text.
    """
    return _dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def ask_output(reason: str) -> str:
    """Build a PreToolUse reply that asks the user to approve the tool call.

    Args:
        reason: Why a human must decide; shown to the user and Claude.

    Returns:
        The JSON text.
    """
    return _dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": reason,
            }
        }
    )


def block_output(reason: str) -> str:
    """Build a PostToolUse or Stop block decision.

    Args:
        reason: What Claude must fix.

    Returns:
        The JSON text.
    """
    return _dump({"decision": "block", "reason": reason})


def system_message_output(message: str) -> str:
    """Build a reply that only shows a notice to the user (FileChanged).

    Args:
        message: The notice.

    Returns:
        The JSON text.
    """
    return _dump({"systemMessage": message})


def truncate(text: str, limit: int = MAX_CONTEXT) -> str:
    """Cut text to at most ``limit`` characters, marking the cut.

    Args:
        text: Any text.
        limit: Maximum length.

    Returns:
        The text, or its first ``limit - 1`` characters plus an ellipsis.
    """
    return text if len(text) <= limit else text[: limit - 1] + "…"
