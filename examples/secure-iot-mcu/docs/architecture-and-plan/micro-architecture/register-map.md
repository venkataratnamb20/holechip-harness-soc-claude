# SIM-1 register map

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-REGISTER-MAP | 0.1 | Draft | 2026-12-16 | rtl-designer |

## 1. Conventions

- Offsets are byte offsets inside each block's address window; the bus decoder places the windows (`microarch-spec.md`, BLK-sys-bus `xbar`). Registers are 32 bits unless stated; unused bits read as zero.
- Access: `RW` software-owned, `RO` hardware-owned, `WO` write-only triggers and FIFOs, `RW1C` interrupt causes, `RC` counters cleared on read.
- The registers implement the command set of `isa.md`: NPU descriptors are fetched from the ring at `RING_BASE`; crypto commands are writes to the BLK-crypto control registers by the secure core; mailbox requests are writes to the BLK-sec-core mailbox registers; pilot commands are byte writes over the Tiny Tapeout pins.
- BLK-crypto, BLK-otp-lc and the secure side of BLK-sec-core are reachable only on the secure bus (REQ-SEC-003). The radio's registers belong to the licensed IP (RISK-009) and the RISC-V debug module's registers are fixed by the RISC-V debug specification, reached through the debug transport; neither is listed here. BLK-sram's retention is controlled by BLK-aon.

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-npu | CTRL | 0x00 | 32 | RW | 0x0 | EN[0]; SOFT_RST[1]; IRQ_EN[2] | Enables the engine and its interrupt |
| BLK-npu | STATUS | 0x04 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; ERR[2]; VERSION_ERR[3] | Engine state; VERSION_ERR flags a descriptor of an unknown version |
| BLK-npu | IRQ | 0x08 | 32 | RW1C | 0x0 | DONE[0]; ERR[1] | Interrupt causes |
| BLK-npu | RING_BASE | 0x0C | 32 | RW | 0x0 | ADDR[31:5] | SRAM address of the descriptor ring, 32-byte aligned |
| BLK-npu | RING_SIZE | 0x10 | 32 | RW | 0x0 | ENTRIES[7:0] | Ring length in descriptors |
| BLK-npu | RING_HEAD | 0x14 | 32 | RW | 0x0 | IDX[7:0] | Next descriptor the driver writes |
| BLK-npu | RING_TAIL | 0x18 | 32 | RO | 0x0 | IDX[7:0] | Next descriptor the engine executes |
| BLK-npu | DOORBELL | 0x1C | 32 | WO | 0x0 | RING[0] | Starts fetching up to RING_HEAD |
| BLK-npu | PERF_CYCLES | 0x20 | 32 | RC | 0x0 | CYCLES[31:0] | Busy cycles since the last read |
| BLK-npu | PERF_STALLS | 0x24 | 32 | RC | 0x0 | CYCLES[31:0] | Cycles waiting for the weight port |
| BLK-npu | VERSION | 0x28 | 32 | RO | 0x00010000 | MINOR[15:0]; MAJOR[31:16] | Descriptor-set version 1.0 |
| BLK-crypto | AES_CTRL | 0x00 | 32 | RW | 0x0 | MODE[2:0]; DIR[3]; KEYLEN[4]; KEY_SLOT[7:5]; START[8] | AES.KEY and AES.CRYPT: mode ECB, CBC, CTR or GCM, direction, key length and slot |
| BLK-crypto | AES_STATUS | 0x04 | 32 | RO | 0x1 | IDLE[0]; OUT_VALID[1]; ERR[2] | AES state |
| BLK-crypto | AES_IN0 | 0x10 | 32 | WO | 0x0 | — | Input block word 0 |
| BLK-crypto | AES_IN1 | 0x14 | 32 | WO | 0x0 | — | Input block word 1 |
| BLK-crypto | AES_IN2 | 0x18 | 32 | WO | 0x0 | — | Input block word 2 |
| BLK-crypto | AES_IN3 | 0x1C | 32 | WO | 0x0 | — | Input block word 3 |
| BLK-crypto | AES_OUT0 | 0x20 | 32 | RO | 0x0 | — | Output block word 0 |
| BLK-crypto | AES_OUT1 | 0x24 | 32 | RO | 0x0 | — | Output block word 1 |
| BLK-crypto | AES_OUT2 | 0x28 | 32 | RO | 0x0 | — | Output block word 2 |
| BLK-crypto | AES_OUT3 | 0x2C | 32 | RO | 0x0 | — | Output block word 3 |
| BLK-crypto | AES_IV0 | 0x30 | 32 | RW | 0x0 | — | IV or counter word 0 |
| BLK-crypto | AES_IV1 | 0x34 | 32 | RW | 0x0 | — | IV or counter word 1 |
| BLK-crypto | AES_IV2 | 0x38 | 32 | RW | 0x0 | — | IV or counter word 2 |
| BLK-crypto | AES_IV3 | 0x3C | 32 | RW | 0x0 | — | IV or counter word 3 |
| BLK-crypto | HASH_CTRL | 0x40 | 32 | RW | 0x0 | HMAC[0]; START[1]; FINAL[2]; KEY_SLOT[5:3] | HASH.START and HASH.FINAL |
| BLK-crypto | HASH_STATUS | 0x44 | 32 | RO | 0x1 | IDLE[0]; FIFO_FULL[1]; DIGEST_VALID[2] | Hash state |
| BLK-crypto | HASH_MSG | 0x48 | 32 | WO | 0x0 | — | Message FIFO input |
| BLK-crypto | HASH_LEN_LO | 0x4C | 32 | RW | 0x0 | — | Message length in bits, low word |
| BLK-crypto | HASH_LEN_HI | 0x50 | 32 | RW | 0x0 | — | Message length in bits, high word |
| BLK-crypto | HASH_DIGEST0 | 0x60 | 32 | RO | 0x0 | — | Digest word 0 |
| BLK-crypto | HASH_DIGEST1 | 0x64 | 32 | RO | 0x0 | — | Digest word 1 |
| BLK-crypto | HASH_DIGEST2 | 0x68 | 32 | RO | 0x0 | — | Digest word 2 |
| BLK-crypto | HASH_DIGEST3 | 0x6C | 32 | RO | 0x0 | — | Digest word 3 |
| BLK-crypto | HASH_DIGEST4 | 0x70 | 32 | RO | 0x0 | — | Digest word 4 |
| BLK-crypto | HASH_DIGEST5 | 0x74 | 32 | RO | 0x0 | — | Digest word 5 |
| BLK-crypto | HASH_DIGEST6 | 0x78 | 32 | RO | 0x0 | — | Digest word 6 |
| BLK-crypto | HASH_DIGEST7 | 0x7C | 32 | RO | 0x0 | — | Digest word 7 |
| BLK-crypto | PKE_CTRL | 0x80 | 32 | RW | 0x0 | START[0]; ENTRY[15:4] | PKE.EXEC: start a loaded program at an entry point |
| BLK-crypto | PKE_STATUS | 0x84 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; ERR[2] | Big-number engine state |
| BLK-crypto | PKE_IMEM_ADDR | 0x88 | 32 | RW | 0x0 | ADDR[11:0] | PKE.LOAD: instruction-memory word address |
| BLK-crypto | PKE_IMEM_DATA | 0x8C | 32 | WO | 0x0 | — | PKE.LOAD: instruction word, auto-increment |
| BLK-crypto | PKE_DMEM_ADDR | 0x90 | 32 | RW | 0x0 | ADDR[11:0] | Data-memory word address |
| BLK-crypto | PKE_DMEM_DATA | 0x94 | 32 | RW | 0x0 | — | Operand and result words, auto-increment |
| BLK-crypto | TRNG_DATA | 0xA0 | 32 | RO | 0x0 | — | TRNG.READ: one entropy word |
| BLK-crypto | TRNG_STATUS | 0xA4 | 32 | RO | 0x0 | VALID[0]; HEALTH_FAIL[1] | Entropy available and health-test result |
| BLK-crypto | IRQ | 0xB0 | 32 | RW1C | 0x0 | AES_DONE[0]; HASH_DONE[1]; PKE_DONE[2]; TRNG_ALERT[3] | Interrupt causes |
| BLK-crypto | IRQ_EN | 0xB4 | 32 | RW | 0x0 | AES_DONE[0]; HASH_DONE[1]; PKE_DONE[2]; TRNG_ALERT[3] | Interrupt enables |
| BLK-sec-core | MBX_REQ0 | 0x00 | 32 | RW | 0x0 | OP[7:0]; VERSION[11:8]; KEY_SLOT[15:12] | Request word 0: mailbox opcode (MBX.CCM, MBX.ECDH, MBX.VERIFY, MBX.RANDOM) |
| BLK-sec-core | MBX_REQ1 | 0x04 | 32 | RW | 0x0 | — | Request word 1: first operand address |
| BLK-sec-core | MBX_REQ2 | 0x08 | 32 | RW | 0x0 | — | Request word 2: second operand address |
| BLK-sec-core | MBX_REQ3 | 0x0C | 32 | RW | 0x0 | — | Request word 3: length or nonce word |
| BLK-sec-core | MBX_REQ4 | 0x10 | 32 | RW | 0x0 | — | Request word 4: output address |
| BLK-sec-core | MBX_DOORBELL | 0x20 | 32 | WO | 0x0 | GO[0] | Hands the request to the secure core |
| BLK-sec-core | MBX_STATUS | 0x24 | 32 | RO | 0x0 | BUSY[0]; DONE[1]; ERR[2]; CODE[15:8] | Request state and result code |
| BLK-sec-core | MBX_RESP0 | 0x30 | 32 | RO | 0x0 | — | Response word 0 |
| BLK-sec-core | MBX_RESP1 | 0x34 | 32 | RO | 0x0 | — | Response word 1 |
| BLK-sec-core | MBX_IRQ | 0x40 | 32 | RW1C | 0x0 | DONE[0] | Response interrupt |
| BLK-otp-lc | LC_STATE | 0x00 | 32 | RO | 0x0 | STATE[7:0] | Lifecycle state |
| BLK-otp-lc | LC_TRANSITION | 0x04 | 32 | WO | 0x0 | TARGET[7:0]; GO[31] | LC.TRANSITION |
| BLK-otp-lc | LC_TOKEN0 | 0x10 | 32 | WO | 0x0 | — | Unlock token word 0 |
| BLK-otp-lc | LC_TOKEN1 | 0x14 | 32 | WO | 0x0 | — | Unlock token word 1 |
| BLK-otp-lc | LC_TOKEN2 | 0x18 | 32 | WO | 0x0 | — | Unlock token word 2 |
| BLK-otp-lc | LC_TOKEN3 | 0x1C | 32 | WO | 0x0 | — | Unlock token word 3 |
| BLK-otp-lc | OTP_ADDR | 0x20 | 32 | RW | 0x0 | ADDR[6:0] | OTP.READ: word address of the 4 Kbit array |
| BLK-otp-lc | OTP_DATA | 0x24 | 32 | RO | 0x0 | — | OTP word read |
| BLK-otp-lc | OTP_STATUS | 0x28 | 32 | RO | 0x0 | BUSY[0]; ERR[1] | OTP controller state |
| BLK-otp-lc | CTR_VALUE | 0x30 | 32 | RO | 0x0 | COUNT[6:0] | Anti-rollback counter, 64 steps |
| BLK-otp-lc | CTR_INCR | 0x34 | 32 | WO | 0x0 | GO[0] | CTR.INCREMENT |
| BLK-otp-lc | DBG_STATUS | 0x38 | 32 | RO | 0x0 | OPEN[0] | Debug enable as driven to BLK-debug |
| BLK-aon | PWR_EN | 0x00 | 32 | RW | 0x3F | SYS[0]; SRAM[1]; CORE[2]; NPU[3]; RADIO[4]; SEC[5] | Power-switch enables of the switchable domains |
| BLK-aon | PWR_ISO | 0x04 | 32 | RW | 0x0 | SYS[0]; SRAM[1]; CORE[2]; NPU[3]; RADIO[4]; SEC[5] | Isolation enables |
| BLK-aon | SRAM_RET | 0x08 | 32 | RW | 0x0 | RET_EN[0] | Retention mode of the 16 KB bank |
| BLK-aon | WAKE_EN | 0x0C | 32 | RW | 0x0 | RTC[0]; GPIO[1]; COMP[2]; RADIO_TMR[3]; NPU[4]; PIN[5] | Wake-source enables |
| BLK-aon | WAKE_CAUSE | 0x10 | 32 | RW1C | 0x0 | RTC[0]; GPIO[1]; COMP[2]; RADIO_TMR[3]; NPU[4]; PIN[5] | Last wake cause |
| BLK-aon | RTC_COUNT | 0x14 | 32 | RO | 0x0 | — | RTC counter at 32.768 kHz |
| BLK-aon | RTC_CMP | 0x18 | 32 | RW | 0x0 | — | RTC compare, also the radio wake timer |
| BLK-aon | LF_SEL | 0x1C | 32 | RW | 0x0 | XTAL[0] | Low-frequency source: RC or crystal |
| BLK-aon | GLITCH | 0x20 | 32 | RW1C | 0x0 | VGLITCH[0]; CGLITCH[1]; BOR[2] | Glitch and brown-out events since the last clear |
| BLK-aon | STATE_REQ | 0x24 | 32 | RW | 0x0 | STATE[2:0] | Requested device state: Run, Listening, Sleep or Off |
| BLK-sys-bus | DMA0_SRC | 0x00 | 32 | RW | 0x0 | — | Channel 0 source address |
| BLK-sys-bus | DMA0_DST | 0x04 | 32 | RW | 0x0 | — | Channel 0 destination address |
| BLK-sys-bus | DMA0_LEN | 0x08 | 32 | RW | 0x0 | LEN[15:0] | Channel 0 length in bytes |
| BLK-sys-bus | DMA0_CTRL | 0x0C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3] | Channel 0 control |
| BLK-sys-bus | DMA1_SRC | 0x10 | 32 | RW | 0x0 | — | Channel 1 source address |
| BLK-sys-bus | DMA1_DST | 0x14 | 32 | RW | 0x0 | — | Channel 1 destination address |
| BLK-sys-bus | DMA1_LEN | 0x18 | 32 | RW | 0x0 | LEN[15:0] | Channel 1 length in bytes |
| BLK-sys-bus | DMA1_CTRL | 0x1C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3] | Channel 1 control |
| BLK-sys-bus | DMA2_SRC | 0x20 | 32 | RW | 0x0 | — | Channel 2 source address |
| BLK-sys-bus | DMA2_DST | 0x24 | 32 | RW | 0x0 | — | Channel 2 destination address |
| BLK-sys-bus | DMA2_LEN | 0x28 | 32 | RW | 0x0 | LEN[15:0] | Channel 2 length in bytes |
| BLK-sys-bus | DMA2_CTRL | 0x2C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3] | Channel 2 control |
| BLK-sys-bus | DMA3_SRC | 0x30 | 32 | RW | 0x0 | — | Channel 3 source address |
| BLK-sys-bus | DMA3_DST | 0x34 | 32 | RW | 0x0 | — | Channel 3 destination address |
| BLK-sys-bus | DMA3_LEN | 0x38 | 32 | RW | 0x0 | LEN[15:0] | Channel 3 length in bytes |
| BLK-sys-bus | DMA3_CTRL | 0x3C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3] | Channel 3 control |
| BLK-sys-bus | DMA_STATUS | 0x40 | 32 | RO | 0x0 | BUSY[3:0] | Busy channels |
| BLK-sys-bus | DMA_IRQ | 0x44 | 32 | RW1C | 0x0 | DONE[3:0] | Channel done interrupts |
| BLK-periph | GPIO_OUT | 0x000 | 32 | RW | 0x0 | OUT[23:0] | GPIO output levels |
| BLK-periph | GPIO_IN | 0x004 | 32 | RO | 0x0 | IN[23:0] | GPIO input levels |
| BLK-periph | GPIO_DIR | 0x008 | 32 | RW | 0x0 | OE[23:0] | GPIO output enables |
| BLK-periph | GPIO_FUNC0 | 0x00C | 32 | RW | 0x0 | PIN0_15[31:0] | Pin functions of GPIO 0 to 15, two bits each |
| BLK-periph | GPIO_FUNC1 | 0x010 | 32 | RW | 0x0 | PIN16_23[15:0] | Pin functions of GPIO 16 to 23 |
| BLK-periph | UART0_DATA | 0x100 | 32 | RW | 0x0 | DATA[7:0] | UART 0 transmit and receive byte |
| BLK-periph | UART0_CTRL | 0x104 | 32 | RW | 0x0 | DIV[15:0]; EN[16]; IRQ_EN[17] | UART 0 baud divider and enables |
| BLK-periph | UART0_STATUS | 0x108 | 32 | RO | 0x0 | TX_FULL[0]; RX_VALID[1]; ERR[2] | UART 0 state |
| BLK-periph | UART1_DATA | 0x110 | 32 | RW | 0x0 | DATA[7:0] | UART 1 transmit and receive byte |
| BLK-periph | UART1_CTRL | 0x114 | 32 | RW | 0x0 | DIV[15:0]; EN[16]; IRQ_EN[17] | UART 1 baud divider and enables |
| BLK-periph | UART1_STATUS | 0x118 | 32 | RO | 0x0 | TX_FULL[0]; RX_VALID[1]; ERR[2] | UART 1 state |
| BLK-periph | SPI0_DATA | 0x200 | 32 | RW | 0x0 | DATA[7:0] | SPI 0 data |
| BLK-periph | SPI0_CTRL | 0x204 | 32 | RW | 0x0 | DIV[7:0]; MODE[9:8]; CS[11:10]; EN[12] | SPI 0 clock divider, mode and chip select |
| BLK-periph | SPI0_STATUS | 0x208 | 32 | RO | 0x0 | BUSY[0]; RX_VALID[1] | SPI 0 state |
| BLK-periph | SPI1_DATA | 0x210 | 32 | RW | 0x0 | DATA[7:0] | SPI 1 data |
| BLK-periph | SPI1_CTRL | 0x214 | 32 | RW | 0x0 | DIV[7:0]; MODE[9:8]; CS[11:10]; EN[12] | SPI 1 clock divider, mode and chip select |
| BLK-periph | SPI1_STATUS | 0x218 | 32 | RO | 0x0 | BUSY[0]; RX_VALID[1] | SPI 1 state |
| BLK-periph | I2C0_DATA | 0x300 | 32 | RW | 0x0 | DATA[7:0] | I2C 0 data |
| BLK-periph | I2C0_CTRL | 0x304 | 32 | RW | 0x0 | DIV[15:0]; START[16]; STOP[17]; ACK[18]; EN[19] | I2C 0 control |
| BLK-periph | I2C0_STATUS | 0x308 | 32 | RO | 0x0 | BUSY[0]; NACK[1]; ARB_LOST[2] | I2C 0 state |
| BLK-periph | I2C1_DATA | 0x310 | 32 | RW | 0x0 | DATA[7:0] | I2C 1 data |
| BLK-periph | I2C1_CTRL | 0x314 | 32 | RW | 0x0 | DIV[15:0]; START[16]; STOP[17]; ACK[18]; EN[19] | I2C 1 control |
| BLK-periph | I2C1_STATUS | 0x318 | 32 | RO | 0x0 | BUSY[0]; NACK[1]; ARB_LOST[2] | I2C 1 state |
| BLK-periph | PDM_CTRL | 0x400 | 32 | RW | 0x0 | EN[0]; CLK_DIV[15:8] | PDM microphone enable and clock divider |
| BLK-periph | PDM_DATA | 0x404 | 32 | RO | 0x0 | SAMPLE[15:0] | 16 kHz PCM sample |
| BLK-periph | ADC_CTRL | 0x500 | 32 | RW | 0x0 | EN[0]; CH[3:1]; START[4] | ADC enable, channel and start |
| BLK-periph | ADC_DATA | 0x504 | 32 | RO | 0x0 | CODE[11:0] | 12-bit conversion result |
| BLK-pilot-hostif | CMD | 0x00 | 8 | WO | 0x0 | OP[7:0] | Pilot command byte (PILOT.LOADW, PILOT.MAC, PILOT.AES, PILOT.TEST) |
| BLK-pilot-hostif | STATUS | 0x01 | 8 | RO | 0x1 | IDLE[0]; DONE[1]; TEST[2] | Pilot state on the output pins |
| BLK-pilot-hostif | TESTSEL | 0x02 | 8 | RW | 0x0 | SEL[3:0] | Read-out select: accumulators or AES state |

## 3. Generated files

The register-map skill's `regmap.py` script writes one SystemRDL `addrmap` per block to `rtl/regs/<block>.rdl` (`npu.rdl`, `crypto.rdl`, `sec-core.rdl`, `otp-lc.rdl`, `aon.rdl`, `sys-bus.rdl`, `periph.rdl`, `pilot-hostif.rdl`); they are generated, never edited. PeakRDL turns them into register RTL and C headers in S6.

## Sources

- [S1] Project file `docs/architecture-and-plan/architecture/isa.md` (SECUREIOTMCU-AP-ISA): commands, descriptors and their blocks.

## Assumptions

- [A1] Window sizes and the gaps left for growth (0x100 per peripheral instance group, 0x40 per DMA channel group) are the RTL designer's choice; the bus decoder in S6 fixes the base addresses.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 128 registers over 8 blocks, implementing the commands of `isa.md` [S1] |
