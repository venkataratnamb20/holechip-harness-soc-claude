# Product requirements document: Otter open accelerator

**Product:** Otter open deep-learning accelerator and compiler stack for FPGA SoC boards
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md` (r2, frozen), `docs/business/workload-catalogue.md`, `docs/competition/competitive-brief.md`

## 1. Product overview and scope

**Problem.** Researchers cannot study hardware and software co-design on closed accelerators (MRD vision).

**Product.** Otter is an open, parameterised deep-learning accelerator written in high-level synthesis, targeted end to end by the team's compiler (back end, JIT runtime, driver, RPC), with a workstation simulator. The harness's two scopes are mapped as follows (ADR-0001): `[Pilot]` is the first release build on the PYNQ-Z1 board (XC7Z020) [S1]; `[Prod]` is the parameterised design and software stack that users retarget to other FPGA boards.

**Scope.**

| Scope | In | Out |
| --- | --- | --- |
| Production (parameterised release) | HLS source with shape, data-type and buffer parameters; compiler back end, runtime, driver, RPC; simulator; documentation | ASIC, training, recurrent networks |
| Pilot (first board build) | Default configuration on the PYNQ-Z1, ResNet networks WL-01 to WL-09 | Other boards, performance tuning beyond the targets |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Run a network on the board | Researcher | WL-01, WL-05, WL-06 | Model compiled on a laptop | Results returned through RPC with a measured speedup |
| UC-02 Change the hardware | Hardware designer | WL-07 | New shape or buffer parameters | Bitstream rebuilt; same compiler runs the network |
| UC-03 Develop without a board | Student | WL-08 | Laptop only | Simulator output equals the board's |
| UC-04 Bring up the first build | Team | WL-09 | First bitstream | One layer matches the golden model bit for bit |

## 3. Non-goals

- An ASIC or any silicon tapeout in this release.
- Training on the accelerator; recurrent networks; binarised dataflow designs.
- Security features such as secure boot or isolation: the research board runs on a trusted lab network.
- Competing with closed accelerators on throughput.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The product shall compile WL-01 from the team's compiler and run it end to end on the board. | MR-001 | Must | pass: WL-01 class scores returned for the validation images through RPC |
| PR-002 | The product shall run WL-01 at least 3 [S2] times faster end to end than the board's CPU running the same compiled model. | MR-002 | Must | speedup >= 3 [S2] on WL-01 |
| PR-003 | The product shall run the convolution layers of WL-02 at least 10 [S2] times faster than the board's CPU. | MR-002 | Should | speedup >= 10 [S2] on WL-02 layers |
| PR-004 | The product shall classify one WL-03 image within 500 [S2] ms end to end. | MR-014 | Should | latency <= 500 [S2] ms per image |
| PR-005 | The product shall expose tensor operations, explicit DMA loads and stores, and compute versus memory synchronisation to the compiler as instructions. | MR-003 | Must | pass: compiler-generated instruction streams use each of these instruction classes on WL-01 |
| PR-006 | The product shall accept new tensor-shape, data-type and buffer-size parameters without compiler source changes. | MR-004 | Must | >= 2 [S2] parameter sets run WL-07 with no compiler source change |
| PR-007 | The product shall be written in a C-like high-level synthesis language that rebuilds into a bitstream with the vendor's free tools. | MR-005 | Must | pass: bitstream rebuilt from source with the free tool edition |
| PR-008 | The product shall compile, deploy and measure a model on the board from a laptop through the compiler's RPC workflow. | MR-006 | Must | pass: WL-01 measured end to end from a laptop over RPC |
| PR-009 | The product shall run on an FPGA SoC board that costs at most 199 [S1] USD. | MR-007 | Must | board price <= 199 [S1] USD at release |
| PR-010 | The product shall be released under the same open-source licence as the team's compiler. | MR-008 | Must | pass: licence review confirms the same licence for hardware and software |
| PR-011 | The product shall provide a workstation simulator whose outputs equal the board's outputs for WL-08. | MR-009 | Should | agreement = 100 [S2] % of outputs |
| PR-012 | The product shall run WL-01 on a second FPGA board family after a parameter change only. | MR-010 | Should | pass: WL-01 runs on a second family with no source change outside the configuration |
| PR-013 | The product shall keep WL-04 top-1 accuracy at or above 99 [S2] % of the FP32 reference. | MR-011 | Should | ratio >= 99 [S2] % |
| PR-014 | The product shall run WL-05 at least 3 [S2] times faster end to end than the board's CPU. | MR-012 | Could | speedup >= 3 [S2] on WL-05 |
| PR-015 | The product shall compile and run WL-06 without hand-written kernels. | MR-012 | Could | pass: WL-06 runs end to end |
| PR-016 | The product shall ship tutorials that take a new user from installation to WL-01 on the board. | MR-013 | Should | pass: a new user completes the tutorial unaided |
| PR-017 | A first board build shall run WL-09 bit-exact with the golden model. | MR-001 | Must | pass: 100 [S2] % of WL-09 outputs match |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| First board build | PR-017 met; PR-005 instruction classes exercised | Simulation and board logs |
| First release | Every `Must` PR met on the PYNQ-Z1 | Release note, benchmark log |
| Retargeting release | PR-012 met on a second family | Benchmark log |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| Every row has one `shall` and one measurable acceptance criterion | pass |
| Every `Must` MR is covered by a PR (`npu-trace matrix`) | pass |
| No design choices in the PRD (HLS and RPC are market-imposed by MR-005 and MR-006) | pass |
| Every number tagged `[S#]` or `[A#]` | pass |

## 7. Open issues

- OI-01: CPU baseline throughput is an estimate until measured (owner chief-architect, due G3, RISK-007).

## Sources

- [S1] CNX Software, PYNQ-Z1 article, 2018-06-15: XC7Z020, USD 199 from Digilent. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: targets of WL-01 to WL-09 with their own tags.

## Assumptions

None beyond the cited project files.
