# Register map: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-REGISTER-MAP | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Inputs:** SMARTCAMERASOC-AP-ISA (the NPU programming model), SMARTCAMERASOC-AP-MICROARCH-SPEC (register ports), SMARTCAMERASOC-PR-SRS
**Generated:** `rtl/regs/<block>.rdl` by `regmap.py`; never edit them by hand

## 1. Conventions

- Offsets are relative to each block's base address, assigned by the interconnect's address map in S6. The NPU registers sit on its AXI4-Lite port; every other block's registers on the APB bus at `clk_apb` (SMARTCAMERASOC-AP-MICROARCH-SPEC).
- Access: `RO` read only, `RW` read-write, `WO` write only, `RW1C` hardware sets and software writes a one to clear, `RC` cleared on read. Bits not listed are reserved and read as zero.
- Interrupt causes are `RW1C` bits with a matching enable register.
- The NPU blocks other than `BLK-npu-ctrl`, the application core and the debug block have no memory-mapped registers: the NPU engines take their configuration from descriptors (SMARTCAMERASOC-AP-ISA), the core has its own CSRs, and the debug block is reached through JTAG. The pilot slice has no register bus: its SPI commands replace registers (SMARTCAMERASOC-AP-ISA, opcodes 0x80 to 0x84).

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-npu-ctrl | VERSION | 0x00 | 32 | RO | 0x01000000 | FMT_MAJOR[31:24]; FMT_MINOR[23:16]; UCODE[15:0] | Descriptor-format version 1.0 and vector-unit microcode version; the runtime checks it before loading a model |
| BLK-npu-ctrl | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; SOFT_RESET[1]; QOS[5:4] | NPU enable, soft reset, DMA QoS class |
| BLK-npu-ctrl | STATUS | 0x08 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; QUEUE_DEPTH[11:8] | Engine state and pending descriptors |
| BLK-npu-ctrl | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | DONE[0]; ERROR[1]; VERSION_MISMATCH[2] | Interrupt causes |
| BLK-npu-ctrl | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | DONE[0]; ERROR[1]; VERSION_MISMATCH[2] | Interrupt enables |
| BLK-npu-ctrl | JOB_ADDR | 0x18 | 64 | RW | 0x0 | ADDR[39:0] | DRAM address of the job's first descriptor |
| BLK-npu-ctrl | JOB_LEN | 0x20 | 32 | RW | 0x0 | DESCRIPTORS[19:0] | Number of descriptors in the job |
| BLK-npu-ctrl | DOORBELL | 0x24 | 32 | WO | 0x0 | GO[0] | Starts the job |
| BLK-npu-ctrl | JOB_ID | 0x28 | 32 | RO | 0x0 | ID[15:0] | ID of the last completed job (from its IRQ descriptor) |
| BLK-npu-ctrl | ERR_INFO | 0x2C | 32 | RO | 0x0 | CODE[7:0]; DESC_INDEX[27:8] | Error code and the index of the failing descriptor |
| BLK-npu-ctrl | PERF_CYCLES | 0x30 | 32 | RC | 0x0 | CYCLES[31:0] | Busy cycles of the last job |
| BLK-npu-ctrl | PERF_STALLS | 0x34 | 32 | RC | 0x0 | DMA_STALLS[31:0] | Cycles the compute queue waited for the DMA |
| BLK-isp | ID | 0x00 | 32 | RO | 0x15000100 | BLOCK[31:16]; REV[15:0] | Block identifier and revision |
| BLK-isp | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; HDR[1]; TNR[2]; NPU_SCALER[3] | Pipeline enables |
| BLK-isp | FRAME_SIZE | 0x08 | 32 | RW | 0x05F00A80 | WIDTH[11:0]; HEIGHT[27:16] | Input frame size, reset 2688 x 1520 |
| BLK-isp | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | FRAME_DONE[0]; STATS_READY[1]; OVERFLOW[2] | Interrupt causes |
| BLK-isp | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | FRAME_DONE[0]; STATS_READY[1]; OVERFLOW[2] | Interrupt enables |
| BLK-isp | REF_ADDR | 0x18 | 64 | RW | 0x0 | ADDR[39:0] | 3D noise-reduction reference frame |
| BLK-isp | OUT_ADDR | 0x20 | 64 | RW | 0x0 | ADDR[39:0] | YUV 4:2:0 output frame |
| BLK-isp | NPU_ADDR | 0x28 | 64 | RW | 0x0 | ADDR[39:0] | 640 x 640 NPU input frame |
| BLK-venc | ID | 0x00 | 32 | RO | 0x0E000100 | BLOCK[31:16]; REV[15:0] | Block identifier and revision |
| BLK-venc | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; CODEC[2:1]; JPEG[3]; VBR[4] | Codec select (H.265, H.264), JPEG snapshot, rate-control mode |
| BLK-venc | BITRATE | 0x08 | 32 | RW | 0x3E80 | KBPS[15:0] | Main-stream bitrate, reset 16,000 kbit/s |
| BLK-venc | QP_RANGE | 0x0C | 32 | RW | 0x3304 | QP_MIN[5:0]; QP_MAX[13:8] | Quantiser limits, reset 4 to 51 |
| BLK-venc | IRQ_STATUS | 0x10 | 32 | RW1C | 0x0 | FRAME_DONE[0]; BUF_FULL[1] | Interrupt causes |
| BLK-venc | IRQ_ENABLE | 0x14 | 32 | RW | 0x0 | FRAME_DONE[0]; BUF_FULL[1] | Interrupt enables |
| BLK-venc | SRC_ADDR | 0x18 | 64 | RW | 0x0 | ADDR[39:0] | Source frame |
| BLK-venc | BS_ADDR | 0x20 | 64 | RW | 0x0 | ADDR[39:0] | Bitstream buffer |
| BLK-csi-rx | CTRL | 0x00 | 32 | RW | 0x6 | ENABLE[0]; LANES[2:1]; HDR_VC[3] | Receiver enable, lane count (3 = four lanes), HDR virtual channels |
| BLK-csi-rx | STATUS | 0x04 | 32 | RO | 0x0 | LANE_LOCK[3:0]; ECC_ERR[4]; CRC_ERR[5] | Lane lock and packet errors |
| BLK-csi-rx | ERR_COUNT | 0x08 | 32 | RC | 0x0 | COUNT[15:0] | Packet errors since the last read |
| BLK-ddr | CTRL | 0x00 | 32 | RW | 0x0 | INIT[0]; SELF_REFRESH[1]; POWER_DOWN[2] | Initialisation and low-power requests |
| BLK-ddr | TIMING | 0x04 | 32 | RW | 0x000D0D0D | TRCD[4:0]; TRP[12:8]; TCL[20:16] | Core timings in DRAM clocks, reset 13-13-13 |
| BLK-ddr | STATUS | 0x08 | 32 | RO | 0x0 | INIT_DONE[0]; IN_SELF_REFRESH[1] | Controller state |
| BLK-ddr | BW_COUNT | 0x0C | 32 | RC | 0x0 | KBYTES[31:0] | Kilobytes transferred since the last read, for the REQ-MEM-003 measurement |
| BLK-noc | QOS_ISP | 0x00 | 32 | RW | 0xF | PRIO[3:0] | ISP priority |
| BLK-noc | QOS_VENC | 0x04 | 32 | RW | 0xE | PRIO[3:0] | Encoder priority |
| BLK-noc | QOS_NPU | 0x08 | 32 | RW | 0x8 | PRIO[3:0] | NPU priority |
| BLK-noc | QOS_CPU | 0x0C | 32 | RW | 0xA | PRIO[3:0] | CPU priority |
| BLK-noc | ERR_STATUS | 0x10 | 32 | RW1C | 0x0 | DECODE_ERR[0]; SLAVE_ERR[1] | Bus errors |
| BLK-periph | ID | 0x00 | 32 | RO | 0x0F000100 | BLOCK[31:16]; REV[15:0] | Block identifier and revision |
| BLK-periph | CLK_EN | 0x04 | 32 | RW | 0x0 | ETH[0]; USB[1]; SDIO[2]; SD[3]; QSPI[4]; AUDIO[5]; LOWSPEED[6] | Peripheral clock enables |
| BLK-periph | IRQ_STATUS | 0x08 | 32 | RW1C | 0x0 | ETH[0]; USB[1]; SDIO[2]; SD[3]; QSPI[4]; AUDIO[5]; GPIO[6] | Summary interrupt causes |
| BLK-periph | IRQ_ENABLE | 0x0C | 32 | RW | 0x0 | ETH[0]; USB[1]; SDIO[2]; SD[3]; QSPI[4]; AUDIO[5]; GPIO[6] | Summary interrupt enables |
| BLK-sec | CTRL | 0x00 | 32 | RW | 0x0 | AES_START[0]; SHA_START[1]; KEY_SEL[5:4] | Crypto start and key-slot select |
| BLK-sec | STATUS | 0x04 | 32 | RO | 0x0 | BUSY[0]; DONE[1]; TRNG_READY[2]; HEALTH_FAIL[3] | Crypto and TRNG state |
| BLK-sec | TRNG_DATA | 0x08 | 32 | RC | 0x0 | DATA[31:0] | Random word |
| BLK-sec | ROLLBACK | 0x0C | 32 | RO | 0x0 | COUNTER[7:0] | Anti-rollback counter read from OTP |
| BLK-sec | DBG_LOCK | 0x10 | 32 | RO | 0x1 | LOCKED[0]; UNLOCKED_BY_TOKEN[1] | Debug-lock state (REQ-SEC-006) |
| BLK-aon | WAKE_EN | 0x00 | 32 | RW | 0x0 | GPIO[5:0]; RTC[8]; WIFI[9] | Wake-source enables |
| BLK-aon | WAKE_STATUS | 0x04 | 32 | RW1C | 0x0 | GPIO[5:0]; RTC[8]; WIFI[9] | Wake causes |
| BLK-aon | PWR_CTRL | 0x08 | 32 | RW | 0x0 | TARGET_STATE[1:0]; GO[4] | Requested power state (0 Active, 1 Idle, 2 Standby, 3 Off) |
| BLK-aon | PWR_STATUS | 0x0C | 32 | RO | 0x0 | STATE[1:0]; PGOOD[4] | Current power state and PMIC power-good |
| BLK-aon | RTC_COUNT | 0x10 | 32 | RO | 0x0 | SECONDS[31:0] | Real-time clock |
| BLK-aon | RTC_ALARM | 0x14 | 32 | RW | 0x0 | SECONDS[31:0] | Alarm time |
| BLK-clkrst | PLL_CTRL | 0x00 | 32 | RW | 0x0 | PLL_EN[4:0]; BYPASS[12:8] | PLL enables and bypass |
| BLK-clkrst | PLL_STATUS | 0x04 | 32 | RO | 0x0 | LOCK[4:0] | PLL lock |
| BLK-clkrst | CLK_GATE | 0x08 | 32 | RW | 0x0 | NPU[0]; ISP[1]; VENC[2]; CSI[3] | Media and NPU clock gates (1 = running) |
| BLK-clkrst | RST_CTRL | 0x0C | 32 | RW | 0x0 | NPU[0]; MEDIA[1]; PERIPH[2] | Software resets |

