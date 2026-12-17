# Register map: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-REGISTER-MAP | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** edge-llm-m2 NPU, production die (DP-02) and Sky130 pilot tile
**Inputs:** `docs/architecture-and-plan/architecture/isa.md` (EDGELLMM2-AP-ISA), `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (EDGELLMM2-AP-MICROARCH-SPEC)

## 1. Conventions

- Production registers are 32 or 64 bits wide on a byte-addressed APB/AXI register bus behind PCIe BAR0; each block's registers start at offset 0x000 of its own 4 KiB window [A1]. Unused bits read as zero.
- Pilot registers (prefix `P_`) live at offsets 0x100 and above of the same block names but in the pilot's own address space, reached through the pin commands P.READ, P.STATUS and P.MODE of `EDGELLMM2-AP-ISA`; the pilot has no register bus [S1].
- Access: `RW` software-owned, `RO` hardware-owned, `WO` write-only strobes, `RW1C` interrupt and error causes, `RC` counters cleared on read.
- `VERSION` carries the ISA version (1) that every descriptor header is checked against, and the register-map version (1.0) [A2].

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-ctrl | VERSION | 0x00 | 32 | RO | 0x01010000 | MINOR[15:0]; MAJOR[23:16]; ISA[31:24] | ISA version 1, register map 1.0 |
| BLK-ctrl | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; SOFT_RESET[1]; HOST_SLEEP_OK[2] | Enables the control core and the queues |
| BLK-ctrl | STATUS | 0x08 | 32 | RO | 0x2 | BUSY[0]; IDLE[1]; ERROR[2]; PSTATE[6:4] | Sequencer state and current power state |
| BLK-ctrl | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | CHAIN_DONE[0]; DMA_ERR[1]; THERMAL[2]; VERSION_MISMATCH[3] | Interrupt causes |
| BLK-ctrl | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | CHAIN_DONE[0]; DMA_ERR[1]; THERMAL[2]; VERSION_MISMATCH[3] | Interrupt enables |
| BLK-ctrl | RING_BASE | 0x18 | 64 | RW | 0x0 | ADDR[63:6] | Descriptor-ring base in module DRAM, 64-byte aligned |
| BLK-ctrl | RING_SIZE | 0x20 | 32 | RW | 0x0 | ENTRIES[15:0] | Descriptor-ring size in entries |
| BLK-ctrl | DOORBELL | 0x24 | 32 | WO | 0x0 | TAIL[15:0] | Host writes the new ring tail |
| BLK-ctrl | PWR_CTRL | 0x28 | 32 | RW | 0x0 | TARGET[2:0]; IDLE_TIMEOUT[15:8] | Requested power state; idle timeout in 0.25 ms steps |
| BLK-ctrl | THERM | 0x2C | 32 | RO | 0x0 | TEMP[9:0]; THROTTLE[16] | Temperature code and throttle flag |
| BLK-ctrl | THERM_LIMIT | 0x30 | 32 | RW | 0x69 | LIMIT_C[7:0] | Junction limit in °C, 105 at reset |
| BLK-ctrl | PERF_CTRL | 0x34 | 32 | RW | 0x0 | ENABLE[0]; SNAPSHOT[1] | Performance-counter control |
| BLK-ctrl | PERF_CYCLES | 0x38 | 64 | RO | 0x0 | COUNT[63:0] | Cycles of the current layer snapshot |
| BLK-ctrl | PERF_MACS | 0x40 | 64 | RO | 0x0 | COUNT[63:0] | MAC operations of the snapshot |
| BLK-ctrl | PERF_DRAM_BYTES | 0x48 | 64 | RO | 0x0 | COUNT[63:0] | DRAM bytes of the snapshot |
| BLK-ctrl | BOOT_STATUS | 0x50 | 32 | RO | 0x0 | SIG_OK[0]; SIG_FAIL[1]; OTP_LOCKED[2] | Signed-firmware check and OTP lock |
| BLK-ctrl | RING_HEAD | 0x54 | 32 | RO | 0x0 | HEAD[15:0] | Device-side head of the submission ring: entries before it have been issued and may be reused |
| BLK-ctrl | COMPL_BASE | 0x58 | 64 | RW | 0x0 | ADDR[63:4] | Completion-ring base in host memory, 16-byte aligned records |
| BLK-ctrl | COMPL_SIZE | 0x60 | 32 | RW | 0x0 | ENTRIES[15:0] | Completion-ring size in entries |
| BLK-ctrl | COMPL_TAIL | 0x64 | 32 | RO | 0x0 | TAIL[15:0] | Device producer index of the completion ring, advanced by TOKEN.OUT |
| BLK-ctrl | COMPL_HEAD | 0x68 | 32 | RW | 0x0 | HEAD[15:0] | Host consumer index of the completion ring; the device stalls TOKEN.OUT when the ring is full |
| BLK-ctrl | PWR_STATUS | 0x6C | 32 | RO | 0x0 | PD_NPU_ON[0]; PD_DDR_ON[1]; DDR_IORET[2]; DDR_SELF_REFRESH[3] | Power-domain, IO-retention and self-refresh state |
| BLK-ctrl | CLK_CTRL | 0x70 | 32 | RW | 0x2 | DECODE_DIV[0]; THROTTLE_AUTO[1]; THROTTLE_MAN[7:4] | DVFS: 1 selects the 0.5 GHz decode point; automatic thermal throttle (on at reset); manual throttle floor in sixteenths |
| BLK-ctrl | CLK_STATUS | 0x74 | 32 | RO | 0x0 | PLL_LOCK[0]; DIV_ACTIVE[1]; SWITCH_BUSY[2]; THROTTLE_LEVEL[7:4] | NPU PLL lock, divider state, glitch-free switch in progress, current throttle level k (k of 16 edges removed) |
| BLK-ctrl | THERM_STEP | 0x78 | 32 | RW | 0x303E8 | STEP_US[15:0]; HYST_C[23:16] | Throttle loop interval (1,000 µs at reset) and hysteresis (3 °C at reset) |
| BLK-ctrl | FW_ADDR | 0x80 | 64 | RW | 0x0 | ADDR[63:4] | Firmware image address in module DRAM, written by the host driver before FW_CTRL.START |
| BLK-ctrl | FW_SIZE | 0x88 | 32 | RW | 0x0 | BYTES[23:0] | Firmware image size in bytes, signature included |
| BLK-ctrl | FW_CTRL | 0x8C | 32 | WO | 0x0 | START[0] | Boot ROM verifies the image against the OTP key hash and starts it; result in BOOT_STATUS |
| BLK-ctrl | FW_VERSION | 0x90 | 32 | RO | 0x0 | VERSION[31:0] | Version word of the running firmware image |
| BLK-ctrl | OTP_CTRL | 0x94 | 32 | RW | 0x0 | WORD[2:0]; PROGRAM[8]; LOCK[9] | OTP provisioning: word of the 256-bit key hash, program strobe, permanent lock |
| BLK-ctrl | OTP_DATA | 0x98 | 32 | RW | 0x0 | DATA[31:0] | OTP word to program, or the word read back |
| BLK-ctrl | OTP_STATUS | 0x9C | 32 | RO | 0x0 | BUSY[0]; ERROR[1]; LOCKED[2]; BLANK[3] | OTP programming state; LOCKED refuses further programming (REQ-SEC-002) |
| BLK-ctrl | P_STATUS | 0x100 | 8 | RO | 0x0 | BUSY[0]; DONE[1]; ERROR[2] | Pilot status byte returned by P.STATUS |
| BLK-ctrl | P_RB_ADDR | 0x102 | 16 | RW | 0x0 | ADDR[11:0] | Pilot read-back address assembled from the address nibbles |
| BLK-dma | DMA_STATUS | 0x00 | 32 | RO | 0x0 | LOAD_BUSY[0]; COMPUTE_BUSY[1]; NL_BUSY[2]; LOAD_DEPTH[15:8]; COMPUTE_DEPTH[23:16]; NL_DEPTH[31:24] | Queue state and depths |
| BLK-dma | DMA_ERR | 0x04 | 32 | RW1C | 0x0 | DECODE_ERR[0]; BUS_ERR[1]; TIMEOUT[2] | DMA error causes |
| BLK-dma | DMA_ERR_ADDR | 0x08 | 64 | RO | 0x0 | ADDR[63:0] | Address of the first error |
| BLK-dma | STREAM_CFG | 0x10 | 32 | RW | 0xFF03 | BURST[3:0]; CLUSTER_MASK[15:8] | Weight-stream burst size and active clusters |
| BLK-dma | P_WCOUNT | 0x100 | 16 | RO | 0x0 | COUNT[15:0] | Pilot weight words received |
| BLK-mac-array | MAC_STATUS | 0x00 | 32 | RO | 0x0 | BUSY[0]; MODE[2:1]; AFMT[3]; WFMT[5:4]; CLUSTERS_ACTIVE[15:8] | Array mode (GEMM, GEMV, CONV), activation format (INT8, UINT16 in two passes), weight format (INT8, INT4, INT4G32) and active clusters |
| BLK-mac-array | MAC_CFG | 0x04 | 32 | RW | 0x20 | GROUP_SIZE[7:0]; GEMV_SPLIT[8] | Weight group size (32 at reset) and decode split |
| BLK-mac-array | SAT_COUNT | 0x08 | 32 | RC | 0x0 | COUNT[31:0] | Requantiser saturations |
| BLK-mac-array | P_ACC_RB | 0x100 | 32 | RO | 0x0 | ACC[23:0] | Pilot accumulator read-back |
| BLK-nonlinear | NL_STATUS | 0x00 | 32 | RO | 0x0 | SOFTMAX_BUSY[0]; NORM_BUSY[1]; ACT_BUSY[2]; ROPE_BUSY[3]; ELTWISE_POOL_BUSY[4] | Engine state |
| BLK-nonlinear | TABLE_SEL | 0x04 | 32 | RW | 0x0 | TABLE[0]; INDEX[15:8] | Activation table (0 SiLU, 1 GELU) and entry index of its 256 entries; RoPE uses ROPE_BASE instead |
| BLK-nonlinear | TABLE_DATA | 0x08 | 32 | WO | 0x0 | DATA[31:0] | Four INT8 table entries per write, auto-incrementing the index by four |
| BLK-nonlinear | NL_SAT_COUNT | 0x0C | 32 | RC | 0x0 | COUNT[31:0] | Output saturations |
| BLK-nonlinear | ROPE_BASE | 0x10 | 64 | RW | 0x0 | ADDR[63:8] | DRAM address of the RoPE cos and sin table (4,096 positions x head_dim / 2 pairs x 2 values x 2 bytes; 1 MiB for head 128), 256-byte aligned |
| BLK-nonlinear | ROPE_CFG | 0x18 | 32 | RW | 0x100080 | HEAD_DIM[7:0]; POSITIONS[23:8] | Table geometry: head 128 and 4,096 positions at reset |
| BLK-sram | SRAM_STATUS | 0x00 | 32 | RO | 0x0 | MBIST_DONE[0]; MBIST_FAIL[1]; BANKS_ON[31:16] | Memory self-test result and powered banks |
| BLK-sram | BANK_EN | 0x04 | 32 | RW | 0xFFFF | EN[15:0] | Bank enables |
| BLK-sram | MBIST_CTRL | 0x08 | 32 | RW | 0x0 | START[0]; BANK_MASK[31:16] | Start the March C- self-test on the selected banks |
| BLK-ddr-ctrl | DDR_STATUS | 0x00 | 32 | RO | 0x0 | INIT_DONE[0]; SELF_REFRESH[1]; TRAIN_ERR[2]; RESTORE_DONE[3] | Controller state; RESTORE_DONE after a power-gated restart |
| BLK-ddr-ctrl | DDR_CTRL | 0x04 | 32 | RW | 0x0 | SR_REQ[0]; TRAIN_START[1]; RESTORE[2] | Self-refresh request, training start, and restart from saved training values without retraining (D3hot-standby exit) |
| BLK-ddr-ctrl | DDR_RD_BYTES | 0x08 | 64 | RC | 0x0 | COUNT[63:0] | Bytes read from DRAM |
| BLK-ddr-ctrl | DDR_WR_BYTES | 0x10 | 64 | RC | 0x0 | COUNT[63:0] | Bytes written to DRAM |
| BLK-host-if | LINK_STATUS | 0x00 | 32 | RO | 0x0 | LINK_UP[0]; WIDTH[5:1]; SPEED[9:6]; LTSSM[15:10] | PCIe link state, width and speed |
| BLK-host-if | MSI_CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; VECTOR[12:8] | MSI enable and vector |
| BLK-host-if | ASPM_CTRL | 0x08 | 32 | RW | 0x0 | L1_EN[0]; L1_2_EN[1] | Link power-management enables |
| BLK-host-if | P_PINMODE | 0x100 | 8 | RW | 0x0 | UIO_OE[0]; TEST_MODE[1]; KEY[3:2] | Pilot data-port direction; scan test mode, set only after P.MODE has seen the key nibbles 0xA then 0x5 (KEY counts them) and cleared only by rst_n; not on the scan chain |

## 3. Notes

- Every command of `EDGELLMM2-AP-ISA` is issued through the submission ring (`RING_BASE`, `RING_SIZE`, `DOORBELL` for the host's tail, `RING_HEAD` for the device's head); results and completion records return through the completion ring (`COMPL_BASE`, `COMPL_SIZE`, `COMPL_TAIL`, `COMPL_HEAD`). The driver can reuse submission entries up to `RING_HEAD` and consume completions up to `COMPL_TAIL` without reading any other state.
- SiLU and GELU tables go through `TABLE_SEL` and `TABLE_DATA`; the RoPE table lives in DRAM at `ROPE_BASE` with the geometry of `ROPE_CFG`, and DMA.LOAD copies the rows a ROPE command needs into SRAM (`EDGELLMM2-AP-ISA`).
- Boot and provisioning: the host driver loads the signed firmware image into DRAM, writes `FW_ADDR` and `FW_SIZE`, and writes `FW_CTRL.START`; the boot ROM checks the ECDSA P-256 signature against the key hash in OTP (REQ-SEC-001) and reports `BOOT_STATUS`. At module test the key hash is programmed word by word through `OTP_CTRL` and `OTP_DATA` and then locked (`OTP_CTRL.LOCK`, `OTP_STATUS.LOCKED`; REQ-SEC-002) [S2].
- Clocks and power: `CLK_CTRL` selects the 0.5 GHz decode point and the throttle mode; `THERM_LIMIT` resets to the 105 °C junction limit of REQ-REL-002 and `THERM_STEP` to a 1 ms loop with 3 °C hysteresis [S2] (`EDGELLMM2-AP-CLOCK-RESET`); `PWR_STATUS` shows the PD_NPU and PD_DDR switches and the IO retention (`EDGELLMM2-AP-POWER-INTENT`).
- The performance counters (`PERF_CYCLES`, `PERF_MACS`, `PERF_DRAM_BYTES`) serve REQ-DBG-001.
- Pilot: P.MODE writes `P_PINMODE` (data-port direction; scan test mode after the key); P.READ uses `P_RB_ADDR`; P.STATUS returns `P_STATUS`.
- `rtl/regs/*.rdl` is generated from this table by `regmap.py`; edit the table, not the SystemRDL.

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| compiler-engineer | registers | 2026-12-17 | Checked against the runtime's needs: ring head and completion indices, firmware load and OTP provisioning, the RoPE table location and geometry, DVFS and throttle controls, the pilot's P.MODE path; every ISA command is reachable through the rings or a pin command |
| rtl-designer | registers | 2026-12-17 | Offsets aligned and non-overlapping; `regmap.py --check` clean and the generated SystemRDL in `rtl/regs/` matches the table |

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen): pilot pin map without a register bus.
- [S2] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-DBG-001, REQ-REL-002 (105 °C), REQ-SEC-001 (ECDSA P-256 over SHA-256), REQ-SEC-002 (key hash in OTP).

## Assumptions

- [A1] 4 KiB register window per block behind BAR0, the driver's convention; the base addresses are set in S6 with the crossbar map.
- [A2] Register-map version 1.0 at the first G4 approval; MINOR rises on compatible additions, MAJOR on incompatible ones.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 41 registers over seven blocks, production and pilot |
| 0.2 | 2026-12-17 | rtl-designer | Ring head and completion-ring registers; firmware-image and OTP-provisioning registers; power and clock status and control for PD_DDR, DVFS and the thermal loop; RoPE table base and geometry (the activation-table path no longer addresses RoPE); MBIST control; DDR restart from saved training; pilot P_PINMODE key for P.MODE; sign-off table |
