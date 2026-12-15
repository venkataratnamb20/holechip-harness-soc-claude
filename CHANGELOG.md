# Changelog

All notable changes to the `npu` plugin. Versions follow [Semantic Versioning](https://semver.org/); the version is the same in `pyproject.toml`, `lib/npu_harness/__init__.py` and every tool's manifest.

## 0.4.0 — 2026-12-15

Datasheets that agents can download, read and cite, with no software to install.

### Added

- `npu-source`, the fifth CLI: `fetch` downloads a datasheet, paper or page into the project's source pack (`docs/research/sources/`), `add` records a file the user saved from a browser, `text` and `find` read it page by page, `list` and `check` keep it honest. `sources.toml` records URL, date and SHA-256 and is committed; the files are not (the harness `.gitignore` keeps them out).
- A PDF reader in the standard library (`lib/npu_harness/pdfobjects.py`, `pdfcrypt.py`, `pdffonts.py`, `pdftext.py`). It handles object streams, xref streams, all common filters, RC4 and AES encryption that opens without a password, standard encodings, glyph names, ToUnicode CMaps and Type0 fonts, and a layout pass that keeps table columns. It warns about scanned pages and fonts without a character map. Unmapped glyphs print as U+FFFD instead of vanishing, so a number is never silently changed.
- The `sources` MCP server (`npu-source mcp`, `lib/npu_harness/mcp_source.py`, standard library only): tools `fetch`, `add`, `read`, `find`, `list` and `check` over stdio, so agents download and read PDFs without shell access. `read` stops at a page boundary and names the next pages; tool errors come back as results the model can act on. Declared for Claude Code (`.mcp.json`), Codex (`.codex-plugin/mcp.json`) and Cursor (`.cursor-plugin/mcp.json`); `plugin_health.py` checks every MCP config.
- `/npu:sources`: plans the key documents for the current stage, downloads them, lists the ones a site refused with the command to add them by hand, and checks the pack. Also runs single operations (`fetch`, `add`, `find`, `read`, `list`, `check`).
- The `pdf-reading` skill: pick a reader (MCP tools, then the CLI), find before reading, read values with their conditions, handle scanned pages and unmapped glyphs, cite `[S#] p. N`. The competitive analyst and the research librarian preload it.
- The source-pack guide (`skills/datasheet-mining/references/source-pack.md`): plan the pack, download, what to do when a site refuses, read, cite by page, keep.
- An agent eval suite for `claude plugin eval` in `evals/plugin/` (four cases with free graders, compared with a no-plugin baseline) and its consistency tests.
- `evals/pdf_extraction.py` and [the PDF evaluation](evals/reports/pdf-extraction/report.md): on 18 real datasheets (714 pages), mean token recall 0.989, precision 0.993 and number recall 0.978 against poppler's pdftotext.

### Changed

- datasheet-mining, `/npu:compete`, `/npu:research`, the competitive analyst and the research librarian download primary sources with `npu-source`, cite the page and never install software to read a PDF; they report every refused download so the user can save it and run `npu-source add`. High confidence needs a value read from a cited page of the source pack.
- The project templates (`CLAUDE.md`, `AGENTS.md`, `.gitignore`) and the Cursor/Antigravity rule describe the source pack.

## 0.3.0 — 2026-12-14

Multi-tool support, laid out like ECC: one source of skills, agents, rules and hooks, with one manifest per tool.

### Added

- Codex: `.codex-plugin/plugin.json`, the `holechip` marketplace in `.agents/plugins/marketplace.json`, and `hooks/codex-hooks.json` (session context, the freeze guard on `Bash` and `apply_patch`, the exit check).
- Cursor: `.cursor-plugin/plugin.json`, the always-on rule `rules/npu-harness.mdc` and `hooks/cursor-hooks.json` (`beforeShellExecution`, and `preToolUse` for `Write` and `Delete`).
- Antigravity (experimental): `.antigravity-plugin/plugin.json` and `.antigravity-plugin/hooks.json`.
- `scripts/install.py` with `install.sh` and `install.ps1`: installs the CLIs (pipx or pip), then Claude Code, Codex, Cursor and Antigravity. For Cursor and Antigravity without a plugin install, it copies the skills as `npu-<skill>` with real paths. `--dry-run` prints the plan.
- `npu-guard --hook` reads each tool's pre-tool hook payload and answers in that tool's format (`lib/npu_harness/hosts.py`). Codex cannot ask the user, so a command that needs approval is denied there with instructions to ask.
- `/npu:init` (harness-setup) also writes a short `AGENTS.md` that points Codex, Cursor and Antigravity at the project's `CLAUDE.md`. The five examples have one too.
- `AGENTS.md` for agents working on this repository, and this changelog.
- `scripts/plugin_health.py` checks every tool's manifest, the marketplaces and that all versions agree.

## 0.2.0 — 2026-12-14

### Fixed

- claude.ai and Cowork refused the plugin ("1 plugin failed validation") because it had a top-level `bin/` folder. The CLI launchers moved to `scripts/cli/`; a SessionStart hook puts them on PATH in Claude Code, and `plugin_health.py` now rejects a top-level `bin/`.

### Added

- The library installs with pip (`pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`) and provides `npu-state`, `npu-gate`, `npu-trace` and `npu-guard` as console scripts, with the gate configuration and schemas packaged.
- `npu-state env [--hook]` prints or persists the PATH line for the CLIs.

## 0.1.0 — 2026-12-14

First release: main stage 1, product research (S0–S3, gates G0–G2).

- 13 command skills, 23 capability skills, 8 subagents and the Claude Code hooks.
- The four CLIs, the gate configuration and JSON Schemas.
- Sky130 by default; `/npu:init` asks for the segment, PDK and shuttle, tile, tracker, automotive profile and EDA vendor.
- Git versioning of documents with gate tags.
- Six evaluation runs and five example projects, each scored against a market quality bar.
