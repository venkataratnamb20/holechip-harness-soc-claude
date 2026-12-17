---
name: register-map
description: Use when S5 defines the software-visible registers of each architecture block - offsets, widths, access policies, reset values and bit fields - checks them and generates SystemRDL for PeakRDL, or when docs/architecture-and-plan/micro-architecture/register-map.md or a SystemRDL file is created, edited or reviewed.
when_to_use: Trigger phrases include "register map", "CSR", "control and status registers", "SystemRDL", "PeakRDL", "reset value", "bit field", "W1C", "address map".
paths:
  - docs/architecture-and-plan/micro-architecture/register-map.md
  - "**/*.rdl"
---

# Register map (S5)

## Purpose

Define every register software and firmware can reach: block, name, byte offset, width, access policy, reset value and fields. G4 requires "registers defined" (`${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, S5 row). The Markdown table is the source of truth that G4's `regmap_valid` checks; `regmap.py` checks the same rules and writes one SystemRDL 2.0 `addrmap` per block to `rtl/regs/<block>.rdl`, which PeakRDL turns into register RTL, C headers and documentation in S6.

The `rtl-designer` writes the file; the `compiler-engineer` reviews it against the ISA, because firmware and the runtime program these registers.

**Other SoCs:** for a microcontroller or root of trust, list each peripheral's registers the same way; for an IP block, the registers its bus slave exposes. The table, rules and script stay the same.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, frozen paths, open ECOs.
- `docs/architecture-and-plan/architecture/isa.md` and `architecture-spec.md` (frozen at G3): commands, descriptors and the blocks that own them.
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md`: sub-blocks (the `csr` sub-block of each block) and the bus ports.
- `docs/product-research/requirements/srs.md` (frozen at G2): `REQ-DBG-`, `REQ-SEC-` and `REQ-SW-` rows that registers implement.
- `${CLAUDE_SKILL_DIR}/templates/register-map.md`: template. `${CLAUDE_SKILL_DIR}/scripts/regmap.py`: checker and SystemRDL generator.

## Outputs

`docs/architecture-and-plan/micro-architecture/register-map.md` (Document `{{DOC_PREFIX}}-AP-REGISTER-MAP`, Owner `rtl-designer`) with `## 1. Conventions`, `## 2. Registers`, `## 3. Generated files`, `## 4. Sign-off`, `## Sources`, `## Assumptions` and `## Revision history`; and `rtl/regs/<block>.rdl` per block (`BLK-mac-array` becomes `rtl/regs/mac-array.rdl`), generated, never edited by hand.

Register table (exact header, phase2-contract §4.2):

```text
| Block | Register | Offset | Width | Access | Reset | Fields | Description |
```

Sign-off table (exact header, in `## 4. Sign-off`; Role a subagent, Scope `registers`, Date `YYYY-MM-DD`):

```text
| Role | Scope | Date | Note |
```

| Column | Rule |
| --- | --- |
| `Block` | One `BLK-` ID from the frozen Block table |
| `Register` | Identifier (letters, digits, `_`), unique within its block |
| `Offset` | Hex byte offset `0x…` inside the block, a multiple of Width / 8; no two registers of a block overlap |
| `Width` | `8`, `16`, `32` or `64` |
| `Access` | `RO`, `RW`, `WO`, `RW1C` (write 1 to clear), `RW1S` (write 1 to set) or `RC` (clear on read) |
| `Reset` | Hex or decimal value that fits in Width bits |
| `Fields` | `NAME[msb:lsb]` or `NAME[bit]` items separated by `;`, inside the width, not overlapping; `—` for one field over the whole register |
| `Description` | What software does with it |

## Procedure

1. **Read the state and the frozen S4 documents.** Copy `${CLAUDE_SKILL_DIR}/templates/register-map.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-REGISTER-MAP`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **List the registers per block**: control (start, mode, enables), status (idle, busy, error), interrupts (`RW1C` cause bits with an enable register), configuration from the ISA's descriptors, counters (`RC` or `RO`), and a version register.
3. **Choose access policies** by who changes the bit: software only (`RW`), hardware only (`RO`), hardware sets and software acknowledges (`RW1C`), clear on read for counters (`RC`).
4. **Assign offsets** from `0x00` in each block, aligned to the width, leaving gaps for growth if the block is likely to gain registers.
5. **Write fields** with their bit ranges; give each field's reset through the register's Reset value. Leave unused bits out (reserved, read as zero).
6. **Check and generate**: `python3 ${CLAUDE_SKILL_DIR}/scripts/regmap.py --check`, fix every error, then `python3 ${CLAUDE_SKILL_DIR}/scripts/regmap.py` to write `rtl/regs/`. If PeakRDL is installed, `peakrdl regblock rtl/regs/<block>.rdl -o rtl/regs/` and `peakrdl c-header` give the RTL and the header; otherwise S6 runs them.
7. **Review with the compiler engineer** that every command of `isa.md` can be issued through these registers (every mode, key or table location, ring index and pin or test mode firmware needs), and record the review as a row of the Sign-off table in `## 4. Sign-off`: Role `compiler-engineer`, Scope `registers`, the date, and a Note of what was checked (for example "every ISA command, mode and ring index has its register"). G4 `regmap_valid` fails without it, and G4-H3 judges the review itself.

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/register-map.md
python3 ${CLAUDE_SKILL_DIR}/scripts/regmap.py --check
python3 ${CLAUDE_SKILL_DIR}/scripts/regmap.py
npu-gate check G4
```

- `regmap.py --check` reports 0 errors: blocks, names, alignment, overlaps, widths, access policies, reset widths and fields (G4 `regmap_valid` applies the same rules).
- The Sign-off table has a dated `compiler-engineer` row with Scope `registers` (G4 `regmap_valid`).
- Every block that `isa.md` says software programs has registers.
- The generated `rtl/regs/*.rdl` files are current: rerun the script after every change of the table. `--check` compares the existing `rtl/regs/*.rdl` with what the table would generate and reports `rdl-drift` (a changed, missing or orphaned generated file) as an error.
- G4's `docs_versioned` passes.

## Pitfalls

- **Editing the generated SystemRDL.** The table is the source; a hand edit in `rtl/regs/` is lost at the next run, and `regmap.py --check` reports it as `rdl-drift` until then. G4 freezes `rtl/regs/**` with the register map, so regenerate before the gate; after it both change only through an ECO.
- **Misaligned 64-bit registers** at an offset that is not a multiple of 8.
- **Reset values wider than the register**, or field resets that disagree with the register reset.
- **Interrupt bits as `RW`.** Software clearing a cause by writing 0 races with hardware setting it; use `RW1C`.
- **No version register.** Firmware cannot tell which map it talks to after an ECO.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §2, §4.2 (Register table), §6 (G4 `regmap_valid`).
- Accellera SystemRDL 2.0: https://www.accellera.org/downloads/standards/systemrdl
- PeakRDL (regblock, C headers, HTML docs): https://peakrdl.readthedocs.io/en/latest/
- OpenTitan register tool and conventions: https://opentitan.org/book/util/reggen/index.html
