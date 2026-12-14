# NRE cost model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-NRE | 1.0 | Approved | 2026-12-10 | program-manager |

Two paths: a pilot tile on an open multi-project shuttle, then a production tapeout. All costs are planning assumptions.

## Pilot (IHP SG13G2 shuttle)

- Shuttle area and fabrication: USD 10 k [A1].
- Packaging and a bring-up board: USD 5 k [A2].
- Engineering time is covered by the program budget and not counted here [A3].

## Production

- Mask set and wafers for a mature node: USD 1.5 M [A4].
- Commercial EDA licences, deferred to the commercial track: USD 0.5 M [A5].

## Break-even

At the ASP in the market-sizing model, production NRE of USD 2.0 M [A4][A5] breaks even at about 133 k units of gross margin at USD 15 per unit [A4][A5][A6].

## Assumptions

- [A1] Pilot shuttle cost assumed for a small multi-tile area.
- [A2] Board and package cost assumed for a two-layer bring-up board.
- [A3] Staff cost is tracked by the program, not the product NRE.
- [A4] Mature-node mask and wafer cost assumed; confirm with a foundry quote before G2.
- [A5] Licence cost assumed for a one-year term.
- [A6] Gross margin per unit assumed equal to the ASP for the break-even estimate (upper bound).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | program-manager | First draft |
| 1.0 | 2026-12-10 | program-manager | Approved for G1 |
