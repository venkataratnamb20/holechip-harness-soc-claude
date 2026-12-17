---
name: formal-sva
description: Use when the verification plan asks for formal verification in S7 - writing assertions, assumptions and covers in the subset open-source Yosys reads, a formal harness around the unchanged RTL, a SymbiYosys .sby job with bmc, prove and cover tasks under formal/ - reading the results and recording them in the Test table, or when someone asks to prove a FIFO, a handshake, a register block or a clock crossing.
when_to_use: Trigger phrases include "formal", "SVA", "assertion", "SymbiYosys", "sby", "prove", "bounded model check", "k-induction", "cover", "formal harness", "EQY".
paths:
  - formal/**/*.sby
  - formal/**/*.sv
---

# Formal properties with SymbiYosys (S7)

## Purpose

Prove what simulation can only sample: that a FIFO never reorders or loses a word, a handshake holds its data, a register block honours every access policy, a crossing's synchronizer behaves for every input sequence. The `formal-engineer` writes a harness per verified module and a SymbiYosys job under `formal/` for every VP row whose Method is `formal`, runs it with `sby -f`, and records each job as a `formal` row of the Test table (contract §2, §4, §8). The flow is fully open source: Yosys reads the properties, SymbiYosys runs the solvers. EQY (equivalence of RTL and netlist) follows in S9.

**Other SoCs:** identical; a root of trust adds security properties (a key register never readable, a debug lock never bypassed) in the same harness style.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, frozen paths.
- Frozen at G4: `verification-plan.md` (rows with Method `formal`, their coverage goals), `clock-reset.md` and `register-map.md`; `docs/design/cdc-review.md` (the instances to prove).
- The RTL under `rtl/` or `pilot/tt/src/`, read only for the `formal-engineer`.
- `${CLAUDE_SKILL_DIR}/templates/mac_lane.sby` and `${CLAUDE_SKILL_DIR}/templates/mac_lane_formal.sv` (a harness with a reference model, two asserts and two covers; `bmc`, `prove` and `cover` all pass).

## Outputs

- `formal/<name>.sby` and `formal/<name>_formal.sv` per verified module. Sources stay directly in `formal/` (`formal/*.sby`, `formal/*.sv`), never in a subfolder whose name contains `_`: SymbiYosys writes its work folders there (`formal/<name>_<task>/`), and the gate ignores every such folder, as it ignores `sim_build/` and `results.xml`, so a source placed in one is invisible to it.
- Rows in the Test table of `docs/verification/verification-status.md`: `| TEST-NNN | formal/<name>.sby | VP-NNN | BLK-... | formal | Pass |`, `Pass` only when every task of the job ended `DONE (PASS, rc=0)`; the date and the `DONE` lines go in `## 1. Regression`. No run records a proof, so the gate reviewer judges each `formal` row (checklist item G5-H13: dated `DONE (PASS, rc=0)` lines that match the current RTL).

## Procedure

