# AVS-1 register map

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-REGISTER-MAP | 0.1 | Draft | 2026-12-16 | rtl-designer |

## 1. Conventions

- All registers are 32 bits wide on byte-addressed APB ports, matching the APB width of ADASVISIONSOC-AP-MICROARCH-SPEC [A1]; offsets are inside each block, whose base address the S6 address map assigns.
- Access policies: `RO` read only, `RW` read and write, `WO` write only, `RW1C` write 1 to clear, `RW1S` write 1 to set, `RC` cleared on read [S2]. Bits not named in Fields are reserved: they read as zero and ignore writes.
- Interrupt and error causes are `RW1C` with a separate enable register, so software never races hardware when it acknowledges an event. Each programmable block has a `VERSION` register.
- The CNN engine is programmed through descriptors (ADASVISIONSOC-AP-ISA); its registers only set up the ring, ring the doorbell and report status. The descriptor format version is `ENGINE_VERSION.DESC_VER`, checked against every descriptor.
- The pilot tile has no bus: BLK-pilot-io's registers are the status words it shifts out on `uo_out` in status mode, selected by the index byte on `ui_in` [S1].

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-cnn-dma | RING_BASE_LO | 0x00 | 32 | RW | 0x0 | ADDR[31:6] | Low half of the 64-byte-aligned descriptor-ring base |
| BLK-cnn-dma | RING_BASE_HI | 0x04 | 32 | RW | 0x0 | ADDR[7:0] | High address bits of the ring base |
| BLK-cnn-dma | RING_SIZE | 0x08 | 32 | RW | 0x0 | ENTRIES[15:0] | Number of descriptors in the ring |
| BLK-cnn-dma | DOORBELL | 0x0C | 32 | WO | 0x0 | TAIL[15:0] | New ring tail; starts fetching up to it |
| BLK-cnn-dma | HEAD | 0x10 | 32 | RO | 0x0 | HEAD[15:0] | Next descriptor the scheduler fetches |
| BLK-cnn-dma | CTRL | 0x14 | 32 | RW | 0x0 | ENABLE[0]; HALT[1]; PREFETCH_EN[2] | Engine enable, halt at the next descriptor, weight prefetch |
| BLK-cnn-dma | STATUS | 0x18 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; HALTED[2]; BAD_VERSION[3] | Scheduler state |
| BLK-cnn-dma | IRQ_STATUS | 0x1C | 32 | RW1C | 0x0 | DONE[0]; DESC_ERR[1]; AXI_ERR[2] | Interrupt causes |
| BLK-cnn-dma | IRQ_ENABLE | 0x20 | 32 | RW | 0x0 | DONE[0]; DESC_ERR[1]; AXI_ERR[2] | Interrupt enables |
| BLK-cnn-dma | BUSY_CYCLES | 0x24 | 32 | RC | 0x0 | — | clk_cnn cycles with a descriptor in flight since the last read |
| BLK-cnn-dma | BYTES_MOVED | 0x28 | 32 | RC | 0x0 | — | Kilobytes moved to and from DRAM since the last read |
| BLK-cnn-array | ENGINE_VERSION | 0x00 | 32 | RO | 0x00010001 | DESC_VER[3:0]; MINOR[15:4]; MAJOR[31:16] | Descriptor format 1, engine 1.0 [A2] |
| BLK-cnn-array | ARRAY_CFG | 0x04 | 32 | RO | 0x00280040 | ROWS[15:0]; COLS[31:16] | 64 rows and 40 columns (DP-03) |
| BLK-cnn-array | PERF_MACS | 0x08 | 32 | RC | 0x0 | — | Useful MAC cycles since the last read, for utilisation (REQ-PERF-008) |
| BLK-cnn-vector | VECTOR_VERSION | 0x00 | 32 | RO | 0x00010000 | MINOR[15:0]; MAJOR[31:16] | Vector DSP firmware interface 1.0 |
| BLK-cnn-vector | LUT_SELECT | 0x04 | 32 | RW | 0x0 | TABLE[1:0]; IN_FRAC[6:4] | Table being loaded: SiLU, sigmoid or user |
| BLK-cnn-vector | LUT_DATA | 0x08 | 32 | WO | 0x0 | ENTRY[7:0]; VALUE[15:8] | Writes one table entry |
| BLK-cnn-safety | SAFETY_CTRL | 0x00 | 32 | RW | 0x7 | CMP_ARRAY_EN[0]; CMP_VECTOR_EN[1]; WDG_EN[2] | Comparator and watchdog enables; on after reset |
| BLK-cnn-safety | ERR_STATUS | 0x04 | 32 | RW1C | 0x0 | CMP_ARRAY[0]; CMP_VECTOR[1]; WDG[2]; SELFTEST_FAIL[3] | Engine error causes, also sent to the safety island |
| BLK-cnn-safety | WDG_WINDOW | 0x08 | 32 | RW | 0x7A120 | TICKS[23:0] | Watchdog window in microsecond ticks; reset 500,000 (500 ms) until software sets the per-frame window [A3] |
| BLK-cnn-safety | INJECT | 0x0C | 32 | WO | 0x0 | TARGET[3:0]; BIT[11:4]; ARM[31] | Arms one fault injection for the next SELFTEST descriptor |
| BLK-cnn-safety | ERR_COUNT | 0x10 | 32 | RC | 0x0 | — | Compare mismatches since the last read |
| BLK-sram | ECC_STATUS | 0x00 | 32 | RW1C | 0x0 | CORRECTED[0]; UNCORRECTABLE[1] | SECDED events |
| BLK-sram | ECC_ADDR | 0x04 | 32 | RO | 0x0 | WORD[16:0]; BANK[19:17] | Address of the last event |
| BLK-sram | ECC_CORR_COUNT | 0x08 | 32 | RC | 0x0 | — | Corrected words since the last read |
| BLK-sram | SCRUB_CTRL | 0x0C | 32 | RW | 0x0 | ENABLE[0]; RATE[7:4] | Background scrubbing |
| BLK-ddr | DDR_ECC_STATUS | 0x00 | 32 | RW1C | 0x0 | CORRECTED[0]; UNCORRECTABLE[1] | Inline-ECC events |
| BLK-ddr | DDR_ECC_ADDR | 0x04 | 32 | RO | 0x0 | ADDR[30:0] | Address of the last event |
| BLK-ddr | DDR_SELF_REFRESH | 0x08 | 32 | RW | 0x0 | REQ[0]; ACTIVE[1] | Self-refresh request for D-Standby |
| BLK-sys-ctrl | POWER_STATE | 0x00 | 32 | RW | 0x0 | TARGET[2:0]; CURRENT[6:4] | Requested and current device state (D-Active to D-Safe) |
| BLK-sys-ctrl | DOMAIN_STATUS | 0x04 | 32 | RO | 0x7 | AON[0]; MAIN[1]; CNN[2] | Power-domain on flags |
| BLK-sys-ctrl | MON_STATUS | 0x08 | 32 | RW1C | 0x0 | CLK_CNN[0]; CLK_CPU[1]; CLK_SYS[2]; VDD_LOW[3]; VDD_HIGH[4] | Clock and supply monitor events (REQ-SAF-013) |
| BLK-sys-ctrl | RESET_CAUSE | 0x0C | 32 | RO | 0x1 | POR[0]; PMIC[1]; WATCHDOG[2]; SAFETY[3]; SOFTWARE[4] | Cause of the last reset |
| BLK-sys-ctrl | SW_RESET | 0x10 | 32 | WO | 0x0 | CNN[0]; ISP[1]; SOC[2] | Software reset requests |
| BLK-pilot-io | PILOT_FLAGS | 0x00 | 8 | RO | 0x0 | ERR_LOCKSTEP[0]; ERR_ECC_CORR[1]; ERR_ECC_UNCORR[2]; ERR_STREAM[3] | Error flags (`uio[4:7]` mirror) |
| BLK-pilot-io | PILOT_CYCLES_LO | 0x01 | 8 | RO | 0x0 | — | Cycle counter bits 7 to 0 since the first input byte |
| BLK-pilot-io | PILOT_CYCLES_HI | 0x02 | 8 | RO | 0x0 | — | Cycle counter bits 15 to 8 |
| BLK-pilot-io | PILOT_ID | 0x03 | 8 | RO | 0xA1 | — | Design identifier of the pilot tile |

