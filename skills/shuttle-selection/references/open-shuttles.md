# Open shuttles and MPW programmes

Starting list for the `shuttle-selection` skill. Retrieved 2026-12-13 from the pages cited (the Tiny Tapeout runs page, the Tiny Tapeout Sky130 template and the ChipFoundry page on 2026-12-14); some pages were served from a cached copy, as noted. Sky130 is the plugin's default PDK (`pdk` = `sky130` in `npu-state show --json`), so sections 1 and 5 list its programmes first. Everything here goes stale with the next run: re-read each page before you cite it, and write `[unverified]` for anything you cannot confirm on a primary page. For a past `as_of`, this list is not usable as it stands: find the programmes that existed then (section 10).

## 1. Tiny Tapeout

Runs page: https://www.tinytapeout.com/runs (retrieved 2026-12-14). The page says its dates are estimates and may change. Prices come from the Tiny Tapeout calculator; the runs page and the home page show none.

| Run | PDK (from the run prefix; confirm on the run page) | Status on 2026-12-14 | Deadline | Chips or shipping estimate |
| --- | --- | --- | --- | --- |
| TTSKY26d, TTSKY26e | SKY130 | Closed | Closed 2026-11-30 | Chips expected 2027-05-25; shipping estimated 2027-06-25 |
| TTIHP27a | IHP SG13G2 | Open (launched 2026-12-10) | Closes 2027-03-08 | Chips expected 2027-07-12; shipping estimated 2027-08-23 |
| TTGF27a | GF180MCU | Planned | April 2027 | Shipping estimated October 2027 |
| TTSKY27a | SKY130 | Planned | May 2027 | Shipping estimated November 2027 |
| TTGF27b | GF180MCU | Planned | July 2027 | Shipping estimated January 2028 |
| TTSKY27b | SKY130 | Planned | September 2027 | Shipping estimated April 2028 |
| TTGF27c | GF180MCU | Planned | October 2027 | Shipping estimated April 2028 |
| TTSKY27c | SKY130 | Planned | December 2027 | Shipping estimated June 2028 |
| TTGF28a | GF180MCU | Planned | January 2028 | Shipping estimated June 2028 |

Recent closed runs, as a guide to turnaround (closing date, then estimated shipping, both from the runs page):

- TTIHP26b: 2026-09-21, est. 2027-09-20. TTIHP26a: 2026-03-23, est. 2027-04-10. TTIHP25b: 2025-09-01, est. 2026-09-18.
- TTGF26c to TTGF26g: closed 2026-12-07 to 2026-12-11, est. 2027-06-09. TTSKY26d and TTSKY26e: 2026-11-30, est. 2027-06-25.
- Sky130 runs in 2026: TTSKY26a 2026-05-11, TTSKY26b 2026-05-18, TTSKY26c 2026-09-07 (est. 2027-04-11), TTSKY26d and TTSKY26e 2026-11-30. Sky130 shuttles were running through late 2026; on 2026-12-14 no TTSKY run is open and the next, TTSKY27a, is planned for May 2027 with no fixed day.
- Runs named `0p2`, `0p3`, `0p4` are test shuttles with no shipping date.

Prices and terms:

- Customer FAQ, last updated 2025-09-29 (retrieved 2026-12-13): for TTIHP25b, EUR 50 per tile, EUR 100 per dev kit, EUR 25 shipping (EU and Switzerland only); IHP chips are "on loan", cannot be sold, and are loaned for up to two years. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- Current TTIHP27a, TTGF and TTSKY prices: `[unverified]`; read them from the calculator on the day. Until then, a Sky130 tile price taken from the TTIHP25b FAQ is an `[A#]` assumption.
- Terms for Sky130 chips (ownership, resale): not re-read `[unverified]`; the "on loan" rule above is stated for IHP chips.
- Home page (retrieved 2026-12-13): early-bird prices are limited per shuttle and only available to individuals. https://tinytapeout.com/

Tile geometry: single-tile size, valid shapes and block outlines for each Tiny Tapeout PDK (Sky130 `ttsky-`, IHP `ttihp-`, GF180MCU `ttgf-` templates; https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml and its IHP and GF siblings) are kept in one place: section 5 of the `ppa-budget` skill's `references/pdk-anchors.md` (`${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/references/pdk-anchors.md`). Copy them from there into `tile-fit.toml` and re-read the chosen run's template before you cite them; the shapes differ by PDK (the GF180 and IHP templates add 3x4 and larger shapes, and GF180 has no 6x2 or 8x2). Sizing tiles from the cell area: section 12.

## 2. IHP Free MPW (IHP's own open-source seats)

