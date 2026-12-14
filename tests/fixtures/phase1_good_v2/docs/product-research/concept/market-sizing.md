# Market sizing

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-MARKET | 1.0 | Approved | 2026-12-10 | product-manager |

Method: bottom-up. Serviceable market = units per year × attach rate × average selling price (ASP). All inputs below are planning assumptions until replaced by cited research.

## Inputs

- Edge devices per year that could run a small language model locally: 50 M units [A1].
- Share of those devices that would add a discrete NPU card or chip: 10 % [A2].
- ASP of the NPU chip: USD 15 [A3].

## Results

- Serviceable addressable market (SAM): 5 M units per year [A1][A2], or USD 75 M per year [A1][A2][A3].
- Serviceable obtainable market in year three after launch: 5 % of SAM, USD 3.75 M per year [A4].

## Sensitivity

The result scales linearly with every input; halving the attach rate halves SAM [A2].

## Assumptions

- [A1] Device volume is a placeholder planning figure for industrial gateways, kiosks and smart-home hubs; replace with a cited analyst figure before G1.
- [A2] Attach rate assumed for devices that need an assistant that runs without a network.
- [A3] ASP assumed from the price band of current edge AI accelerator modules.
- [A4] Obtainable share assumed for a new entrant with an open software stack.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | product-manager | First draft |
| 1.0 | 2026-12-10 | product-manager | Approved for G1 |
