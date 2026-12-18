---
name: microarch-spec-writer
description: Use when S5 refines the frozen G3 architecture into sub-blocks and frozen ports for RTL - each architecture block split into sub-blocks with their clock and power domain, every block port with direction, width, protocol and clock, and the block-to-block interfaces - or when docs/architecture-and-plan/micro-architecture/microarch-spec.md is created, edited or reviewed.
when_to_use: Trigger phrases include "micro-architecture", "uarch spec", "block spec", "sub-blocks", "port list", "freeze the ports", "interface between blocks", "valid/ready".
paths:
  - docs/architecture-and-plan/micro-architecture/microarch-spec.md
---

# Micro-architecture specification (S5)

## Purpose

Turn each architecture block of the frozen G3 architecture spec into the structure S6 writes in RTL: sub-blocks with their clock and power domain, and every block port with direction, width, protocol and clock. G4 freezes the ports ("features final, registers defined, ports frozen"; `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, S5 row), so RTL, testbenches and physical design can start from a fixed boundary. The register map, clocks and resets, power intent and block budget are separate S5 documents that this one names.

The `rtl-designer` writes the file; the `chief-architect` is accountable for S5 (phase2-contract §8).

**Other SoCs:** for a microcontroller or root of trust, the blocks are the CPU subsystem, bus fabric, memories, peripherals and security blocks; the tables and rules stay the same, with bus protocols (AHB, APB, TileLink) in the Protocol column.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (open-shuttle, fpga, commercial-shuttle or none), `pdk`, `tile`, frozen paths and open ECOs.
- `docs/architecture-and-plan/architecture/architecture-spec.md` (frozen at G3): the Block table (`BLK-` IDs, functions, interfaces), the Memory and Partition tables, and the selected design point `DP-NN`.
- `docs/architecture-and-plan/architecture/isa.md`, `numerics.md` and `design-space.md` (frozen at G3): opcodes, number formats and array size each sub-block must implement.
- `docs/product-research/requirements/interfaces.md` and `srs.md` (frozen at G2): external interfaces and the `REQ-` IDs to cite.
- `docs/architecture-and-plan/micro-architecture/clock-reset.md` and `power-intent.md`: clock and power-domain names (written in the same S5 pass; agree the names first).
- `${CLAUDE_SKILL_DIR}/templates/microarch-spec.md`: template.

## Outputs

`docs/architecture-and-plan/micro-architecture/microarch-spec.md` (phase2-contract §2) with: the H1, the document control table (Document `{{DOC_PREFIX}}-AP-MICROARCH-SPEC`, Owner `rtl-designer`), `## 1. Scope`, `## 2. Sub-blocks`, `## 3. Ports`, `## 4. Interfaces between blocks`, `## 5. Timing and area notes`, `## 6. Sign-off`, `## Sources`, `## Assumptions` and, last, `## Revision history`.

Sub-block table (exact header, phase2-contract §4.2):

```text
| Block | Sub-block | Function | Clock | Power domain | Req |
```

Port table (exact header):

```text
| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
```

Sign-off table (exact header, in `## 6. Sign-off`):

```text
| Role | Scope | Date | Note |
```

| Column | Rule |
| --- | --- |
| `Block` | One `BLK-` ID from the frozen Block table; every block has at least one sub-block and one port |
| `Clock` | A name from the Clock table of `clock-reset.md`; a port may say `async` |
| `Power domain` | A name from the Power-domain table of `power-intent.md` |
| `Direction` | `in`, `out` or `inout`. A bus port is one row in its request direction: `out` on the manager, `in` on the subordinate, Width its data width; the response rides the same pair. List a response of another width as its own port pair |
| `Width` | Integer ≥ 1 (bits) |
| `Port` | Unique within its block; the RTL port name |
| `Peer` | The counterpart port in another block, `BLK-<block>.<port>`; several comma-separated for a broadcast (each as wide as this port) or a concatenation (their widths sum to this one); `external` for a chip pin, or for an IP block the integrator's SoC |
| `Role` | The signing subagent (`rtl-designer`, `chief-architect`) |
| `Scope` | `micro-architecture`, `ports` or both, comma-separated (the table also accepts the other document scopes of the contract, such as `clocks` or `power-intent`, for a joint review) |
| `Date` | `YYYY-MM-DD` |
| `Req` | One or more `REQ-` IDs |

## Procedure

1. **Read the state and the frozen S4 documents** (`npu-state show --json`, the architecture spec, ISA, numerics, design space). Copy `${CLAUDE_SKILL_DIR}/templates/microarch-spec.md`: fill the control table (Document `{{DOC_PREFIX}}-AP-MICROARCH-SPEC` with the prefix in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `rtl-designer`) and the first revision row.
2. **Agree the names.** With the clock-reset and power-intent authors (normally yourself), fix the clock names and power-domain names before filling the tables, so all three documents use the same words.
3. **Split each block into sub-blocks**: datapath, control, storage and interface parts that S6 writes as separate modules. Give each its clock and power domain. A block with sub-blocks on two clocks contains a clock crossing; list it in `clock-reset.md`.
4. **Define every port of every block**: direction, width in bits, protocol (valid/ready, AXI4, APB, SPI mode 0, wire, pulse), clock and Peer. Ports between two blocks appear on both, each naming the other in its Peer cell, with compatible directions (`out` to `in`, `inout` to `inout`) and the same width and protocol; interrupts, idle flags, clock enables and wake requests need their receiver too. External pins use the protocol of `interfaces.md` and the Peer `external`. Two connected ports on different clocks need a CDC row in `clock-reset.md` from the driver's clock to the receiver's (G4 `clocks_valid`).
5. **Trace every command and every byte.** The Port table is complete when each of these walks ends at a port:
   - **Delivery.** For each row of `isa.md`, the block it names has a port (or, in `register-map.md`, a register) through which the command arrives, and its Description names the mnemonic (`GEMM, GEMV and CONV descriptors`, `DMA.*` for a family); G4 `isa_delivered` fails a command no port or register of its block names. Then follow its operands in, and its result out, to their source and destination: a block that verifies an image has a read path to that image, a result command has a path to the host ring, a ring tail reaches the core that reads it at its full width.
   - **Memories.** Every memory block has, per client, the address, request or descriptor ports that say what to read, as well as the data ports.
   - **External interfaces.** Every pin its standard needs, against `interfaces.md` and the standard itself (a DRAM interface has clock, clock-enable, chip-select, strobes, mask and reset beside data and command; RMII has TX_EN, CRS_DV, MDC and MDIO; an IP block has its clock and reset inputs). The pilot's external ports are the pins of the S3 pin map, test-mode and scan pins included; a pin that must change needs an ECO on `interfaces.md` first.
   - **Control paths.** Clock-gate requests, power and self-refresh acknowledges, error, count and done wires, scan-enable and scan-data: each thing another S5 document says happens has the wire that makes it happen.
   - **Asynchronous pins.** A logic input with Clock `async` gets a synchroniser row in `clock-reset.md` that names it; a pin that is no logic input says so in the first word of its Protocol (`analog`, `clock`, `reset`, `power`, `supply`).
   - **Agreement with S4.** A bus the architecture spec gives a block exists here with the same protocol, and width × clock of each data port sustains the rate the KPIs rest on.
6. **Write the interface rules**: handshake semantics, ordering, back-pressure, and what may not be combinational.
7. **Specify the pilot as a design, and derive its throughput.** State the pilot command's order of operations, its storage map, how blocks frame data between them, whether lanes share a multiplier, and its requantiser constants: S6 builds this first and builds only what is written. Then compute the cycles per layer from what the pilot's data port and memory deliver per cycle (one activation and one weight byte per clock feed one MAC per cycle, whatever the array could do), and compare with the S3 latency tree and the pilot KPI; if they disagree, the port, the schedule or the requirement changes now, through an ADR or an ECO.
8. **Check each sub-block against the numerics.** Lane and accumulator widths, dividers, square roots and multipliers match what the golden functions of `numerics.md` compute (a 39-bit sum does not fit a 32-bit lane); every function of the architecture spec, and everything the DFT plan, the Reset table and the interface spec assume (a test access port, a memory self-test, a watchdog, a console), has a sub-block.
9. **Write timing and area notes**: pipeline depth against the clock of the selected design point; areas go in `block-budget.md`, not here.
10. **Freeze the ports.** Ports change after G4 only through an ECO the user approves; say so in section 3. Have the compiler engineer review the firmware-facing ports (interrupts, mailboxes, DMA requests, test and pin modes) and record it as a Sign-off row with Scope `ports`, check that every master port has its slave and every request its receiver, and record the dated sign-off of the RTL designer and the chief architect in the Sign-off table of `## 6. Sign-off`, each with Scope `micro-architecture, ports`; G4 `microarch_valid` fails without both.
11. **Run the Quality checks** and fix every finding.

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/microarch-spec.md
npu-trace evidence docs/architecture-and-plan/micro-architecture/microarch-spec.md
npu-trace allocation
npu-gate check G4
```

- Every `BLK-` of the frozen Block table has sub-blocks and ports (G4 `microarch_valid`); no block appears that the architecture does not define.
- Every clock and power-domain name exists in `clock-reset.md` and `power-intent.md`.
- Both ends of every internal connection name each other and agree on width and direction (G4 `microarch_valid`); connections across clocks have CDC rows (G4 `clocks_valid`).
- The Sign-off table holds dated rows by `rtl-designer` and `chief-architect` covering `micro-architecture` and `ports` (G4 `microarch_valid`).
- Every mnemonic of `isa.md` is named in a Port Description or a Register row of its block (G4 `isa_delivered`); every asynchronous logic input has its CDC row (G4 `clocks_valid`).
- Run `npu-state show --json` first: while G3 is open (`gates.G3.status` is not `passed`), S5 documents are a pre-draft and G4 `issued_after_architecture` fails; re-issue each after G3 with the changes G3 asked for.
- Every number in prose carries `[S#]` or `[A#]`; G4's `docs_versioned` passes.

## Pitfalls

- **New blocks in S5.** A block the architecture does not have breaks the allocation chain; add it through an ECO on the architecture spec, not here.
- **Silent clock crossings.** A port clocked differently from its sub-block is a crossing: list it in the CDC table.
- **Width mismatches** between the two ends of a connection surface only at S6 lint; check them now.
- **Ports that change after G4** need an ECO; finish the review before the gate.
- **Areas in the wrong file.** Budgets live in `block-budget.md`; this file names sub-blocks only.
- **Data ports without an address.** A buffer with nine data ports and no address, request or descriptor input cannot be told what to read; reviews found this on a production buffer whose pilot twin had the address port.
- **A command with nowhere to arrive.** `TOKEN.OUT` on a host interface whose only inputs were DMA data; a boot ROM whose payload port reached application SRAM but not the image it must hash. Trace the command, then its data.
- **A pilot faster than its port.** A latency tree that assumes 16 MACs per cycle on a port that delivers one operand pair per cycle is off by the array width before any RTL exists.
- **Deferring to S6 what G4 freezes.** A descriptor layout, block base addresses or a retention scope "settled in S6" on a file that freezes now needs an ADR, or the answer.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §2, §4.2 (Sub-block and Port tables), §6 (G4).
- Plan: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, S5 row of the stage-by-stage plan.
- AMBA AXI and ACE protocol specification (valid/ready handshake rules): https://developer.arm.com/documentation/ihi0022/latest/
- OpenTitan hardware design guide (block structure, comportability): https://opentitan.org/book/doc/contributing/hw/design.html
