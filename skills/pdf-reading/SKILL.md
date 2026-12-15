---
name: pdf-reading
description: Use when a PDF must be read, searched or quoted - a vendor datasheet, application note, paper, standard, market report or a file the user attached - or when a PDF reader seems missing or fails. Reads text page by page with the plugin's source-pack MCP tools (read, find) or the npu-source CLI with nothing to install, finds values before reading whole documents, handles scanned pages and unmapped glyphs, and cites the page of every value.
argument-hint: "[PDF path or stored source name] [what to find]"
---

# PDF reading

**Task.** Read the PDF, stored source or question given as arguments: `$ARGUMENTS`. If that is empty, read the document the current task names.

## Purpose

Get values out of PDFs reliably and show where each came from. Datasheets bury the numbers that matter (NETD, supply current, frame rate, TOPS, power) in tables with conditions and footnotes; reading the right page, with its conditions, and citing that page is what makes a value High confidence instead of a guess.

**Other SoCs:** identical.

## Inputs

| Input | Use |
| --- | --- |
| The plugin's `sources` MCP server: `mcp__plugin_npu_sources__read`, `mcp__plugin_npu_sources__find`, `mcp__plugin_npu_sources__fetch`, `mcp__plugin_npu_sources__add`, `mcp__plugin_npu_sources__list`, `mcp__plugin_npu_sources__check` (Claude Code names; other tools show them under the server `sources`) | First choice |
| `npu-source text <name or path> --pages 3-5`, `npu-source find "<regex>" -i` | When the MCP tools are absent |
| `docs/research/sources/sources.toml` and `<name>.txt` | The stored pack; the text files can be searched with any file tool |
| The rendered PDF (an attachment the session shows, or the user) | Pages with no text layer or with `�` in the values |

## Outputs

The values asked for, each with its unit, its conditions (min/typ/max, temperature, supply, mode) and its citation `[S#] p. N`, written where the calling task wants them (a table row, a research note, a reply), plus any warning that limits confidence. A PDF that backs a project number is stored in `docs/research/sources/` (`fetch` or `add`) so the citation can be checked later.

## Procedure

1. **Pick a reader**, in this order: the `sources` MCP tools; the `npu-source` CLI; a PDF the session shows directly (still `add` it to the pack if its values will be cited). Never install software to read a PDF (pip, apt, brew, npm, poppler). If no reader works, say so and ask the user for the values and their pages. In Codex or Cursor, pass `project_dir` (the project's absolute root) when a tool works in a different folder.
2. **Get the document into the pack** when it backs a project number: `fetch` with a title such as `"<Vendor> <Part> datasheet"`; when the site refuses, ask the user to save it from a browser and `add` it with its URL (source-pack guide §2).
3. **Find before reading.** Search with the parameter and its synonyms, for example `NETD|noise equivalent`, `supply current|current consumption|I_?DD`, `frame rate|refresh rate`, `TOPS|TOPS/W`. Then read only those pages plus the conditions or notes table, with `read` and `pages`. A long reading stops at a page boundary and names the pages to ask for next.
4. **Read the value with its conditions.** Table columns are separated by two or more spaces; read the header row to tell min, typ and max apart. Keep the unit, the test conditions and any footnote marker.
5. **Heed the warnings.**
   - **no text layer on page N**: scanned or drawn; read the rendered page or ask the user. Without that, the value is at most Medium.
   - **glyphs … have no Unicode mapping**: the font has no character map and those characters show as `�`. Check the value against the rendered page. Never delete a `�` from a number: `0�2420` is `0x2420`. Bullets from Wingdings-type fonts also show as `�` but raise no warning.
   - **needs a password**: ask the user for an unprotected copy.
6. **Cite.** Use the `[S#]` line that `fetch` or `add` printed (replace `undated` with the document's revision date) and the page: `NETD 0.1 K RMS at 1 Hz [S3] (p. 1)`, or `[S3] p. 1` in a Source cell.

## Quality checks

- Every value carries a unit, its conditions and `p. N`.
- No value from a warned page is quoted without the rendered-page check, or it is marked Medium with the reason.
- `npu-source check` (or the `check` tool) passes for the sources cited.

```bash
npu-source find "<the value as quoted>" <name>   # the quoted value is on the cited page
npu-source check
```

## Pitfalls

- **Reading whole documents.** A 150-page datasheet floods the context; search first, then read pages.
- **Typical for maximum.** Power and current tables give typ and max side by side; the requirement usually needs max.
- **Drawings and figures.** Labels on diagrams come out in drawing order, not reading order; confirm figure values on the rendered page.
- **Summary pages.** A distributor's or search engine's summary is not the datasheet; read the datasheet page.
- **Micro signs.** `µ` and `μ` are the same prefix; do not treat them as different units.

## References

- Source-pack guide (download, refusal routes, confidence): `${CLAUDE_PLUGIN_ROOT}/skills/datasheet-mining/references/source-pack.md`
- How well the built-in reader matches poppler on real datasheets: `${CLAUDE_PLUGIN_ROOT}/evals/reports/pdf-extraction/report.md`
