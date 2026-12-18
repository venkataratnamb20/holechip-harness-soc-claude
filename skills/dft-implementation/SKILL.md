---
name: dft-implementation
description: Use when S8 makes the RTL scan-ready and implements the S5 DFT plan - test mode, reset and clock-gate bypasses, JTAG or pin-shared test access, memory tests, and on a Tiny Tapeout tile the access the shuttle flow does not insert - checked by npu-eda dftcheck and recorded in docs/design/dft-implementation.md, or when G5 dft_rules_clean or dft_implemented is red.
when_to_use: Trigger phrases include "DFT", "scan-ready", "test mode", "dftcheck", "scan chain", "JTAG TAP", "march test", "clock gating bypass", "reset bypass", "dft-implementation.md".
paths:
  - docs/design/dft-implementation.md
---

# DFT implementation (S8)

## Purpose

Make the RTL testable before it freezes: every flop scannable on a declared clock with a controllable reset, no latches or loops left unexplained, a test mode that opens the design to the tester and nothing else, and every row of the S5 DFT plan implemented in the RTL or deferred with a reason. G5 `dft_rules_clean` needs a fresh `dftcheck` run per judged target with no unwaived error; `dft_implemented` needs a row in the DFT implementation table for every S5 DFT row of the judged blocks, `Implemented` rows naming modules in the sources, and a `dft-engineer` Sign-off row (contract §4, §5.1, §6). Scan insertion and ATPG run on the netlist: coverage is measured in S8 and S9 and judged at G7, not at G5. The `dft-engineer` leads; the `rtl-designer` reviews RTL changes, the `security-architect` the test-mode lockout.

**Other SoCs:** identical; a microcontroller adds its debug port (SWD or JTAG to the CPU) and boot-ROM test, an IP block its IEEE 1500 wrapper.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (on an `open-shuttle` Tiny Tapeout tile the flow inserts no scan, and pins are few), `pdk`, frozen paths.
- Frozen at G4: `dft-plan.md` (DFT table: Item, Approach, Target, Blocks), `clock-reset.md` (clocks a chain must follow, reset synchronizers), `register-map.md` (registers a memory test or self-test uses); `srs.md` (`REQ-DBG-`, `REQ-SEC-` rows).
- `docs/design/rtl-design.md` (Module table), `eda/config.toml`.
- `${CLAUDE_SKILL_DIR}/templates/dft-implementation.md`, `${CLAUDE_SKILL_DIR}/references/scan-ready-rules.md`.

## Outputs

