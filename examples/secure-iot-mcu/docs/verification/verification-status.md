# Verification status: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-VE-VERIFICATION-STATUS | 0.1 | Draft | 2026-12-18 | dv-engineer |

**Product:** SIM-1 secure wireless microcontroller, pilot tile on the Tiny Tapeout sky130 shuttle TTSKY27a
**Inputs:** `docs/architecture-and-plan/micro-architecture/verification-plan.md`, `docs/architecture-and-plan/architecture/golden-model.md`, `numerics.md`, `isa.md` and `model/vectors/manifest.toml`; `eda/config.toml`; `docs/design/rtl-design.md`

This document stays open after G5 and closes at G6.

## 1. Regression

- `npu-eda sim --target pilot` runs the tile test `pilot/tt/test/test.py` on Icarus Verilog through the tile's pins only. The latest fresh run is RUN-699c3d5857: 11 tests passed, none failed, none skipped.
- The verification plan has no row with Stage S6 for a pilot block: its S6 rows (VP-048, VP-049, VP-053) are inspections of production blocks, which G5 does not judge. The pilot's simulation rows VP-041 and VP-043 are Stage S7 and pass already at RTL; VP-047 (gate-level simulation) closes at S9 with the same `test.py` on the hardened netlist, and VP-045 on silicon at S14. The tests listed under those two rows are early evidence, not their closure.
- The plan asks for no formal proof on a pilot block. Two SymbiYosys jobs were added all the same, for the logic where a proof is cheap and stronger than vectors. They ran on 2026-12-18 on the RTL of RUN-699c3d5857 [A1]:

```text
SBY  0:21:52 [sim1_aes_sbox_bmc] DONE (PASS, rc=0)
SBY  0:21:52 [sim1_aes_sbox_cover] DONE (PASS, rc=0)
SBY  0:21:52 [sim1_aes_sbox_prove] DONE (PASS, rc=0)
SBY  0:21:52 [sim1_hostif_bmc] DONE (PASS, rc=0)
SBY  0:21:53 [sim1_hostif_cover] DONE (PASS, rc=0)
SBY  0:21:52 [sim1_hostif_prove] DONE (PASS, rc=0)
```

  `formal/sim1_aes_sbox.sby` proves the S-box and MixColumns equal to their definitions in FIPS 197 for every input (the S-box as the affine map of the inverse in GF(2^8)); `formal/sim1_hostif.sby` proves the pin rules of the host interface for every behaviour of the host and the blocks: fixed pin directions, a byte offered on `uo_out` stays until it is taken, one block at a time, STATUS consistent, DONE only after the last result byte has left. Each job reaches its four covers [A1].

## 2. Tests

| ID | Test | VP | Block | Kind | Status |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | pilot/tt/test/test.py::test_reset_state | VP-047 | BLK-pilot-hostif | cocotb | Pass |
| TEST-002 | pilot/tt/test/test.py::test_pointwise_layer_vectors | VP-041 | BLK-pilot-mac | cocotb | Pass |
| TEST-003 | pilot/tt/test/test.py::test_pointwise_wl15_layer | VP-041 | BLK-pilot-mac | cocotb | Pass |
| TEST-004 | pilot/tt/test/test.py::test_aes128_vectors | VP-043 | BLK-pilot-aes | cocotb | Pass |
| TEST-005 | pilot/tt/test/test.py::test_requantize_vectors | VP-041 | BLK-pilot-mac | cocotb | Pass |
| TEST-006 | pilot/tt/test/test.py::test_requantize_corners | VP-041 | BLK-pilot-mac | cocotb | Pass |
| TEST-007 | pilot/tt/test/test.py::test_accumulator_readout_gemm_vectors | VP-045 | BLK-pilot-hostif | cocotb | Pass |
| TEST-008 | pilot/tt/test/test.py::test_buffer_march_and_state_readout | VP-045 | BLK-pilot-hostif | cocotb | Pass |
| TEST-009 | pilot/tt/test/test.py::test_command_corners | VP-047 | BLK-pilot-hostif | cocotb | Pass |
| TEST-010 | pilot/tt/test/test.py::test_handshake_stalls | VP-047 | BLK-pilot-hostif | cocotb | Pass |
| TEST-011 | pilot/tt/test/test.py::test_reset_release_and_test_mode | VP-047 | BLK-pilot-hostif | cocotb | Pass |
| TEST-012 | formal/sim1_aes_sbox.sby | VP-043 | BLK-pilot-aes | formal | Pass |
| TEST-013 | formal/sim1_hostif.sby | VP-047 | BLK-pilot-hostif | formal | Pass |

What each test compares, all through the pins:

