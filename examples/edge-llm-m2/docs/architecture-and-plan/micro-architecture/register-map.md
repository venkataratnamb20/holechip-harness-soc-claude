# Register map: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-REGISTER-MAP | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** edge-llm-m2 NPU, production die (DP-02) and Sky130 pilot tile
**Inputs:** `docs/architecture-and-plan/architecture/isa.md` (EDGELLMM2-AP-ISA), `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (EDGELLMM2-AP-MICROARCH-SPEC)

## 1. Conventions

- Production registers are 32 or 64 bits wide on a byte-addressed APB/AXI register bus behind PCIe BAR0; each block's registers start at offset 0x000 of its own 4 KiB window [A1]. Unused bits read as zero.
- Pilot registers (prefix `P_`) live at offsets 0x100 and above of the same block names but in the pilot's own address space, reached through the pin commands P.READ and P.STATUS of `EDGELLMM2-AP-ISA`; the pilot has no register bus [S1].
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
| BLK-ctrl | P_STATUS | 0x100 | 8 | RO | 0x0 | BUSY[0]; DONE[1]; ERROR[2] | Pilot status byte returned by P.STATUS |
| BLK-ctrl | P_RB_ADDR | 0x102 | 16 | RW | 0x0 | ADDR[11:0] | Pilot read-back address assembled from the address nibbles |
| BLK-dma | DMA_STATUS | 0x00 | 32 | RO | 0x0 | LOAD_BUSY[0]; COMPUTE_BUSY[1]; NL_BUSY[2]; LOAD_DEPTH[15:8]; COMPUTE_DEPTH[23:16]; NL_DEPTH[31:24] | Queue state and depths |
| BLK-dma | DMA_ERR | 0x04 | 32 | RW1C | 0x0 | DECODE_ERR[0]; BUS_ERR[1]; TIMEOUT[2] | DMA error causes |
| BLK-dma | DMA_ERR_ADDR | 0x08 | 64 | RO | 0x0 | ADDR[63:0] | Address of the first error |
| BLK-dma | STREAM_CFG | 0x10 | 32 | RW | 0xFF03 | BURST[3:0]; CLUSTER_MASK[15:8] | Weight-stream burst size and active clusters |
| BLK-dma | P_WCOUNT | 0x100 | 16 | RO | 0x0 | COUNT[15:0] | Pilot weight words received |
| BLK-mac-array | MAC_STATUS | 0x00 | 32 | RO | 0x0 | BUSY[0]; MODE[2:1]; CLUSTERS_ACTIVE[15:8] | Array mode (GEMM, GEMV, CONV) and active clusters |
| BLK-mac-array | MAC_CFG | 0x04 | 32 | RW | 0x20 | GROUP_SIZE[7:0]; GEMV_SPLIT[8] | Weight group size (32 at reset) and decode split |
| BLK-mac-array | SAT_COUNT | 0x08 | 32 | RC | 0x0 | COUNT[31:0] | Requantiser saturations |
| BLK-mac-array | P_ACC_RB | 0x100 | 32 | RO | 0x0 | ACC[23:0] | Pilot accumulator read-back |
| BLK-nonlinear | NL_STATUS | 0x00 | 32 | RO | 0x0 | SOFTMAX_BUSY[0]; NORM_BUSY[1]; ACT_BUSY[2]; ROPE_BUSY[3] | Engine state |
| BLK-nonlinear | TABLE_SEL | 0x04 | 32 | RW | 0x0 | TABLE[2:0]; INDEX[19:8] | Table (SiLU, GELU, RoPE cos, RoPE sin) and entry index |
| BLK-nonlinear | TABLE_DATA | 0x08 | 32 | WO | 0x0 | DATA[31:0] | Table entry write, auto-incrementing the index |
| BLK-nonlinear | NL_SAT_COUNT | 0x0C | 32 | RC | 0x0 | COUNT[31:0] | Output saturations |
| BLK-sram | SRAM_STATUS | 0x00 | 32 | RO | 0x0 | MBIST_DONE[0]; MBIST_FAIL[1]; BANKS_ON[31:16] | Memory self-test result and powered banks |
| BLK-sram | BANK_EN | 0x04 | 32 | RW | 0xFFFF | EN[15:0] | Bank enables |
| BLK-ddr-ctrl | DDR_STATUS | 0x00 | 32 | RO | 0x0 | INIT_DONE[0]; SELF_REFRESH[1]; TRAIN_ERR[2] | Controller state |
| BLK-ddr-ctrl | DDR_CTRL | 0x04 | 32 | RW | 0x0 | SR_REQ[0]; TRAIN_START[1] | Self-refresh request and training start |
| BLK-ddr-ctrl | DDR_RD_BYTES | 0x08 | 64 | RC | 0x0 | COUNT[63:0] | Bytes read from DRAM |
| BLK-ddr-ctrl | DDR_WR_BYTES | 0x10 | 64 | RC | 0x0 | COUNT[63:0] | Bytes written to DRAM |
| BLK-host-if | LINK_STATUS | 0x00 | 32 | RO | 0x0 | LINK_UP[0]; WIDTH[5:1]; SPEED[9:6]; LTSSM[15:10] | PCIe link state, width and speed |
| BLK-host-if | MSI_CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; VECTOR[12:8] | MSI enable and vector |
| BLK-host-if | ASPM_CTRL | 0x08 | 32 | RW | 0x0 | L1_EN[0]; L1_2_EN[1] | Link power-management enables |
| BLK-host-if | P_PINMODE | 0x100 | 8 | RW | 0x0 | TEST_MODE[0]; UIO_OE[1] | Pilot test mode and data-port direction |

## 3. Notes

- Every command of `EDGELLMM2-AP-ISA` is issued through the descriptor ring (`RING_BASE`, `RING_SIZE`, `DOORBELL`); table contents for ACT and ROPE go through `TABLE_SEL` and `TABLE_DATA`; the pilot commands use `P_RB_ADDR` and `P_STATUS`.
- The performance counters (`PERF_CYCLES`, `PERF_MACS`, `PERF_DRAM_BYTES`) serve REQ-DBG-001; `THERM_LIMIT` resets to the 105 °C junction limit of REQ-REL-002 [S2].
- `rtl/regs/*.rdl` is generated from this table by `regmap.py`; edit the table, not the SystemRDL.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen): pilot pin map without a register bus.
- [S2] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-DBG-001, REQ-REL-002 (105 °C).

## Assumptions

- [A1] 4 KiB register window per block behind BAR0, the driver's convention; the base addresses are set in S6 with the crossbar map.
- [A2] Register-map version 1.0 at the first G4 approval; MINOR rises on compatible additions, MAJOR on incompatible ones.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 41 registers over seven blocks, production and pilot |