- RTL for test access (`rtl/dft/` or the tile's `src/`), listed in the Module table by the `rtl-designer`.
- `eda/runs/RUN-<10 hex>.json`, kind `dftcheck`, from `npu-eda dftcheck`: `findings` (`rule`, `severity`, `object`, `message`, `waived_by`), `errors`, `waived`, `flops_by_clock`.
- `docs/design/dft-implementation.md` (Document `{{DOC_PREFIX}}-DE-DFT-IMPLEMENTATION`, Owner `dft-engineer`) with `## 1. Test access`, `## 2. Scan-ready rules`, `## 3. Implementation`, `## 4. Sign-off`, `## Sources`, `## Assumptions`, `## Revision history`.

Exact headers (contract §4):

```text
| Item | Approach | Implementation | Blocks | Status | Note |
| Role | Scope | Date | Note |
```

| Column | Rule |
| --- | --- |
| `Item` | The Item of an S5 DFT row, the same text; one row per S5 row of the judged blocks |
| `Implementation` | The RTL modules or instances that implement it (present in the target's sources) |
| `Status` | `Implemented`, `Deferred` or `Not applicable`; the last two need a Note with the reason |
| Sign-off | A `dft-engineer` row covering `dft-implementation`; the `security-architect`'s advisory row covers it too |

## Procedure

1. **Read the state and the DFT plan.** Run `npu-state show --json`. Copy `${CLAUDE_SKILL_DIR}/templates/dft-implementation.md`, fill the control table (Document `{{DOC_PREFIX}}-DE-DFT-IMPLEMENTATION`, Version `0.1`, Status `Draft`, Owner `dft-engineer`), and add one row per S5 DFT row with its Item unchanged.
2. **Run the rule check**: `npu-eda dftcheck --target pilot --json` (MCP: `mcp__plugin_npu_eda__eda_dftcheck`). It reports latches, combinational loops, flops on undeclared clocks, uncontrollable asynchronous resets, gated clocks without a test bypass, and undriven or multi-driven nets, with `flops_by_clock` (one scan chain per clock domain needs these counts).
3. **Fix each finding in the RTL** as `${CLAUDE_SKILL_DIR}/references/scan-ready-rules.md` shows; the `rtl-designer` reviews every RTL change. A finding that is right by design (a latch memory) becomes a `dft` waiver with the test that covers it instead (`waiver-management`): copy the rule name from the finding, and note that the waived `latch` findings are also what lets the latch count of the quick synthesis pass.
4. **Add the test mode.** One `test_mode` signal, from a pin or a TAP instruction, bypasses the reset synchronizers (`cdc_reset_sync` has the input), forces clock gates open, and selects the test access. Tie it to 0 in the functional configuration and document the pin.
5. **Implement each DFT row or defer it.**
   - Test access: on a production die an IEEE 1149.1 TAP (IDCODE, BYPASS, scan chains as data registers). On a Tiny Tapeout tile there are eight inputs, eight outputs and eight bidirectional pins, and no scan insertion in the shuttle flow: share pins with a functional interface under `test_mode` (a TAP on four `uio` pins), or use a register-driven self-test, as the DFT plan chose.
   - Scan: make the RTL scan-ready now; insertion is a netlist step (OpenROAD `dft`, Fault) of the production die. On a tile, the row is `Deferred` with that reason unless the plan asks for a hand-built shift path.
   - ATPG stuck-at and transition: `Deferred` to S8 and S9 on the netlist, judged at G7.
   - Memory test: MBIST for compiled SRAM macros; a march test through the controller and the register map for latch or flop memories.
   - A row that does not apply after all (no memory left in the pilot) is `Not applicable` with the reason.
   - Every S5 row whose Blocks cell meets a judged block needs a row here, and Blocks `all` meets every judged block. So on an open-shuttle pilot the rows the plan wrote for the production die with Blocks `all` ("Production scan", "Production ATPG") need a row in the pilot's table too: copy the Item text, set Status `Deferred`, Implementation `—`, and say in the Note that the item belongs to the production die and where it is implemented. `dft_implemented` fails on a missing row; it does not read which die a row means.
6. **Ask the `security-architect` to review the test-mode lockout**: entering test mode or opening the TAP must not read keys or bypass a debug lock; findings go back to you and the `rtl-designer`.
7. **Re-run and record.** Re-run `npu-eda dftcheck` (and `npu-eda lint`, `npu-eda synth`: test logic costs area) after the changes; cite the `dftcheck` run in `## 2. Scan-ready rules`, write the rows, add your Sign-off row, and run the Quality checks.

## Quality checks

```bash
npu-eda dftcheck --target pilot     # exit 0: no unwaived error
npu-trace validate docs/design/dft-implementation.md
npu-gate check G5
```

- `dft_rules_clean`: a fresh `dftcheck` run per judged target with 0 unwaived errors.
- `dft_implemented`: every S5 DFT row of the judged blocks has a row; `Implemented` rows name modules or instances in the sources; `Deferred` and `Not applicable` rows have a Note; the Sign-off has a `dft-engineer` row covering `dft-implementation`.
- `synth_fits`: the test logic still fits the tile with the headroom.

## Pitfalls

- **Clock dividers**: a divided clock is an undeclared clock for scan; use a clock enable.
- **Reset synchronizers without a bypass**: every flop behind them is uncontrollable during shift.
- **A test mode that unlocks debug**: the classic hardware security hole; test mode clears or locks secrets.
- **Rewording the Item**: `dft_implemented` matches the S5 Item text exactly.
- **Counting ATPG at G5**: coverage needs the netlist; promising a number here invents it.
- **Pins promised twice**: a test pin shared with a function needs its `uio_oe` and the Pin table to agree in both modes.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§4 DFT implementation table, §5.1 `dftcheck` results, §6 `dft_rules_clean`, `dft_implemented`).
- OpenROAD DFT (scan insertion): https://openroad.readthedocs.io/en/latest/main/src/dft/README.html
- Fault (open ATPG and scan insertion): https://github.com/AUCOHL/Fault
- IEEE 1149.1 test access port: https://standards.ieee.org/ieee/1149.1/4484/
- Rules and fixes: `${CLAUDE_SKILL_DIR}/references/scan-ready-rules.md`
