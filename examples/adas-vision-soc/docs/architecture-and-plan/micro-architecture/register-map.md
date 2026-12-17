# AVS-1 register map

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-REGISTER-MAP | 0.2 | Draft | 2026-12-17 | rtl-designer |

## 1. Conventions

- All registers are 32 bits wide on byte-addressed APB ports, matching the APB width of ADASVISIONSOC-AP-MICROARCH-SPEC [A1]; offsets are inside each block, whose base address the S6 address map assigns. BLK-noc's registers sit behind its own APB bridge; BLK-periph's and BLK-sys-ctrl's on the always-on bus, reachable by the safety island in every state.
- Access policies: `RO` read only, `RW` read and write, `WO` write only, `RW1C` write 1 to clear, `RW1S` write 1 to set, `RC` cleared on read [S2]. Bits not named in Fields are reserved: they read as zero and ignore writes.
- Every interrupt or error cause register (`*_STATUS`, `RW1C`) has an enable register with the same fields right after it, so software never races hardware when it acknowledges an event. Safety error enables are on after reset; interrupt enables are off. Each programmable block has a version register.
- The CNN engine is programmed through descriptors (ADASVISIONSOC-AP-ISA); its registers set up the ring, ring the doorbell, load the vector-DSP program and report status and errors. The descriptor format version is `ENGINE_VERSION.DESC_VER`, checked against every descriptor.
- Third-party IP keeps its own register set, imported in S6: the CPU cluster and its interrupt controller, the safety island's cores, the Ethernet and CAN controllers, the octal-SPI controller, the I2C, GPIO and SPI controllers, the crypto engines and the debug access port.
- The pilot tile has no bus: BLK-pilot-io's registers are the status words it shifts out on `uo_out` in status mode, selected by the index byte on `ui_in` [S1].

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-cnn-dma | RING_BASE_LO | 0x00 | 32 | RW | 0x0 | ADDR[31:6] | Low half of the 64-byte-aligned descriptor-ring base |
| BLK-cnn-dma | RING_BASE_HI | 0x04 | 32 | RW | 0x0 | ADDR[7:0] | High address bits of the ring base |
| BLK-cnn-dma | RING_SIZE | 0x08 | 32 | RW | 0x0 | ENTRIES[15:0] | Number of descriptors in the ring |
| BLK-cnn-dma | DOORBELL | 0x0C | 32 | WO | 0x0 | TAIL[15:0] | New ring tail; starts fetching up to it |
| BLK-cnn-dma | HEAD | 0x10 | 32 | RO | 0x0 | HEAD[15:0] | Next descriptor the scheduler fetches |
| BLK-cnn-dma | CTRL | 0x14 | 32 | RW | 0x0 | ENABLE[0]; HALT[1]; STREAM_EN[2] | Engine enable, halt at the next descriptor, weight streaming (`DMA.STREAM`) enable |
| BLK-cnn-dma | STATUS | 0x18 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; HALTED[2]; BAD_VERSION[3]; STOPPED[4] | Scheduler state; STOPPED when the safety monitor halted it |
| BLK-cnn-dma | IRQ_STATUS | 0x1C | 32 | RW1C | 0x0 | DONE[0]; DESC_ERR[1]; AXI_ERR[2]; STOPPED[3] | Interrupt causes |
| BLK-cnn-dma | IRQ_ENABLE | 0x20 | 32 | RW | 0x0 | DONE[0]; DESC_ERR[1]; AXI_ERR[2]; STOPPED[3] | Interrupt enables |
| BLK-cnn-dma | BUSY_CYCLES | 0x24 | 32 | RC | 0x0 | — | clk_cnn cycles with a descriptor in flight since the last read |
| BLK-cnn-dma | BYTES_MOVED | 0x28 | 32 | RC | 0x0 | — | Kilobytes moved to and from DRAM since the last read |
| BLK-cnn-dma | STREAM_HALF | 0x2C | 32 | RW | 0x100 | KIB[9:0] | Size of each weight-cache half `DMA.STREAM` uses, in KiB; 256 at reset [S3] |
| BLK-cnn-dma | STREAM_STALLS | 0x30 | 32 | RC | 0x0 | — | clk_cnn cycles the array waited for a weight half since the last read (VP-045) |
| BLK-cnn-array | ENGINE_VERSION | 0x00 | 32 | RO | 0x00020002 | DESC_VER[3:0]; MINOR[15:4]; MAJOR[31:16] | Descriptor format 2, engine 2.0 [S4] [A2] |
| BLK-cnn-array | ARRAY_CFG | 0x04 | 32 | RO | 0x00400040 | ROWS[15:0]; COLS[31:16] | 64 rows and 64 columns per lockstep copy (DP-06) [S3] |
| BLK-cnn-array | PERF_MACS | 0x08 | 32 | RC | 0x0 | — | Useful MAC cycles since the last read, for utilisation (REQ-PERF-008) |
| BLK-cnn-array | ACC_CFG | 0x0C | 32 | RO | 0x00020100 | POSITIONS[15:0]; BANKS[19:16] | Accumulator buffer of 2 banks of 256 positions [S3] |
| BLK-cnn-array | ACC_ECC_STATUS | 0x10 | 32 | RW1C | 0x0 | CORRECTED[0]; UNCORRECTABLE[1] | Accumulator-buffer SECDED events |
| BLK-cnn-array | ACC_ECC_ENABLE | 0x14 | 32 | RW | 0x3 | CORRECTED[0]; UNCORRECTABLE[1] | Report enables to the safety monitor |
| BLK-cnn-array | ACC_ECC_ADDR | 0x18 | 32 | RO | 0x0 | POSITION[7:0]; BANK[8]; COLUMN[14:9] | Position, bank and column of the last event |
| BLK-cnn-array | ACT_TABLE_SEL | 0x1C | 32 | RW | 0x0 | TABLE[1:0] | Write-back activation table being loaded (SiLU, sigmoid or two user tables); loads both copies |
| BLK-cnn-array | ACT_TABLE_DATA | 0x20 | 32 | WO | 0x0 | ENTRY[7:0]; VALUE[15:8] | Writes one entry of the selected table |
| BLK-cnn-vector | VECTOR_VERSION | 0x00 | 32 | RO | 0x00020000 | MINOR[15:0]; MAJOR[31:16] | Vector DSP firmware interface 2.0 [A2] |
| BLK-cnn-vector | LUT_SELECT | 0x04 | 32 | RW | 0x0 | TABLE[1:0]; IN_FRAC[6:4] | Table being loaded: SiLU, sigmoid or user |
| BLK-cnn-vector | LUT_DATA | 0x08 | 32 | WO | 0x0 | ENTRY[7:0]; VALUE[15:8] | Writes one table entry |
| BLK-cnn-vector | PROG_CTRL | 0x0C | 32 | RW | 0x4 | LOAD[0]; RUN[1]; CORE_RESET[2] | LOAD opens the instruction memory to the DMA; RUN releases both copies once the CRC matched; CORE_RESET holds them (set at reset) |
| BLK-cnn-vector | PROG_SIZE | 0x10 | 32 | RW | 0x0 | WORDS[12:0] | Program length in 64-bit words, at most 4096 (32 KiB) [S3] |
| BLK-cnn-vector | PROG_CRC_EXP | 0x14 | 32 | RW | 0x0 | CRC[31:0] | Expected CRC-32 of the program, from the signed boot image |
| BLK-cnn-vector | PROG_CRC_CALC | 0x18 | 32 | RO | 0x0 | CRC[31:0] | CRC-32 computed over the loaded words |
| BLK-cnn-vector | PROG_STATUS | 0x1C | 32 | RO | 0x0 | LOADED[0]; CRC_OK[1]; RUNNING[2]; HALTED[3] | Program-load and core state |
| BLK-cnn-vector | PC | 0x20 | 32 | RO | 0x0 | PC[14:0] | Program counter of copy A, byte address in the instruction memory |
| BLK-cnn-vector | ERR_STATUS | 0x24 | 32 | RW1C | 0x0 | IMEM_CORR[0]; IMEM_UNCORR[1]; DMEM_CORR[2]; DMEM_UNCORR[3]; CRC_FAIL[4]; ILLEGAL[5] | Memory ECC, program CRC and illegal-instruction causes |
| BLK-cnn-vector | ERR_ENABLE | 0x28 | 32 | RW | 0x3F | IMEM_CORR[0]; IMEM_UNCORR[1]; DMEM_CORR[2]; DMEM_UNCORR[3]; CRC_FAIL[4]; ILLEGAL[5] | Report enables to the safety monitor |
| BLK-cnn-safety | SAFETY_CTRL | 0x00 | 32 | RW | 0x7 | CMP_ARRAY_EN[0]; CMP_VECTOR_EN[1]; WDG_EN[2] | Comparator and watchdog enables; on after reset |
| BLK-cnn-safety | ERR_STATUS | 0x04 | 32 | RW1C | 0x0 | CMP_ARRAY[0]; CMP_VECTOR[1]; WDG[2]; SELFTEST_FAIL[3]; ACC_UNCORR[4]; VEC_UNCORR[5] | Engine error causes |
| BLK-cnn-safety | ERR_ENABLE | 0x08 | 32 | RW | 0x3F | CMP_ARRAY[0]; CMP_VECTOR[1]; WDG[2]; SELFTEST_FAIL[3]; ACC_UNCORR[4]; VEC_UNCORR[5] | Causes forwarded to the safety island on `err_out`; on after reset |
| BLK-cnn-safety | WDG_WINDOW | 0x0C | 32 | RW | 0x7A120 | TICKS[23:0] | Watchdog window in microsecond ticks; reset 500,000 (500 ms) until software sets the per-frame window [A3] |
| BLK-cnn-safety | WDG_KICK | 0x10 | 32 | WO | 0x0 | KICK[0] | Frame start: restarts the watchdog window |
| BLK-cnn-safety | INJECT | 0x14 | 32 | WO | 0x0 | TARGET[3:0]; BIT[11:4]; ARM[31] | Arms one fault injection for the next SELFTEST descriptor |
| BLK-cnn-safety | ERR_COUNT | 0x18 | 32 | RC | 0x0 | — | Compare mismatches since the last read |
| BLK-cnn-safety | SELFTEST_STATUS | 0x1C | 32 | RO | 0x0 | DONE[0]; PASS[1]; MBIST_FAIL[2]; INJECT_MISSED[3] | Result of the start-up self-test |
| BLK-sram | ECC_STATUS | 0x00 | 32 | RW1C | 0x0 | CORRECTED[0]; UNCORRECTABLE[1] | SECDED events |
| BLK-sram | ECC_ENABLE | 0x04 | 32 | RW | 0x3 | CORRECTED[0]; UNCORRECTABLE[1] | Corrected-event interrupt and uncorrectable-error report enables |
| BLK-sram | ECC_ADDR | 0x08 | 32 | RO | 0x0 | WORD[12:0]; BANK[16:13] | Word and bank of the last event (16 banks of 7808 words) [S3] |
| BLK-sram | ECC_CORR_COUNT | 0x0C | 32 | RC | 0x0 | — | Corrected words since the last read |
| BLK-sram | SCRUB_CTRL | 0x10 | 32 | RW | 0x0 | ENABLE[0]; RATE[7:4] | Background scrubbing |
| BLK-noc | NOC_ERR_STATUS | 0x00 | 32 | RW1C | 0x0 | ECC_CORR[0]; ECC_UNCORR[1]; PARITY[2]; TIMEOUT[3]; ARB_MISMATCH[4]; FIREWALL[5] | Crossbar error causes |
| BLK-noc | NOC_ERR_ENABLE | 0x04 | 32 | RW | 0x3F | ECC_CORR[0]; ECC_UNCORR[1]; PARITY[2]; TIMEOUT[3]; ARB_MISMATCH[4]; FIREWALL[5] | Report enables to the safety island |
| BLK-noc | NOC_ERR_INFO | 0x08 | 32 | RO | 0x0 | MANAGER[2:0]; SUBORDINATE[6:4] | Manager and subordinate of the last error |
| BLK-noc | NOC_TIMEOUT | 0x0C | 32 | RW | 0x400 | CYCLES[15:0] | Transaction timeout per manager in clk_sys cycles; 1024 at reset [A4] |
| BLK-noc | FW_SEL | 0x10 | 32 | RW | 0x0 | REGION[2:0] | Firewall region the next three registers address |
| BLK-noc | FW_BASE | 0x14 | 32 | RW | 0x0 | ADDR[31:12] | Base of the selected region, 4 KiB aligned |
| BLK-noc | FW_LIMIT | 0x18 | 32 | RW | 0x0 | ADDR[31:12] | Last 4 KiB page of the selected region |
| BLK-noc | FW_ALLOW | 0x1C | 32 | RW | 0x0 | MANAGERS[5:0]; WRITE[8] | Managers allowed into the region, and whether they may write |
| BLK-noc | FW_LOCK | 0x20 | 32 | RW1S | 0x0 | LOCK[0] | Locks the firewall until reset; set by the boot code |
| BLK-ddr | DDR_ECC_STATUS | 0x00 | 32 | RW1C | 0x0 | CORRECTED[0]; UNCORRECTABLE[1] | Inline-ECC events |
| BLK-ddr | DDR_ECC_ENABLE | 0x04 | 32 | RW | 0x3 | CORRECTED[0]; UNCORRECTABLE[1] | Corrected-event interrupt and uncorrectable-error report enables |
| BLK-ddr | DDR_ECC_ADDR | 0x08 | 32 | RO | 0x0 | ADDR[30:0] | Address of the last event |
| BLK-ddr | DDR_SELF_REFRESH | 0x0C | 32 | RO | 0x0 | REQ[0]; ACTIVE[1] | Self-refresh request from the power controller and the controller's state |
| BLK-isp | ISP_SAFETY_CTRL | 0x00 | 32 | RW | 0x0 | PATTERN_EN[0]; STATS_EN[1] | Known-pattern injection and statistics checks, enabled by the island after it writes the expected values |
| BLK-isp | ISP_SIG_EXP | 0x04 | 32 | RW | 0x0 | CRC[31:0] | Expected CRC-32 of the known pattern's output |
| BLK-isp | ISP_SIG | 0x08 | 32 | RO | 0x0 | CRC[31:0] | CRC-32 of the last pattern's output |
| BLK-isp | ISP_STATS_LIMITS | 0x0C | 32 | RW | 0x0 | MEAN_LO[9:0]; MEAN_HI[25:16] | Bounds of the per-frame mean luma |
| BLK-isp | ISP_ERR_STATUS | 0x10 | 32 | RW1C | 0x0 | SIG_MISMATCH[0]; STATS_BOUND[1]; LINE_ECC_CORR[2]; LINE_ECC_UNCORR[3] | Image-pipeline error causes |
| BLK-isp | ISP_ERR_ENABLE | 0x14 | 32 | RW | 0xF | SIG_MISMATCH[0]; STATS_BOUND[1]; LINE_ECC_CORR[2]; LINE_ECC_UNCORR[3] | Report enables to the safety island |
| BLK-csi2 | CSI_ERR_STATUS | 0x00 | 32 | RW1C | 0x0 | CRC[0]; HDR_ECC[1]; LINE_COUNT[2]; FRAME_COUNT[3] | Camera-input error causes |
| BLK-csi2 | CSI_ERR_ENABLE | 0x04 | 32 | RW | 0xF | CRC[0]; HDR_ECC[1]; LINE_COUNT[2]; FRAME_COUNT[3] | Report enables to the safety island |
| BLK-csi2 | CSI_FRAME_COUNT | 0x08 | 32 | RO | 0x0 | COUNT[15:0] | The sensor's embedded frame counter of the last frame |
| BLK-csi2 | CSI_LINES | 0x0C | 32 | RO | 0x0 | LINES[11:0] | Lines received in the last frame |
| BLK-csi2 | CSI_LINES_EXP | 0x10 | 32 | RW | 0x500 | LINES[11:0] | Expected lines per frame; 1280 at reset [S1] |
| BLK-aon-bus | AON_ERR_STATUS | 0x00 | 32 | RW1C | 0x0 | PARITY[0]; TIMEOUT[1] | Always-on bus error causes |
| BLK-aon-bus | AON_ERR_ENABLE | 0x04 | 32 | RW | 0x3 | PARITY[0]; TIMEOUT[1] | Report enables to the safety island |
| BLK-aon-bus | AON_ERR_INFO | 0x08 | 32 | RO | 0x0 | ADDR[15:0]; MANAGER[16] | Address and manager (island or crossbar) of the last error |
| BLK-aon-bus | AON_TIMEOUT | 0x0C | 32 | RW | 0x100 | CYCLES[15:0] | Response timeout in clk_per cycles; 256 at reset [A4] |
| BLK-periph | PERIPH_ERR_STATUS | 0x00 | 32 | RW1C | 0x0 | PMIC_LINK[0]; ERR_PIN_FB[1] | PMIC SPI link error and error-pin feedback mismatch |
| BLK-periph | PERIPH_ERR_ENABLE | 0x04 | 32 | RW | 0x3 | PMIC_LINK[0]; ERR_PIN_FB[1] | Report enables to the safety island |
| BLK-periph | ERR_PIN_STATE | 0x08 | 32 | RO | 0x0 | REQUEST[0]; FEEDBACK[1] | The island's error-pin request and the pin's read-back level |
| BLK-sys-ctrl | POWER_STATE | 0x00 | 32 | RW | 0x0 | TARGET[2:0]; CURRENT[6:4] | Requested and current device state (D-Active to D-Safe) |
| BLK-sys-ctrl | DOMAIN_STATUS | 0x04 | 32 | RO | 0x7 | AON[0]; MAIN[1]; CNN[2] | Power-domain on flags |
| BLK-sys-ctrl | MON_STATUS | 0x08 | 32 | RW1C | 0x0 | CLK_LOSS[9:0]; VDD_LOW[10]; VDD_HIGH[11] | Loss or out-of-range flags of clk_cnn, clk_sys, clk_cpu, clk_safe, clk_isp, clk_csi, clk_ddr, clk_per, clk_ospi and clk_eth, and the supply monitors (REQ-SAF-013) |
| BLK-sys-ctrl | MON_ENABLE | 0x0C | 32 | RW | 0xFFF | CLK_LOSS[9:0]; VDD_LOW[10]; VDD_HIGH[11] | Report enables to the safety island; a clock's flag is masked by hardware while its domain is off |
| BLK-sys-ctrl | RESET_CAUSE | 0x10 | 32 | RO | 0x1 | POR[0]; PMIC[1]; WATCHDOG[2]; SAFETY[3]; SOFTWARE[4] | Cause of the last reset |
| BLK-sys-ctrl | SW_RESET | 0x14 | 32 | WO | 0x0 | CNN[0]; ISP[1]; SOC[2] | Software reset requests; the island's CNN reset holds rst_cnn_n in D-Safe |
| BLK-sys-ctrl | PS_IRQ_STATUS | 0x18 | 32 | RW1C | 0x0 | DONE[0]; WAKE_CAN[1]; WAKE_PIN[2] | Power-state change and wake causes |
| BLK-sys-ctrl | PS_IRQ_ENABLE | 0x1C | 32 | RW | 0x0 | DONE[0]; WAKE_CAN[1]; WAKE_PIN[2] | Interrupt enables |
| BLK-sys-ctrl | CLK_SWITCH | 0x20 | 32 | RO | 0x0 | SAFE_ON_REF[0]; PER_ON_REF[1] | clk_safe and clk_per running from clk_ref (D-Standby) |
| BLK-pilot-io | PILOT_FLAGS | 0x00 | 8 | RO | 0x0 | ERR_LOCKSTEP[0]; ERR_ECC_CORR[1]; ERR_ECC_UNCORR[2]; ERR_STREAM[3] | Error flags (`uio[4:7]` mirror) |
| BLK-pilot-io | PILOT_CYCLES_LO | 0x01 | 8 | RO | 0x0 | — | Cycle counter bits 7 to 0 since the first input byte |
| BLK-pilot-io | PILOT_CYCLES_HI | 0x02 | 8 | RO | 0x0 | — | Cycle counter bits 15 to 8 |
| BLK-pilot-io | PILOT_ID | 0x03 | 8 | RO | 0xA1 | — | Design identifier of the pilot tile |