## 3. Generated files

`regmap.py` wrote one SystemRDL `addrmap` per block to `rtl/regs/` (`cnn-dma.rdl`, `cnn-array.rdl`, `cnn-vector.rdl`, `cnn-safety.rdl`, `sram.rdl`, `ddr.rdl`, `sys-ctrl.rdl`, `pilot-io.rdl`); PeakRDL turns them into the register RTL and the firmware header in S6. Blocks without registers here are configured by third-party IP register sets (CPU, Ethernet, CAN, crypto) whose maps S6 imports.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): pilot status mode on `uo_out`, error flags on `uio[4:7]`; and `srs.md` REQ-DBG-002 (flags and cycle counter read back in status mode).
- [S2] Accellera SystemRDL 2.0 standard, https://www.accellera.org/downloads/standards/systemrdl

## Assumptions

- [A1] 32-bit APB registers match the APB ports of the micro-architecture; the pilot's status words are 8 bits because its output port is one byte [S1].
- [A2] Engine version 1.0 with descriptor format 1; both change with every ECO that touches the engine or the descriptor layout [S2].
- [A3] Watchdog reset window 500 ms (0x7A120 ticks of 1 µs): longer than the 500 ms cold boot so the engine is not flagged before software configures the per-frame window, which the 5 ms detection leaf of the safe-state tree then sets.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 38 registers on eight blocks from the ISA, the safety mechanisms and the pilot status mode |
