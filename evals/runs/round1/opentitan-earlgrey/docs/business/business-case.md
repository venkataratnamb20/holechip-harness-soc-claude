# Business case: Kestrel open silicon root of trust

**Project:** kestrel
**Revision:** r2
**Date:** 2026-12-14 (evidence as of the 2019 concept year)
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Platform owners must trust the first firmware their machines run, but every root-of-trust chip on the market is closed, and the two hyperscaler designs published in 2017 and 2018 are in-house (IDEA-01, IDEA-02) [S1].

## Solution

One open root-of-trust design, delivered as a discrete chip built by several commercial partners (IDEA-01) and as IP for other SoCs (IDEA-02). It runs the use cases WL-01 to WL-08: own secure boot, host-flash verification before host reset release, attestation, key derivation, random numbers, protected update, protected storage and control firmware [S2]. An FPGA prototype runs WL-09 first (ADR-0001).

## Why now

- Two hyperscalers published root-of-trust architectures in 2017 and 2018, showing demand and a common shape [S1].
- Secure embedded hardware shipments were forecast to double by 2023 [S1].
- An open RISC-V core makes a fully open design possible (brief).

## Market

For 2019: TAM about USD 31 M, SAM about USD 12.9 M, year-3 SOM USD 1.3 M to USD 4.0 M a year across the data-centre chip and client IP segments; confidence Low [S3].

## Competition summary

S2 compared five products in `docs/competition/competitive-brief.md` [S5]. On adjusted totals OURS ranks first (5.39), just ahead of COMP-lattice-machxo3d (5.31) and COMP-infineon-optiga-tpm-slb-9670 (4.93); under Edge and Client weights it drops to third [S5]. OURS leads on openness and matches the best on boot integrity and crypto; it trails on certification (-4), I/O (-3) and availability (-7) [S5]. COMP-infineon-optiga-tpm-slb-9670 and COMP-lattice-machxo3d bound the opportunity as certified and available substitutes.

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, FPGA prototype | USD 1.58 M [S4] | NRE model, `pilot-fpga-prototype` |
| Open release | USD 24.2 M to USD 49.2 M, base USD 34.2 M [S4] | NRE model and sensitivity |
| First partner production chip | USD 12.4 M to USD 16.3 M [S4] | NRE model; estimates, not quotes |
| Partner unit economics | ASP USD 5, unit cost USD 2.50, margin USD 2.50 [S4] | NRE model economics |

## Revenue scenarios

The coalition earns no revenue; the partner does. Partner chips a year = data-centre SOM ÷ ASP; gross profit = chips × USD 2.50 margin; years to recover the partner's base NRE of USD 13.65 M = NRE ÷ gross profit [S4][A1].

| Scenario | Data-centre SOM in year 3 | Chips a year | Gross profit a year | Years to recover partner NRE |
| --- | --- | --- | --- | --- |
| Low | USD 0.9 M [S3] | 0.18 M [S3][S4] | USD 0.45 M [S3][S4] | 30 [S3][S4][A1] |
| Base | USD 1.8 M [S3] | 0.36 M [S3][S4] | USD 0.90 M [S3][S4] | 15 [S3][S4][A1] |
| High | USD 3.6 M [S3] | 0.72 M [S3][S4] | USD 1.80 M [S3][S4] | 7.6 [S3][S4][A1] |

The scenarios ignore client and IoT volume, price erosion, capital cost and the coalition members' indirect returns (fleet security for the cloud member) [A1]. On data-centre volume alone a single partner does not recover its NRE within a product life.

## Risks

- RISK-007: flash, OTP and entropy-source macros unproven until a partner tapes out.
- RISK-008: no partner builds the chip because the economics do not close on data-centre volume.
- RISK-009: certification labs hesitate over an open design.
- RISK-010: physical attacks break the root of trust while hardening is undecided.
- RISK-003: unsourced numbers drive requirements.

## Recommendation

**Go with conditions** for the pilot and the open release; **No-go** for committing a partner tape-out on data-centre volume alone.

- Pilot: Go; USD 1.58 M [S4].
- Open release: Go, on two conditions checked at G2: (1) the SRS keeps the design certifiable (life cycle, debug lock, entropy health tests are `Must` requirements); (2) at least two manufacturers state intent to build silicon before the release is funded beyond the pilot [A2].
- Partner tape-out: revisit when client or IoT volume, or a shared-mask plan, brings recovery under 5 years [A3].

## Sources

- [S1] Project file `docs/business/ideation.md`, revision r1, citing the Google Titan (2017) and Microsoft Cerberus (2018) posts and ABI Research (2019).
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: WL-01 to WL-09.
- [S3] Project file `docs/business/market-sizing.md`, revision r1.
- [S4] Project file `docs/business/nre-cost-model.md`, revision r1.
- [S5] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1.

## Assumptions

- [A1] Method: simple payback on gross profit; ignores capital cost, erosion, ramp and indirect returns; two significant digits.
- [A2] Condition set by the product manager.
- [A3] Payback horizon a partner would accept; product-manager judgement.
