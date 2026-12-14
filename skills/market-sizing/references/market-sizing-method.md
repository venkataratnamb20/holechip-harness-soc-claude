# Market sizing method for chip products

Long-form guidance for the `market-sizing` skill. Figures quoted below were read from the cited public pages on 2026-12-13; re-verify before relying on them, and tag them `[S#]` in your own file.

## 1. Definitions

| Term | Meaning for a chip product | Formula in `market_model.py` |
| --- | --- | --- |
| Units | Devices shipped per year in the segment, in the model year | input |
| Attach rate | Fraction of those devices that need a part of our class | input |
| ASP | Average selling price of our part to its buyer (module price to the OEM, chip price to the module maker, or royalty per unit for IP) | input |
| TAM | Total addressable market: what all parts of our class would earn if every such device used one | units × attach × ASP |
| SAM | Serviceable available market: the part of TAM our product can serve (interface, power, OS and driver support, channel, region) | TAM × serviceable share |
| SOM | Serviceable obtainable market: the part of SAM we could realistically win in a stated time | SAM × obtainable share |

Write money values in one currency and one year. TAM, SAM and SOM are annual values unless the file says otherwise.

## 2. Source hierarchy for top-down figures

Prefer sources higher in the list; record what the public page states, not what a paid report might hold.

1. Company filings and investor presentations (annual reports, earnings materials).
2. Industry association statistics.
3. Analyst press releases (the free summary of a paid report): publisher, title, date, scope, value.
4. News articles quoting analysts: only to find the primary page, then cite that page.

Record for each figure: publisher, title, publication date, URL, retrieval date, scope (products, devices, regions), year and value.

## 3. Verified anchors (retrieved 2026-12-13)

Public summaries that a project can cite as `[S#]`. They show why ranges matter: two 2030 edge-AI figures differ by about two times because their scopes differ.

| Anchor | Publisher and date | Scope stated on the page | Figures stated on the page | URL |
| --- | --- | --- | --- | --- |
| Edge AI hardware | MarketsandMarkets press release; the page shows both 2025-06-25 and 2025-07-04 | Processors: CPU, GPU, ASIC (NPU not named); all devices | USD 26.14 B in 2025, USD 58.90 B by 2030, CAGR 17.6% | https://www.marketsandmarkets.com/PressReleases/edge-ai-hardware.asp |
| Edge AI chips | Grand View Research press release, December 2024 | Chipset: CPU, GPU, ASIC, others; training and inference; consumer and enterprise devices | USD 120.0 B by 2030, CAGR 33.9% for 2024–2030; no base-year value on the page | https://www.grandviewresearch.com/press-release/global-edge-artificial-intelligence-chips-market |
| AI PC shipments | Gartner press release, 2025-08-28 | AI PCs (the page does not define the term) | 77.8 million units (31.0% of PCs) in 2025; 143 million units (54.7%) in 2026 | https://www.gartner.com/en/newsroom/press-releases/2025-08-28-gartner-says-artificial-intelligence-pcs-will-represent-31-percent-of-worldwide-pc-market-by-the-end-of-2025 |

Caveats:

- Neither edge-AI release breaks out NPUs, so a scope share (`[A#]`) is always needed to compare with an NPU or module TAM.
- The MarketsandMarkets page gives two publication dates; cite both or the one in the press-release block.
- The Gartner page gives no AI PC definition; say so when you use it.

## 4. Bottom-up inputs and where to find them

| Input | Good evidence | Weaker evidence (tag as `[A#]`, explain) |
| --- | --- | --- |
| Units | Analyst shipment press releases (PCs, phones, wearables); company filings; association statistics | Extrapolation from an older year |
| Attach rate | OEM product announcements; teardown reports; buyer interviews | Analogy with an earlier accelerator category |
| ASP | Distributor list prices of comparable modules or chips; filings (revenue ÷ units); licensor filings for royalty rates | Cost-plus estimate from die area and package |
| Serviceable share | Interface and OS support matrices; regional or export limits; channel reach | Team judgement |
| Obtainable share | Share reached by comparable entrants after a stated number of years; design-win pipeline | Team judgement |

Segment unit drivers to look up for an NLP NPU: AI PCs and laptops; smartphones; hearables and smart speakers (speech); handheld translators; industrial operator panels and other embedded devices (embedded NLP); client and edge SoCs that license NPU IP.

## 5. SAM and SOM

- Serviceable filters are multiplicative: if 40% of TAM has a free M.2 slot and 80% of that runs a supported OS, the serviceable share is 32%. Write each factor with its tag; enter the product in the TOML and explain it in prose.
- Obtainable share needs a time horizon ("by year 3 after launch"). For a ramp, list each year's share with its own tag, and multiply by SAM in the prose or in a small table.
- A new entrant's obtainable share is usually small; a large share needs named design-win evidence.

## 6. Triangulation

`market_model.py` divides the bottom-up TAM by each comparable top-down figure (anchor value × scope share) and flags a ratio outside the tagged `meta.max_ratio` tolerance.

