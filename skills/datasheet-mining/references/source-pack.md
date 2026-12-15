# The source pack: download, read and cite datasheets

Last checked 2026-12-15. Every competitor, benchmark and requirement number rests on a document. This guide says how a project keeps those documents in one place, how to read PDFs without installing anything, and how to cite the page a number comes from.

## 1. Plan the pack

Before mining, list the key documents, one line each (product, document, URL):

- the datasheet or product brief of each of the top three to five competitors;
- the reference products the MVP is scaled from;
- MLPerf, MLPerf Client or MLPerf Tiny result pages for the matching suite (https://mlcommons.org/benchmarks/);
- the standards the requirements will cite (interfaces, safety, power states).

Prefer the vendor's own PDF. Product pages change without notice, so download the datasheet behind them.

## 2. Download

The plugin's `sources` MCP server offers the same operations as tools: `fetch`, `add`, `read` (the CLI's `text`), `find`, `list` and `check` (in Claude Code `mcp__plugin_npu_sources__fetch` and so on). Use them when they are present; otherwise use the `npu-source` CLI shown below. `/npu:sources` runs the whole plan.

```bash
npu-source fetch https://vendor.example/ds/part.pdf --title "Vendor Part datasheet"
```

It stores the file and its text in `docs/research/sources/`, records the URL, SHA-256 and retrieval date in `docs/research/sources/sources.toml`, and prints the `[S#]` line to paste into `## Sources`. Fetching the same URL again updates it. A product web page works too (`.html` plus its text).

### When the site refuses

A refused download prints the reason (`HTTP 403 Forbidden`, a time-out, or `expected a PDF but got a web page` for a login or cookie wall). In order:

1. Find the direct PDF link on the vendor's product page (fetch the page and look for the datasheet link), and fetch that.
2. Try a distributor copy of the same document. Mouser, Digi-Key and Farnell host vendor datasheets. Record the URL you used.
3. If the session has a browser tool, download the file there.
4. Otherwise ask the user to save the file from a browser, then record it:

   ```bash
   npu-source add ~/Downloads/part.pdf --url https://vendor.example/ds/part.pdf --title "Vendor Part datasheet"
   ```

Never use a copy whose origin you cannot name. Never guess a value because the document was not reachable: write `n/a`, mark the row Low and list the document as missing.

## 3. Read

```bash
npu-source find "NETD|supply current|frame rate" part -i   # where is it? source, page, line
npu-source text part --pages 4-6                            # the pages around it
```

The stored text (`docs/research/sources/<name>.txt`) has a `--- page N ---` line before each page, so it can also be opened or searched with any file tool. Tables keep their columns apart with two or more spaces.

**Never install software to read a PDF** (pip, apt, brew, npm). `npu-source` reads PDFs with Python's standard library, including files that are encrypted but open without a password. When poppler is already installed, `--engine pdftotext` gives a second reading to compare (poppler: https://poppler.freedesktop.org/).

Warnings come with the text:

- **no text layer on page N**: the page is scanned or drawn as an image. Read the rendered page instead (an image-capable file reader, or ask the user for the value and its page). Values from such a page are at most Medium unless you read the rendered page yourself.
- **glyphs on page N have no Unicode mapping**: a font on that page has no character map, so its characters show as `�`. Check any number from that page against the rendered page before quoting it.
- A `�` inside a number is a character the PDF does not map, never something to delete: `0�2420` in the MLX90640 equations is `0x2420`, and dropping the `�` would give the wrong number `02420`. Bullets from picture fonts (Wingdings) also show as `�` but raise no warning.
- **the PDF needs a password**: ask the user for an unprotected copy. Do not try to break the protection.

## 4. Cite

Paste the `[S#]` line that `fetch` printed into the document's `## Sources`, replacing `undated` with the document's revision date (its revision history or page footer), and give the page where the value sits, for example "NETD 50 mK [S3] (p. 4)" in prose, or "[S3] p. 4" in a Source cell. The line names the local copy and its SHA-256, so a reviewer can open the exact file.

Confidence follows the reading:

| Confidence | When |
| --- | --- |
| High | The value was read in this run from the vendor's datasheet, databook or reference manual in the source pack, with conditions, and its page is cited |
| Medium | Product brief, product page or press release; or a datasheet value read from a page with a warning above |
| Low | Third-party or derived, undated, older than about 18 months, conflicting, or the document could not be downloaded |

## 5. Keep

`sources.toml` is committed. The downloaded files and their text are not (the harness `.gitignore` keeps them out, since vendors rarely allow redistribution). On a fresh clone, or before a gate, run:

```bash
npu-source check    # lists missing or changed files with the command that restores each
npu-source list
```
