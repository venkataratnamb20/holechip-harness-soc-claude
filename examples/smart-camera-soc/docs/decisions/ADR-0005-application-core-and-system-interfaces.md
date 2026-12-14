# ADR-0005: One RV64GC application core; MIPI CSI-2, RMII Ethernet, SDIO and USB 2.0 as the system interfaces

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer; accepted by the example's product owner (the agent running this worked example; no user was present)
- Stage: S3
- Related: REQ-PERF-015, REQ-IF-001 to REQ-IF-008, SPEC-015, SPEC-040 to SPEC-048

## Context

SCS-1 is the camera's main processor, so it has no host bus; its system interfaces are the sensor link, the network and module links and storage [S1]. The MVP keeps one application core at the RV1106 level against four on the CV25S [S2][S3].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | One RV64GC core with MMU at 1.0 GHz; 4-lane MIPI CSI-2 RX; 10/100 RMII MAC without PHY; SDIO 3.0; USB 2.0 OTG | No Arm core licence; Linux-capable; covers wired and wireless cameras; smallest IO area | No gigabit Ethernet; PHY on the board; RISC-V Linux camera software less mature than Arm | [S2][S3] |
| B | Arm Cortex-A class core and gigabit Ethernet with an embedded PHY | Mature software; RV1106-level integration | Arm licence and royalty; analog PHY area and IP cost | [S2] |

## Decision

We choose option A because it meets every MR interface need at the lowest IP cost, and Linux on RV64GC runs the RTSP and ONVIF stack that the core must carry while ISP, codec and NPU are hardware.

## Consequences

- Positive: lower IP cost; no Arm royalty in the USD 4.50 unit cost [S4].
- Negative and accepted trade-offs: an external Ethernet PHY on wired boards (integration score 7 against 9 for the RV1106) [S3]; software ecosystem risk folded into RISK-012.
- Follow-ups: pick a RISC-V core supplier that meets REQ-PROC-002; plan the BSP in REQ-SW-004.
- How to revisit: a customer requires gigabit Ethernet or an Arm core.

## Sources

- [S1] Project file `docs/product-research/requirements/prd.md`, version 0.1: PR-019, PR-020, PR-025.
- [S2] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12: single Cortex-A7; 10/100 Ethernet with embedded PHY; USB 2.0; SDIO 3.0; two 2-lane MIPI CSI ports combinable into 4 lanes. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S3] Project files `docs/product-research/competition/competitors.md` and `scorecard.md`, version 1.0: CV25S quad Cortex-A53; integration scores.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: unit cost USD 4.50.