## 3. Review with the ISA

Every NPU command is issued through these registers: the runtime writes `JOB_ADDR` and `JOB_LEN` and rings `DOORBELL`; `HDR` descriptors are checked against `VERSION`; `IRQ` descriptors set `IRQ_STATUS.DONE` and `JOB_ID`; errors report `ERR_INFO`. Register counts by block, from the table above: 12 for BLK-npu-ctrl, 8 for BLK-isp, 8 for BLK-venc, 3 for BLK-csi-rx, 4 for BLK-ddr, 5 for BLK-noc, 4 for BLK-periph (whose controllers keep their own register files behind it), 5 for BLK-sec, 6 for BLK-aon and 4 for BLK-clkrst, 59 in all.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): 2688 x 1520 frames (REQ-PERF-007), 16 Mbit/s bitrate (REQ-PERF-011), DDR3L-1866 (REQ-MEM-002), debug lock (REQ-SEC-006), six always-on wake GPIOs (SMARTCAMERASOC-PR-INTERFACES).

## Assumptions

- [A1] 40-bit physical addresses, matching the application core's AXI port (SMARTCAMERASOC-PR-INTERFACES); DDR3L-1866 CL13 core timings as reset values, to be set by the boot firmware from the DRAM die's datasheet [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 59 registers on 10 blocks |
