---
name: npu-isa-design
description: Use when S4 must define the instruction or descriptor set the compiler and runtime use to drive the NPU - opcodes, formats, operands, the block that executes each command, synchronisation and versioning - when docs/architecture-and-plan/architecture/isa.md is created or edited, or when someone asks how an operator maps to hardware commands or what the compiler-hardware contract is.
when_to_use: Trigger phrases include "ISA", "instruction set", "descriptor", "command queue", "opcode", "compiler contract", "programming model".
paths:
  - docs/architecture-and-plan/architecture/isa.md
---

# NPU instruction and descriptor set (S4)

## Purpose

Define the contract between the compiler and the hardware: every command the NPU accepts, its format and operands, and the block that executes it, so that every operator of the workloads maps onto hardware (or onto a named host fallback) and the compiler, the runtime and the RTL are built against one table. Owner: `compiler-engineer`, with the chief architect (contract §8). The table is checked at G3 (`isa_valid`) and becomes the register and descriptor layout in S5.

**Other SoCs:** for a SoC without its own instruction set, the table lists the programming model's commands, descriptors or register-triggered operations (Format `descriptor` or `CSR`), for example a crypto engine's job descriptors or a DMA's transfer records.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `profile`, `business_model`.
- `docs/architecture-and-plan/architecture/workload-analysis.md`: the operators every workload needs.
- `docs/architecture-and-plan/architecture/architecture-spec.md`: the Block table (`BLK-` IDs) of the selected architecture.
- `docs/architecture-and-plan/architecture/sota-survey.md`: how the reference architectures are programmed (instruction streams, descriptor queues, decoupled access-execute).
- Frozen, read only: `docs/product-research/requirements/srs.md` (`REQ-SW-`, `REQ-NUM-`, `REQ-PERF-`), `docs/product-research/requirements/interfaces.md` (host interface).
- `${CLAUDE_SKILL_DIR}/templates/isa.md`.

## Outputs

`docs/architecture-and-plan/architecture/isa.md`, document `{{DOC_PREFIX}}-AP-ISA`, Owner `compiler-engineer`, with the ISA table (contract §4.1), exact header:

```text
| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
```

| Column | Rule |
| --- | --- |
| `Opcode` | Hex `0x…`, unique |
| `Mnemonic` | Unique, upper case, letters, digits, `_` and `.` (`DMA.LOAD`) |
| `Format` | `descriptor`, `CSR`, `R` or the project's format name |
| `Operands` | The fields the command carries, naming every parameter of the golden functions of its `Numerics` ops (`src (x)` when the names differ) |
| `Operation` | What it does, including the number formats it accepts |
| `Numerics` | The `Op` of the `numerics.md` row (or rows, separated by `;`) that the command computes, one per mode or format; `—` only for a command that moves, configures or synchronises data. An Op may hold a comma (`GEMM (W4A8, group 32)`): the gate matches whole Op names first (case and spacing aside), then splits on commas |
| `Block` | One `BLK-` ID of the Block table |
| `Req` | `REQ-` IDs, or `—` for plumbing commands |

The document also states the programming model, the compiler mapping (operator → opcodes, and the operators left on the host with their cost), versioning, `## Operands not carried` (one line per command, `- <MNEMONIC>: <parameter>[, <parameter>] <why>`, for golden-function parameters no operand carries), `## Sources`, `## Assumptions` and `## Revision history`.

## Procedure

