# ADR-0008: Production node: 40 nm ultra-low-power with embedded NVM and RF (pending foundry quotes)

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect; acceptance needs the foundry quotes REQ-PROC-002 names and the product owner's agreement
- Stage: S4
- Related: REQ-PROC-002, REQ-PROC-003, REQ-AREA-002, REQ-MEM-001, REQ-IF-001, RISK-013, RISK-018, ADR-0007

## Context

REQ-PROC-002 asks for the production node to be recorded in an ADR at G3 with foundry quotes. The S4 model puts the selected architecture at 4.446 mm² of cell and macro area on a 40 nm estimate (RUN-66408c2f42) and the S5 die estimate at 4.82 mm² (`pd-plan.md`), inside the 5.0 mm² cap of REQ-AREA-002, and the die needs embedded NVM (1 MB, REQ-MEM-001) and RF devices (REQ-IF-001) on one node. No foundry or IP quote has been obtained (RISK-013), so the decision can only be proposed.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | 40 nm ultra-low-power with embedded NVM and RF | The node the S3 budget and the S4 model assume; NVM, radio and low leakage on one die | No quote yet; area leaves are estimates | REQ-PROC-002; `design-space.md` |
| B | 22 nm ultra-low-power with embedded MRAM or flash | Smaller logic and lower active energy | Higher mask and NRE cost against the USD 1.05 unit cost (REQ-PROC-003); no model of it in S4 | REQ-PROC-003 |
| C (do nothing) | Leave the node open until quotes arrive | No premature commitment | S5 block budgets and the PD plan need a node for the production trees | — |

## Decision

We propose A, and keep it Proposed until two foundry quotes for a 40 nm process with embedded NVM and RF are in hand. The pilot stays on Sky130 (ADR-0002) whatever the production node.

## Consequences

- Positive: S5 can budget the production blocks against one node; the S4 KPIs hold on its estimates.
- Negative and accepted trade-offs: REQ-PROC-002's acceptance (an ADR with foundry quotes at G3) is not met by this record alone; the user decides at G3 whether to accept the gap or wait for the quotes.
- Follow-ups: request quotes (RISK-013); rerun `npu-perf sweep` with the quoted area and energy figures; supersede this ADR with an Accepted one.
- How to revisit: a quote that puts the die above 4.5 mm² (the 5.0 mm² cap less its 10 % margin [S1]) or the unit cost above USD 1.05 [S1].

## Sources

- [S1] Project files `docs/product-research/requirements/ppa-budget.md` and `srs.md` (SECUREIOTMCU-PR-PPA-BUDGET, SECUREIOTMCU-PR-SRS): 5.0 mm² die root with a 10 % margin; unit cost of USD 1.05 (REQ-PROC-003).