IHP runs free MPW tape-ins for open-source designs in its SG13G2 (and SG13CMOS) process, organised through the IHP-Open-DesignLib repository and funded by the German FMD-QNC project. Documentation: https://ihp-open-ip.readthedocs.io/en/latest/ (retrieved 2026-12-13).

- **Eligibility:** funds are only for non-commercial activities (education, research and similar). Mandatory criteria include delivering the design data under an open-source licence, a DRC-clean design, and checking export restrictions. A Hackster.io article on the programme (about two years old when read) adds that the design should use tools the IHP open PDK supports and that first-time submitters and features not seen before are favoured: https://www.hackster.io/news/ihp-offers-open-source-chip-designs-a-shot-at-a-free-130nm-bicmos-production-run-b88d98620be9
- **Area:** "maximum area below 2 mm² preferred (larger designs only if area is available)". This is a preference for sharing the run, not a design limit; size the die first (section 7).
- **Submission:** fork IHP-Open-DesignLib and open a pull request with the design and its `metadata.json`; for the September 2025 tape-in the initial pull request was due before 1 September and the final GDS by 14 September 2025.
- **Past tape-ins listed (area available per tape-in):** 10 May 2024 SG13G2 (10 mm²), 11 Nov 2024 SG13CMOS (220 mm²), 22 Nov 2024 SG13G2 (20 mm²), 7 Apr 2025 SG13G2 (140 mm²), 9 May 2025 SG13G2 (30 mm²), 18 Jul 2025 SG13G2 (30 mm²), 14 Sep 2025 SG13CMOS (220 mm²).
- **2026 and 2027 tape-in dates:** not listed on the page read `[unverified]`; ask IHP or watch the repository.
- **Dies delivered:** not stated `[unverified]`.

## 3. Europractice: IHP runs

Schedule and prices 2026: https://europractice-ic.com/schedules-prices-2026/ (retrieved 2026-12-13).

- **Open-source runs, 2026 registration deadlines:** SG13CMOS and SG13CMOS5L on 2026-03-06, 2026-06-19 and 2026-10-23. All have passed; a 2027 schedule was not found on 2026-12-13 `[unverified]`.
- **Open-source prices:** SG13G2 open source EUR 2,800 per mm²; SG13CMOS open source EUR 1,500 per mm², falling to EUR 1,000 per mm² when the cumulative area exceeds 150 mm². The page also ties these rows to a 100 mm² cumulative-area condition; read its footnotes before quoting. Most runs charge a minimum of 0.8 mm²; chips under 0.8 mm² or with an aspect ratio above 1:3 are on request. Open-source runs need a signed MPW participation agreement.
- **Closed-source comparison on the same page:** SG13G2 EUR 5,840 or 4,964 per mm²; SG13CMOS EUR 3,600 or 3,060 per mm² (two price tiers).
- **Caveat:** the page defines its standard and discounted tiers inconsistently between two lists; check the tier that applies before quoting it.

IHP's own announcement (mos-ak group, 2025-08-01, retrieved 2026-12-13), https://groups.google.com/g/mos-ak/c/ggijtHMlmfo:

- Prices apply when all design views work with open-source EDA tools; customers who keep their IP closed can join the OpenMPW programme at a 20% discount.
- The basic offer includes 20 bare dies; packaging on request for an extra fee.
- Turnaround about 6 months for SG13CMOS and about 8 months for SG13G2. SG13CMOS has no HBTs.

## 4. wafer.space (GF180MCU)

- **Run 3:** campaign page https://www.crowdsupply.com/wafer-space/gf180mcu-run-3 (retrieved 2026-12-13 from a cached copy) says "coming soon" with no funding deadline, tapeout date or delivery date. Listed prices per slot, early bird then standard: full slot 3.93 mm × 5.12 mm (20.14 mm²) USD 7,000 or USD 8,000; half-width or half-height slot (about 9.9 mm²) USD 4,000 or USD 5,000; quarter slot 1.94 mm × 2.53 mm (4.90 mm²) USD 2,000 or USD 3,000. Every slot includes 1,000 dies; wire bonding is an add-on at USD 1,500.
- **Run 2:** closed on 2026-06-30 at USD 7,000 per full slot, according to its campaign page https://www.crowdsupply.com/wafer-space/gf180mcu-run-2 (not re-read on 2026-12-13 `[unverified]`).
- Tiny Tapeout announced wafer.space as a fabrication partner: https://tinytapeout.com/news/wafer-space-partnership/ (not re-read `[unverified]`).

## 5. SKY130: ChipFoundry, Cadence and SkyWater (besides Tiny Tapeout Sky130)

