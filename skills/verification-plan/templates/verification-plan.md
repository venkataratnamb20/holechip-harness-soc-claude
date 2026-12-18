# Verification plan: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-VERIFICATION-PLAN | 0.1 | Draft | 2026-12-16 | dv-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile
**Inputs:** `docs/product-research/requirements/srs.md` (frozen at G2), `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `docs/architecture-and-plan/architecture/golden-model.md` (frozen at G3)

> Template from the `verification-plan` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly. Every `Must` requirement verified by test, simulation or demonstration and every `BLK-` block needs at least one row. For an open-shuttle pilot every pilot block needs a Stage `S6` row, and every pilot block that runs a Numerics op a Stage `S6` simulation row whose goal is bit-exact agreement with the golden model: G5 judges the tile by its `S6` rows. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Strategy

EXAMPLE: Block benches in cocotb compare the RTL bit-exact with the golden model's vectors; formal properties cover the control registers and the clock crossing; the FPGA prototype runs the reference workload end to end before tapeout [S1] [S2].

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: VP-001 | Pilot INT8 matrix multiply matches the golden model | BLK-mac-array | REQ-PERF-003, REQ-NUM-001 | simulation | bit-exact with the golden model on 100% of the `gemm_i8` vectors [A1] | S6 |
| EXAMPLE: VP-002 | Pilot softmax, RMSNorm and GELU match the golden model | BLK-nonlinear | REQ-NUM-001 | simulation | bit-exact with the golden model on 100% of the vectors of each unit [A1] | S6 |
| EXAMPLE: VP-003 | SPI command set, including back-to-back frames | BLK-host-if | REQ-IF-002 | simulation | 100% functional coverage of opcodes and frame lengths [A2] | S6 |
| EXAMPLE: VP-004 | Clock crossing keeps every command in order | BLK-host-if | REQ-IF-002 | formal | 100% of FIFO ordering properties proven | S7 |
| EXAMPLE: VP-005 | Register access policies and reset values | BLK-ctrl | REQ-DBG-002 | formal | 100% of register properties proven | S6 |
| EXAMPLE: VP-006 | Latch memory read after write at every address | BLK-sram | REQ-MEM-003 | simulation | 100% of 64 addresses [A3] | S6 |
| EXAMPLE: VP-007 | Reference workload end to end on the FPGA prototype | BLK-ctrl | REQ-PERF-003 | fpga | pass on 100 [A4] prompts, output bit-exact | S13 |

## 3. Coverage and sign-off

- EXAMPLE: Code coverage of every block >= 95% [A2]; waivers carry a reason and an approver.
- Regressions run in CI on every change; no open high-priority bug at G6.

## Sources

- [S1] cocotb documentation, https://docs.cocotb.org/en/stable/
- [S2] SymbiYosys documentation, https://symbiyosys.readthedocs.io/en/latest/

## Assumptions

- [A1] EXAMPLE: The golden model's vector set and error bounds as recorded in the golden run cited by `golden-model.md`.
- [A2] EXAMPLE: Coverage goals from the plugin plan's G6 bar; tightened per block where a requirement asks.
- [A3] EXAMPLE: Word count of the latch memory in the micro-architecture.
- [A4] EXAMPLE: Prompt count of the workload catalogue's acceptance test.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | EXAMPLE: First plan from the frozen requirements and the micro-architecture |
