---
name: dft-architecture
description: Use when S5 plans design for test - scan chains, ATPG stuck-at and transition coverage targets, JTAG test access, memory test and IEEE 1500 wrappers - with measurable targets per block, or when docs/architecture-and-plan/micro-architecture/dft-plan.md is created, edited or reviewed.
when_to_use: Trigger phrases include "DFT", "design for test", "scan chain", "ATPG", "JTAG", "MBIST", "test coverage", "IEEE 1149.1", "IEEE 1500".
paths:
  - docs/architecture-and-plan/micro-architecture/dft-plan.md
---

# DFT plan (S5)

## Purpose

Decide how the silicon will be tested before RTL is written, because scan, test access and memory test change the RTL, the pins and the area. S8 inserts the structures and generates patterns; its exit check is coverage that meets the DPPM target ("typ. ≥99% stuck-at, ≥90–97% transition"; `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, S8 row). G4's `dft_plan_valid` checks the table and, for a shuttle or commercial pilot, that the plan has a scan row and a JTAG row.

The `dft-engineer` writes the file; the `rtl-designer` and `physical-design-engineer` review the pin and area cost.

**Other SoCs:** a microcontroller adds a debug port (SWD or JTAG to the CPU) and boot-ROM and flash test; an IP block delivered to another SoC adds an IEEE 1500 wrapper so the host chip can test it. For an `fpga` pilot, the plan can hold only the production intent.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (scan and JTAG rows are required unless `fpga` or `none`), `pdk`, `shuttle`.
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md` and `clock-reset.md`: blocks, clocks (one scan chain per clock domain at least) and memories.
- `docs/product-research/requirements/srs.md` and `interfaces.md` (frozen at G2): `REQ-DBG-`, `REQ-REL-` rows and the pins available.
- `${CLAUDE_SKILL_DIR}/templates/dft-plan.md`: template.

## Outputs

`docs/architecture-and-plan/micro-architecture/dft-plan.md` (Document `{{DOC_PREFIX}}-AP-DFT-PLAN`, Owner `dft-engineer`) with `## 1. Test access`, `## 2. Plan`, `## Sources`, `## Assumptions` and `## Revision history`.

DFT table (exact header, phase2-contract §4.2):

```text
| Item | Approach | Target | Blocks | Req |
```

| Column | Rule |
| --- | --- |
| `Item` | What is tested or inserted; include `scan` and `JTAG` rows for a shuttle or commercial pilot |
| `Approach` (deferred rows) | A row the pilot does not carry starts with `Deferred` or `Not in pilot` (`Deferred to the production die: IEEE 1149.1 TAP …`) |
| `Approach` | How (full scan with mux-D flops, launch-on-capture ATPG, march test, IEEE 1149.1 TAP) |
| `Target` | Measurable: a coverage percentage, a count or `pass: <what>`; Target `n/a` only on a `Deferred` or `Not in pilot` row |
| `Blocks` | `BLK-` IDs or `all` |
| `Req` | `REQ-` IDs or `—` |

## Procedure

1. **Read the state and the micro-architecture.** Copy `${CLAUDE_SKILL_DIR}/templates/dft-plan.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-DFT-PLAN`, Version `0.1`, Status `Draft`, Owner `dft-engineer`).
2. **Plan test access**: an IEEE 1149.1 TAP (IDCODE, BYPASS, scan chains as user data registers) and the pins it needs; on a shuttle with few pins, share them with a functional interface under a test-mode input. A Tiny Tapeout tile has no spare pins for a TAP: keep the JTAG row for the production die with an Approach that starts with `Deferred` (or `Not in pilot`) and Target `n/a`, and add a row for how the pilot is accessed instead (scan through shared pins under a test-mode input, a register-driven self-test). The same applies to scan when the pilot cannot afford it; record the choice in an ADR.
3. **Plan scan**: full scan with mux-D flops, at least one chain per clock domain, scan enable and test clocks controlled from the TAP; list logic that cannot be scanned (latch memories, clock dividers) and how it is tested instead.
4. **Set ATPG targets**: stuck-at and transition coverage from the plan's typical bars, tightened if the product's DPPM target asks; the open flow is OpenROAD's `dft` with Fault for ATPG.
5. **Plan memory test**: MBIST for compiled SRAM macros, a march test through the controller for small latch or flop memories.
6. **For an IP block**, plan an IEEE 1500 wrapper; for a production die, plan IJTAG (IEEE 1687) access to embedded instruments.
7. **Check that the pilot's plan can be built on the tile.** Four questions, each answered in the document:
   - **Area.** A scanned flop costs about one 2:1 multiplexer: multiply the Flops column of the Pilot cell-count table of `block-budget.md` by the PDK's mux area (sky130 11.26 µm², IHP SG13G2 18.14, GF180MCU 28.54; `npu_harness.edasynth.CELL_AREAS`), add the chain routing, and have the RTL designer put that allowance in the pilot area tree. If it does not fit, plan partial scan or a functional self-test and say what coverage that gives.
   - **Flow.** Say whether the shuttle's flow inserts chains (the Tiny Tapeout flow does not by default) or the RTL carries them.
   - **Test-mode entry.** A pin, or a sequence held in logic that is not on the chain it enables: a test-mode flop inside the scan chain is overwritten by the first shift.
   - **Pins and ports.** Scan-enable, scan-in, scan-out and test-mode are pins of the pin map in the frozen `interfaces.md` with the direction the map gives them (an ECO moves a pin, the DFT plan does not), and ports of the Port table between the pilot blocks.
8. **Run the Quality checks.**

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/dft-plan.md
npu-trace evidence docs/architecture-and-plan/micro-architecture/dft-plan.md
npu-gate check G4
```

- A shuttle or commercial pilot has a scan row and a JTAG row (G4 `dft_plan_valid`); every target is measurable, except Target `n/a` on a `Deferred` or `Not in pilot` row.
- Every clock domain of `clock-reset.md` is reached by a scan chain or named as untestable with the reason.
- Every number carries a tag; G4's `docs_versioned` passes.

## Pitfalls

- **Planning DFT after RTL**: scan muxes, test clocks and pin sharing change the RTL and the block budget.
- **One chain across clock domains** without lock-up latches breaks shift timing.
- **Ignoring latch memories**: ATPG cannot test them; plan a functional or march test.
- **No IDCODE**: bring-up cannot confirm the TAP works before anything else.
- **A JTAG row that only says there is no JTAG**: write it as a `Deferred` production row and plan the pilot's real access path in its own row.
- **A scan plan that does not fit.** The one pilot built from an S5 plan needed about 9,200 µm² of scan multiplexers against a 3,300 µm² allowance, on a flow that inserted no chain, with test mode held in a flop on the chain and the scan pin assigned to another signal in the S3 pin map. Each of the four checks of step 7 would have caught one of these at S5.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2 (DFT table), §6 (G4 `dft_plan_valid`).
- IEEE 1149.1 test access port and boundary scan: https://standards.ieee.org/ieee/1149.1/4484/
- IEEE 1500 embedded core test: https://standards.ieee.org/ieee/1500/4446/
- OpenROAD DFT (scan insertion): https://openroad.readthedocs.io/en/latest/main/src/dft/README.html
- Fault (open-source ATPG and scan insertion): https://github.com/AUCOHL/Fault