- TEST-001: the pins after reset: `uio_oe`, STATUS idle, nothing offered.
- TEST-002 and TEST-003: every output byte of every vector of `model/vectors/pointwise_layer_i8.jsonl`, bit-exact. Lanes are positions: up to four positions of one output channel per step, the channel's bias added as INT8 products. TEST-003 is the first vector, the whole WL-15 layer; TEST-002 the others.
- TEST-004: the ciphertext of every AES-128 vector of `model/vectors/aes_encrypt.jsonl`; the AES-256 vectors of the file are not for the pilot core (`isa.md`, PILOT.AES).
- TEST-005: every vector of `model/vectors/requantize.jsonl` on lane 0, the accumulator built from INT8 products. The tile always applies ReLU, so a negative golden output must read zero.
- TEST-006: directed corners of the two roundings, the saturation and ReLU, with expected values worked by hand in the test from the formulas of `numerics.md`.
- TEST-007: the INT32 accumulators, read in test mode, against every output of `model/vectors/gemm_i8.jsonl`.
- TEST-008: march patterns loaded with PILOT.LOADW and read back with PILOT.TEST; the AES state read-out after an encryption.
- TEST-009: unknown opcodes, kept sums, commands mixed between the blocks, reset in the middle of a command, the AES state lockout, the datasheet example.
- TEST-010: pointwise and AES vectors again with random idle cycles on both handshakes.
- TEST-011: the reset is released two clock cycles after the pin, and at once with the test-mode pin high.

## 3. Golden comparison

Every golden operation a pilot block executes is compared bit-exactly in RUN-699c3d5857 [S1]:

- pointwise convolution layer (PILOT.MAC, BLK-pilot-mac): `model/vectors/pointwise_layer_i8.jsonl`, every vector, by TEST-002 and TEST-003;
- AES encrypt (PILOT.AES, BLK-pilot-aes): `model/vectors/aes_encrypt.jsonl`, every AES-128 vector, by TEST-004.

Beyond what the plan asks: `model/vectors/requantize.jsonl` (TEST-005) and `model/vectors/gemm_i8.jsonl` (TEST-007).

One branch of the golden arithmetic cannot be seen at the pins: the rounding of a negative value in the right shift (ties away from zero). The tile clamps every negative result to zero, so a wrong rounding there changes no output byte. The RTL keeps the branch as `numerics.md` defines it; it is covered by reading the code only (mutation M02 below, finding F-04).

## 4. Failures and bugs

None open. Found and fixed before the first recorded run:

- 2026-12-18, `test_requantize_vectors` and `test_pointwise_layer_vectors`, first draft of the bench: the host sent the last load of a dot product twice (an accumulate-only PILOT.MAC, then the requantising one). Cause: the bench, not the RTL: every PILOT.MAC adds the buffer once. Fixed in `Host.accumulate`.
- 2026-12-18, every test but the first: Icarus crashed at exit and cocotb's makefile deleted `results.xml`, so `npu-eda sim` reported no result. Cause: a test that ends in the time step of its last pin write crashes this Icarus and cocotb pair. Fixed in the bench: `tile_test` ends every test, passing or failing, two clock cycles later.

Mutations. Each test was shown to fail by breaking the RTL once, running the test with `npu-eda sim --no-record --test`, and restoring the file [A2]:

- M01 rounding bit of the high multiply dropped: TEST-006 and TEST-002 fail; TEST-005 alone does not see it.
- M03 product zero-extended: TEST-007 and TEST-003 fail. M08 test multiplexer stuck on one byte: TEST-007 fails.
- M04 round constant, M05 MixColumns reduction, M06 ShiftRows, M07 one S-box gate, M22 RotWord: TEST-004 fails each time; M05 and M07 also fail TEST-012.
- M09 no zero fill: TEST-008 fails. M10 DONE never set, M12 state read-out not masked, M16 lane count 0 clears the sums: TEST-009 fails.
- M11 no saturation: TEST-005 fails. M23 the shift never rounds up: TEST-006 fails.
- M13 test-mode bypass removed, M14 no reset synchronizer: TEST-011 fails.
- M15 pairs taken one byte late, M20 shift count off by one, M21 lanes not cleared: TEST-002 fails.
- M17 output register overwritten under a stall: TEST-010 and TEST-013 fail. M18 an input pin driven: TEST-001 fails.
- M02 negative ties rounded like positive ones: no test fails. The mutant is equivalent at the pins (Golden comparison, above; finding F-04).

## 5. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| dv-engineer | tests | 2026-12-18 | The pilot's two golden operations are compared bit-exactly on every vector; every test was seen to fail on a mutation; one branch is not observable at the pins (F-04); signed by the role agent in the example's S7 work, to be confirmed by the product owner at G5 |
| formal-engineer | tests | 2026-12-18 | Both jobs pass every task on the RTL of the cited run, with their covers reached and with mutants that make them fail; signed by the role agent |

## Sources

- [S1] Project file `model/vectors/manifest.toml`: the vector files of `npu_golden.conv.pointwise_layer_i8`, `npu_golden.aes.encrypt_block`, `npu_golden.quant.requantize` and `npu_golden.gemm.gemm_i8`, 64 vectors each, recorded with the golden run of `golden-model.md`.

## Assumptions

- [A1] SymbiYosys v0.71 of the OSS CAD Suite; the lines are its log lines, the first column its wall-clock time (UTC). No `npu-eda` run records a proof, so the gate reviewer reads these lines against the current RTL (checklist item G5-H13).
- [A2] The mutation runs are not recorded: a mutated source would make a record stale at once. Their list, with the changed line of each, is in `quality/phase3-findings.md`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-18 | dv-engineer | First regression of the pilot tile: 11 cocotb tests and 2 formal jobs; golden comparison of the pointwise layer and AES-128; mutation results |
