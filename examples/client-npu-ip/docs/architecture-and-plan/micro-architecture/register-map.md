# CN-4K register map

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-REGISTER-MAP | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** CLIENTNPUIP-AP-ISA (programming model, contexts, rings, firmware boot, cluster events, pilot SPI commands), CLIENTNPUIP-AP-MICROARCH-SPEC (register ports), CLIENTNPUIP-AP-POWER-INTENT (always-on front end), CLIENTNPUIP-PR-INTERFACES (AXI4-Lite, APB4, SPI), ADR-0008

## 1. Conventions

- **Register ports** [S1]:
  - The 32-bit AXI4-Lite port (REQ-IF-002) ends in BLK-pmu's always-on front end. The port's map is BLK-pmu at 0x0000, BLK-ctrl at 0x1000 and BLK-dma at 0x2000.
  - BLK-pmu answers its own registers in every power state. It forwards the BLK-ctrl and BLK-dma ranges to BLK-ctrl while PD_CORE is on, and answers them with SLVERR while it is off.
  - BLK-debug sits on the APB4 port (REQ-DBG-001), and the pilot registers of BLK-pilot-io on SPI (REQ-DBG-002).
  - Offsets below are byte offsets from each block's base.
- **Access types** follow SystemRDL [S2]: `RO` read only, `RW` read and write, `WO` write only, `RW1C` write one to clear, `RW1S` write one to set, `RC` clear on read.
- **64-bit registers.** A 64-bit register is read or written as two 32-bit halves, low word first. The only 64-bit registers that change while running, the counters, are snapshots that change only when a snapshot is taken (SNAP, PERF.SNAP), so two reads always return one consistent value. [S2]
- **Addresses.** System addresses are 40 bits [S1]. Ring bases are 64-byte aligned; window bases, limits and the firmware base are 4 KiB aligned.
- **Secure-only registers.** FW_BASE, FW_LEN and FW_AUTH accept only secure writes (AxPROT[1] = 0) from the SoC root of trust; non-secure writes are ignored and reads return the value (REQ-SEC-003).

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-pmu | RING0_DOORBELL | 0x00 | 32 | WO | 0x0 | TAIL[15:0] | Context 0 new ring tail; decoded in the always-on domain, wakes the core from D0-idle or Retention and is replayed to BLK-ctrl once PD_CORE is on |
| BLK-pmu | RING1_DOORBELL | 0x04 | 32 | WO | 0x0 | TAIL[15:0] | Context 1 new ring tail, as RING0_DOORBELL |
| BLK-pmu | PSTATE | 0x08 | 32 | RO | 0x3 | STATE[1:0]; IN_TRANSITION[2]; CORE_ON[3] | Power state (0 D0-active, 1 D0-idle, 2 Retention, 3 Off), a transition in progress, and PD_CORE powered |
| BLK-pmu | WAKE_STATUS | 0x0C | 32 | RW1C | 0x0 | DB0[0]; DB1[1]; PWR_REQ[2] | Wake causes latched while PD_CORE was off |
| BLK-pmu | CG_OVERRIDE | 0x10 | 32 | RW | 0x0 | FORCE_ON[5:0] | Force a block's clock on for debug |
| BLK-pmu | IDLE_THRESH | 0x14 | 32 | RW | 0x400 | CYCLES[15:0] | clk_aon cycles of all-idle before D0-idle entry |
| BLK-pmu | FW_BASE | 0x18 | 64 | RW | 0x0 | BASE[39:12] | Firmware image base in system memory; secure-only; a write clears FW_AUTH |
| BLK-pmu | FW_LEN | 0x20 | 32 | RW | 0x0 | LEN[16:0] | Firmware image length in bytes, at most the retained bank; secure-only; a write clears FW_AUTH |
| BLK-pmu | FW_AUTH | 0x24 | 32 | RW | 0x0 | AUTH[0] | Set by the SoC root of trust once it has verified the image at FW_BASE; secure-only |
| BLK-pmu | FW_BOOT | 0x28 | 32 | WO | 0x0 | GO[0] | FW.BOOT: with AUTH set, BLK-dma copies the image into BLK-ret-sram and BLK-pmu releases the control core; without AUTH, sets REJECTED and does nothing else |
| BLK-pmu | FW_STATUS | 0x2C | 32 | RO | 0x0 | COPY_BUSY[0]; COPY_DONE[1]; CORE_RELEASED[2]; REJECTED[3] | Firmware boot state |
| BLK-ctrl | VERSION | 0x00 | 32 | RO | 0x00020000 | MINOR[15:0]; MAJOR[31:16] | Register-map version 2.0 [A1] |
| BLK-ctrl | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; SOFT_RESET[1]; CTX1_EN[2] | Core enable, soft reset and second context enable |
| BLK-ctrl | STATUS | 0x08 | 32 | RO | 0x1 | IDLE[0]; BUSY0[1]; BUSY1[2]; FW_OK[3] | Core and per-context state |
| BLK-ctrl | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | DONE0[0]; ERR0[1]; DONE1[2]; ERR1[3] | Interrupt causes per context |
| BLK-ctrl | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | DONE0[0]; ERR0[1]; DONE1[2]; ERR1[3] | Interrupt enables per context |
| BLK-ctrl | RING0_BASE_LO | 0x14 | 32 | RW | 0x0 | ADDR[31:6] | Context 0 descriptor ring base, low bits |
| BLK-ctrl | RING0_BASE_HI | 0x18 | 32 | RW | 0x0 | ADDR[7:0] | Context 0 descriptor ring base, bits 39 to 32 |
| BLK-ctrl | RING0_SIZE | 0x1C | 32 | RW | 0x0 | ENTRIES[15:0] | Context 0 ring entries |
| BLK-ctrl | RING0_HEAD | 0x20 | 32 | RO | 0x0 | HEAD[15:0] | Context 0: index of the next descriptor the control core will fetch; the driver may reuse every slot before it |
| BLK-ctrl | RING0_DONE | 0x24 | 32 | RO | 0x0 | INDEX[15:0]; SEQ[31:16] | Context 0: last completed descriptor and a wrapping completion count |
| BLK-ctrl | RING1_BASE_LO | 0x28 | 32 | RW | 0x0 | ADDR[31:6] | Context 1 descriptor ring base, low bits |
| BLK-ctrl | RING1_BASE_HI | 0x2C | 32 | RW | 0x0 | ADDR[7:0] | Context 1 descriptor ring base, bits 39 to 32 |
| BLK-ctrl | RING1_SIZE | 0x30 | 32 | RW | 0x0 | ENTRIES[15:0] | Context 1 ring entries |
| BLK-ctrl | RING1_HEAD | 0x34 | 32 | RO | 0x0 | HEAD[15:0] | Context 1: index of the next descriptor the control core will fetch |
| BLK-ctrl | RING1_DONE | 0x38 | 32 | RO | 0x0 | INDEX[15:0]; SEQ[31:16] | Context 1: last completed descriptor and a wrapping completion count |
| BLK-ctrl | ERR_CAUSE | 0x3C | 32 | RO | 0x0 | CTX[0]; CODE[7:4]; DESC_INDEX[31:16] | Last error: context, cause and descriptor |
| BLK-ctrl | CORE_ID | 0x40 | 32 | RO | 0x0 | ID[1:0] | This core's number from the core-number strap (four-core configuration) |
| BLK-ctrl | CORE_COUNT | 0x44 | 32 | RO | 0x1 | COUNT[2:0] | Cores in the cluster, an integration parameter from one to four; the driver reads it |
| BLK-ctrl | EVT_STATUS | 0x48 | 32 | RO | 0x0 | ARRIVED[3:0] | Cluster events arrived and not yet consumed by EVT.WAIT |
| BLK-dma | WIN0_BASE | 0x00 | 64 | RW | 0x0 | BASE[39:12] | Context 0 memory window base; host writes ignored while WIN_LOCK is set |
| BLK-dma | WIN0_LIMIT | 0x08 | 64 | RW | 0x0 | LIMIT[39:12] | Context 0 memory window limit; host writes ignored while WIN_LOCK is set |
| BLK-dma | WIN1_BASE | 0x10 | 64 | RW | 0x0 | BASE[39:12] | Context 1 memory window base; host writes ignored while WIN_LOCK is set |
| BLK-dma | WIN1_LIMIT | 0x18 | 64 | RW | 0x0 | LIMIT[39:12] | Context 1 memory window limit; host writes ignored while WIN_LOCK is set |
| BLK-dma | WIN_LOCK | 0x20 | 32 | RW1S | 0x0 | LOCK[0] | Set by the host after it writes both windows; from then on only the control-core firmware changes them; only a reset clears it |
| BLK-dma | AXI_CFG | 0x24 | 32 | RW | 0x00001020 | MAX_OUTSTANDING[5:0]; BURST_LEN[15:8]; QOS0[19:16]; QOS1[23:20] | AXI4 outstanding reads, burst length and QoS per manager |
| BLK-debug | CNT_CTRL | 0x00 | 32 | RW | 0x0 | ENABLE[0]; FREEZE[1] | Counter enable and freeze |
| BLK-debug | SNAP | 0x04 | 32 | WO | 0x0 | TAKE[0] | Copy all eight live counters into the snapshot registers in one clk_core cycle; PERF.SNAP does the same |
| BLK-debug | CNT_CLEAR | 0x08 | 32 | WO | 0x0 | CLEAR[0] | Clear the live counters |
| BLK-debug | SNAP_SEQ | 0x0C | 32 | RO | 0x0 | SEQ[31:0] | Snapshots taken; a reader checks it is unchanged across its reads |
| BLK-debug | CTX0_CYCLES | 0x10 | 64 | RO | 0x0 | COUNT[63:0] | Context 0 busy cycles at the last snapshot |
| BLK-debug | CTX0_MACS | 0x18 | 64 | RO | 0x0 | COUNT[63:0] | Context 0 MAC operations at the last snapshot |
| BLK-debug | CTX0_STALLS | 0x20 | 64 | RO | 0x0 | COUNT[63:0] | Context 0 stall cycles at the last snapshot |
| BLK-debug | CTX0_BYTES | 0x28 | 64 | RO | 0x0 | COUNT[63:0] | Context 0 bytes moved at the last snapshot |
| BLK-debug | CTX1_CYCLES | 0x30 | 64 | RO | 0x0 | COUNT[63:0] | Context 1 busy cycles at the last snapshot |
| BLK-debug | CTX1_MACS | 0x38 | 64 | RO | 0x0 | COUNT[63:0] | Context 1 MAC operations at the last snapshot |
| BLK-debug | CTX1_STALLS | 0x40 | 64 | RO | 0x0 | COUNT[63:0] | Context 1 stall cycles at the last snapshot |
| BLK-debug | CTX1_BYTES | 0x48 | 64 | RO | 0x0 | COUNT[63:0] | Context 1 bytes moved at the last snapshot |
| BLK-pilot-io | ID | 0x00 | 8 | RO | 0x4B | ID[7:0] | Pilot identification byte |
| BLK-pilot-io | CFG | 0x01 | 8 | RW | 0x0 | MODE_W4[0]; RELU[1]; NL_SEL[2] | INT4-weight mode, ReLU clamp, non-GEMM operator (0 softmax, 1 RMSNorm) |
| BLK-pilot-io | REQ_MULT | 0x02 | 16 | RW | 0x4000 | MULT[15:0] | Requantisation multiplier |
| BLK-pilot-io | REQ_SHIFT | 0x04 | 8 | RW | 0x0 | SHIFT[4:0] | Requantisation right shift |
| BLK-pilot-io | STATUS | 0x05 | 8 | RO | 0x1 | IDLE[0]; BUSY[1]; ERR[2] | Pilot state |
| BLK-pilot-io | ACC_SEL | 0x06 | 8 | RW | 0x0 | PE[3:0] | PE whose accumulator ACC_DATA returns |
| BLK-pilot-io | NL_LEN | 0x07 | 8 | RW | 0x10 | LEN[4:0] | Elements per row for PILOT.NL, 1 to 16 |
| BLK-pilot-io | ACC_DATA | 0x08 | 32 | RO | 0x0 | ACC[23:0] | 24-bit accumulator of the selected PE |
| BLK-pilot-io | CYCLES | 0x0C | 32 | RC | 0x0 | COUNT[31:0] | Cycles of the last run |
| BLK-pilot-io | NL_PARAM | 0x10 | 16 | RW | 0x334 | SM_FRAC[2:0]; GAMMA_FRAC[5:3]; OUT_FRAC[8:6]; EPS[15:9] | Softmax logit fraction bits, RMSNorm gain and output fraction bits and epsilon, as `softmax_i8` and `rmsnorm_i8` take them; RMSNorm gains stream in ahead of each row |

