# ADR-0001: FPGA platform instead of a PDK and shuttle

- Status: Proposed
- Date: 2026-12-14
- Deciders: product-manager (draft), chief-architect; user agreement pending
- Stage: S1
- Related: WL-01, WL-09, IDEA-01, IDEA-03, RISK-008, RISK-011

## Context

The harness expects an open-PDK pilot on a shuttle. The brief puts an ASIC out of scope for the first release and names a low-cost, older-generation FPGA SoC board as the first target. The candidate board has an XC7Z020 with 220 DSP slices and 4.9 Mb of block RAM [S1] and sells for USD 199 [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | PYNQ-Z1 (XC7Z020) as the first target, simulator for workstations | Student price; ARM host runs the RPC server; Python tooling | Older part; limited DSP and block RAM | [S1][S2] |
| B | Larger FPGA development board first | More resources | Price outside a student budget (brief) | brief |
| C | Open-PDK shuttle pilot | Silicon results | ASIC out of scope (brief); no open shuttle at the concept date | nre-cost-model.md |

## Decision

We choose option A because it matches the brief's board class and budget, and keep shapes and buffers as parameters so option B remains a retargeting step.

## Consequences

- Positive: no silicon cost; users can buy the same board.
- Negative and accepted trade-offs: resource limits bound the first configuration (RISK-008); the project PDK flag in `.npu/state.json` has no meaning for this release.
- Follow-ups: S3 budgets DSP, LUT and block-RAM use; WL-07 proves retargeting.
- How to revisit: users report the board unavailable, or a study needs more resources.

## Assumptions

- [A1] None beyond the cited sources.

## Sources

- [S1] Xilinx DS190 v1.11.1, 2018-07-02: Z-7020 device summary. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf
- [S2] CNX Software, PYNQ-Z1 article, 2018-06-15. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board
