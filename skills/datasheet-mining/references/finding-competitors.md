# Finding competitors: where to look, how to dedupe, how to date

Reference for the `datasheet-mining` skill. Written 2026-12-13, revised 2026-12-14. Suite names and versions change; re-check them on the cited pages before use.

## 1. Build the candidate list

Work from broad to narrow and write down where each candidate came from.

| Channel | What it gives | How to use it |
| --- | --- | --- |
| Seed list (`seed-landscape.md`) | Commercial products and primary-source URLs found when the plugin was written | Start here; every entry must be re-verified |
| Open IP list (`open-ip-landscape.md`) | Open-source NPUs and SoCs a buyer could adopt instead | Use it for licensable IP, pilot tiles and open roots of trust (skip it in blind evaluations; see `${CLAUDE_PLUGIN_ROOT}/evals/socs/README.md`); without it, search open-hardware repositories and conference papers |
| MLPerf result tables | Vendors that submitted audited results in a suite | Inference Edge for edge accelerators and IP, Client for PC NPUs, Mobile for phone SoCs, Tiny for microcontroller-class ML, Datacenter only for the datacenter profile [S1] [S2] [S3] [S5] |
| IP vendor catalogues | Licensable NPU IP and its configurations | Arm, Cadence, Ceva, MIPS (ARC NPX), VeriSilicon and others; one row per configuration you compare |
| Conference programmes | Disclosed architectures and measured silicon | Hot Chips, ISSCC, VLSI Symposium; papers with measured silicon can be High |
| Trade shows and press | New and announced products | CES, Computex, Embedded World; press is Low until a vendor document confirms it |
| Distributors | Availability, package, sometimes price | Mouser, Digi-Key and similar; availability and price only |

Search queries that work:

- `"<segment>" NPU datasheet filetype:pdf`, `"<product>" product brief pdf`
- `site:<vendor domain> "<product>" TOPS`
- `"<product>" Hot Chips` or `"<product>" ISSCC` for disclosed architectures
- `MLPerf Inference Edge results <round>` and the submitter list on mlcommons.org

Keep products that sell into the segment now or will within the program's horizon (from the MRD). List everything you drop, with the reason, under `## Gaps and conflicts`.

## 2. As-of projects (a concept date in the past)

Read `as_of` from `npu-state show --json`. When it is earlier than today:

- Competitors are products **announced on or before `as_of`**; later products are out of scope, even if they would win today.
- Cite sources **dated on or before `as_of`** (datasheets, press releases, papers, archived pages). A later source may only confirm an earlier fact; then mark the row Low and say so in an `[A#]`.
- Benchmark suites that did not exist on `as_of` are not used; "no public benchmark existed" is a valid finding.
- `competitors.py lint --as-of <date>` (or the state file) warns on rows that cite sources dated after `as_of`.

## 3. Research budget

When web calls are limited (for example an eval run with a fixed budget), spend them in this order and stop when the budget runs out:

1. The **primary source of the top three to five competitors** in the segment (datasheet or product brief), one fetch each.
2. One **benchmark source** for the segment (MLPerf results page or the vendor's own benchmark note).
3. Every other candidate: keep the row with what an existing tagged note or a single search result gives, set **Confidence Low**, and add an `[A#]` line saying it was not fetched in this run.

Record the budget and what was skipped under `## Gaps and conflicts`, so the next run knows where to spend.

## 4. Dedupe

1. Generate the ID with `competitors.py id "<Vendor>" "<Product>"`. Same ID means same product; a configuration in parentheses is left out of the ID.
2. **Renames and acquisitions.** Record the current owner and product name, and put the former name in Gaps and conflicts (for example Kinara's Ara-2 is now sold as NXP Ara240 [S4]).
3. **Same silicon, several form factors.** A chip, its M.2 module and its PCIe card share one row; state module-level memory and power as such.
4. **Product families.** One row per SKU the segment buys; do not average across SKUs.
5. **Configurable IP.** One row per configuration you compare; name the configuration in Product in parentheses (`Ethos-U85 (256 MACs)`). The ID may omit it (`COMP-arm-ethos-u85`) or add a short suffix (`COMP-arm-ethos-u85-256`); two configurations need two different IDs.
6. **Platform versus engine.** For client SoCs the row is the NPU engine, not the whole chip.

## 5. Dates and staleness

- Record the publication date of each source (or "undated") and the access date.
- Record product status in Gaps and conflicts when it matters: announced, sampling, generally available, end of life.
- Default policy: re-check any product data older than about 18 months before G1, and mark rows Low when only an old or undated source exists.
- When a newer source contradicts an older one from the same vendor, the newer wins; keep the older under Gaps and conflicts.

## 6. When the trail goes cold

- No datasheet: use the product page or brief (Medium) and list the missing values as `n/a`.
- Only press coverage: Low, and look for the vendor's own release to cite instead.
- Contradictory vendor pages: cite both, keep the more conservative figure, Low until resolved.

## Sources

- [S1] MLCommons, "MLPerf Inference: Edge" results page (v6.1), https://mlcommons.org/benchmarks/inference-edge/ (accessed 2026-12-13)
- [S2] MLCommons, "MLPerf Client" benchmark page (v2.5), https://mlcommons.org/benchmarks/client/ (accessed 2026-12-13)
- [S3] MLCommons, "MLPerf Mobile v6.0", 15 June 2026, https://mlcommons.org/2026/06/mlperf-mobile-v6/ (accessed 2026-12-13)
- [S4] NXP, "Ara240 discrete NPU" fact sheet, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-13); the ownership change is noted in the plugin's landscape research, `${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`
- [S5] MLCommons, "MLPerf Tiny" benchmark page (v1.4 results), https://mlcommons.org/benchmarks/inference-tiny/ (accessed 2026-12-14)