## 3. Generated files

`regmap.py` (register-map skill) checks this table and writes one SystemRDL `addrmap` per block to `rtl/regs/<block>.rdl`; regenerate after every change instead of editing the RDL. AXI_CFG resets to 32 outstanding reads and 16-beat bursts [A2]. NL_PARAM resets to the golden functions' defaults: 4 logit fraction bits, 6 gain fraction bits, 4 output fraction bits and an epsilon of 1 [A3].

## 4. Firmware view

- **Boot after Off.**
  1. The root of trust writes FW_BASE and FW_LEN, verifies the image, and sets FW_AUTH.
  2. The driver writes FW_BOOT.GO and polls FW_STATUS.CORE_RELEASED.
  3. The firmware then reads CORE_ID and CORE_COUNT, and sets up the rings with the driver.
- **Job submission.**
  1. The driver writes descriptors, then the context's RINGn_DOORBELL in BLK-pmu.
  2. It reads RINGn_HEAD to reclaim slots, and RINGn_DONE in its interrupt handler.
  3. A doorbell written in Retention wakes the core; WAKE_STATUS says which.
- **Isolation.** The host writes WIN0 and WIN1, then sets WIN_LOCK. From then on only the firmware moves the windows (REQ-SEC-002).
- **Profiling.** PERF.SNAP or SNAP freezes the counters; SNAP_SEQ shows that no snapshot happened during a read.

