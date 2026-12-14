# Open shuttles and MPW programmes

Starting list for the `shuttle-selection` skill. Retrieved 2026-12-13 from the pages cited (the Tiny Tapeout runs page again on 2026-12-14); some pages were served from a cached copy, as noted. Everything here goes stale with the next run: re-read each page before you cite it, and write `[unverified]` for anything you cannot confirm on a primary page. For a past `as_of`, this list is not usable as it stands: find the programmes that existed then (section 10).

## 1. Tiny Tapeout

Runs page: https://www.tinytapeout.com/runs (retrieved 2026-12-14). The page says its dates are estimates and may change. Prices come from the Tiny Tapeout calculator; the runs page and the home page show none.

| Run | PDK (from the run prefix; confirm on the run page) | Status on 2026-12-14 | Deadline | Chips or shipping estimate |
| --- | --- | --- | --- | --- |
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
- Runs named `0p2`, `0p3`, `0p4` are test shuttles with no shipping date.

Prices and terms:

- Customer FAQ, last updated 2025-09-29 (retrieved 2026-12-13): for TTIHP25b, EUR 50 per tile, EUR 100 per dev kit, EUR 25 shipping (EU and Switzerland only); IHP chips are "on loan", cannot be sold, and are loaned for up to two years. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- Current TTIHP27a, TTGF and TTSKY prices: `[unverified]`; read them from the calculator on the day.
- Home page (retrieved 2026-12-13): early-bird prices are limited per shuttle and only available to individuals. https://tinytapeout.com/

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

## 5. SKY130: ChipFoundry, Cadence and SkyWater

- **ChipFoundry:** ran a SKY130 shuttle in September 2025 according to Tiny Tapeout news, https://tinytapeout.com/news/sky130-confirmed/ (not re-read `[unverified]`). Its 2026 and 2027 schedule and prices: `[unverified]`.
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
| Area fit | Slot or tile area covers the die estimate with little waste; minimum charge not dominant |
| Cost per useful mm² | Lowest price for the area actually used, packaging included |
| Dies delivered | Enough dies for bring-up, characterisation and demos |
| Packaging and boards | Packaged parts or a dev board available, so bring-up starts quickly |
| Terms | Publication, non-commercial, ownership and resale terms acceptable for the project's `business_model` |
| Programme risk | Stable organiser, track record of delivered runs, a planned next run as fallback |
| PDK fit | Matches the project PDK, so no flow re-targeting |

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
