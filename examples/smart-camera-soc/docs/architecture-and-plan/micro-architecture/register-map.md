# Register map: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-REGISTER-MAP | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** SMARTCAMERASOC-AP-ISA (the NPU programming model), SMARTCAMERASOC-AP-MICROARCH-SPEC (register ports), SMARTCAMERASOC-AP-POWER-INTENT (sequences), SMARTCAMERASOC-PR-SRS
**Generated:** `rtl/regs/<block>.rdl` by `regmap.py`; never edit them by hand

## 1. Conventions

- Offsets are relative to each block's base address, assigned by the interconnect's address map in S6. The NPU registers sit on its AXI4-Lite port; every other block's registers on the APB bus at `clk_apb` (SMARTCAMERASOC-AP-MICROARCH-SPEC).
- Access: `RO` read only, `RW` read-write, `WO` write only, `RW1C` hardware sets and software writes a one to clear, `RC` cleared on read. Bits not listed are reserved and read as zero.
- Interrupt causes are `RW1C` bits with a matching enable register; every block with an interrupt output has both, except BLK-periph, whose 8 lines come straight from its controllers and are masked in their own register files.
- **Addresses.** Every DMA address register is 32 bits: the DRAM sits at 0x80000000 inside the 4 GiB that the NPU's 32-bit AXI port addresses, and every other DMA manager uses the same window (SMARTCAMERASOC-AP-ISA) [A1].
- The NPU blocks other than `BLK-npu-ctrl`, the application core, the debug block, the DDR3L IO ring and the pilot's `BLK-pilot-io` have no memory-mapped registers: the NPU engines take their configuration from descriptors (SMARTCAMERASOC-AP-ISA), the core has its own CSRs, the debug block is reached through JTAG, the IO ring takes its codes from `BLK-ddr`'s `PHY_CFG`, and the pilot's SPI commands replace registers (SMARTCAMERASOC-AP-ISA, opcodes 0x80 to 0x84).

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-npu-ctrl | VERSION | 0x00 | 32 | RO | 0x02000000 | FMT_MAJOR[31:24]; FMT_MINOR[23:16]; UCODE[15:0] | Descriptor-format version 2.0 and the loaded vector-unit microcode version; the runtime checks it before loading a model and HDR descriptors are checked against it |
| BLK-npu-ctrl | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; SOFT_RESET[1]; QOS[5:4] | NPU enable, soft reset, DMA QoS class |
| BLK-npu-ctrl | STATUS | 0x08 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; QUEUE_DEPTH[11:8] | Engine state and pending descriptors |
| BLK-npu-ctrl | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | DONE[0]; ERROR[1]; VERSION_MISMATCH[2]; BUS_ERROR[3] | Interrupt causes |
| BLK-npu-ctrl | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | DONE[0]; ERROR[1]; VERSION_MISMATCH[2]; BUS_ERROR[3] | Interrupt enables |
| BLK-npu-ctrl | JOB_ADDR | 0x18 | 32 | RW | 0x0 | ADDR[31:0] | DRAM address of the job's first descriptor, 32 bits like the NPU's AXI port |
| BLK-npu-ctrl | JOB_LEN | 0x1C | 32 | RW | 0x0 | DESCRIPTORS[19:0] | Number of descriptors in the job |
| BLK-npu-ctrl | DOORBELL | 0x20 | 32 | WO | 0x0 | GO[0] | Starts the job |
| BLK-npu-ctrl | JOB_ID | 0x24 | 32 | RO | 0x0 | ID[15:0] | ID of the last completed job (from its IRQ descriptor) |
| BLK-npu-ctrl | ERR_INFO | 0x28 | 32 | RO | 0x0 | CODE[7:0]; DESC_INDEX[27:8] | Error code and the index of the failing descriptor |
| BLK-npu-ctrl | ERR_ADDR | 0x2C | 32 | RO | 0x0 | ADDR[31:0] | Address of the AXI transfer that returned an error |
| BLK-npu-ctrl | PERF_CYCLES | 0x30 | 32 | RC | 0x0 | CYCLES[31:0] | Busy cycles of the last job |
| BLK-npu-ctrl | PERF_STALLS | 0x34 | 32 | RC | 0x0 | DMA_STALLS[31:0] | Cycles the compute queue waited for the DMA |
| BLK-isp | ID | 0x00 | 32 | RO | 0x15000100 | BLOCK[31:16]; REV[15:0] | Block identifier and revision |
| BLK-isp | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; HDR[1]; TNR[2]; NPU_OUT[3]; SUB_OUT[4]; STATS[5] | Pipeline enables: HDR merge, noise reduction, the scaler's NPU and sub-stream outputs, 3A statistics |
| BLK-isp | FRAME_SIZE | 0x08 | 32 | RW | 0x05F00A80 | WIDTH[11:0]; HEIGHT[27:16] | Input frame size, reset 2688 x 1520 [S1] |
| BLK-isp | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | FRAME_DONE[0]; STATS_READY[1]; OVERFLOW[2]; NPU_DONE[3] | Interrupt causes; NPU_DONE when the 640 x 640 frame is in DRAM, the NPU job's trigger |
| BLK-isp | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | FRAME_DONE[0]; STATS_READY[1]; OVERFLOW[2]; NPU_DONE[3] | Interrupt enables |
| BLK-isp | REF_ADDR | 0x14 | 32 | RW | 0x0 | ADDR[31:0] | Previous main output frame, read as the 3D noise-reduction reference (ADR-0009) |
| BLK-isp | OUT_ADDR | 0x18 | 32 | RW | 0x0 | ADDR[31:0] | Main YUV 4:2:0 output frame |
| BLK-isp | SUB_ADDR | 0x1C | 32 | RW | 0x0 | ADDR[31:0] | Sub-stream YUV 4:2:0 output frame |
| BLK-isp | SUB_SIZE | 0x20 | 32 | RW | 0x01680280 | WIDTH[11:0]; HEIGHT[27:16] | Sub-stream size, reset 640 x 360 [S1] |
| BLK-isp | NPU_ADDR | 0x24 | 32 | RW | 0x0 | ADDR[31:0] | RGB NPU input frame |
| BLK-isp | NPU_SIZE | 0x28 | 32 | RW | 0x02800280 | WIDTH[11:0]; HEIGHT[27:16] | NPU input size, reset 640 x 640 [S1] |
| BLK-isp | STATS_ADDR | 0x2C | 32 | RW | 0x0 | ADDR[31:0] | 3A statistics buffer, written once per frame |
| BLK-isp | STATS_CFG | 0x30 | 32 | RW | 0x00030F0F | AE_ZONES_X[4:0]; AE_ZONES_Y[12:8]; AWB_EN[16]; AF_EN[17] | Auto-exposure grid (reset 15 x 15 zones) and white-balance and focus statistics enables [A2] |
| BLK-venc | ID | 0x00 | 32 | RO | 0x0E000100 | BLOCK[31:16]; REV[15:0] | Block identifier and revision |
| BLK-venc | CTRL | 0x04 | 32 | RW | 0x0 | ENABLE[0]; CODEC[2:1]; JPEG_GO[3]; VBR[4]; SUB_EN[5]; SUB_CODEC[7:6] | Main-stream codec (H.265, H.264), JPEG snapshot start, rate-control mode, sub-stream enable and codec |
| BLK-venc | BITRATE | 0x08 | 32 | RW | 0x3E80 | KBPS[15:0] | Main-stream bitrate, reset 16,000 kbit/s [S1] |
| BLK-venc | QP_RANGE | 0x0C | 32 | RW | 0x3304 | QP_MIN[5:0]; QP_MAX[13:8] | Quantiser limits, reset 4 to 51 |
| BLK-venc | IRQ_STATUS | 0x10 | 32 | RW1C | 0x0 | FRAME_DONE[0]; BUF_FULL[1]; SUB_DONE[2]; JPEG_DONE[3] | Interrupt causes |
| BLK-venc | IRQ_ENABLE | 0x14 | 32 | RW | 0x0 | FRAME_DONE[0]; BUF_FULL[1]; SUB_DONE[2]; JPEG_DONE[3] | Interrupt enables |
| BLK-venc | SRC_ADDR | 0x18 | 32 | RW | 0x0 | ADDR[31:0] | Main-stream source frame |
| BLK-venc | REF_ADDR | 0x1C | 32 | RW | 0x0 | ADDR[31:0] | Main-stream reference frame (read) |
| BLK-venc | RECON_ADDR | 0x20 | 32 | RW | 0x0 | ADDR[31:0] | Main-stream reconstructed frame (written, the next frame's reference) |
| BLK-venc | BS_ADDR | 0x24 | 32 | RW | 0x0 | ADDR[31:0] | Main-stream bitstream buffer |
| BLK-venc | BS_SIZE | 0x28 | 32 | RW | 0x0 | BYTES[23:0] | Main-stream bitstream buffer size |
| BLK-venc | BS_LEVEL | 0x2C | 32 | RO | 0x0 | BYTES[23:0] | Bytes of the last encoded main-stream frame |
| BLK-venc | SUB_BITRATE | 0x30 | 32 | RW | 0x0 | KBPS[15:0] | Sub-stream bitrate, set by the driver |
| BLK-venc | SUB_SRC_ADDR | 0x34 | 32 | RW | 0x0 | ADDR[31:0] | Sub-stream source frame (the ISP's sub-stream output) |
| BLK-venc | SUB_REF_ADDR | 0x38 | 32 | RW | 0x0 | ADDR[31:0] | Sub-stream reference frame |
| BLK-venc | SUB_RECON_ADDR | 0x3C | 32 | RW | 0x0 | ADDR[31:0] | Sub-stream reconstructed frame |
| BLK-venc | SUB_BS_ADDR | 0x40 | 32 | RW | 0x0 | ADDR[31:0] | Sub-stream bitstream buffer |
| BLK-venc | JPEG_SRC_ADDR | 0x44 | 32 | RW | 0x0 | ADDR[31:0] | Snapshot source frame |
| BLK-venc | JPEG_BS_ADDR | 0x48 | 32 | RW | 0x0 | ADDR[31:0] | Snapshot output buffer |
| BLK-venc | JPEG_QUALITY | 0x4C | 32 | RW | 0x0 | QUALITY[6:0] | JPEG quality factor, set by the driver |
| BLK-csi-rx | CTRL | 0x00 | 32 | RW | 0x6 | ENABLE[0]; LANES[2:1]; HDR_VC[3] | Receiver enable, lane count (3 = four lanes), HDR virtual channels |
| BLK-csi-rx | STATUS | 0x04 | 32 | RO | 0x0 | LANE_LOCK[3:0]; ECC_ERR[4]; CRC_ERR[5] | Lane lock and packet errors |
| BLK-csi-rx | ERR_COUNT | 0x08 | 32 | RC | 0x0 | COUNT[15:0] | Packet errors since the last read |
| BLK-csi-rx | IRQ_STATUS | 0x0C | 32 | RW1C | 0x0 | FRAME_START[0]; ECC_ERR[1]; CRC_ERR[2] | Interrupt causes |
| BLK-csi-rx | IRQ_ENABLE | 0x10 | 32 | RW | 0x0 | FRAME_START[0]; ECC_ERR[1]; CRC_ERR[2] | Interrupt enables |
| BLK-ddr | CTRL | 0x00 | 32 | RW | 0x0 | INIT[0]; SELF_REFRESH[1]; POWER_DOWN[2]; ZQ_CAL[3] | Initialisation, self-refresh and power-down requests, ZQ calibration |
| BLK-ddr | TIMING | 0x04 | 32 | RW | 0x000D0D0D | TRCD[4:0]; TRP[12:8]; TCL[20:16] | Core timings in DRAM clocks, reset 13-13-13 [A3] |
| BLK-ddr | STATUS | 0x08 | 32 | RO | 0x0 | INIT_DONE[0]; IN_SELF_REFRESH[1]; ZQ_DONE[2] | Controller state; the power sequencer waits for IN_SELF_REFRESH before it latches the IO retention |
| BLK-ddr | BW_COUNT | 0x0C | 32 | RC | 0x0 | KBYTES[31:0] | Kilobytes transferred since the last read, for the REQ-MEM-003 measurement |
| BLK-ddr | IRQ_STATUS | 0x10 | 32 | RW1C | 0x0 | INIT_DONE[0]; SR_EXIT[1]; ERROR[2] | Interrupt causes |
| BLK-ddr | IRQ_ENABLE | 0x14 | 32 | RW | 0x0 | INIT_DONE[0]; SR_EXIT[1]; ERROR[2] | Interrupt enables |
| BLK-ddr | PHY_CFG | 0x18 | 32 | RW | 0x0 | DRIVE[3:0]; ODT[7:4]; ZQ_CODE[15:8] | Drive strength, termination and ZQ codes sent to the IO ring of BLK-ddr-io; saved to the always-on SRAM before Standby |
| BLK-noc | QOS_ISP | 0x00 | 32 | RW | 0xF | PRIO[3:0] | ISP priority |
| BLK-noc | QOS_VENC | 0x04 | 32 | RW | 0xE | PRIO[3:0] | Encoder priority |
| BLK-noc | QOS_NPU | 0x08 | 32 | RW | 0x8 | PRIO[3:0] | NPU priority |
| BLK-noc | QOS_CPU | 0x0C | 32 | RW | 0xA | PRIO[3:0] | CPU priority |
| BLK-noc | QOS_PERIPH | 0x10 | 32 | RW | 0x6 | PRIO[3:0] | Peripheral-DMA priority |
| BLK-noc | QOS_SEC | 0x14 | 32 | RW | 0x6 | PRIO[3:0] | Security-DMA priority |
| BLK-noc | ERR_STATUS | 0x18 | 32 | RW1C | 0x0 | DECODE_ERR[0]; SLAVE_ERR[1] | Bus errors, the interconnect's interrupt causes |
| BLK-noc | ERR_ENABLE | 0x1C | 32 | RW | 0x0 | DECODE_ERR[0]; SLAVE_ERR[1] | Bus-error interrupt enables |
| BLK-noc | ERR_ADDR | 0x20 | 32 | RO | 0x0 | ADDR[31:0] | Address of the first failing transfer since ERR_STATUS was cleared |
| BLK-noc | ERR_MGR | 0x24 | 32 | RO | 0x0 | MANAGER[2:0] | Manager port of that transfer (0 NPU, 1 ISP, 2 encoder, 3 CPU, 4 peripheral DMA, 5 security DMA) |
| BLK-periph | ID | 0x00 | 32 | RO | 0x0F000100 | BLOCK[31:16]; REV[15:0] | Block identifier and revision |
| BLK-periph | CLK_EN | 0x04 | 32 | RW | 0x0 | ETH[0]; USB[1]; SDIO[2]; SD[3]; QSPI[4]; AUDIO[5]; LOWSPEED[6] | Peripheral clock enables |
| BLK-periph | IRQ_STATUS | 0x08 | 32 | RO | 0x0 | ETH[0]; USB[1]; SDIO[2]; SD[3]; QSPI[4]; AUDIO[5]; LOWSPEED[6]; GPIO[7] | Levels of the 8 interrupt lines, each cleared in its controller's own register file |
| BLK-sec | CTRL | 0x00 | 32 | RW | 0x0 | AES_START[0]; SHA_START[1]; KEY_SEL[5:4]; AES_MODE[9:8]; AES_256[10]; DMA_EN[12] | Crypto start, key slot (0 to 2 OTP keys, 3 the KEY registers), AES mode (ECB, CBC, CTR), key length, data from the security DMA instead of the data registers |
| BLK-sec | STATUS | 0x04 | 32 | RO | 0x0 | BUSY[0]; DONE[1]; TRNG_READY[2]; HEALTH_FAIL[3]; OTP_BUSY[4]; OTP_ERR[5]; PKE_BUSY[6] | Crypto, TRNG, OTP and public-key engine state |
| BLK-sec | TRNG_DATA | 0x08 | 32 | RC | 0x0 | DATA[31:0] | Random word |
| BLK-sec | ROLLBACK | 0x0C | 32 | RO | 0x0 | COUNTER[7:0] | Anti-rollback counter read from OTP |
| BLK-sec | DBG_LOCK | 0x10 | 32 | RO | 0x1 | LOCKED[0]; UNLOCKED_BY_TOKEN[1] | Debug-lock state (REQ-SEC-006) |
| BLK-sec | IRQ_STATUS | 0x14 | 32 | RW1C | 0x0 | CRYPTO_DONE[0]; TRNG_READY[1]; HEALTH_FAIL[2]; DMA_DONE[3]; PKE_DONE[4] | Interrupt causes |
| BLK-sec | IRQ_ENABLE | 0x18 | 32 | RW | 0x0 | CRYPTO_DONE[0]; TRNG_READY[1]; HEALTH_FAIL[2]; DMA_DONE[3]; PKE_DONE[4] | Interrupt enables |
| BLK-sec | KEY0 | 0x20 | 32 | WO | 0x0 | KEY[31:0] | AES key word 0 (key slot 3); KEY0 to KEY7 hold a 256-bit key and read as zero |
| BLK-sec | KEY1 | 0x24 | 32 | WO | 0x0 | KEY[31:0] | AES key word 1 |
| BLK-sec | KEY2 | 0x28 | 32 | WO | 0x0 | KEY[31:0] | AES key word 2 |
| BLK-sec | KEY3 | 0x2C | 32 | WO | 0x0 | KEY[31:0] | AES key word 3 |
| BLK-sec | KEY4 | 0x30 | 32 | WO | 0x0 | KEY[31:0] | AES key word 4 (AES-256 only) |
| BLK-sec | KEY5 | 0x34 | 32 | WO | 0x0 | KEY[31:0] | AES key word 5 (AES-256 only) |
| BLK-sec | KEY6 | 0x38 | 32 | WO | 0x0 | KEY[31:0] | AES key word 6 (AES-256 only) |
| BLK-sec | KEY7 | 0x3C | 32 | WO | 0x0 | KEY[31:0] | AES key word 7 (AES-256 only) |
| BLK-sec | IV0 | 0x40 | 32 | WO | 0x0 | IV[31:0] | AES initialisation vector or counter word 0 |
| BLK-sec | IV1 | 0x44 | 32 | WO | 0x0 | IV[31:0] | AES initialisation vector or counter word 1 |
| BLK-sec | IV2 | 0x48 | 32 | WO | 0x0 | IV[31:0] | AES initialisation vector or counter word 2 |
| BLK-sec | IV3 | 0x4C | 32 | WO | 0x0 | IV[31:0] | AES initialisation vector or counter word 3 |
| BLK-sec | DATA_IN0 | 0x50 | 32 | WO | 0x0 | DATA[31:0] | Register-mode input block word 0 (AES block or SHA-256 message word) |
| BLK-sec | DATA_IN1 | 0x54 | 32 | WO | 0x0 | DATA[31:0] | Register-mode input block word 1 |
| BLK-sec | DATA_IN2 | 0x58 | 32 | WO | 0x0 | DATA[31:0] | Register-mode input block word 2 |
| BLK-sec | DATA_IN3 | 0x5C | 32 | WO | 0x0 | DATA[31:0] | Register-mode input block word 3 |
| BLK-sec | DATA_OUT0 | 0x60 | 32 | RO | 0x0 | DATA[31:0] | Register-mode AES output word 0 |
| BLK-sec | DATA_OUT1 | 0x64 | 32 | RO | 0x0 | DATA[31:0] | Register-mode AES output word 1 |
| BLK-sec | DATA_OUT2 | 0x68 | 32 | RO | 0x0 | DATA[31:0] | Register-mode AES output word 2 |
| BLK-sec | DATA_OUT3 | 0x6C | 32 | RO | 0x0 | DATA[31:0] | Register-mode AES output word 3 |
| BLK-sec | DIGEST0 | 0x70 | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 0 |
| BLK-sec | DIGEST1 | 0x74 | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 1 |
| BLK-sec | DIGEST2 | 0x78 | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 2 |
| BLK-sec | DIGEST3 | 0x7C | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 3 |
| BLK-sec | DIGEST4 | 0x80 | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 4 |
| BLK-sec | DIGEST5 | 0x84 | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 5 |
| BLK-sec | DIGEST6 | 0x88 | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 6 |
| BLK-sec | DIGEST7 | 0x8C | 32 | RO | 0x0 | DIGEST[31:0] | SHA-256 digest word 7 |
| BLK-sec | DMA_SRC | 0x90 | 32 | RW | 0x0 | ADDR[31:0] | Security-DMA source in DRAM |
| BLK-sec | DMA_DST | 0x94 | 32 | RW | 0x0 | ADDR[31:0] | Security-DMA destination in DRAM (unused for SHA-256) |
| BLK-sec | DMA_LEN | 0x98 | 32 | RW | 0x0 | BYTES[23:0] | Security-DMA length in bytes, a multiple of 16 for AES |
| BLK-sec | OTP_ADDR | 0xA0 | 32 | RW | 0x0 | WORD[7:0] | OTP word address (256 words of 32 bits, the 8 kbit array) [S1] |
| BLK-sec | OTP_DATA | 0xA4 | 32 | RW | 0x0 | DATA[31:0] | OTP read data, or the word to program; key words read as zero |
| BLK-sec | OTP_CMD | 0xA8 | 32 | WO | 0x0 | READ[0]; PROGRAM[1]; UNLOCK[31:16] | OTP read or program; PROGRAM needs the unlock pattern in UNLOCK in the same write |
| BLK-sec | PKE_CTRL | 0xB0 | 32 | RW | 0x0 | START[0]; OP[2:1] | ECDSA P-256 public-key engine: start, operation (signature verify, point check) |
| BLK-sec | PKE_ARGS | 0xB4 | 32 | RW | 0x0 | ADDR[31:0] | Address of the operand block: public key, signature and digest |
| BLK-sec | PKE_RESULT | 0xB8 | 32 | RO | 0x0 | VALID[0]; ERROR[1] | Signature-verify result of the last operation |
| BLK-sec | UNLOCK_TOKEN0 | 0xC0 | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 0; the 256-bit token's SHA-256 is compared with the hash in OTP (REQ-SEC-006) |
| BLK-sec | UNLOCK_TOKEN1 | 0xC4 | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 1 |
| BLK-sec | UNLOCK_TOKEN2 | 0xC8 | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 2 |
| BLK-sec | UNLOCK_TOKEN3 | 0xCC | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 3 |
| BLK-sec | UNLOCK_TOKEN4 | 0xD0 | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 4 |
| BLK-sec | UNLOCK_TOKEN5 | 0xD4 | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 5 |
| BLK-sec | UNLOCK_TOKEN6 | 0xD8 | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 6 |
| BLK-sec | UNLOCK_TOKEN7 | 0xDC | 32 | WO | 0x0 | TOKEN[31:0] | Debug-unlock token word 7 |
| BLK-sec | UNLOCK_CMD | 0xE0 | 32 | WO | 0x0 | CHECK[0] | Compares the written token; success sets DBG_LOCK.UNLOCKED_BY_TOKEN until the next reset |
| BLK-aon | WAKE_EN | 0x00 | 32 | RW | 0x0 | GPIO[5:0]; RTC[8]; WIFI[9] | Wake-source enables |
| BLK-aon | WAKE_STATUS | 0x04 | 32 | RW1C | 0x0 | GPIO[5:0]; RTC[8]; WIFI[9] | Wake causes |
| BLK-aon | PWR_CTRL | 0x08 | 32 | RW | 0x0 | TARGET_STATE[1:0]; GO[4] | Requested power state (0 Active, 1 Idle, 2 Standby, 3 Off) |
| BLK-aon | PWR_STATUS | 0x0C | 32 | RO | 0x0 | STATE[1:0]; PGOOD[4]; SEQ_BUSY[5]; SW_ACK[9:8] | Current power state, PMIC power-good, sequencer busy, PD_MEDIA and PD_NPU switch acknowledges |
| BLK-aon | RTC_COUNT | 0x10 | 32 | RO | 0x0 | SECONDS[31:0] | Real-time clock |
| BLK-aon | RTC_ALARM | 0x14 | 32 | RW | 0x0 | SECONDS[31:0] | Alarm time |
| BLK-aon | PD_REQ | 0x18 | 32 | RW | 0x0 | NPU_OFF[0]; MEDIA_OFF[1] | Powers PD_NPU or PD_MEDIA off in Active or Idle (recording without detection) |
| BLK-aon | IRQ_STATUS | 0x1C | 32 | RW1C | 0x0 | WAKE[0]; ALARM[1]; PD_DONE[2] | Interrupt causes |
| BLK-aon | IRQ_ENABLE | 0x20 | 32 | RW | 0x0 | WAKE[0]; ALARM[1]; PD_DONE[2] | Interrupt enables |
| BLK-clkrst | PLL_CTRL | 0x00 | 32 | RW | 0x0 | PLL_EN[4:0]; BYPASS[12:8] | PLL enables and bypass |
| BLK-clkrst | PLL_STATUS | 0x04 | 32 | RO | 0x0 | LOCK[4:0] | PLL lock |
| BLK-clkrst | CLK_GATE | 0x08 | 32 | RW | 0x0 | NPU[0]; ISP[1]; VENC[2]; CSI[3] | Media and NPU clock gates (1 = running) |
| BLK-clkrst | RST_CTRL | 0x0C | 32 | RW | 0x0 | NPU[0]; MEDIA[1]; PERIPH[2] | Software resets |
| BLK-clkrst | NPU_DVFS | 0x10 | 32 | RW | 0x0 | POINT[0]; DONE[4] | NPU clock point: 0 = 500 MHz, 1 = 250 MHz; the hardware gates clk_npu, re-locks PLL1, ungates it and sets DONE [S2] |

## 3. Review with the ISA and firmware

- **NPU** [A1]. Every NPU command is issued through these registers: the runtime writes `JOB_ADDR` (32 bits, the width of every descriptor address) and `JOB_LEN` and rings `DOORBELL`; `HDR` descriptors are checked against `VERSION` (format 2.0); `IRQ` descriptors set `IRQ_STATUS.DONE` and `JOB_ID`; errors report `ERR_INFO` and `ERR_ADDR`.
- **Media.** The ISP driver programs one pass with three outputs (`OUT_ADDR`, `SUB_ADDR`, `NPU_ADDR`), the noise-reduction reference (`REF_ADDR`, the previous `OUT_ADDR`) and the 3A statistics buffer; the encoder driver programs the main stream, the sub-stream and JPEG snapshots with their own source, reference, reconstruction and bitstream addresses (ADR-0009).
- **Security.** The boot ROM code verifies the next stage with `PKE_*` and `DIGEST*`; streams are encrypted through the security DMA (`DMA_*`) with an OTP key slot or the write-only `KEY*` registers; the OTP holds keys, the anti-rollback counter and the unlock-token hash, programmed only with the unlock pattern; debug unlock writes the token and `UNLOCK_CMD`.
- **Power.** Suspend writes `BLK-ddr.CTRL.SELF_REFRESH` after saving `TIMING` and `PHY_CFG` to the always-on SRAM, then `BLK-aon.PWR_CTRL`; resume restores them (SMARTCAMERASOC-AP-POWER-INTENT).
- **Counts.** Registers by block, from the table above: 13 for BLK-npu-ctrl, 13 for BLK-isp, 20 for BLK-venc, 5 for BLK-csi-rx, 7 for BLK-ddr, 10 for BLK-noc, 3 for BLK-periph (whose controllers keep their own register files behind it), 53 for BLK-sec, 9 for BLK-aon and 5 for BLK-clkrst, 138 in all.

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| compiler-engineer | registers | 2026-12-17 | NPU job registers against SMARTCAMERASOC-AP-ISA (32-bit JOB_ADDR, format 2.0); firmware paths of the ISP, encoder, security, DDR and power drivers; example build, role played by the agent, pending human confirmation |
| rtl-designer | registers | 2026-12-17 | Offsets, widths, fields and resets checked by `regmap.py`; SystemRDL regenerated; example build, role played by the agent, pending human confirmation |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): 2688 x 1520 frames (REQ-PERF-007), 640 x 360 sub-stream and 640 x 640 NPU input (REQ-PERF-012), 16 Mbit/s bitrate (REQ-PERF-011), DDR3L-1866 (REQ-MEM-002), 8 kbit OTP (REQ-SEC-004), debug lock (REQ-SEC-006), six always-on wake GPIOs (SMARTCAMERASOC-PR-INTERFACES).
- [S2] Project file `docs/product-research/requirements/power-states.md` (SMARTCAMERASOC-PR-POWER-STATES): NPU DVFS points of 500 and 250 MHz.

## Assumptions

- [A1] 32-bit DMA addresses for every manager, compiler-engineer and rtl-designer choice: the 256 MiB DRAM at 0x80000000 lies inside 4 GiB, the NPU port is 32-bit by SMARTCAMERASOC-PR-INTERFACES, and one address width keeps the drivers simple; the application core's 40-bit port sees the same map.
- [A2] 3A statistics grid of 15 x 15 auto-exposure zones as the reset value, the 3A firmware's starting point; the firmware may change it.
- [A3] DDR3L-1866 CL13 core timings as reset values, to be set by the boot firmware from the DRAM die's datasheet [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 59 registers on 10 blocks |
| 0.2 | 2026-12-17 | rtl-designer | Review round 2: 32-bit JOB_ADDR and DMA addresses (the NPU port's width); VERSION reset for format 2.0; ISP sub-stream, NPU and 3A statistics outputs and the noise-reduction reference; encoder sub-stream, JPEG, reference and reconstruction addresses; security key, IV, data, digest, DMA, OTP, public-key and unlock-token registers; interrupt status and enable on every block with an interrupt; DDR PHY codes; power-domain requests and NPU DVFS; compiler-engineer sign-off; 138 registers |
