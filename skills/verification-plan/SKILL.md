---
name: verification-plan
description: Use when S5 plans how every block and every testable requirement will be verified - features, methods (simulation, formal, FPGA, silicon), measurable coverage goals and the stage that closes each item, tied to REQ- and BLK- IDs - or when docs/architecture-and-plan/micro-architecture/verification-plan.md is created, edited or reviewed.
when_to_use: Trigger phrases include "verification plan", "testplan", "coverage goals", "what do we test", "formal properties", "cocotb bench plan", "FPGA prototype plan".
paths:
  - docs/architecture-and-plan/micro-architecture/verification-plan.md
---

# Verification plan (S5)

## Purpose

Decide, before RTL, how each requirement and each block will be shown to work: the feature, the method, a measurable coverage goal and the stage that closes it. S7 closes the plan at G6 ("100% code and functional coverage with justified waivers"; `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, S7 row). The golden model of S4 is the reference: block benches compare the RTL with its vectors bit-exact. G4's `verification_planned` checks that every block and every `Must` requirement has a row: one verified by Test, Simulation, Demonstration or Inspection needs any row, one verified by Analysis a row whose Method is `analysis`; `npu-trace allocation` shows the `REQ → VP` chain.

The `dv-engineer` writes the file; the `rtl-designer` and `chief-architect` review it.

**Other SoCs:** a microcontroller plan adds firmware-driven tests on the CPU and boot-ROM tests; a root of trust adds security properties (formal) and fault-injection tests. The table stays the same.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (an `fpga` pilot makes FPGA the last pre-silicon stage; a shuttle pilot adds `silicon` rows at S14).
- `docs/product-research/requirements/srs.md` (frozen at G2): every `REQ-` with its priority, acceptance criterion and Verification method.
- `docs/architecture-and-plan/architecture/golden-model.md` and `numerics.md` (frozen at G3): the golden functions, vectors and error bounds.
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `register-map.md` and `clock-reset.md`: blocks, ports, registers and crossings to cover.
- `${CLAUDE_SKILL_DIR}/templates/verification-plan.md`: template.

## Outputs

`docs/architecture-and-plan/micro-architecture/verification-plan.md` (Document `{{DOC_PREFIX}}-AP-VERIFICATION-PLAN`, Owner `dv-engineer`) with `## 1. Strategy`, `## 2. Plan`, `## 3. Coverage and sign-off`, `## Sources`, `## Assumptions` and `## Revision history`.

VP table (exact header, phase2-contract §4.2):

```text
| ID | Feature | Block | Req | Method | Coverage goal | Stage |
```

| Column | Rule |
| --- | --- |
| `ID` | `VP-NNN`, unique |
| `Block` | One `BLK-` ID |
| `Req` | One or more `REQ-` IDs |
| `Method` | `simulation`, `formal`, `emulation`, `fpga`, `silicon`, `analysis` or `inspection` |
| `Coverage goal` | Measurable: a number, a comparison or `pass` |
| `Stage` | `S6`, `S7`, `S9`, `S11`, `S13` or `S14` |

## Procedure

1. **Read the state, the SRS and the frozen S4 documents.** Copy `${CLAUDE_SKILL_DIR}/templates/verification-plan.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-VERIFICATION-PLAN`, Version `0.1`, Status `Draft`, Owner `dv-engineer`).
2. **Write the strategy**: cocotb (or pyuvm) benches per block on Verilator or Icarus comparing bit-exact with the golden model's vectors; SymbiYosys properties for control, registers and clock crossings; gate-level simulation at S9; the FPGA prototype for end-to-end software; silicon tests at S14.
3. **One row per feature and block**: every datapath operation against its golden function, every register access policy, every clock crossing from `clock-reset.md`, every external interface, every power-state transition from `power-intent.md`.
4. **Cover every testable requirement**: each `Must` REQ whose Verification is Test, Simulation, Demonstration or Inspection gets at least one row (an `inspection` row for an Inspection requirement); every `Must` REQ whose Verification is Analysis gets an `analysis` row that says which analysis closes it and when (a clock target closed by sign-off STA at S11, a die area by the floorplan, a bandwidth by the performance model at S7), because a KPI at G3 is a model, not the closure. A `Must` `REQ-PERF-` verified by Test, Inspection or Demonstration has no KPI at G3: its VP row here is its only coverage.
5. **Set measurable goals** (`100% of golden vectors pass bit-exact`, `max error <= bound`, `100% of properties proven`, `pass: all properties proven`) and the stage that closes each row. A goal needs a number, a comparison or the word `pass`; "all properties proven" alone fails the measurable rule.
6. **Update the allocation** with `npu-trace allocation --write` (with the chief architect) and run the Quality checks.

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/verification-plan.md
npu-trace allocation
npu-trace allocation --write
npu-gate check G4
```

- `npu-trace allocation` lists no uncovered testable `Must` REQ, no Analysis `Must` REQ without an `analysis` row and no block without a VP row (G4 `verification_planned`).
- Every coverage goal is measurable; every row names a method and a stage.
- Every number carries a tag; G4's `docs_versioned` passes.

## Pitfalls

- **Testing against hand-written expected values** instead of the golden model: the model is the reference, bit-exact.
- **No row for clock crossings**: simulation rarely finds CDC bugs; plan formal properties.
- **Goals without numbers** ("good coverage") fail the measurable rule and cannot close G6.
- **Late FPGA planning**: the prototype needs the software path ready by S13.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2 (VP table), §6 (G4 `verification_planned`).
- cocotb: https://docs.cocotb.org/en/stable/
- pyuvm: https://pyuvm.github.io/pyuvm/
- SymbiYosys: https://symbiyosys.readthedocs.io/en/latest/
- OpenTitan verification methodology (testplans, coverage, sign-off): https://opentitan.org/book/doc/contributing/dv/methodology/index.html
