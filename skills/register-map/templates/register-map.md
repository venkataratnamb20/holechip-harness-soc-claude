# Register map: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-REGISTER-MAP | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile
**Inputs:** `docs/architecture-and-plan/architecture/isa.md` and `architecture-spec.md` (frozen at G3), `docs/architecture-and-plan/micro-architecture/microarch-spec.md`

> Template from the `register-map` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly. Offsets are hexadecimal byte offsets inside each block; `regmap.py` checks the table and writes one SystemRDL file per block to `rtl/regs/`. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Conventions

- EXAMPLE: All registers are 32 bits [A1] wide on a byte-addressed bus; the host reaches them through the SPI command set of the ISA.
- Access policies: `RO` read only, `RW` read and write, `WO` write only, `RW1C` write 1 to clear, `RW1S` write 1 to set, `RC` cleared on read.
- Bits not named in Fields are reserved: they read as zero and ignore writes.

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: BLK-ctrl | CTRL | 0x00 | 32 | RW | 0x0 | START[0]; MODE[2:1]; IRQ_EN[3] | Starts a layer; selects prefill or decode mode |
| EXAMPLE: BLK-ctrl | STATUS | 0x04 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; ERR[2] | Sequencer state |
| EXAMPLE: BLK-ctrl | IRQ | 0x08 | 32 | RW1C | 0x0 | DONE[0]; ERR[1] | Interrupt causes |
| EXAMPLE: BLK-ctrl | LAYER_CFG | 0x0C | 32 | RW | 0x0 | N_LAYERS[7:0]; SEQ_LEN[19:8] | Layers and sequence length of the next run |
| EXAMPLE: BLK-ctrl | VERSION | 0x10 | 32 | RO | 0x00010000 | MINOR[15:0]; MAJOR[31:16] | Register-map version 1.0 [A2] |
| EXAMPLE: BLK-mac-array | MAC_CFG | 0x00 | 32 | RW | 0x0 | ROWS_EN[3:0]; COLS_EN[7:4]; PREC[9:8] | Enabled rows and columns, operand precision |
| EXAMPLE: BLK-mac-array | MAC_CYCLES | 0x04 | 32 | RC | 0x0 | CYCLES[31:0] | Busy cycles since the last read |

## 3. Generated files

EXAMPLE: `regmap.py` wrote `rtl/regs/ctrl.rdl` and `rtl/regs/mac-array.rdl`; PeakRDL turns them into the register RTL, the C header for the firmware and the register chapter of the reference manual.

## 4. Sign-off

The compiler engineer reviews the map against the ISA and the firmware (G4 `regmap_valid` needs the row).

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| compiler-engineer | registers | 2026-12-16 | EXAMPLE: Every ISA command, mode and ring index has its register |

## Sources

- [S1] Accellera SystemRDL 2.0 standard, https://www.accellera.org/downloads/standards/systemrdl

## Assumptions

- [A1] EXAMPLE: 32-bit registers match the control processor's bus width in the architecture spec; the SystemRDL access properties follow [S1].
- [A2] EXAMPLE: The version register starts at 1.0 and changes with every ECO that touches this map.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | EXAMPLE: First register map from the ISA and the micro-architecture |
