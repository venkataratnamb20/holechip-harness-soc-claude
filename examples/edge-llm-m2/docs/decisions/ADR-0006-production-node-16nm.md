# ADR-0006: Production die on a 16nm-class FinFET node

- Status: Proposed
- Date: 2026-12-16 (figures updated 2026-12-17 to the engine version 3 sweep)
- Deciders: chief-architect; to be accepted by the example's product owner at G3 (REQ-PROC-002)
- Stage: S4
- Related: REQ-PROC-002, REQ-AREA-001, REQ-CLK-001, REQ-PWR-001, RISK-001, RISK-015, ADR-0005

## Context

REQ-PROC-002 requires the production die on a 16nm or 12nm FinFET node chosen by an ADR in S4 [S1]. The S4 performance model needs one set of production technology constants; the selected design point DP-02 models at a 15.33 mm² die against the 20 mm² cap of REQ-AREA-001 and 4.003 W at the 3.3 V supply against 5.0 W [S2]. The SRS puts the full mask set at that node at USD 2M to 3M [S1]. No sourced 16nm or 12nm logic density was found in S3 (RISK-015) [S3].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | 16nm-class FinFET | DP-02 fits with 2.67 mm² of die-area headroom under the 18 mm² constraint at 16nm-class constants [S2]; the SRAM area leaf already uses a 16nm bitcell [S3]; LPDDR4X and PCIe Gen3 PHYs are mature there [A1] | Larger and somewhat less efficient than 12nm | [S2] [S3] [A1] |
| B | 12nm-class FinFET | Smaller logic, lower power | Gains are small next to the fixed PHY and IO area (8.25 mm² of the 15.33 mm² die) [S2]; no sourced density to model it | [S2] |
| C (do nothing) | Leave the node open | No commitment now | REQ-PROC-002 fails at G3; the model's constants have no node | [S1] |

## Decision

We choose option A, a 16nm-class FinFET (one of the two nodes REQ-PROC-002 allows [S1]), because the selected architecture fits its area and power caps there with margin at conservative constants, and the area that 12nm would shrink is mostly fixed PHY and IO area. The choice of foundry and exact process variant stays with the deferred commercial track.

## Consequences

- Positive: `perf/arch.toml` has a named node; the KPI proof rests on 16nm-class constants [S2].
- Negative and accepted trade-offs: the constants are assumptions until foundry or IP-vendor data arrives (RISK-015 stays open).
- Follow-ups: replace the area and energy assumptions of EDGELLMM2-AP-DESIGN-SPACE with vendor data on the commercial track; revisit at the production go or no-go after pilot silicon.
- How to revisit: IP-vendor quotes that make 12nm PHYs cheaper or 16nm area exceed 18 mm² for DP-02.

## Assumptions

- [A1] LPDDR4X and PCIe Gen3 x4 PHY IP is offered at 16nm-class nodes; the area leaves of the PPA budget (3.0 and 1.5 mm²) are estimates pending vendor data [S3].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-PROC-002 (16nm or 12nm FinFET by ADR in S4; mask set USD 2M to 3M), REQ-AREA-001 (20 mm²).
- [S2] Project run RUN-3055ae71f6 in `perf/runs/` as reported in `docs/architecture-and-plan/architecture/design-space.md` (EDGELLMM2-AP-DESIGN-SPACE): DP-02 at a 15.33 mm² die and 4.003 W at the 3.3 V supply; fixed area 8.25 mm².
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): 16nm SRAM bitcell anchor, PHY area leaves, technology anchors marked Low confidence.
