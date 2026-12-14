# ADR-0001: Pilot route: NPU slice on Tiny Tapeout TTIHP27a (IHP SG13G2), Europractice IHP backup

- Status: Accepted
- Date: 2026-12-14
- Deciders: product-manager, program-manager; accepted by the example's product owner (the agent running this worked example; no user was present, see `CLAUDE.md`)
- Stage: S1
- Related: WL-14, RISK-004, RISK-007, IDEA-01, IDEA-02

## Context

The project settings fix the pilot as an open shuttle on IHP SG13G2 with TTIHP27a named at init. The product (SCS-1) is far larger than any open-shuttle tile, so the pilot can only prove one critical block. TTIHP27a closes on 2027-03-08 [S1], about twelve weeks after the concept date; a single IHP tile is about 202 x 155 µm and projects may use up to 8x4 tiles [S2]. Tiny Tapeout IHP chips are loaned for up to two years, cannot be sold and ship to the EU or Switzerland only [S3]. Without a decision the pilot misses the only open IHP run listed [S1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | NPU convolution slice (WL-14) on a 4x4-tile TTIHP27a project | Project PDK; cheapest silicon (USD 920 [S4]); dev kit included; proves the MAC and requantisation arithmetic that every detection row depends on | Twelve weeks to GDS [S1]; chips loaned, EU-only [S3] | WL-14, tile fit in `nre-cost-model.md` [S4] |
| B | Same slice with a pad ring on a 0.8 mm² Europractice IHP SG13G2 MPW die in 2027 | Same PDK; dies owned; more schedule room | 2027 dates and prices not published when read [S5]; USD 274.60 K against USD 190.10 K [S4] | [S4][S5] |
| C | ISP or encoder slice instead of the NPU slice | Proves an image-quality block | ISP and codec are licensed IP in production [S4]; an open-shuttle copy would not be the product's block | [S4] |
| D (do nothing) | No silicon pilot; FPGA only | No shuttle risk | Contradicts the project setting `pilot` = open-shuttle; leaves the NPU arithmetic unproven on silicon | init settings |

## Decision

We choose option A, with option B as the backup, because it keeps the project PDK, costs least, and proves the block the product designs itself (the NPU slice); the twelve-week schedule is accepted with B as the fallback if the GDS is not ready by 2027-03-01 [A1].

## Consequences

- Positive: a bit-exact NPU slice on silicon by about August 2027 [S1]; the open flow and the golden model are exercised end to end.
- Negative and accepted trade-offs: pilot chips cannot be sold or used in paid demos and must be evaluated in the EU or Switzerland [S3]; the pilot says nothing about ISP, codec, DRAM or power of the product.
- Follow-ups: RISK-004 (TTIHP27a close in the critical path) and RISK-007 (loan and shipping terms); S3 writes the pilot area tree and `[Pilot]` SRS rows for the slice; read the Tiny Tapeout calculator for the TTIHP27a price.
- How to revisit: the slice's GDS is not ready on 2027-03-01, Tiny Tapeout changes the TTIHP27a date or terms, or Europractice publishes 2027 IHP dates that suit better [S5].

## Assumptions

- [A1] GDS-ready date 2027-03-01, one week before the close, set by the program manager.

## Sources

- [S1] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTIHP27a closes 2027-03-08, chips expected 2027-07-12, shipping estimated 2027-08-23. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout, ttihp-verilog-template `info.yaml`, retrieved 2026-12-14: a single tile is about 202 x 155 µm; valid tile values 1x1 to 8x4. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S3] Tiny Tapeout customer FAQ, last updated 2025-09-29, retrieved 2026-12-14: IHP chips loaned for up to two years, cannot be sold, EU and Switzerland shipping only. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1: tile fit 4x4, pilot USD 190.10 K, backup USD 274.60 K, production IP licensed.
- [S5] Europractice, schedules and prices 2026, retrieved 2026-12-14: IHP SG13G2 open-source runs EUR 2,800 per mm²; no 2027 dates shown. https://europractice-ic.com/schedules-prices-2026/
