# Competitive brief: Kestrel open silicon root of trust

Project: kestrel · Segment: data-centre platform root of trust · Revision: r1 · Date: 2026-12-14 (products as of the concept year in the brief) · Owner: competitive-analyst

## Landscape

- Five products compared [S1]: two in-house or reference data-centre designs (COMP-google-titan, COMP-microsoft-cerberus), a TPM (COMP-infineon-optiga-tpm-slb-9670), a security FPGA (COMP-lattice-machxo3d) and a secure element (COMP-microchip-atecc608a).
- On adjusted totals OURS ranks first (5.39) just ahead of COMP-lattice-machxo3d (5.31) and COMP-infineon-optiga-tpm-slb-9670 (4.93) [S2]. Under the Edge and Client profiles, which weigh availability and certification more, OURS drops to third [S2]: the lead depends on the data-centre weights and on targets (Low evidence) [A1].
- No competitor publishes performance on the project's basis (boot time, signing latency) [S3].

## Positioning

Generated with `scorecard.py quadrant --x "Openness" --y "Boot integrity"` (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Root of trust positioning
    x-axis Low Openness and inspectability --> High Openness and inspectability
    y-axis Low Boot integrity --> High Boot integrity
    quadrant-1 Strong on both
    quadrant-2 Boot integrity only
    quadrant-3 Weak on both
    quadrant-4 Openness and inspectability only
    COMP-google-titan: [0.10, 0.90]
    COMP-microsoft-cerberus: [0.50, 0.80]
    COMP-infineon-optiga-tpm-slb-9670: [0.10, 0.30]
    COMP-lattice-machxo3d: [0.10, 0.80]
    COMP-microchip-atecc608a: [0.10, 0.30]
    OURS: [1.00, 0.90]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Certified, cheap, available today | COMP-infineon-optiga-tpm-slb-9670 | CC EAL4+ and FIPS 140-2 L2 [S1] | Platform owners can buy attestation now; certification is our largest gap (-4) [S2] |
| Firmware-resilience FPGA | COMP-lattice-machxo3d | PFR compliance claim, 383 I/Os [S1] | Closest substitute for host-flash protection; available as a catalogue part |
| In-house designs | COMP-google-titan | verified boot and host interposition [S1] | The largest buyers may keep their own chips |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Openness and inspectability | 0.20 | 10 | COMP-microsoft-cerberus | 5 | +5 | Lead |
| Boot integrity (own and host first-instruction) | 0.20 | 9 | COMP-google-titan | 9 | 0 | Parity |
| Crypto coverage | 0.15 | 8 | COMP-infineon-optiga-tpm-slb-9670 | 8 | 0 | Parity |
| Keys and attestation | 0.10 | 8 | COMP-infineon-optiga-tpm-slb-9670 | 9 | -1 | Gap |
| Life cycle and certification readiness | 0.15 | 6 | COMP-infineon-optiga-tpm-slb-9670 | 10 | -4 | Gap |
| Platform I/O | 0.10 | 7 | COMP-lattice-machxo3d | 10 | -3 | Gap |
| Availability to buyers | 0.10 | 3 | COMP-infineon-optiga-tpm-slb-9670 | 10 | -7 | Gap |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Host reset release | 2 s (WL-02) [S3] | none published | n/a | BM-04 |
| Largest RSA key | 3072 bits (WL-01) [S3] | COMP-infineon-optiga-tpm-slb-9670 | 2048 bits [S3] | BM-01 |

## Recommended positioning

Position OURS as the open, multi-vendor data-centre root of trust that combines host-flash interposition with TPM-class crypto and attestation. Close the certification gap by engaging a lab during S3 and making life-cycle and entropy requirements `Must`. Availability is a partner problem (RISK-008), not a design one.

## Differentiators for the MRD

- Openness: OURS leads every competitor, by 5 points over COMP-microsoft-cerberus and 9 over the closed parts (scorecard gap table) [S2].
- Boot integrity among parts a buyer can obtain: OURS (9) leads COMP-lattice-machxo3d (8) by 1 and COMP-infineon-optiga-tpm-slb-9670 (3) by 6; it is at parity only with COMP-google-titan, which is not sold [S2]. Rests on targets (Low).
- Combined boot, crypto and keys: OURS scores at least 8 on all three criteria, which no single competitor does (COMP-infineon-optiga-tpm-slb-9670 scores 3 on boot, COMP-lattice-machxo3d 5 on keys) [S2]. Rests on targets (Low).

## Sources

- [S1] `docs/competition/competitors.md`, revision r1
- [S2] `docs/competition/scorecard.md`, revision r1 (Scorecard, Weighted totals, gaps)
- [S3] `docs/competition/benchmarks.md`, revision r1, and `docs/business/workload-catalogue.md`

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until the FPGA prototype or silicon backs the targets.
