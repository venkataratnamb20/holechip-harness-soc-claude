# Verification status: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-VE-VERIFICATION-STATUS | 0.1 | Draft | 2026-12-17 | dv-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout sky130 shuttle
**Inputs:** `docs/architecture-and-plan/micro-architecture/verification-plan.md` (frozen at G4), `docs/architecture-and-plan/architecture/golden-model.md` and `model/vectors/manifest.toml` (frozen at G3), `eda/config.toml`

> Template from the `cocotb-testbench` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly. A `cocotb` row is `Pass` only when the latest fresh `sim` run of its target ran and passed it; every `S6` row of the verification plan needs a `Pass` row at G5. This document stays open after G5 and closes at G6. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Regression

EXAMPLE: `npu-eda sim --target pilot` runs `tb/mac`, `tb/nonlinear`, `tb/sram` and `pilot/tt/test` on Icarus; the latest fresh run is RUN-0123456789 with 6 tests passed and none failed [A1]; the tile test `pilot/tt/test/test.py` drives the SPI frames of VP-003 through the tile's pins.

## 2. Tests

| ID | Test | VP | Block | Kind | Status |
| --- | --- | --- | --- | --- | --- |
| EXAMPLE: TEST-001 | tb/mac/test_mac_lane.py::test_dot_i8_golden_vectors | VP-001 | BLK-mac-array | cocotb | Pass |
| EXAMPLE: TEST-002 | tb/nonlinear/test_nonlinear.py::test_softmax_golden_vectors | VP-002 | BLK-nonlinear | cocotb | Pass |
| EXAMPLE: TEST-003 | pilot/tt/test/test.py::test_spi_frames | VP-003 | BLK-host-if | cocotb | Pass |
| EXAMPLE: TEST-004 | formal/cmd_fifo.sby | VP-004 | BLK-host-if | formal | Planned |
| EXAMPLE: TEST-005 | formal/ctrl_regs.sby | VP-005 | BLK-ctrl | formal | Pass |
| EXAMPLE: TEST-006 | tb/sram/test_latch_bank.py::test_read_after_write | VP-006 | BLK-sram | cocotb | Pass |

## 3. Golden comparison

EXAMPLE: Every golden operation the pilot executes is compared bit-exactly in RUN-0123456789: `model/vectors/gemm_i8.jsonl` by TEST-001 and `model/vectors/softmax_i8.jsonl` by TEST-002, every vector of each file [S1].

## 4. Failures and bugs

EXAMPLE: None open. A failure is listed here with its date, test, seed, first divergence, cause, fix and the run that shows the fix.

## 5. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| EXAMPLE: dv-engineer | tests | 2026-12-17 | S6 rows of the verification plan pass; golden operations compared bit-exactly |

## Sources

- [S1] EXAMPLE: `model/vectors/manifest.toml`, the vector files and their sha256 recorded at G3

## Assumptions

- [A1] EXAMPLE: Test counts as reported by the cited sim run.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | dv-engineer | EXAMPLE: First regression of the pilot's S6 rows |
