---
name: sources
description: Use when the user runs /soc:sources to build, extend or check the project's source pack in docs/research/sources/ - download the key datasheets and references for the current stage, record a file the user saved by hand, read or search the stored documents, or check that every file is present before a gate. User-invoked only.
argument-hint: "[plan | fetch <url> [title] | add <file> --url <url> [title] | find <regex> [names] | read <name or path> [pages] | list | check]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-source *) mcp__plugin_npu_sources__fetch mcp__plugin_npu_sources__add mcp__plugin_npu_sources__read mcp__plugin_npu_sources__find mcp__plugin_npu_sources__list mcp__plugin_npu_sources__check
---

# /soc:sources — the source pack

## Purpose

Keep every document the project's numbers rest on in one place, downloaded once and readable page by page, so stage owners cite the page a value comes from instead of quoting from memory or from a search snippet. The same operations exist as MCP tools (the plugin's `sources` server) and as the `npu-source` CLI; this command uses whichever the session has.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS`
  - empty or `plan`: plan and download the key documents for the current stage;
  - `fetch <url> [title]`, `add <file> --url <url> [title]`, `find <regex> [names]`, `read <name or path> [pages]`, `list`, `check`: one operation.
- `.npu/state.json` (stage, profile, `as_of` and any per-stage `stage_as_of` date), if the project exists.
- `docs/product-research/competition/competitors.md`, `docs/product-research/concept/mrd.md`, `docs/product-research/requirements/*.md` and `docs/research/*.md`: the products, standards and documents already cited.
- `docs/research/sources/sources.toml`, if it exists: what is already in the pack.

## Outputs

- `docs/research/sources/`: each document as downloaded, its text (`<name>.txt`, a `--- page N ---` line before each page) and `sources.toml` (URL, access date `retrieved`, the document's own date `published` when given, the project `stage` it was recorded in, SHA-256, pages, warnings).
- A chat report: downloaded, already present, refused (with each URL), warnings, and the `[S#]` lines to paste into the documents that cite them.

## Procedure

1. **Show state and the pack.** Captured when this command loaded:

   !`npu-state show || echo "No harness state here - sources still go to docs/research/sources/."`

   !`npu-source list || echo "npu-source did not run here - use the plugin's MCP tools (server: sources) instead."`

2. **Pick the interface.** If the `mcp__plugin_npu_sources__*` tools are present, use them: `fetch`, `add`, `read`, `find`, `list`, `check`. Otherwise run `npu-source fetch|add|text|find|list|check` in Bash (`read` is `text` there). If neither works, say so and stop. Never install software to download or read a PDF (pip, apt, brew, npm): the built-in reader needs nothing.
3. **One operation.** For `fetch`, `add`, `find`, `read`, `list` or `check`, run it with the arguments given, show the result and stop. A title in quotes becomes the `title` argument; `pages` is `7` or `3-5`.
4. **Plan** (empty or `plan`). List the key documents, one line each (product, document, URL), and skip any whose URL is already in `sources.toml`:
   - S1: market reports and workload papers the MRD cites;
   - S2: the datasheet or product brief of every product in the competitor table (top three to five first), the reference products the MVP is scaled from, and the MLPerf result pages used for benchmarks;
   - S3: the standards the requirements cite (interfaces, power states, safety).

   Prefer the vendor's own PDF; find its URL with a web search when the table has only a product page. Show the plan before downloading more than ten documents.
5. **Download.** `fetch` each with a title such as `"<Vendor> <Part> datasheet"`, and with `--published <date>` (MCP: `published`; `YYYY`, `YYYY-MM` or `YYYY-MM-DD`) when the document states its own date (a datasheet revision date, a paper's publication date): the access date alone cannot show that a document existed by the as-of date. A repository file pinned at a commit (a GitHub `blob/<sha>/` or `raw` URL) takes the commit date of that commit: the URL holds only the commit, not its date, so look it up (`git show -s --format=%cs <sha>` in a clone, or the date on the commit's page) and pass it. A page that carries no date at all (a README on a moving branch) gets `--published undated` (MCP: `"undated"`), so `check` stops asking for a date it cannot have. When a site refuses (HTTP 403, a login or cookie page, a time-out), try in order: the direct PDF link on the vendor's product page, a distributor copy of the same document (Mouser, Digi-Key, Farnell; record that URL), a browser tool if the session has one. Otherwise put it on the refused list.
6. **Read the warnings.** A page with no text layer or with unmapped glyphs (`�`) needs the rendered page before any value from it is quoted (`pdf-reading` skill).
7. **Check.** Run `check` (or `npu-source check`). Its `note:` lines (never a failure) name sources published after the as-of date of the stage they serve (the stage's `stage_as_of` date, else the project's `as_of`) and sources accessed after it with no publication date; the sources recorded as `undated` and accessed after it share one summary note. Resolve each: record the document's date with `--published` (the commit date for a pinned repository file), `--published undated` for a page that has none, or cite a later source only to confirm an earlier fact (Low, with an `[A#]`); an undated page cited past the as-of date says so in an `[A#]`. When a live project's stage really works as of a later date than the concept date, tell the user that `npu-state as-of <stage> <date>` records it; do not run it for them, and never in an as-of project whose concept date is deliberately in the past.
8. **Report**: a table of downloaded documents (name, pages, warnings), the refused list with each URL and the line to run after saving it from a browser (`/soc:sources add <file> --url <url>`, or `npu-source add <file> --url <url> --title "<title>"`), and the `[S#]` lines. Remind the user that `sources.toml` is committed and the downloaded files are not.

## Quality checks

```bash
npu-source check     # every file present and unchanged
npu-source list
git check-ignore -q docs/research/sources/x.pdf && echo "downloaded files are ignored"
```

## Pitfalls

- **A copy whose origin you cannot name.** Every source needs the URL it came from; a distributor copy records the distributor's URL and should match the vendor's revision.
- **Guessing when a download fails.** A refused document goes on the refused list; values that depend on it stay `n/a` or Low until the user saves it.
- **Installing PDF tools.** Never install software to read a PDF; `npu-source` and the MCP tools read PDFs with the Python standard library.
- **Access date taken for a publication date.** `retrieved` is the day the file was fetched; the as-of rule is about the document's own date. Record `--published` (for a pinned repository file, its commit date), or `--published undated` when the page has no date; otherwise the note in `check` stays.
- **Committing vendor files.** Projects made before plugin 0.4.0 need two lines in `.gitignore`: `docs/research/sources/*` and `!docs/research/sources/sources.toml`.

## References

- Source-pack guide: `${CLAUDE_PLUGIN_ROOT}/skills/datasheet-mining/references/source-pack.md`
- Reading and citing PDFs: `${CLAUDE_PLUGIN_ROOT}/skills/pdf-reading/SKILL.md`