1. **Read the state and the operators.** Run `npu-state show --json`. List every operator of the workload analysis per phase.
2. **Choose the programming model.** From the survey and the partition in `architecture-spec.md`: instruction stream fetched by the NPU, descriptor ring written by the host driver, or commands issued by an on-chip control core. Prefer a model in which the host can sleep during a generation when a power-state requirement asks for it.
3. **Define the commands.** One opcode per operation the hardware executes: data movement (load, store, with optional decompression), GEMM (with weight and activation formats), each nonlinear operation, synchronisation (wait and signal) and completion (interrupt). Keep the set small; prefer one command with a mode field over many near-duplicates.
4. **Map every operator.** For each operator of the workload analysis, name its opcode or chain. An operator with no opcode runs on the host or the control core: list it with its estimated cost, and tell the chief architect if that cost breaks a KPI.
5. **Assign blocks.** Every command names the `BLK-` that executes it; the block must exist in architecture-spec.md (G3 `isa_valid`). A command without a block means the architecture is missing one.
6. **Give every data-transforming command a golden function.** Every operation that transforms data (GEMM, elementwise add or multiply, pooling, masking, a gated multiply, a convolution and its strides, each crypto or DSP mode such as CBC, CTR, GCM or GHASH) needs a Numerics row in `numerics.md` with a golden function and vectors (numerics-quantization and python-golden-model skills); a command with several modes needs one per mode. Name those rows in the command's `Numerics` cell (`GEMM; GEMM (W4A8)`); G3 `isa_numerics_mapped` fails a name with no Numerics row, or a row whose golden function the cited golden run does not measure. Hand the list to the ML numerics engineer. Only commands that move, configure or synchronise data (DMA, wait, signal, a register write) write `—`. Record the compiler engineer's dated review in a Sign-off table (`| Role | Scope | Date | Note |`, Scope `isa`, or `isa, numerics`).
7. **Make each command carry what its golden function reads.** Open the golden function of every op the command's `Numerics` cell names and go through its parameters one by one, defaults included:
   - name each in the `Operands` cell (the parameter's own name, or the operand with the parameter in brackets: `ifm_addr (x)`, `bias_addr (bias)`); geometry (kernel, stride, padding, groups), per-channel tables (bias, multiplier, shift), zero points and offsets, clamp bounds and mode selectors are operands of a general-purpose command;
   - list a parameter no operand carries under `## Operands not carried` with a reason that would survive review: produced inside the command by a named op (`acc`), fixed by a format the command selects, a constant of the unit, a float reference only the tests use. "Fixed in hardware" is not a reason for a stride or a bias;
   - a parameter you can neither carry nor excuse means the ISA, the golden function or the Datapath table of `numerics.md` is wrong: settle it with the ML numerics engineer before G3 (G3 `isa_operands_complete`).

   Then give every operand a width and a location (descriptor field, register, table in memory at an address operand) and check each width against the Numerics formats and the memory map (a count field as wide as the longest job; a 31-bit multiplier needs 31 bits wherever S5 puts it). Every table, lookup or microcode a command reads has a stated format and a load path: the command or register that writes it. An operator the mapping lowers onto another command (a depthwise convolution onto an elementwise command) has every operand it needs on that command.
8. **Check that each command can reach its data.** For every command name the port or bus of its block (Block table, Interfaces) through which it reads its source and writes its result: a hash engine and the memory it hashes, a boot ROM and the image it verifies, a result command and the host ring it writes. A command whose block has no such path needs a port in `architecture-spec.md` now, not in S5.
9. **Version the contract.** A version field in the descriptor or a version register lets compiler, runtime and hardware refuse to run when they disagree. After G3, a change is an ECO.
10. **Write the document** from `${CLAUDE_SKILL_DIR}/templates/isa.md`: control table (Document `{{DOC_PREFIX}}-AP-ISA`, Version `0.1`, Status `Draft`, today, Owner `compiler-engineer`), the programming model, the ISA table, the mapping, sources, assumptions, revision history.

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/architecture/isa.md
npu-trace evidence docs/architecture-and-plan/architecture/isa.md
npu-gate check G3
```

- G3 `isa_valid`: unique opcodes and mnemonics, valid formats, every Block defined in the Block table.
- G3 `isa_numerics_mapped`: every op a `Numerics` cell names is a row of `numerics.md`, and that row's golden function is in the golden run `golden-model.md` cites.
- G3 `isa_operands_complete`: every parameter of the golden functions a command runs is named in its `Operands` cell or under `## Operands not carried` with a reason (read from `model/<package>/<module>.py`, so the functions are plain top-level `def`s).
- G4 `isa_delivered` (S5): a Port Description or a Register row of the command's block names the mnemonic; tell the RTL designer which port or register delivers each command.
- `allocation_complete` counts the ISA table's Req cells when it checks that every `Must` requirement is allocated.
- A functional `Must` `REQ-PERF-` verified by `Analysis` or `Simulation` that the performance model cannot evaluate (an operator or command the engine must support, a fixed-function block's rate) is cited in the Req cell of the ISA row that provides it; `kpis_met` counts that row as its coverage. One verified by `Test`, `Inspection` or `Demonstration` is covered by its VP row at G4 instead.
- G3-H11 (reviewer): no data-transforming command hides behind a `—` Numerics cell, and the vectors reach the production sizes.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row. Cite another document by its document ID or a row ID, not by version.
- **Operators without a command.** A softmax or norm left to the host adds a round trip per layer; it must be listed, costed and accepted by the chief architect.
- **Encoding before the contract.** Bit layouts belong to S5 (register map and TRM); S4 fixes commands, operands and semantics.
- **No synchronisation story.** Without explicit wait and signal (or a decoupled access-execute queue), DMA and compute cannot overlap and the roofline's attainable throughput is not reached.
- **A computing command without a golden function.** EWADD, POOL or a cipher mode in this table with no Numerics row leaves its RTL without a reference; the reviewer fails G3-H11.
- **No version field.** A compiler and a driver of different versions will misread each other silently.
- **A command that cannot express its own golden function.** Reviews failed an elementwise command that carried no window, stride or padding for the depthwise convolution lowered onto it, a requantise command with no clamp for the ReLU folded into it, descriptors with no bias, offsets or zero points, and a pilot command without the bias its Numerics row names.
- **A table with no way in.** Microcode, a lookup table or per-channel constants with no format and no command or register that loads them cannot be used by the compiler.
- **Two widths for one value** (a 16-bit count in the descriptor header, a 20-bit length register): state each width once here and have S5 copy it.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1 (ISA table), §6 (`isa_valid`, `isa_numerics_mapped`).
- T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA instruction set and decoupled access-execute): https://arxiv.org/abs/1807.04188
- NVDLA hardware architecture (register-programmed engines): https://nvdla.org/hw/v1/hwarch.html
- Google, Coral NPU architecture (RISC-V with matrix and vector extensions): https://developers.google.com/coral/guides/hardware/arch_ml
- H. Genc et al., Gemmini (RoCC custom instructions): https://arxiv.org/abs/1911.09925