## 3. Generated files

`regmap.py` wrote one SystemRDL `addrmap` per block to `rtl/regs/` (`cnn-dma.rdl`, `cnn-array.rdl`, `cnn-vector.rdl`, `cnn-safety.rdl`, `sram.rdl`, `noc.rdl`, `ddr.rdl`, `isp.rdl`, `csi2.rdl`, `aon-bus.rdl`, `periph.rdl`, `sys-ctrl.rdl`, `pilot-io.rdl`); `regmap.py --check` reports no drift. PeakRDL turns them into the register RTL and the firmware header in S6; it is not installed in this flow yet, so the RDL has not been compiled.

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| compiler-engineer | registers | 2026-12-17 | Reviewed for the driver and firmware: ring and doorbell, descriptor-format check, weight streaming, vector-DSP program load with CRC and release, activation-table loading, every error cause with its enable, the self-test result and the performance counters the runtime needs |
| rtl-designer | registers | 2026-12-17 | Every register maps to a sub-block of ADASVISIONSOC-AP-MICROARCH-SPEC; `regmap.py --check` clean |

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): pilot status mode on `uo_out`, error flags on `uio[4:7]`; and `srs.md` REQ-DBG-002 (flags and cycle counter read back in status mode); the camera's 2048 x 1280 frames (REQ-IF-001, VP-016).
- [S2] Accellera SystemRDL 2.0 standard, https://www.accellera.org/downloads/standards/systemrdl
- [S3] Project files `docs/architecture-and-plan/architecture/architecture-spec.md` (ADASVISIONSOC-AP-ARCHITECTURE-SPEC) and `docs/decisions/ADR-0007-cnn-engine-features.md`: 64 x 64 array per copy; accumulator of 2 banks x 256 positions; 32 KiB vector-DSP instruction memory; 1952 KiB of shared SRAM in 16 banks of 16-byte words (7808 words each); weight streaming through two 256 KiB halves.
- [S4] Project file `docs/architecture-and-plan/architecture/isa.md` (ADASVISIONSOC-AP-ISA): descriptor format 2.