- **ChipFoundry chipIgnite** (home page https://chipfoundry.io/, retrieved 2026-12-14): a shuttle on SkyWater 130 nm at USD 14,950 per tapeout; up to 15 mm² of user area with a standard IO ring and 38 IOs; 100 QFN-packaged parts, or bare die with a dev board. Schedule (commitment, tapeout, delivery):

  | Shuttle | Commitment | Tapeout | Delivery |
  | --- | --- | --- | --- |
  | CI2612 | 2026-11-04 | 2026-12-07 | 2027-05-25 |
  | CI2705 | 2027-03-20 | 2027-05-19 | 2027-11-03 |
  | CI2709 | 2027-07-24 | 2027-09-22 | 2028-03-08 |

  The commitment date is the one to plan against; licence and ownership terms were not read `[unverified]`. An earlier SKY130 shuttle in September 2025 is reported by Tiny Tapeout news, https://tinytapeout.com/news/sky130-confirmed/ (not re-read `[unverified]`).
- **Cadence and SkyWater MPW aggregation (SKY130):** Electronics-Lab, 2025-10-24 (retrieved 2026-12-13), https://www.electronics-lab.com/news/cadence-and-skywater-detail-next-open-multi-project-wafer-shuttle-program/: submissions due 2026-01-16; USD 10,000 to 12,000 per design block (standard or ReRAM option); die delivery targeted for July 2026. A later run: `[unverified]`.
- **SkyWater MPW page:** https://www.skywatertechnology.com/mpw/ (retrieved 2026-12-13, cached copy) lists S130 shuttle cutoffs on 2026-01-15 and 2026-04-15, with no prices and no aggregator named; whether S130 is the open SKY130 flow is not stated `[unverified]`.

## 6. Commercial MPWs and full-mask runs

- **Commercial MPW (`pilot` = `commercial-shuttle`):** foundry or aggregator MPW on a commercial PDK under NDA; cost it from a quote, with the PDK access and any commercial EDA the flow needs.
- **Full mask (deferred commercial track):** not a pilot option. Cost it only in the `production-full-mask` scenario of the NRE model, from foundry quotes or as `[A#]` estimates.

## 7. Die-size estimate

Estimate the die before reading any programme's area rules, so a programme's typical or preferred area never becomes the design's size. Every input is a tagged figure: PDK library data `[S#]`, the design's counts `[A#]` until RTL exists.

1. **Logic:** gate count (NAND2 equivalents) × NAND2 cell area from the PDK standard-cell library ÷ placement utilisation.
2. **Memory:** for each SRAM, the macro area from the PDK's SRAM macros (or bits × bitcell area ÷ array efficiency when no macro fits); add register files built from flip-flops to the logic.
3. **IO:** pad count × pad pitch gives the minimum perimeter of a pad-limited die; check whether the core or the pad ring sets the size. Shuttle tiles that provide the IO ring (Tiny Tapeout) replace this step with the tile's pin budget.
4. **Margins:** add power-grid, clock-tree and routing margin as an `[A#]` fraction, and the seal ring the PDK requires.
5. **Fit:** compare the result with each option's slot, tile count or minimum charge; record "fits", "needs N tiles" or "exceeds" in the comparison table.

## 8. Selection criteria

Use these criteria with `score_options.py`; set weights per project as `[A#]` judgements (weights sum to one) and score each option on the 1 to 5 scale.

| Criterion | What scores well |
| --- | --- |
| Deadline fit | Deadline after the planned GDS-ready date (relative to `as_of`) with schedule margin |
| Time to silicon | An earlier chips-in-hand date (estimated delivery or shipping, relative to `as_of`); score 5 for the earliest feasible run and lower by how many months later each other run delivers |
| Area fit | Slot or tile area covers the die estimate with little waste; minimum charge not dominant |
| Cost per useful mm² | Lowest price for the area actually used, packaging included |
| Dies delivered | Enough dies for bring-up, characterisation and demos |
| Packaging and boards | Packaged parts or a dev board available, so bring-up starts quickly |
| Terms | Publication, non-commercial, ownership and resale terms acceptable for the project's `business_model` |
| Programme risk | Stable organiser, track record of delivered runs, a planned next run as fallback |
| PDK fit | Matches the project PDK, so no flow re-targeting |

Deadline fit and time to silicon pull in opposite directions: a later run always has more margin before its deadline, so scored on deadline fit alone it would outrank an earlier run that the design can still make. Score both, and give time to silicon at least as much weight as deadline fit unless the project says why the date does not matter. An option whose deadline leaves no margin is excluded (step 7 of the skill), not scored low on time to silicon.

For an FPGA pilot, score boards on logic and memory capacity for the pilot workload, DSP blocks, price, availability and tool licence instead.

## 9. Re-verification checklist (S1 and S12)

1. Open every URL above; note the retrieval date and whether the page is live or cached.
2. Compare status, deadlines and prices with this list; write what changed.
3. Read the programme terms: licence of submitted designs, commercial use, chip ownership and resale, shipping regions, export rules.
4. Confirm the precheck tool, GDS format and area or IO limits.
5. Confirm packaging and board options and their prices.
6. Search for new programmes and verify any hit on its primary page.
7. Mark everything unconfirmed `[unverified]` and tag its numbers `[A#]`.

## 10. As-of dates and research budget

- **Past concept date.** Only programmes that accepted designs before `as_of` are options; judge each deadline against `as_of`, not today. Use archived copies of the programme pages where you can, and cite their dates. If no open-PDK shuttle existed then, the pilot is an FPGA prototype, a commercial MPW or none, and this skill writes "Not applicable" for the shuttle comparison.
- **No archived copy.** When an archived copy of a programme page as it stood at `as_of` cannot be fetched, cite the current page for the older fact, recording the page's access date and the fact's own date. This is sound when the page itself dates the fact (the Tiny Tapeout runs table with its close and shipping dates, the IHP-Open-DesignLib tape-in table, a dated price list or changelog). When the page does not date the fact (an undated price, a "coming soon" campaign), lower its confidence one step (High to Medium, Medium to Low) and say so in the comparison table.
- **Budget order.** With few web calls: (1) the most likely primary option, (2) the most likely backup, (3) a search for new programmes; list the rest as `[unverified]`.

## 11. Known programme risk

Efabless, which aggregated the earlier open SKY130 shuttles, closed in 2025 and Tiny Tapeout had to recover (eeNews Europe, https://www.eenewseurope.com/en/tiny-tapeout-hit-as-efabless-closes/ and https://www.eenewseurope.com/en/tiny-tapeout-sees-industrial-boost-as-it-recovers-from-efabless-closure/; headlines read 2026-12-13, articles not re-read `[unverified]`). Always keep a backup on a different programme.

## 12. Tile fit (`scripts/tile_fit.py`)

State `tile` in `npu-state show --json` selects the mode; the script reads `docs/product-research/concept/tile-fit.toml` (examples in `templates/tile-fit.toml` and `templates/tile-fit-fixed.toml`).

- **Inputs.** Tile width and height and the valid configurations of the chosen PDK (from `pdk-anchors.md` section 5, tagged `[S#]`), optional `[tile.outlines]` with the exact block outline of each shape (all three PDKs, from the shuttle tools' `tile_sizes.yaml`, in the same section), the planned placement utilisation `[A#]`, and the cell area from the die-size estimate (section 7) without placement margin. Without an outline, a WxH shape counts as W x H single tiles, a little smaller than the real block, so the fit stays on the safe side.
- **Estimate mode** (`{"mode": "estimate"}`). The script lists every configuration with its area and usable area (area × utilisation) and recommends the smallest that holds the cell area, with fill and headroom. If even `8x2` is too small, it recommends `8x2` and the number of slots (one slot per tiled design) needed, and states the shortfall of a single slot. Example: a 0.05 mm² cell area at 60% utilisation needs `3x2` in one slot (fill about 77%).
- **Fixed mode** (`{"mode": "fixed", "tiles": "2x2"}` or `{"mode": "fixed", "area_mm2": 0.5}`, optional `"slots": N`). The capacity is the fixed area × utilisation × slots; the script prints the gap and ranks the `[[option]]` entries by saving, with the cumulative saving and the option at which the gap closes ("Yes", "No" or "Not needed"). Example: the same design in a fixed Sky130 `2x2` block has a gap of about 0.0046 mm², and a bit-serial MAC array alone closes it.
- **Alternatives.** Options that cannot be combined (two sizes of one array, two precisions) share an `exclusive_group = "<name>"`: the table lists them all, but only the largest saving of the group counts towards the cumulative saving; the others show "Alternative (group <name>)".
- **The chosen fit, in one file.** Mark the options you choose by impact with `selected = true` and rerun the same file: the script subtracts their savings from the cell area and prints the "Selected fit" line (fits with headroom, or the gap left). At most one option per exclusive group may be selected. `--strict` uses the selected fit. Record the choice as an ADR.
- **Fit options to list** (each with a tagged saving and its impact): scale the array or datapath; cut SRAM (registers instead of macros, or external memory); lower precision; bit-serial or time-multiplexed compute; move blocks to an FPGA companion; split across tiles or slots; pilot only the critical block. The largest saving is not always the right choice: weigh the impact on the pilot's purpose, record the choice as an ADR, update the cell area and rerun until it fits.
- **Exit codes.** 0 success; 1 invalid inputs, or with `--strict` a design that does not fit in one slot; 2 usage error.