1. **Read the state and the formal rows.** Run `npu-state show --json`; list the VP rows with Method `formal` and their goals (for example `pass: all FIFO ordering properties proven`).
2. **Write a harness, not an edited RTL.** A module `<name>_formal` instantiates the RTL unchanged and checks it from its ports, as in `${CLAUDE_SKILL_DIR}/templates/mac_lane_formal.sv`. Open-source Yosys has no `bind`, does not parse concurrent assertions (`assert property (@(posedge clk) a |-> b)`; those need the commercial Verific front end), and has no hierarchical references: `dut.state` becomes an undriven implicit wire, an error only under `` `default_nettype none``, so keep that line first.
3. **State the properties in the supported subset**: immediate `assert`, `assume` and `cover` inside clocked `always` blocks; `$past`, `$stable`, `$rose`, `$fell` and `$initstate`; a register `f_past_valid` that gates every `$past`; `initial assume (!rst_n);` to start in reset; `(* anyconst *)` and `(* anyseq *)` for free values (an arbitrary word to follow through a FIFO). Build reference models from the inputs, never from the RTL's internals. Constrain inputs with `assume` only as the interface specification allows: an over-constrained environment proves nothing.
4. **Add covers** for the behaviour the asserts talk about (a full FIFO, a three-term dot product): a cover that cannot be reached shows a vacuous proof.
5. **Write the job** from `${CLAUDE_SKILL_DIR}/templates/mac_lane.sby`: `[tasks]` `bmc`, `prove`, `cover`; `[options]` `mode bmc` with a `depth`, `mode prove`, `mode cover`; `[engines]` `smtbmc` for bmc and cover, `abc pdr` for prove (it finds inductive invariants itself on small blocks; `smtbmc` k-induction needs the properties to be inductive, which an output-only harness of a stateful block rarely is); `[script]` `read -formal` each file, `prep -top <name>_formal`; `[files]` the RTL paths relative to `formal/` (`../rtl/mac/mac_lane.v`) and the harness. Two clocks (a CDC instance) need `multiclock on` in `[options]`.
6. **Run and read.** `sby -f formal/<name>.sby` (or one task, `sby -f formal/<name>.sby prove`). Each task ends with `DONE (PASS, rc=0)` or `DONE (FAIL, rc=2)`; a failure names the assertion and writes a counterexample trace (`formal/<name>_<task>/engine_0/trace.vcd`) to open in GTKWave or Surfer. A bounded `bmc` pass proves the property for `depth` cycles only; `prove` is unbounded; the VP goal says which is needed.
7. **Report a failure to the owner**, never fix the RTL yourself: the trace, the assertion, and the property's intent go to the `rtl-designer`. When a proof needs an invariant on internal state, ask the `rtl-designer` to add it inside the module under `` `ifdef FORMAL`` (Yosys defines `FORMAL` with `read -formal`).
8. **Record** the Test row (`Kind` `formal`, Test `formal/<name>.sby`), the `DONE` lines and the date in the verification status, and run the Quality checks.

## Quality checks

```bash
sby -f formal/mac_lane.sby                                       # every task DONE (PASS, rc=0)
npu-trace validate docs/verification/verification-status.md
npu-gate check G5
```

- `tests_pass`: Test table rules hold for `formal` rows too; a VP row with Stage `S6` of a judged block needs a `Pass` row, which may be a formal job.
- `cdc_reviewed`: the formal proofs of crossings are evidence the review cites; the review row itself is the `rtl-designer`'s.
- No `npu-eda` run records formal results; the Test row and the dated `DONE` lines are the evidence the reviewer reads at G5-H13, so re-run the jobs after any RTL change before the gate and update the date.

## Pitfalls

- **Concurrent SVA or `bind`** copied from a commercial flow: `syntax error, unexpected '@'`, or `unexpected TOK_ID` at the `bind`; rewrite as immediate assertions in a harness.
- **A vacuous proof**: an `assume` that excludes the interesting inputs, or a reset held forever; the covers catch it.
- **`$past` in the first cycle**: without `f_past_valid` the property reads an undefined past value.
- **k-induction failing on unreachable states**: the solver starts the induction from any state that satisfies the asserts; add invariants or use `abc pdr`, never weaken the property.
- **Sources in a work folder**: a harness saved as `formal/fifo_props/harness.sv` sits in a folder the gate skips; keep sources at `formal/*.sby` and `formal/*.sv`.
- **Deep `bmc` on wide arithmetic**: multipliers make SMT slow; prove with a narrower parameter (the template uses a 20-bit accumulator) when the logic does not depend on the width.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§2 `formal/`, §4 Test table, §8 `formal-engineer`).
- SymbiYosys reference (`.sby` sections, modes, engines, `multiclock`): https://yosyshq.readthedocs.io/projects/sby/en/latest/reference.html
- Yosys formal extensions (immediate assertions, `$past`, `anyconst`, `anyseq`): https://yosyshq.readthedocs.io/projects/sby/en/latest/verilog.html
- EQY, equivalence checking for S9: https://yosyshq.readthedocs.io/projects/eqy/en/latest/