## Assumptions

- [A1] 32-bit APB registers match the APB ports of the micro-architecture; the pilot's status words are 8 bits because its output port is one byte [S1].
- [A2] Engine 2.0 with descriptor format 2 and vector-DSP interface 2.0; both change with every ECO that touches the engine, the descriptor layout or the firmware interface [S4].
- [A3] Watchdog reset window 500 ms (0x7A120 ticks of 1 µs): longer than the 500 ms cold boot so the engine is not flagged before software configures the per-frame window, which the 5 ms detection leaf of the safe-state tree then sets.
- [A4] Timeouts: 1024 clk_sys cycles (1.28 µs at 800 MHz) for a crossbar transaction and 256 clk_per cycles (2.56 µs at 100 MHz, 10.24 µs at 25 MHz in D-Standby) for an always-on bus response, far longer than any legal response and far shorter than the 5 ms detection leaf; tuned in S7.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 38 registers on eight blocks from the ISA, the safety mechanisms and the pilot status mode |
| 0.2 | 2026-12-17 | rtl-designer | Rework for DP-06 and the G4 pre-review: engine 2.0 (64 x 64, accumulator buffer and its ECC, write-back activation tables, weight streaming); vector-DSP program load, CRC, release and error registers; an enable register for every cause register; safety registers of the crossbar, image pipeline, CSI-2, always-on bus and PMIC link; power-controller wake causes and the D-Standby clock switch; Sign-off table; RDL regenerated (90 registers on 13 blocks) |
