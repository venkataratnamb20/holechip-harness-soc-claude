# PDF reading and the source pack: evaluation

Date: 2026-12-15. Plugin version 0.4.0.

## Why

A user's S2 run (an LIR thermopile array project) mined ten competitor parts: Grid-EYE AMG8833, Melexis MLX90640/41/42, Heimann HTPA8x8d and HTPA32x32d, and others. It ended with 4 rows at Medium, 6 at Low and none at High, for three reasons:

1. Vendor pages refused the environment's downloads.
2. The datasheets were PDFs that the environment could not read.
3. Installing a PDF reader (`poppler-utils`) was blocked by auto mode, correctly, because installing software to get past a block weakens oversight.

The datasheet-mining skill allows High only for a vendor datasheet that states the conditions, so without a way to read the datasheet no row could reach High.

## What changed

- **A built-in PDF reader** (`lib/npu_harness/pdfobjects.py`, `pdfcrypt.py`, `pdffonts.py`, `pdftext.py`, standard library only). It covers:
  - classic and stream cross-reference tables, object streams and repair by scanning;
  - Flate, LZW, ASCIIHex, ASCII85 and RunLength filters, with PNG and TIFF predictors;
  - files encrypted with RC4 40/128 or AES 128/256 (revisions 2–6) that open without a password;
  - Type1, TrueType, Type3 and Type0 fonts with standard encodings, `/Differences`, glyph names and ToUnicode CMaps;
  - a layout pass that keeps table columns apart, keeps sub- and superscripts on their line and puts rotated text after the body.

  It warns about pages with no text layer and pages whose fonts have no character map.
- **Unmapped glyphs are shown, not dropped.** A glyph the PDF does not map prints as `�`. Dropping it can make a wrong number: in the MLX90640 equations, `0x2420` with an unmapped `x` became `02420`. Bullets from picture fonts (Wingdings, Webdings) also print as `�` but do not count toward the warning. Before this change, 22 bullets put a warning on the MLX90640 page that holds the key specifications.
- **`npu-source`**, the fifth CLI, keeps a project's source pack in `docs/research/sources/`:
  - `fetch` downloads a datasheet or page;
  - `add` records a file the user saved from a browser;
  - `text` and `find` read it page by page;
  - `list` and `check` keep it honest.

  `sources.toml` records the URL, retrieval date and SHA-256 and is committed; the vendor files are not.
- **The `sources` MCP server** (`npu-source mcp`, `lib/npu_harness/mcp_source.py`): the same six operations as tools (`fetch`, `add`, `read`, `find`, `list`, `check`), so an agent without shell access can download and read PDFs. It is declared for Claude Code (`.mcp.json`), Codex and Cursor. **`/npu:sources`** plans the key documents for a stage, downloads them and lists the refused ones. The **`pdf-reading`** skill says how to find a value, read it with its conditions and cite the page.
- **Skills and agents** (datasheet-mining, compete, research, competitive-analyst, research-librarian, the project templates and the Cursor/Antigravity rule) download sources with `npu-source`, cite the page, never install software to read a file, and name every refused download so the user can save it and run `npu-source add`. High confidence now requires that the value was read from a cited page of the source pack.

## Method

`evals/pdf_extraction.py` reads every PDF in a corpus with both engines and compares their text with poppler's `pdftotext -layout` as the reference. It reports token recall, precision and recall over tokens holding a digit. A `�` counts as a separator, since pdftotext prints a space there, and is also counted on its own. Means cover files that both engines read and whose reference has at least 50 tokens.

```bash
python3 evals/pdf_extraction.py <corpus> --out evals/reports/pdf-extraction/corpus.md
python3 evals/pdf_extraction.py tests/fixtures/pdf --out evals/reports/pdf-extraction/fixtures.md
```

The corpus is 18 distinct real datasheets and documents (714 pages) taken from public GitHub repositories of SparkFun, Adafruit, Melexis and Arduino. They include:

- the Melexis MLX90640 datasheet, one of the parts in the user's run;
- Bosch BME280;
- ST LSM6DSO and STM32;
- TI TMP236, ADI MAX22211 and Broadcom APDS-9960;
- Arduino board datasheets;
- an assembly drawing, a scanned test record and a schematic.

The vendor files are not in this repository. `tests/fixtures/pdf/` holds eight small PDFs made for the tests: six encrypted files from qpdf, a reportlab datasheet with symbols, a table, rotated text and Courier, and a LibreOffice brief with sub- and superscripts, ligatures and CJK.

## Results

| Set | Files | Pages | Mean recall | Mean precision | Mean number recall | Errors |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Real corpus ([corpus.md](corpus.md)) | 18 | 714 | 0.989 | 0.993 | 0.978 | none |
| Fixtures ([fixtures.md](fixtures.md)) | 8 | 8 | 0.990 | 0.990 | 1.000 | `needs-password.pdf`, refused with "the PDF needs a password to open" as intended |

- Every encrypted fixture (RC4 40, RC4 128, AES 128, AES 256 revisions 5 and 6) reads in full.
- The slowest file is the 54-page BME280 datasheet at 3.9 s. Every other file reads in under 2 s.
- Five files match the reference exactly. Fourteen of the 17 measured files reach recall 0.98 or more.