## 5. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| compiler-engineer | registers | 2026-12-17 | Reviewed for the driver, runtime and firmware: ring heads and completions, doorbells in the always-on block, window lock, firmware boot handshake with secure-only registers, core number and count, cluster events, 64-bit counter snapshots, pilot non-GEMM parameters matching the golden functions |
| rtl-designer | registers | 2026-12-17 | Offsets aligned, no overlaps, fields inside their widths; every register maps to a sub-block of CLIENTNPUIP-AP-MICROARCH-SPEC |

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): 32-bit AXI4-Lite control port, 40-bit AXI4 addresses, APB4 debug port, SPI pilot port.
- [S2] Accellera SystemRDL 2.0 standard, https://www.accellera.org/downloads/standards/systemrdl.

## Assumptions

- [A1] The version register is 2.0 after this rework (1.0 was version 0.1 of this map) and changes with every ECO that touches the map.
- [A2] Reset AXI settings of 32 outstanding reads and 16-beat bursts cover 64 GB/s at a few hundred nanoseconds of memory latency; S6 tunes them against the licensee fabric.
- [A3] The defaults of `npu_golden.softmax.softmax_i8` (`frac_bits=4`) and `npu_golden.norm.rmsnorm_i8` (`gamma_frac_bits=6`, `out_frac_bits=4`, `eps=1`) in `model/npu_golden/`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 40 registers on five blocks from the ISA and the micro-architecture |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: doorbells, power and secure-only firmware registers (FW_BASE, FW_LEN, FW_AUTH, FW_BOOT, FW_STATUS) in BLK-pmu's always-on front end; ring HEAD and DONE per context; WIN_LOCK; CORE_ID, CORE_COUNT and EVT_STATUS; 64-bit counter snapshots with SNAP and SNAP_SEQ instead of clear-on-read halves; pilot NL_LEN and NL_PARAM; Sign-off table |
