# Harness tooling: Claude Code plugin format

Researched 13 December 2026 for the harness plan ([PLAN.md](../../PLAN.md)).

Official docs:
- [Plugins reference](https://code.claude.com/docs/en/plugins-reference)
- [Components](https://code.claude.com/docs/en/plugins/components)
- [Hooks](https://code.claude.com/docs/en/hooks)
- [Skills](https://code.claude.com/docs/en/skills)
- [Subagents](https://code.claude.com/docs/en/sub-agents)
- [MCP](https://code.claude.com/docs/en/mcp)
- [Output styles](https://code.claude.com/docs/en/output-styles)
- [Marketplaces](https://code.claude.com/docs/en/plugin-marketplaces)

## Layout

All folders sit at the plugin root, not inside `.claude-plugin/`.

```text
.claude-plugin/plugin.json   # optional manifest
skills/<name>/SKILL.md       # preferred over commands/
commands/*.md                # legacy flat commands
agents/*.md                  # subfolders become part of the agent name
hooks/hooks.json             # wraps the event map in {"hooks": {...}}
.mcp.json  .lsp.json  output-styles/  workflows/  themes/  monitors/monitors.json
bin/                         # added to the Bash tool's PATH while the plugin is enabled
```

- **claude.ai and Cowork refuse a plugin with executables in a top-level `bin/`** (it is marked "Can't be installed" in Anthropic's [platform support table](https://claude.com/docs/plugins/platform-support)); Claude Code accepts it. This plugin keeps its CLIs in `scripts/cli/` and puts them on PATH from a SessionStart hook through `CLAUDE_ENV_FILE`.

- A `CLAUDE.md` at the plugin root is **not** loaded; put that guidance in skills.
- Validate with `claude plugin validate [--strict]`.

## `plugin.json`

- **Required:** `name` (kebab-case) is the only required field. Every component is namespaced under it, for example `/plugin:skill`.
- **Metadata:** `displayName`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`.
- **Compatibility:** `engines{"claude-code": semver}`, `dependencies`, `network{hosts}`.
- **User config:** `userConfig` (`type`, `title`, `description`, `required`, `default`, `options`, `multiple`, `sensitive`, `min`/`max`).
- **Component paths:** `skills` adds to the default folder; `commands`, `agents`, `outputStyles` and `workflows` replace theirs; `hooks`, `mcpServers` and `lspServers` merge with their default files. Paths must start with `./`.
- **Variables:**
  - `${CLAUDE_PLUGIN_ROOT}` is the install directory and changes on update, so never keep state there.
  - `${CLAUDE_PLUGIN_DATA}` persists across updates.
  - `${CLAUDE_PROJECT_DIR}` is the project root.
  - Config values are available as `${user_config.KEY}` or the env var `CLAUDE_PLUGIN_OPTION_<KEY>`.
  - None of these are set inside Bash-tool commands.

## Skills

- **Frontmatter:** `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context: fork`, `agent`, `background`, `hooks`, `paths` (globs that auto-activate the skill), `shell`, `metadata`.
- Commands and skills are merged. A plugin skill is invoked as `/plugin:skill`.
- The body can use `$ARGUMENTS`, `$0`/`$1`, `${CLAUDE_SKILL_DIR}`, and `` !`cmd` `` to inject command output.
- Keep `SKILL.md` under 500 lines and put the rest in supporting files.

## Subagents

- **Required:** `name` and `description`.
- **Optional:** `tools`, `disallowedTools`, `model` (`sonnet`, `opus`, `haiku`, `fable`, a full ID, or `inherit`), `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory` (`user`, `project` or `local`), `background`, `effort`, `isolation: worktree`, `color`.
- **Plugin agents ignore `hooks`, `mcpServers`, `permissionMode` and `initialPrompt`.** Ship those through `hooks/hooks.json` and `.mcp.json` instead.

## Hook events

The hooks page lists 35 events, but its summary says 36. Check the list again before freezing it.

| Event | Matcher | Exit 2 blocks? |
| --- | --- | --- |
| SessionStart | startup / resume / clear / compact / fork | No |
| Setup | init / maintenance | No |
| UserPromptSubmit | none | Yes |
| UserPromptExpansion | command name | Yes |
| PreSkillShellCommand | Bash / PowerShell | Yes |
| PreToolUse | tool name | Yes |
| PermissionRequest | tool name | No (JSON decision) |
| PermissionDenied | tool name | No |
| PostToolUse | tool name | No |
| PostToolUseFailure | tool name | No |
| PostToolBatch | none | Yes |
| Notification | notification type | No |
| MessageDisplay | none | No |
| SubagentStart | agent type | No |
| SubagentStop | agent type | Yes |
| TaskCreated | none | Yes |
| TaskCompleted | none | Yes |
| Stop | none | Yes |
| StopFailure | error type | No |
| Interrupt | user / session / system | No |
| TeammateIdle | none | Yes |
| InstructionsLoaded | load reason | No |
| ConfigChange | settings source | Yes (except policy settings) |
| CwdChanged | none | No |
| DirectoryAdded | slash_command / register_repo_root | No |
| FileChanged | literal filenames | No |
| WorktreeCreate | none | Yes (any non-zero) |
| WorktreeRemove | none | Yes (any non-zero) |
| PreCompact | manual / auto | Yes |
| PostCompact | manual / auto | No |
| PreModelSwitch | model name | Yes |
| PostModelSwitch | model name | No |
| Elicitation | MCP server name | Yes |
| ElicitationResult | MCP server name | Yes |
| SessionEnd | clear / resume / logout / prompt_input_exit / other | No |

## Hook mechanics

- **Handler types:** `command`, `http`, `prompt`, `agent`, `mcp_tool`. Shared fields are `if`, `timeout`, `statusMessage` and `once`. Command hooks also take `args`, `async`, `asyncRewake`, `shell` and `onFailure`.
- **Exit codes:**
  - 0 means success, and stdout is parsed as JSON. On UserPromptSubmit, UserPromptExpansion, SessionStart and PostModelSwitch, plain-text stdout is added as context.
  - 2 blocks, with stderr as the reason.
  - Any other code is a non-blocking error unless `"onFailure":"block"` is set.
- **Common JSON fields:** `continue`, `stopReason`, `suppressOutput`, `systemMessage`, `decision`/`reason`, and `hookSpecificOutput.additionalContext` (capped at 10k characters).
- **PreToolUse:** `permissionDecision` is `allow`, `deny`, `ask` or `defer`. Precedence across hooks is deny > defer > ask > allow. `updatedInput` replaces the whole tool input.
- **Stop and SubagentStop:** `decision:"block"` plus a reason keeps Claude working. Check `stop_hook_active` to avoid a block that never clears. There is a cap of 8 consecutive blocks, adjustable with `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`.

## MCP, output styles and marketplaces

- **MCP:**
  - `.mcp.json` holds `{"mcpServers": {...}}`, with `${VAR}` and `${VAR:-default}` expansion.
  - Plugin servers start automatically. Their tools are named `mcp__plugin_<plugin>_<server>__<tool>`, so hook matchers must use that full name.
- **Output styles:** frontmatter `name`, `description`, `keep-coding-instructions`, and the plugin-only `force-for-plugin`.
- **Marketplaces:**
  - `.claude-plugin/marketplace.json` needs `name`, `owner` and `plugins[]`.
  - Install with `claude plugin marketplace add owner/repo`, then `claude plugin install p@mkt`.