### MLX90640 trial

The MLX90640 datasheet was put into a scratch project with `npu-source add`. `npu-source find "NETD|refresh rate|current consumption|supply voltage" -i` found every key value on page 1, a page with no warning:

- NETD 0.1 K RMS at 1 Hz;
- programmable refresh rate 0.5–64 Hz;
- 3.3 V supply;
- current consumption under 23 mA.

Each can be cited as `[S#] p. 1`, which meets the High rule. `npu-source check` confirmed the file and its hash. Pages 22–29 and 35–47 hold the calibration equations in a Cambria Math subset without a character map. They carry a warning, as they should.

### Where the engines differ

- **Fonts without a character map** (STM32 pp. 15, 38, 60, 65, 103; LSM6DSO application note DM00133076 pp. 24, 30–31, 34–40, 93; MLX90640 equation pages). Neither engine can know these characters. pdftotext prints raw codes, spaces or nothing; the built-in reader prints `�` and warns with the page numbers. This accounts for most of the lower recall on those three files.
- **Tokenisation of subscripts and footnotes** ("VDD" against "V DD", "I2C" with a superscript, footnote markers next to numbers). Both texts carry the same characters but split them differently; this is most of the remaining gap.
- **Drawings and schematics** (RT-072, recall 0.957). Labels scattered over a drawing come out in a different order.
- **No text layer** (the SparkFun Grid-EYE schematic and three scanned pages of the BME280 test record). Both engines get nothing, and the built-in reader warns that those pages must be read from the rendered PDF.

## MCP server, command and skill

| Check | Result |
| --- | --- |
| Unit and stdio tests (`tests/cli/test_mcp_source.py`, `tests/integration/test_mcp_server.py`) | 47 tests; `mcp_source.py` at 100 % line and branch coverage; the server started from `.mcp.json` answers a full session over real pipes |
| Official MCP Python SDK 2.3.0 as the client (its newest protocol is 2026-07-28) | It probes `server/discover`, gets `-32601`, falls back to `initialize` as the specification says, and agrees on 2025-11-25. It accepts all six tool definitions |
| `add` of real datasheets through the SDK | MLX90640 60 pages in 1.5 s, STM32 151 pages in 1.4 s, BME280 54 pages in 4.0 s |
| `find` `NETD\|refresh rate\|current consumption\|supply voltage` on MLX90640 | 0.01 s; the four key values, all on page 1 |
| `read` page 1 of MLX90640 | 1,508 characters; NETD 0.1 K and 0.5–64 Hz present; the 22 `�` are Wingdings bullets |
| `read` all of STM32 | Stops at page 14 (39,482 characters) with "call read with pages "15-151" for the rest" |
| Errors | Page 999 and a non-boolean `ignore_case` come back as tool errors the model can correct; an unknown tool is JSON-RPC `-32602` |
| `fetch` of the MLX90640 datasheet from GitHub over HTTPS | 60 pages in 2.2 s, stored with its text and SHA-256; `check` then reports 4 sources present and unchanged |
| `claude --plugin-dir . plugin details npu` | 38 skills including `sources` and `pdf-reading`, and the MCP server `sources`; the two skills add about 200 tokens to every session |
| `claude plugin eval` suite in `evals/plugin/` (4 cases) | Loads with no warnings once the tools are granted. Not run here: this container has no signed-in model and no sandbox for Bash |

Run the agent evaluation on a machine where Claude Code is signed in:

```bash
claude plugin eval . --scaffold --mocks off --allow-tools Bash WebFetch "mcp__plugin_npu_sources__*"
```

It compares the plugin with a no-plugin baseline on four cases:

- `datasheet-from-url`: the LIR case, with values from a downloaded datasheet;
- `local-datasheet-question`: maximum against typical current in a local PDF;
- `sources-command-fetch`: `/npu:sources fetch`;
- `unrelated-question`: no PDF tools for a general question.

Not tested here: Codex and Cursor loading their `mcp.json` (both files follow those tools' documented formats, and `plugin_health.py` checks them), and `claude mcp list`, which starts a project's servers only after the user trusts the folder.

## Limits

- Characters in fonts without a character map stay unknown (`�`). The value must be read from the rendered page.
- Scanned pages have no text. They need an image-capable reader or the user.
- Vendor sites that refuse automated downloads still refuse. The skills now say what to try next: the direct PDF link, a distributor copy, a browser tool, or the user saving the file and running `npu-source add`. They also report the refused documents instead of guessing.
- The comparison uses pdftotext as the reference, so where pdftotext is wrong, agreeing with it scores as correct. For the cases that matter most here (numbers in key-feature lists and specification tables), the fixtures check exact values against known text.

## Re-running the LIR analysis

In the LIR project:

1. Run `/npu:compete` again. The analyst now builds the source pack first.
2. For each part, it fetches the vendor datasheet (or a distributor copy) and reads it with `npu-source text` and `npu-source find`.
3. It reports any document a site refused. Save those from a browser and run `npu-source add <file> --url <url> --title "<Vendor> <Part> datasheet"`.

The candidates for High are the rows whose values come from a cited datasheet page with stated conditions (NETD, frame rate, supply, current, field of view, resolution).
