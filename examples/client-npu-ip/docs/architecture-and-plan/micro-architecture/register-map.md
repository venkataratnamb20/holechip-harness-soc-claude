# CN-4K register map

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-REGISTER-MAP | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Inputs:** CLIENTNPUIP-AP-ISA (programming model, contexts, rings, pilot SPI commands), CLIENTNPUIP-AP-MICROARCH-SPEC (register ports), CLIENTNPUIP-PR-INTERFACES (AXI4-Lite, APB4, SPI)

## 1. Conventions

- Offsets are byte offsets from each block's base. Production registers of BLK-ctrl are reached through the 32-bit AXI4-Lite port (REQ-IF-002), BLK-dma and BLK-pmu through BLK-ctrl's window, and BLK-debug through the APB4 port (REQ-DBG-001); pilot registers of BLK-pilot-io through SPI (REQ-DBG-002) [S1].
- Access types follow SystemRDL: `RO` read only, `RW` read and write, `WO` write only, `RW1C` write one to clear, `RC` clear on read [S2]. 64-bit registers are read low word first.
- System addresses are 40 bits [S1]; ring bases are 64-byte aligned, window bases and limits 4 KiB aligned.

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-ctrl | VERSION | 0x00 | 32 | RO | 0x00010000 | MINOR[15:0]; MAJOR[31:16] | Register-map version 1.0 [A1] |
| BLK-ctrl | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; SOFT_RESET[1]; CTX1_EN[2] | Core enable, soft reset and second context enable |
| BLK-ctrl | STATUS | 0x08 | 32 | RO | 0x1 | IDLE[0]; BUSY0[1]; BUSY1[2]; FW_OK[3] | Core and per-context state |
| BLK-ctrl | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | DONE0[0]; ERR0[1]; DONE1[2]; ERR1[3] | Interrupt causes per context |
| BLK-ctrl | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | DONE0[0]; ERR0[1]; DONE1[2]; ERR1[3] | Interrupt enables per context |
| BLK-ctrl | RING0_BASE_LO | 0x14 | 32 | RW | 0x0 | ADDR[31:6] | Context 0 descriptor ring base, low bits |
| BLK-ctrl | RING0_BASE_HI | 0x18 | 32 | RW | 0x0 | ADDR[7:0] | Context 0 descriptor ring base, bits 39 to 32 |
| BLK-ctrl | RING0_SIZE | 0x1C | 32 | RW | 0x0 | ENTRIES[15:0] | Context 0 ring entries |
| BLK-ctrl | RING0_DOORBELL | 0x20 | 32 | WO | 0x0 | TAIL[15:0] | Context 0 new tail; wakes the core |
| BLK-ctrl | RING1_BASE_LO | 0x24 | 32 | RW | 0x0 | ADDR[31:6] | Context 1 descriptor ring base, low bits |
| BLK-ctrl | RING1_BASE_HI | 0x28 | 32 | RW | 0x0 | ADDR[7:0] | Context 1 descriptor ring base, bits 39 to 32 |
| BLK-ctrl | RING1_SIZE | 0x2C | 32 | RW | 0x0 | ENTRIES[15:0] | Context 1 ring entries |
| BLK-ctrl | RING1_DOORBELL | 0x30 | 32 | WO | 0x0 | TAIL[15:0] | Context 1 new tail; wakes the core |
| BLK-ctrl | ERR_CAUSE | 0x34 | 32 | RO | 0x0 | CTX[0]; CODE[7:4]; DESC_INDEX[31:16] | Last error: context, cause and descriptor |
| BLK-ctrl | FW_STATUS | 0x38 | 32 | RO | 0x0 | AUTH_OK[0]; BOOTED[1]; FW_VERSION[31:16] | Firmware authentication and version |
| BLK-dma | WIN0_BASE | 0x00 | 64 | RW | 0x0 | BASE[39:12] | Context 0 memory window base |
| BLK-dma | WIN0_LIMIT | 0x08 | 64 | RW | 0x0 | LIMIT[39:12] | Context 0 memory window limit |
| BLK-dma | WIN1_BASE | 0x10 | 64 | RW | 0x0 | BASE[39:12] | Context 1 memory window base |
| BLK-dma | WIN1_LIMIT | 0x18 | 64 | RW | 0x0 | LIMIT[39:12] | Context 1 memory window limit |
| BLK-dma | AXI_CFG | 0x20 | 32 | RW | 0x00001020 | MAX_OUTSTANDING[5:0]; BURST_LEN[15:8]; QOS0[19:16]; QOS1[23:20] | AXI4 outstanding reads, burst length and QoS per manager |
| BLK-pmu | PSTATE | 0x00 | 32 | RO | 0x0 | STATE[1:0]; IN_TRANSITION[2] | Current power state |
| BLK-pmu | CG_OVERRIDE | 0x04 | 32 | RW | 0x0 | FORCE_ON[5:0] | Force a block's clock on for debug |
| BLK-pmu | IDLE_THRESH | 0x08 | 32 | RW | 0x400 | CYCLES[15:0] | Idle cycles before D0-idle entry |
| BLK-debug | CTX0_CYCLES | 0x00 | 64 | RC | 0x0 | COUNT[63:0] | Context 0 busy cycles |
| BLK-debug | CTX0_MACS | 0x08 | 64 | RC | 0x0 | COUNT[63:0] | Context 0 MAC operations |
| BLK-debug | CTX0_STALLS | 0x10 | 64 | RC | 0x0 | COUNT[63:0] | Context 0 stall cycles |
| BLK-debug | CTX0_BYTES | 0x18 | 64 | RC | 0x0 | COUNT[63:0] | Context 0 bytes moved |
| BLK-debug | CTX1_CYCLES | 0x20 | 64 | RC | 0x0 | COUNT[63:0] | Context 1 busy cycles |
| BLK-debug | CTX1_MACS | 0x28 | 64 | RC | 0x0 | COUNT[63:0] | Context 1 MAC operations |
| BLK-debug | CTX1_STALLS | 0x30 | 64 | RC | 0x0 | COUNT[63:0] | Context 1 stall cycles |
| BLK-debug | CTX1_BYTES | 0x38 | 64 | RC | 0x0 | COUNT[63:0] | Context 1 bytes moved |
| BLK-debug | CNT_CTRL | 0x40 | 32 | RW | 0x0 | ENABLE[0]; FREEZE[1] | Counter enable and freeze |
| BLK-pilot-io | ID | 0x00 | 8 | RO | 0x4B | ID[7:0] | Pilot identification byte |
| BLK-pilot-io | CFG | 0x01 | 8 | RW | 0x0 | MODE_W4[0]; RELU[1]; NL_SEL[3:2] | INT4-weight mode, ReLU clamp, non-GEMM select |
| BLK-pilot-io | REQ_MULT | 0x02 | 16 | RW | 0x4000 | MULT[15:0] | Requantisation multiplier |
| BLK-pilot-io | REQ_SHIFT | 0x04 | 8 | RW | 0x0 | SHIFT[4:0] | Requantisation right shift |
| BLK-pilot-io | STATUS | 0x05 | 8 | RO | 0x1 | IDLE[0]; BUSY[1]; ERR[2] | Pilot state |
| BLK-pilot-io | ACC_SEL | 0x06 | 8 | RW | 0x0 | PE[3:0] | PE whose accumulator ACC_DATA returns |
| BLK-pilot-io | ACC_DATA | 0x08 | 32 | RO | 0x0 | ACC[23:0] | 24-bit accumulator of the selected PE |
| BLK-pilot-io | CYCLES | 0x0C | 32 | RC | 0x0 | COUNT[31:0] | Cycles of the last run |

## 3. Generated files

`regmap.py` (register-map skill) checks this table and writes one SystemRDL `addrmap` per block to `rtl/regs/<block>.rdl`; regenerate after every change instead of editing the RDL. AXI_CFG resets to 32 outstanding reads and 16-beat bursts [A2].

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): 32-bit AXI4-Lite control port, 40-bit AXI4 addresses, APB4 debug port, SPI pilot port.
- [S2] Accellera SystemRDL 2.0 standard, https://www.accellera.org/downloads/standards/systemrdl.

## Assumptions

- [A1] The version register starts at 1.0 and changes with every ECO that touches this map.
- [A2] Reset AXI settings of 32 outstanding reads and 16-beat bursts cover 64 GB/s at a few hundred nanoseconds of memory latency; S6 tunes them against the licensee fabric.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 40 registers on five blocks from the ISA and the micro-architecture |