- Ratio well below 1: the bottom-up attach rate or ASP may be too low, or the anchor scope share too generous.
- Ratio well above 1: attach rate or ASP may be optimistic, or the segment counts devices the anchor excludes.
- Agreement that rests on an assumed scope share is weak evidence; say so.

## 7. Sensitivity

1. Pick the two least certain inputs (usually attach rate and ASP).
2. Choose low and high values with reasons, tagged like the base value.
3. Copy the TOML, change one input, rerun with `--json`, and record the SOM.
4. Present a small table: input, low, base, high, SOM at low, SOM at high.

## 8. Writing numbers

- Every number gets `[S#]` or `[A#]`; a derived number carries the tags of its inputs, as the script prints them.
- Round for prose (two or three significant digits) but keep the generated tables unedited.
- State the year and currency once in the header and keep them consistent.

## 9. `market_model.py` reference

```text
python3 market_model.py MODEL.toml [--json] [--strict]
```

| Exit | Meaning |
| --- | --- |
| 0 | Success (warnings, if any, go to stderr) |
| 1 | Invalid model (every error listed), or `--strict` with an anchor outside tolerance |
| 2 | File unreadable or invalid TOML |

TOML schema:

| Table | Keys |
| --- | --- |
| `[meta]` | `currency` (three letters, default USD), `year` (integer), `mode` (`revenue` default, or `adoption`), `unit_label` (what one counted unit is; default `units` or `adopters`), `max_ratio` (number above 1 or tagged table; default 3) |
| `[tags]` | `S1 = "source description with URL"`, `A1 = "assumption with reasoning"` |
| `[[segment]]` | `name`, and tagged `units`, `attach_rate`, `serviceable_share`, `obtainable_share`; plus `asp` (revenue mode, required) or `value_per_unit` (adoption mode, optional, on every segment or none); optional `unit_label` (what this segment counts, when segments count different things: counts are then totalled per unit, never across units) and, in revenue mode, `stream` (`product`, `royalty` or `licence-fee`; an `ip-licensing` business sizes one segment per stream) |
| `[[top_down]]` (optional) | `label`, tagged `value` (money when priced, a count otherwise), tagged `scope_share` |

A tagged value is `{ value = 0.25, tag = "A3" }`, or `{ value = 0.25, tag = ["S1", "A3"] }` when a source and an assumption both stand behind it. Fractions must lie between 0 and 1. Warnings flag anchors outside tolerance and tags defined but never used.

## 10. Adoption mode

Use it when `business_model` is `open-source`, `academic` or `internal`: there is no unit revenue, so the chain counts adopters.

| Input | Meaning in adoption mode | Example evidence |
| --- | --- | --- |
| `units` | Yearly base population: design teams, university courses, research groups, internal product lines | Course listings, community statistics, programme reports (for example projects per shuttle run) |
| `attach_rate` | Share of that population that would adopt the open design | Adoption of comparable open projects; surveys; `[A#]` with reasoning |
| `value_per_unit` (optional) | Licence, royalty or teaching-kit cost an adopter avoids, or internal cost avoided | Published licence or kit prices; internal quotes |
| `serviceable_share` | Share able to use it (open PDK and tool access, language, region) | Tool and PDK support matrices |
| `obtainable_share` | Share reached by a stated year through community or course channels | Growth of comparable projects |

Adoption metrics to report: designs, tape-outs, users, courses or internal product lines per year, with the displaced value next to the count when `value_per_unit` is given. Strategic value (supply security, research lead, ecosystem control) is argued in prose in the business case, not turned into an invented number. An example lives in `templates/market-model-adoption.toml`.

## 11. As-of dates and research budget

- **Past concept date.** With `as_of` in the past, use only figures published on or before it, and treat any later number as hindsight. A forecast published before `as_of` is fine even if it later proved wrong; that is what the team could know.
- **No archived copy.** Cite the current page for an older figure, recording the page's access date and the figure's own date; this is sound when the page itself dates the figure (a dated press release or results table). When the page does not date it, lower its confidence one step.
- **Budget order.** With few web calls: (1) the unit or population count of the largest segment, (2) one top-down anchor, (3) the ASP or displaced value; everything else becomes `[A#]` with its reason and a note on what to verify.

## 12. Automotive segment (`automotive` true)

- **Units:** vehicles produced per year in the target regions, times the share fitted with the function the chip serves (driver assistance, driver monitoring, in-cabin voice), from industry or company sources tagged `[S#]`.
- **Qualification:** parts must pass AEC-Q100 at a temperature grade (for example Grade 1, -40 °C to 125 °C; All About Circuits, 2020-05-29, https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/), which raises unit cost and NRE (the NRE model's Qualification category).
- **Timing and lifetime:** automotive design-in cycles and product lifetimes are longer than consumer ones; state the years you assume as `[A#]`, start the ramp after the design-in cycle, and keep the SOM horizon within the product lifetime.
- **Buyers:** tier-1 suppliers and carmakers; serviceable share depends on functional-safety support (ISO 26262 ASIL) as well as interfaces.

## 13. Adapting to a non-ML SoC

The method is unchanged. Units become devices or teams using the SoC class; attach rate becomes the share of those that need the new feature set; ASP is the SoC price or royalty, or, for a free design, adoption mode applies.
