---
name: market-sizing
description: Use when S1 needs the market size or adoption potential of a pursued chip idea, when someone asks for TAM, SAM or SOM, segment sizes, unit volumes, attach rates, ASP assumptions, adopters or "how big is the market", or when docs/product-research/concept/market-sizing.md or docs/product-research/concept/market-model.toml is created or edited. Sizes each segment top-down from cited published figures and bottom-up with the bundled market_model.py, in revenue mode (units × attach rate × ASP) for commercial products or adoption mode (designs, tape-outs, users or courses, with optional displaced licence value) for open-source, academic or internal projects; triangulates, runs a sensitivity check, and tags every number [S#] or [A#].
argument-hint: "[IDEA-NN or segment name]"
context: fork
background: false
paths:
  - docs/product-research/concept/market-sizing.md
  - docs/product-research/concept/market-model.toml
---

# Market sizing

## Purpose

Give the business case defensible market numbers for each pursued idea: a top-down range from published figures, a bottom-up model, and an honest account of the gap between them. For a commercial product the numbers are revenue; for an open-source, academic or internal project they are adoption (and, where it can be argued, the licence or royalty value adopters avoid). Every number carries its evidence.

When this skill runs forked it starts without the conversation, so it reads everything it needs from the files under Inputs.

**Other SoCs.** For a non-ML SoC, keep the method and files; units become devices or teams that use that SoC class (for example payment terminals for a secure microcontroller, courses for a teaching SoC).

## Inputs

- `docs/product-research/concept/ideation.md`: the `Pursue` ideas (`IDEA-` IDs), target users and business models. If no idea is marked `Pursue`, stop and report that `product-ideation` must run first.
- `npu-state show --json`: `business_model` (`commercial`, `ip-licensing`, `open-source`, `academic` or `internal`) selects the model mode; `as_of` dates the sizing; `profile` (the primary segment), `automotive` (adds the automotive segment) and the project name. `$ARGUMENTS` may name one idea or segment to size.
- `docs/research/*.md`: the team's own notes.
- The web, through WebSearch and then WebFetch on the primary page (press release, company filing, association statistics, programme or course listings), never an aggregator quote alone.
- Method, verified anchors and pitfalls: [references/market-sizing-method.md](references/market-sizing-method.md).
- Templates: [templates/market-sizing.md](templates/market-sizing.md), [templates/market-model.toml](templates/market-model.toml) (revenue mode), [templates/market-model-ip-licensing.toml](templates/market-model-ip-licensing.toml) (licence fees and royalties) and [templates/market-model-adoption.toml](templates/market-model-adoption.toml) (adoption mode).

## Outputs

- `docs/product-research/concept/market-sizing.md`: no table of the contract's kinds besides the document control table, but every number carries an `[S#]` or `[A#]` tag listed in its `## Sources` or `## Assumptions` section. The H1, then the document control table `| Document | Version | Status | Date | Owner |`, then sections in order: Segments, Top-down sizing, Bottom-up sizing, SAM and SOM, Triangulation, Sensitivity, Conclusion, Sources, Assumptions, Revision history (`| Version | Date | Author | Change |`).
- `docs/product-research/concept/market-model.toml`: the tagged inputs of the bottom-up model, kept so anyone can regenerate the numbers.

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. If it lies in the past, size the market as of that date: use only sources published on or before `as_of`, set `meta.year` to the concept year (or the forecast year the team plans for, stated), and never use later actuals as forecasts. **Research budget.** If web calls are limited, spend them on primary sources for the two or three figures that drive the decision (usually the unit or population count of the largest segment and one top-down anchor); record the rest as `[A#]` assumptions with the reason, and say which figures to verify first. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Pick the mode from the business model.** `commercial` uses revenue mode (`asp` per segment). `ip-licensing` also uses revenue mode, with one segment per revenue stream: `stream = "royalty"` (units are the licensees' shipped devices, `asp` the royalty per unit) and `stream = "licence-fee"` (units are licensed design projects, `asp` the fee per design); the script adds a Revenue streams table. `open-source`, `academic` or `internal` use adoption mode (`meta.mode = "adoption"`, a `meta.unit_label` such as designs, tape-outs, users or courses, and an optional `value_per_unit` for the displaced licence or royalty value). A mixed model (an open core with paid support) sizes the paid part in revenue mode and the open part in a second, adoption-mode file.
3. **Read the pursued ideas** from `docs/product-research/concept/ideation.md` and the profile from state.
4. **Start the file and define segments.** Copy `${CLAUDE_SKILL_DIR}/templates/market-sizing.md` to `docs/product-research/concept/market-sizing.md` and fill the document control table: Document `{{DOC_PREFIX}}-PR-MARKET-SIZING` (replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`), Version `0.1`, Status `Draft`, today's date, Owner `product-manager`, with the matching first row of `## Revision history`; bump the minor version and add a revision row on every later change, and never set `Approved` or `1.0` yourself (the gate skill does that at G1). Then define one segment per pursued idea and end market. For each, write the unit definition (what one unit or adopter is), buyer or adopter, business model, year, region and currency in `## Segments`. Two segments must not count the same device or team twice. With `automotive` true, add the automotive segment: vehicles produced per year times the share fitted with the target function, at the AEC-Q100 temperature grade the function needs; note the longer design-in cycle and product lifetime, and use them for the ramp and the year range (reference section 12).
5. **Size top-down.** Aim for two independent published figures per segment; under a tight research budget, one primary figure plus a stated reason is acceptable. Search, then WebFetch the primary page and record publisher, title, date, URL, retrieval date, scope and value as `[S#]`. Where the published scope is wider than the segment, convert it with an explicit scope share tagged `[A#]`. In adoption mode, anchors are counts (design starts, courses, tape-outs per year). Report a range, never one source's number.
6. **Write the bottom-up inputs.** Copy the template that matches the mode to `docs/product-research/concept/market-model.toml`. Per segment set `units`, `attach_rate`, `asp` or `value_per_unit`, `serviceable_share` and `obtainable_share`, each tagged. When segments count different things (PCs and design projects), give each a `unit_label`: the script adds money across segments but totals unit counts per unit label, never across different units. Number the `[tags]` exactly as `market-sizing.md` numbers its Sources and Assumptions, because the pasted block cites them verbatim; a tag cited only in that document's prose, or inside another tag's text, counts as used (the script reads `market-sizing.md` beside the TOML, or `--host PATH`). When a source and an assumption both stand behind a value (a published count grown to the model year), give both: `tag = ["S1", "A2"]`. Add each `[[top_down]]` anchor with its scope share, and tag `meta.max_ratio`.
7. **Run the model:**

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/market_model.py" docs/product-research/concept/market-model.toml --strict
   ```

   Paste the output unedited under `## Bottom-up sizing`. Write `market-sizing.md` before the first run (or pass `--host`), so tags cited only in its prose are not reported as unused. Exit 1 lists every input error, or says an anchor is outside tolerance: fix the inputs, or explain the gap under `## Triangulation` and rerun without `--strict`. Exit 2 means the path or the TOML syntax is wrong. `--json` gives the same numbers for other tools.
8. **Justify SAM and SOM.** Under `## SAM and SOM`, explain each serviceable filter (interface, power envelope, OS and driver support, open PDK and tool access, channel, region) and the obtainable share (comparable entrants or projects, sales or community capacity, design-win or course cycle). If the business case needs a ramp, give the share for each year after launch, each tagged.
9. **Triangulate.** Compare the bottom-up TAM with each comparable top-down figure using the ratio the script prints. State which inputs drive the gap and whether agreement rests on an assumption (a scope share is one).
10. **Run sensitivity.** Vary the two least certain inputs to justified low and high values (rerun the script on copies of the TOML) and tabulate the SOM at each, tagged.
11. **Conclude.** Per segment: TAM, SAM and SOM as ranges (money, adopters, or both), confidence (High, Medium or Low) and the evidence that would change them.
12. **List evidence.** Every tag used appears once under `## Sources` (publisher, title, date, URL, retrieval date) or `## Assumptions` (statement, reasoning, who should confirm). Delete every `EXAMPLE` line.

## Quality checks

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/market_model.py" docs/product-research/concept/market-model.toml --strict
npu-trace validate docs/product-research/concept/market-sizing.md
npu-gate check G1 --partial S1      # artifacts_exist and no_placeholders for this file
grep -n "EXAMPLE" docs/product-research/concept/market-sizing.md docs/product-research/concept/market-model.toml   # must print nothing
```

Then check by reading:

- Every number carries a tag that is defined in the same file; derived numbers carry the tags of their inputs.
- The mode matches `business_model`; an open-source, academic or internal project shows no revenue it does not have.
- The document control table and the revision history agree (`docs_versioned` in the partial G1 check); with `automotive` true, the automotive segment is sized.
- Each segment has two independent top-down figures, or the file says why it has fewer; no source is dated after `as_of`.
- Units, year and currency agree between the TOML, the tables and the prose; the generated tables match a fresh script run.

## Pitfalls

- **One source, one number.** Published edge-AI figures disagree by about two times for the same year because their scopes differ (see the reference); use ranges.
- **Revenue for a free product.** Open-source, academic and internal projects have no ASP; size adopters and, where it can be argued, the licence or royalty value they displace.
- **Scope mismatch.** "Edge AI hardware" includes CPUs and GPUs in every device; your part is one slice. Make the slice an explicit `[A#]` share.
- **Hindsight.** With a past `as_of`, later actuals are not forecasts.
- **Paywalled numbers.** Cite only what the public page states, not what the paid report might contain.
- **SOM as a forecast.** SOM is the share you could win, not booked revenue or committed adopters.
- **Mixed years or currencies.** Convert explicitly and tag the rate.
- **Double counting.** A laptop counted once in a module segment and again in an IP segment.
- **Hand-edited output.** Edit the TOML and rerun; never patch the generated tables.

## References

- [references/market-sizing-method.md](references/market-sizing-method.md): definitions, source hierarchy, verified anchors (retrieved 2026-12-13), unit drivers, SAM and SOM filters, sensitivity, adoption mode, as-of dates and research budget, script reference.
- [templates/market-sizing.md](templates/market-sizing.md), [templates/market-model.toml](templates/market-model.toml) and [templates/market-model-adoption.toml](templates/market-model-adoption.toml).
- `${CLAUDE_SKILL_DIR}/scripts/market_model.py`: bottom-up model in revenue or adoption mode, with a top-down cross-check (standard library only).
- Contract §2 (paths) and §4 (evidence tags): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
