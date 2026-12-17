# SIM-1 register map

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-REGISTER-MAP | 0.2 | Draft | 2026-12-17 | rtl-designer |

## 1. Conventions

- Offsets are byte offsets inside each block's address window; the bus decoder places the windows (`microarch-spec.md`, BLK-sys-bus `xbar`). Registers are 32 bits unless stated; unused bits read as zero.
- Access: `RW` software-owned, `RO` hardware-owned, `WO` write-only triggers, keys and FIFOs, `RW1C` interrupt causes, `RW1S` sticky flags and locks set by writing a one, `RC` counters cleared on read. Every block that interrupts has `RW1C` causes and an enable (a register or the block's control register).
- The registers implement the command set of `isa.md`: NPU descriptors are fetched from the ring at `RING_BASE` (run mode) or the chain at `LISTEN_BASE` (listen mode); the front end is configured by AFE.START and AFE.MELLOAD; crypto commands are writes to the BLK-crypto control registers by the secure core; mailbox requests are writes to the BLK-sec-core mailbox registers; pilot commands are byte writes over the Tiny Tapeout pins.
- BLK-crypto, BLK-otp-lc, the secure side of BLK-sec-core, the secure window of BLK-nvm (offsets from 0x100, port prog_s) and the secure always-on registers of BLK-aon (offsets from 0x100, port sec_s) are reachable only on the secure bus (REQ-SEC-003). The radio's registers belong to the licensed IP (RISK-009) and the RISC-V debug module's registers are fixed by the RISC-V debug specification, reached through the debug transport; neither is listed here. BLK-sram's retention and BLK-io's pads are controlled by BLK-aon and BLK-periph, so neither has registers.
- Key handling [S3]: the eight `AES_KEY` words are write-only and read as zero; OTP keys (slots 1 to 3) never appear in a register; `KEY_STATUS` shows only which slots are programmed.

## 2. Registers

| Block | Register | Offset | Width | Access | Reset | Fields | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-app-core | IRQ_PENDING | 0x00 | 32 | RO | 0x0 | PEND[16:0] | Pending interrupt sources in the order of microarch-spec.md section 4 |
| BLK-app-core | IRQ_ENABLE | 0x04 | 32 | RW | 0x0 | EN[16:0] | Interrupt enables |
| BLK-app-core | IRQ_PRIO0 | 0x08 | 32 | RW | 0x0 | PRIO[31:0] | Priorities of sources 0 to 15, two bits each |
| BLK-app-core | IRQ_PRIO1 | 0x0C | 32 | RW | 0x0 | PRIO16[1:0] | Priority of source 16 |
| BLK-app-core | IRQ_THRESHOLD | 0x10 | 32 | RW | 0x0 | LEVEL[1:0] | Sources at or below this priority do not interrupt |
| BLK-app-core | IRQ_CLAIM | 0x14 | 32 | RW | 0x0 | ID[4:0] | Read claims the highest pending source; write its ID to complete |
| BLK-app-core | MTIME_LO | 0x20 | 32 | RW | 0x0 | — | Machine timer, low word, counting at 1 MHz from clk_sys |
| BLK-app-core | MTIME_HI | 0x24 | 32 | RW | 0x0 | — | Machine timer, high word |
| BLK-app-core | MTIMECMP_LO | 0x28 | 32 | RW | 0xFFFFFFFF | — | Machine-timer compare, low word |
| BLK-app-core | MTIMECMP_HI | 0x2C | 32 | RW | 0xFFFFFFFF | — | Machine-timer compare, high word |
| BLK-npu | CTRL | 0x00 | 32 | RW | 0x0 | EN[0]; SOFT_RST[1]; IRQ_EN[2]; KWS_IRQ_EN[3]; KWS_WAKE_EN[4] | Enables the engine, its interrupts and the keyword wake towards BLK-aon |
| BLK-npu | STATUS | 0x04 | 32 | RO | 0x1 | IDLE[0]; BUSY[1]; ERR[2]; VERSION_ERR[3]; LISTEN[4] | Engine state; VERSION_ERR flags a descriptor of an unknown version; LISTEN shows the armed sequencer |
| BLK-npu | IRQ | 0x08 | 32 | RW1C | 0x0 | DONE[0]; ERR[1]; KWS[2] | Interrupt causes; KWS on a keyword decision |
| BLK-npu | RING_BASE | 0x0C | 32 | RW | 0x0 | ADDR[31:5] | SRAM address of the descriptor ring, 32-byte aligned |
| BLK-npu | RING_SIZE | 0x10 | 32 | RW | 0x0 | ENTRIES[7:0] | Ring length in descriptors |
| BLK-npu | RING_HEAD | 0x14 | 32 | RW | 0x0 | IDX[7:0] | Next descriptor the driver writes |
| BLK-npu | RING_TAIL | 0x18 | 32 | RO | 0x0 | IDX[7:0] | Next descriptor the engine executes |
| BLK-npu | DOORBELL | 0x1C | 32 | WO | 0x0 | RING[0] | Starts fetching up to RING_HEAD |
| BLK-npu | PERF_CYCLES | 0x20 | 32 | RC | 0x0 | CYCLES[31:0] | Busy cycles since the last read |
| BLK-npu | PERF_STALLS | 0x24 | 32 | RC | 0x0 | CYCLES[31:0] | Cycles waiting for the weight port |
| BLK-npu | VERSION | 0x28 | 32 | RO | 0x00010000 | MINOR[15:0]; MAJOR[31:16] | Descriptor-set version 1.0 |
| BLK-npu | LISTEN_CTRL | 0x2C | 32 | RW | 0x0 | ARM[0] | Arms the listen sequencer: each feat_rdy pulse runs the chain at LISTEN_BASE |
| BLK-npu | LISTEN_BASE | 0x30 | 32 | RW | 0x0 | ADDR[31:5] | SRAM address of the listen chain, 32-byte aligned, ending in NPU.END |
| BLK-npu | LISTEN_COUNT | 0x34 | 32 | RC | 0x0 | RUNS[15:0]; MISSED[31:16] | Listen chains run, and feat_rdy pulses that arrived while a chain was still running |
| BLK-npu | DET_THRESH | 0x38 | 32 | RW | 0x7F | SCORE[7:0] | NPU.DETECT: lowest INT8 logit that counts as a hit (two's complement) |
| BLK-npu | DET_CLASS_MASK | 0x3C | 32 | RW | 0x0 | MASK[15:0] | NPU.DETECT: classes that count as keywords |
| BLK-npu | DET_VOTE | 0x40 | 32 | RW | 0x101 | HITS[4:0]; WINDOW[12:8] | NPU.DETECT: HITS of the last WINDOW decisions (at most 16) raise a keyword |
| BLK-npu | DET_RESULT | 0x44 | 32 | RO | 0x0 | CLASS[3:0]; SCORE[15:8]; HIT[16]; DETECT[17] | Result of the last NPU.DETECT |
| BLK-npu | DET_HISTORY | 0x48 | 32 | RW | 0x0 | BITS[15:0] | Vote history, newest decision in bit 0; write 0 to clear |
| BLK-afe | CTRL | 0x00 | 32 | RW | 0x0 | EN[0]; PCM_EN[1]; FEAT_EN[2]; IRQ_EN[3]; SOFT_RST[4] | AFE.START: starts the PDM clock, the decimator and the feature pipeline |
| BLK-afe | STATUS | 0x04 | 32 | RO | 0x0 | RUN[0]; OVERRUN[1]; PCM_VALID[2]; FRAMES[15:8] | Front-end state and frames since the last window copy |
| BLK-afe | IRQ | 0x08 | 32 | RW1C | 0x0 | FEAT[0]; PCM[1]; OVERRUN[2] | Interrupt causes |
| BLK-afe | PDM_CFG | 0x0C | 32 | RW | 0x2 | EDGE[0]; DC_EN[1] | Capture edge of the PDM data (microphone channel) and the DC blocker |
| BLK-afe | FRAME_CFG | 0x10 | 32 | RW | 0x14001E0 | FRAME[9:0]; HOP[25:16] | Frame length and hop in samples (480 and 320 for the MLPerf Tiny features) |
| BLK-afe | MEL_CFG | 0x14 | 32 | RW | 0xA28 | BANDS[5:0]; COEFS[11:8] | Mel bands and DCT outputs (40 and 10) |
| BLK-afe | QMULT | 0x18 | 32 | RW | 0x40000000 | MULT[30:0] | Output requantisation multiplier of the Q8 MFCCs to INT8 |
| BLK-afe | QSHIFT | 0x1C | 32 | RW | 0x1F | SHIFT[5:0] | Output requantisation shift (31 to 62) |
| BLK-afe | QZP | 0x20 | 32 | RW | 0x0 | ZP[7:0] | Output zero point |
| BLK-afe | FEAT_DST | 0x24 | 32 | RW | 0x0 | ADDR[31:2] | SRAM address of the 49-frame window |
| BLK-afe | HOP_FRAMES | 0x28 | 32 | RW | 0x5 | FRAMES[3:0] | Frames between window copies and feat_rdy pulses |
| BLK-afe | PCM_DATA | 0x2C | 32 | RO | 0x0 | SAMPLE[15:0] | Latest 16 kHz PCM sample for firmware |
| BLK-afe | COEF_ADDR | 0x30 | 32 | RW | 0x0 | ADDR[9:0] | AFE.MELLOAD: word address of the window, mel and DCT coefficient memory |
| BLK-afe | COEF_DATA | 0x34 | 32 | WO | 0x0 | — | AFE.MELLOAD: coefficient word, auto-increment |
| BLK-afe | VERSION | 0x38 | 32 | RO | 0x00010000 | MINOR[15:0]; MAJOR[31:16] | Front-end version 1.0 |
| BLK-crypto | AES_CTRL | 0x00 | 32 | RW | 0x0 | MODE[2:0]; DIR[3]; KEYLEN[4]; KEY_SLOT[8:5]; START[9]; CTR32[10]; GCM_PHASE[12:11] | AES.KEY and AES.CRYPT: mode ECB, CBC, CTR or GCM, direction, key length, key slot (0 the key registers, 1 to 3 OTP keys), 32-bit counter, GCM phase (hash key, associated data, data, tag) |
| BLK-crypto | AES_STATUS | 0x04 | 32 | RO | 0x1 | IDLE[0]; OUT_VALID[1]; ERR[2]; TAG_VALID[3] | AES state; ERR for a refused key slot |
| BLK-crypto | AES_IN0 | 0x10 | 32 | WO | 0x0 | — | Input block word 0 |
| BLK-crypto | AES_IN1 | 0x14 | 32 | WO | 0x0 | — | Input block word 1 |
| BLK-crypto | AES_IN2 | 0x18 | 32 | WO | 0x0 | — | Input block word 2 |
| BLK-crypto | AES_IN3 | 0x1C | 32 | WO | 0x0 | — | Input block word 3 |
| BLK-crypto | AES_OUT0 | 0x20 | 32 | RO | 0x0 | — | Output block word 0 |
| BLK-crypto | AES_OUT1 | 0x24 | 32 | RO | 0x0 | — | Output block word 1 |
| BLK-crypto | AES_OUT2 | 0x28 | 32 | RO | 0x0 | — | Output block word 2 |
| BLK-crypto | AES_OUT3 | 0x2C | 32 | RO | 0x0 | — | Output block word 3 |
| BLK-crypto | AES_IV0 | 0x30 | 32 | RW | 0x0 | — | IV, chaining value or counter word 0 |
| BLK-crypto | AES_IV1 | 0x34 | 32 | RW | 0x0 | — | IV, chaining value or counter word 1 |
| BLK-crypto | AES_IV2 | 0x38 | 32 | RW | 0x0 | — | IV, chaining value or counter word 2 |
| BLK-crypto | AES_IV3 | 0x3C | 32 | RW | 0x0 | — | IV, chaining value or counter word 3 |
| BLK-crypto | HASH_CTRL | 0x40 | 32 | RW | 0x0 | HMAC[0]; START[1]; FINAL[2]; KEY_SLOT[6:3] | HASH.START and HASH.FINAL |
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
| BLK-crypto | TRNG_STATUS | 0xA4 | 32 | RO | 0x0 | VALID[0]; HEALTH_FAIL[1]; CONFIGURED[2] | Entropy available and health-test result; no word is valid until TRNG_CFG is written |
| BLK-crypto | TRNG_CFG | 0xA8 | 32 | RW | 0x0 | RCT_CUT[5:0]; APT_CUT[17:8] | Repetition-count and adaptive-proportion cutoffs, written by the boot ROM from the entropy assessment |
| BLK-crypto | IRQ | 0xB0 | 32 | RW1C | 0x0 | AES_DONE[0]; HASH_DONE[1]; PKE_DONE[2]; TRNG_ALERT[3] | Interrupt causes |
| BLK-crypto | IRQ_EN | 0xB4 | 32 | RW | 0x0 | AES_DONE[0]; HASH_DONE[1]; PKE_DONE[2]; TRNG_ALERT[3] | Interrupt enables |
| BLK-crypto | AES_KEY0 | 0xC0 | 32 | WO | 0x0 | — | AES.KEY: key word 0 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY1 | 0xC4 | 32 | WO | 0x0 | — | AES.KEY: key word 1 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY2 | 0xC8 | 32 | WO | 0x0 | — | AES.KEY: key word 2 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY3 | 0xCC | 32 | WO | 0x0 | — | AES.KEY: key word 3 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY4 | 0xD0 | 32 | WO | 0x0 | — | AES.KEY: key word 4 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY5 | 0xD4 | 32 | WO | 0x0 | — | AES.KEY: key word 5 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY6 | 0xD8 | 32 | WO | 0x0 | — | AES.KEY: key word 6 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_KEY7 | 0xDC | 32 | WO | 0x0 | — | AES.KEY: key word 7 of key slot 0 (words 4 to 7 for AES-256); write-only |
| BLK-crypto | AES_GCM_ALEN | 0xE0 | 32 | RW | 0x0 | — | GCM associated-data length in bytes for the length block |
| BLK-crypto | AES_GCM_PLEN | 0xE4 | 32 | RW | 0x0 | — | GCM payload length in bytes for the length block |
| BLK-crypto | AES_TAG0 | 0xF0 | 32 | RO | 0x0 | — | GCM tag word 0, valid after the tag phase |
| BLK-crypto | AES_TAG1 | 0xF4 | 32 | RO | 0x0 | — | GCM tag word 1, valid after the tag phase |
| BLK-crypto | AES_TAG2 | 0xF8 | 32 | RO | 0x0 | — | GCM tag word 2, valid after the tag phase |
| BLK-crypto | AES_TAG3 | 0xFC | 32 | RO | 0x0 | — | GCM tag word 3, valid after the tag phase |
| BLK-sec-core | MBX_REQ0 | 0x00 | 32 | RW | 0x0 | OP[7:0]; VERSION[11:8]; KEY_SLOT[15:12]; MODE[18:16]; DIR[19] | Request word 0: mailbox opcode (MBX.CCM, MBX.ECDH, MBX.VERIFY, MBX.RANDOM, MBX.SIGN, MBX.CIPHER, MBX.SUSPEND), key slot, mode and direction |
| BLK-sec-core | MBX_REQ1 | 0x04 | 32 | RW | 0x0 | — | Request word 1: first operand address |
| BLK-sec-core | MBX_REQ2 | 0x08 | 32 | RW | 0x0 | — | Request word 2: second operand address |
| BLK-sec-core | MBX_REQ3 | 0x0C | 32 | RW | 0x0 | — | Request word 3: length or nonce word |
| BLK-sec-core | MBX_REQ4 | 0x10 | 32 | RW | 0x0 | — | Request word 4: output address |
| BLK-sec-core | MBX_REQ5 | 0x14 | 32 | RW | 0x0 | — | Request word 5: associated-data address or IV address |
| BLK-sec-core | MBX_REQ6 | 0x18 | 32 | RW | 0x0 | — | Request word 6: associated-data and tag lengths |
| BLK-sec-core | MBX_DOORBELL | 0x20 | 32 | WO | 0x0 | GO[0] | Hands the request to the secure core |
| BLK-sec-core | MBX_STATUS | 0x24 | 32 | RO | 0x0 | BUSY[0]; DONE[1]; ERR[2]; CODE[15:8] | Request state and result code |
| BLK-sec-core | MBX_RESP0 | 0x30 | 32 | RO | 0x0 | — | Response word 0 |
| BLK-sec-core | MBX_RESP1 | 0x34 | 32 | RO | 0x0 | — | Response word 1 |
| BLK-sec-core | MBX_IRQ | 0x40 | 32 | RW1C | 0x0 | DONE[0] | Response interrupt |
| BLK-sec-core | MBX_IRQ_EN | 0x44 | 32 | RW | 0x0 | DONE[0] | Response interrupt enable |
| BLK-otp-lc | LC_STATE | 0x00 | 32 | RO | 0x0 | STATE[7:0] | Lifecycle state |
| BLK-otp-lc | LC_TRANSITION | 0x04 | 32 | WO | 0x0 | TARGET[7:0]; GO[31] | LC.TRANSITION |
| BLK-otp-lc | LC_TOKEN0 | 0x10 | 32 | WO | 0x0 | — | Unlock token word 0 |
| BLK-otp-lc | LC_TOKEN1 | 0x14 | 32 | WO | 0x0 | — | Unlock token word 1 |
| BLK-otp-lc | LC_TOKEN2 | 0x18 | 32 | WO | 0x0 | — | Unlock token word 2 |
| BLK-otp-lc | LC_TOKEN3 | 0x1C | 32 | WO | 0x0 | — | Unlock token word 3 |
| BLK-otp-lc | OTP_ADDR | 0x20 | 32 | RW | 0x0 | ADDR[6:0] | OTP.READ and OTP.PROGRAM: word address of the 4 Kbit array |
| BLK-otp-lc | OTP_DATA | 0x24 | 32 | RO | 0x0 | — | OTP word read |
| BLK-otp-lc | OTP_STATUS | 0x28 | 32 | RO | 0x0 | BUSY[0]; ERR[1]; PROG_LOCKED[2] | OTP controller state; PROG_LOCKED outside the manufacturing and provisioning lifecycle states |
| BLK-otp-lc | OTP_WDATA | 0x2C | 32 | WO | 0x0 | — | OTP.PROGRAM: word to program |
| BLK-otp-lc | CTR_VALUE | 0x30 | 32 | RO | 0x0 | COUNT[6:0] | Anti-rollback counter, 64 steps |
| BLK-otp-lc | CTR_INCR | 0x34 | 32 | WO | 0x0 | GO[0] | CTR.INCREMENT |
| BLK-otp-lc | DBG_STATUS | 0x38 | 32 | RO | 0x0 | OPEN[0] | Debug enable as driven to BLK-debug |
| BLK-otp-lc | OTP_CMD | 0x3C | 32 | WO | 0x0 | READ[0]; PROGRAM[1] | Starts an OTP read or program of the word at OTP_ADDR |
| BLK-otp-lc | KEY_STATUS | 0x40 | 32 | RO | 0x0 | VALID[3:1] | OTP key slots 1 to 3 that hold a programmed key |
| BLK-nvm | NVM_CTRL | 0x00 | 32 | RW | 0x0 | OP[1:0]; GO[4]; IRQ_EN[5] | Application window: program a word or erase a page of the staging region |
| BLK-nvm | NVM_ADDR | 0x04 | 32 | RW | 0x0 | ADDR[19:2] | Application window: word address |
| BLK-nvm | NVM_WDATA | 0x08 | 32 | WO | 0x0 | — | Application window: word to program |
| BLK-nvm | NVM_STATUS | 0x0C | 32 | RO | 0x0 | BUSY[0]; DONE[1]; ERR[2]; PROT_ERR[3] | Application window state; PROT_ERR for an address outside the staging region |
| BLK-nvm | NVM_IRQ | 0x10 | 32 | RW1C | 0x0 | DONE[0]; ERR[1] | Program and erase interrupt causes |
| BLK-nvm | NVM_STAGE | 0x14 | 32 | RO | 0x0 | BASE[7:0]; PAGES[16:8] | Staging region the secure core set, in 4 KB pages |
| BLK-nvm | NVM_TIMING | 0x18 | 32 | RW | 0x1 | WAIT[2:0] | Read wait states of the system port |
| BLK-nvm | SEC_CTRL | 0x100 | 32 | RW | 0x0 | OP[1:0]; GO[4] | Secure window (prog_s only): program a word or erase a page of any region |
| BLK-nvm | SEC_ADDR | 0x104 | 32 | RW | 0x0 | ADDR[19:2] | Secure window: word address |
| BLK-nvm | SEC_WDATA | 0x108 | 32 | WO | 0x0 | — | Secure window: word to program |
| BLK-nvm | SEC_STATUS | 0x10C | 32 | RO | 0x0 | BUSY[0]; DONE[1]; ERR[2] | Secure window state |
| BLK-nvm | STAGE_CFG | 0x110 | 32 | RW | 0x0 | BASE[7:0]; PAGES[16:8] | Secure window: staging region the application domain may program |
| BLK-nvm | LOCK | 0x114 | 32 | RW1S | 0x0 | BOOT[0]; STAGE_CFG[1] | Secure window: locks the boot region and the staging configuration until reset |
| BLK-aon | PWR_EN | 0x00 | 32 | RW | 0x3F | SYS[0]; SRAM[1]; CORE[2]; NPU[3]; RADIO[4]; SEC[5] | Power-switch enables of the switchable domains |
| BLK-aon | PWR_ISO | 0x04 | 32 | RW | 0x0 | SYS[0]; SRAM[1]; CORE[2]; NPU[3]; RADIO[4]; SEC[5] | Isolation enables |
| BLK-aon | SRAM_RET | 0x08 | 32 | RW | 0x0 | RET_EN[0]; LS_EN[1] | Retention of the 16 KB bank and light sleep of the others (ret_o) |
| BLK-aon | WAKE_EN | 0x0C | 32 | RW | 0x0 | RTC[0]; GPIO[1]; COMP[2]; RADIO_TMR[3]; NPU[4]; PIN[5] | Wake-source enables |
| BLK-aon | WAKE_CAUSE | 0x10 | 32 | RW1C | 0x0 | RTC[0]; GPIO[1]; COMP[2]; RADIO_TMR[3]; NPU[4]; PIN[5] | Last wake cause |
| BLK-aon | RTC_COUNT | 0x14 | 32 | RO | 0x0 | — | RTC counter at 32.768 kHz |
| BLK-aon | RTC_CMP | 0x18 | 32 | RW | 0x0 | — | RTC compare, also the radio wake timer |
| BLK-aon | LF_SEL | 0x1C | 32 | RW | 0x0 | XTAL[0] | Low-frequency source: RC or crystal |
| BLK-aon | GLITCH | 0x20 | 32 | RW1C | 0x0 | VGLITCH[0]; CGLITCH[1]; BOR[2] | Glitch and brown-out events since the last clear |
| BLK-aon | STATE_REQ | 0x24 | 32 | RW | 0x0 | STATE[2:0] | Requested device state: Run, Listening, Sleep or Off |
| BLK-aon | WDT_CTRL | 0x28 | 32 | RW | 0x8 | EN[0]; RST_EN[1]; IRQ_EN[2]; PAUSE_LP[3] | Watchdog enable, reset and warning enables; PAUSE_LP pauses it in Listening and Sleep |
| BLK-aon | WDT_LOAD | 0x2C | 32 | RW | 0xFFFFFF | COUNT[23:0] | Watchdog reload value in 32.768 kHz ticks; the warning comes at half |
| BLK-aon | WDT_KICK | 0x30 | 32 | WO | 0x0 | — | Write the kick key to reload the watchdog |
| BLK-aon | WDT_COUNT | 0x34 | 32 | RO | 0x0 | COUNT[23:0] | Watchdog counter |
| BLK-aon | AON_IRQ | 0x38 | 32 | RW1C | 0x0 | RTC[0]; WDT_WARN[1]; WAKE[2]; GLITCH[3] | Always-on interrupt causes |
| BLK-aon | AON_IRQ_EN | 0x3C | 32 | RW | 0x0 | RTC[0]; WDT_WARN[1]; WAKE[2]; GLITCH[3] | Always-on interrupt enables |
| BLK-aon | IO_RET | 0x40 | 32 | RW | 0x0 | HOLD[0] | GPIO pads held by their retention latches; the sequencer sets it before PD_SYS goes down, firmware clears it after restoring the peripherals |
| BLK-aon | FLL_CTRL | 0x44 | 32 | RW | 0x1 | EN[0]; REF_XO[1] | RC-oscillator trim loop and its reference (32.768 kHz or the 32 MHz crystal) |
| BLK-aon | FLL_STATUS | 0x48 | 32 | RO | 0x0 | LOCK[0]; TRIM[15:8] | Trim loop state |
| BLK-aon | XO_CTRL | 0x4C | 32 | RW | 0x0 | EN[0] | 32 MHz crystal oscillator enable before a radio event |
| BLK-aon | XO_STATUS | 0x50 | 32 | RO | 0x0 | READY[0] | Crystal settled |
| BLK-aon | PMU_CTRL | 0x54 | 32 | RW | 0x3 | BUCK_EN[0]; LDO_SLEEP[1] | Buck converter in the active states, LDO in Sleep |
| BLK-aon | SEC_WARM | 0x100 | 32 | RW | 0x0 | WARM[0] | Secure registers (sec_s only): a wrapped session blob is waiting; cleared by power-on reset |
| BLK-aon | SEC_BLOB | 0x104 | 32 | RW | 0x0 | ADDR[31:2] | Secure registers: address of the wrapped blob in the retention bank |
| BLK-aon | SEC_CNT | 0x108 | 32 | RW | 0x0 | — | Secure registers: restore counter, associated data of the blob |
| BLK-aon | SEC_BOOT | 0x10C | 32 | RW1S | 0x0 | OK[0] | Secure registers: secure boot verified (boot_ok); cleared only by rst_sys_n |
| BLK-aon | SEC_ALERT | 0x110 | 32 | RW1C | 0x0 | VGLITCH[0]; CGLITCH[1]; BOR[2]; DBG_REQ[3] | Secure registers: security events behind sec_alert_o |
| BLK-sys-bus | DMA0_SRC | 0x00 | 32 | RW | 0x0 | — | Channel 0 source address |
| BLK-sys-bus | DMA0_DST | 0x04 | 32 | RW | 0x0 | — | Channel 0 destination address |
| BLK-sys-bus | DMA0_LEN | 0x08 | 32 | RW | 0x0 | LEN[15:0] | Channel 0 length in bytes |
| BLK-sys-bus | DMA0_CTRL | 0x0C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3]; IRQ_EN[7] | Channel 0 control; REQ_SEL picks one of the 11 peripheral requests |
| BLK-sys-bus | DMA1_SRC | 0x10 | 32 | RW | 0x0 | — | Channel 1 source address |
| BLK-sys-bus | DMA1_DST | 0x14 | 32 | RW | 0x0 | — | Channel 1 destination address |
| BLK-sys-bus | DMA1_LEN | 0x18 | 32 | RW | 0x0 | LEN[15:0] | Channel 1 length in bytes |
| BLK-sys-bus | DMA1_CTRL | 0x1C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3]; IRQ_EN[7] | Channel 1 control; REQ_SEL picks one of the 11 peripheral requests |
| BLK-sys-bus | DMA2_SRC | 0x20 | 32 | RW | 0x0 | — | Channel 2 source address |
| BLK-sys-bus | DMA2_DST | 0x24 | 32 | RW | 0x0 | — | Channel 2 destination address |
| BLK-sys-bus | DMA2_LEN | 0x28 | 32 | RW | 0x0 | LEN[15:0] | Channel 2 length in bytes |
| BLK-sys-bus | DMA2_CTRL | 0x2C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3]; IRQ_EN[7] | Channel 2 control; REQ_SEL picks one of the 11 peripheral requests |
| BLK-sys-bus | DMA3_SRC | 0x30 | 32 | RW | 0x0 | — | Channel 3 source address |
| BLK-sys-bus | DMA3_DST | 0x34 | 32 | RW | 0x0 | — | Channel 3 destination address |
| BLK-sys-bus | DMA3_LEN | 0x38 | 32 | RW | 0x0 | LEN[15:0] | Channel 3 length in bytes |
| BLK-sys-bus | DMA3_CTRL | 0x3C | 32 | RW | 0x0 | START[0]; INC_SRC[1]; INC_DST[2]; REQ_SEL[6:3]; IRQ_EN[7] | Channel 3 control; REQ_SEL picks one of the 11 peripheral requests |
| BLK-sys-bus | DMA_STATUS | 0x40 | 32 | RO | 0x0 | BUSY[3:0] | Busy channels |
| BLK-sys-bus | DMA_IRQ | 0x44 | 32 | RW1C | 0x0 | DONE[3:0] | Channel done interrupts |
| BLK-sys-bus | FILTER_ERR | 0x48 | 32 | RW1C | 0x0 | HIT[0]; MASTER[3:1] | Secure-range filter: an access was refused, and by which master |
| BLK-sys-bus | FILTER_ADDR | 0x4C | 32 | RO | 0x0 | — | Address of the last refused access |
| BLK-periph | GPIO_OUT | 0x000 | 32 | RW | 0x0 | OUT[23:0] | GPIO output levels |
| BLK-periph | GPIO_IN | 0x004 | 32 | RO | 0x0 | IN[23:0] | GPIO input levels |
| BLK-periph | GPIO_DIR | 0x008 | 32 | RW | 0x0 | OE[23:0] | GPIO output enables |
| BLK-periph | GPIO_FUNC0 | 0x00C | 32 | RW | 0x0 | PIN0_15[31:0] | Pin functions of GPIO 0 to 15, two bits each |
| BLK-periph | GPIO_FUNC1 | 0x010 | 32 | RW | 0x0 | PIN16_23[15:0] | Pin functions of GPIO 16 to 23 |
| BLK-periph | GPIO_IRQ_EN | 0x014 | 32 | RW | 0x0 | EN[23:0] | GPIO interrupt enables |
| BLK-periph | GPIO_IRQ_TYPE | 0x018 | 32 | RW | 0x0 | EDGE[23:0] | Edge (1) or level (0) interrupt per pin |
| BLK-periph | GPIO_IRQ_POL | 0x01C | 32 | RW | 0x0 | HIGH[23:0] | Rising or high (1), falling or low (0) |
| BLK-periph | GPIO_IRQ | 0x020 | 32 | RW1C | 0x0 | PEND[23:0] | GPIO interrupt causes |
| BLK-periph | GPIO_PU | 0x024 | 32 | RW | 0x0 | PU[23:0] | Pull-up enables (pad_ctl_o) |
| BLK-periph | GPIO_PD | 0x028 | 32 | RW | 0x0 | PD[23:0] | Pull-down enables (pad_ctl_o) |
| BLK-periph | GPIO_IE | 0x02C | 32 | RW | 0x0 | IE[23:0] | Input-buffer enables (pad_ctl_o) |
| BLK-periph | UART0_DATA | 0x100 | 32 | RW | 0x0 | DATA[7:0] | UART 0 transmit and receive byte |
| BLK-periph | UART0_CTRL | 0x104 | 32 | RW | 0x0 | DIV[15:0]; EN[16]; IRQ_EN[19:17] | UART 0 baud divider, enable and interrupt enables |
| BLK-periph | UART0_STATUS | 0x108 | 32 | RO | 0x0 | TX_FULL[0]; RX_VALID[1]; ERR[2] | UART 0 state |
| BLK-periph | UART0_IRQ | 0x10C | 32 | RW1C | 0x0 | TX_EMPTY[0]; RX_VALID[1]; ERR[2] | UART 0 interrupt causes |
| BLK-periph | UART1_DATA | 0x110 | 32 | RW | 0x0 | DATA[7:0] | UART 1 transmit and receive byte |
| BLK-periph | UART1_CTRL | 0x114 | 32 | RW | 0x0 | DIV[15:0]; EN[16]; IRQ_EN[19:17] | UART 1 baud divider, enable and interrupt enables |
| BLK-periph | UART1_STATUS | 0x118 | 32 | RO | 0x0 | TX_FULL[0]; RX_VALID[1]; ERR[2] | UART 1 state |
| BLK-periph | UART1_IRQ | 0x11C | 32 | RW1C | 0x0 | TX_EMPTY[0]; RX_VALID[1]; ERR[2] | UART 1 interrupt causes |
| BLK-periph | SPI0_DATA | 0x200 | 32 | RW | 0x0 | DATA[7:0] | SPI 0 data |
| BLK-periph | SPI0_CTRL | 0x204 | 32 | RW | 0x0 | DIV[7:0]; MODE[9:8]; CS[11:10]; EN[12]; IRQ_EN[13] | SPI 0 clock divider, mode, chip select and interrupt enable |
| BLK-periph | SPI0_STATUS | 0x208 | 32 | RO | 0x0 | BUSY[0]; RX_VALID[1] | SPI 0 state |
| BLK-periph | SPI0_IRQ | 0x20C | 32 | RW1C | 0x0 | DONE[0] | SPI 0 interrupt cause |
| BLK-periph | SPI1_DATA | 0x210 | 32 | RW | 0x0 | DATA[7:0] | SPI 1 data |
| BLK-periph | SPI1_CTRL | 0x214 | 32 | RW | 0x0 | DIV[7:0]; MODE[9:8]; CS[11:10]; EN[12]; IRQ_EN[13] | SPI 1 clock divider, mode, chip select and interrupt enable |
| BLK-periph | SPI1_STATUS | 0x218 | 32 | RO | 0x0 | BUSY[0]; RX_VALID[1] | SPI 1 state |
| BLK-periph | SPI1_IRQ | 0x21C | 32 | RW1C | 0x0 | DONE[0] | SPI 1 interrupt cause |
| BLK-periph | I2C0_DATA | 0x300 | 32 | RW | 0x0 | DATA[7:0] | I2C 0 data |
| BLK-periph | I2C0_CTRL | 0x304 | 32 | RW | 0x0 | DIV[15:0]; START[16]; STOP[17]; ACK[18]; EN[19]; IRQ_EN[20] | I2C 0 control |
| BLK-periph | I2C0_STATUS | 0x308 | 32 | RO | 0x0 | BUSY[0]; NACK[1]; ARB_LOST[2] | I2C 0 state |
| BLK-periph | I2C0_IRQ | 0x30C | 32 | RW1C | 0x0 | DONE[0]; NACK[1]; ARB_LOST[2] | I2C 0 interrupt causes |
| BLK-periph | I2C1_DATA | 0x310 | 32 | RW | 0x0 | DATA[7:0] | I2C 1 data |
| BLK-periph | I2C1_CTRL | 0x314 | 32 | RW | 0x0 | DIV[15:0]; START[16]; STOP[17]; ACK[18]; EN[19]; IRQ_EN[20] | I2C 1 control |
| BLK-periph | I2C1_STATUS | 0x318 | 32 | RO | 0x0 | BUSY[0]; NACK[1]; ARB_LOST[2] | I2C 1 state |
| BLK-periph | I2C1_IRQ | 0x31C | 32 | RW1C | 0x0 | DONE[0]; NACK[1]; ARB_LOST[2] | I2C 1 interrupt causes |
| BLK-periph | TIMER0_CTRL | 0x400 | 32 | RW | 0x0 | EN[0]; ONESHOT[1]; IRQ_EN[2]; CAPT_EN[3]; PRESCALE[15:8] | Timer 0 control and prescaler |
| BLK-periph | TIMER0_LOAD | 0x404 | 32 | RW | 0x0 | — | Timer 0 reload value |
| BLK-periph | TIMER0_COUNT | 0x408 | 32 | RO | 0x0 | — | Timer 0 counter |
| BLK-periph | TIMER0_CMP | 0x40C | 32 | RW | 0x0 | — | Timer 0 compare value |
| BLK-periph | TIMER0_CAPT | 0x410 | 32 | RO | 0x0 | — | Timer 0 capture value |
| BLK-periph | TIMER0_IRQ | 0x414 | 32 | RW1C | 0x0 | MATCH[0]; CAPT[1]; WRAP[2] | Timer 0 interrupt causes |
| BLK-periph | TIMER1_CTRL | 0x420 | 32 | RW | 0x0 | EN[0]; ONESHOT[1]; IRQ_EN[2]; CAPT_EN[3]; PRESCALE[15:8] | Timer 1 control and prescaler |
| BLK-periph | TIMER1_LOAD | 0x424 | 32 | RW | 0x0 | — | Timer 1 reload value |
| BLK-periph | TIMER1_COUNT | 0x428 | 32 | RO | 0x0 | — | Timer 1 counter |
| BLK-periph | TIMER1_CMP | 0x42C | 32 | RW | 0x0 | — | Timer 1 compare value |
| BLK-periph | TIMER1_CAPT | 0x430 | 32 | RO | 0x0 | — | Timer 1 capture value |
| BLK-periph | TIMER1_IRQ | 0x434 | 32 | RW1C | 0x0 | MATCH[0]; CAPT[1]; WRAP[2] | Timer 1 interrupt causes |
| BLK-periph | ADC_CTRL | 0x500 | 32 | RW | 0x0 | EN[0]; CH[3:1]; START[4]; CONT[5]; DMA_EN[6]; IRQ_EN[7] | ADC enable, channel, start, continuous mode, DMA and interrupt enables |
| BLK-periph | ADC_DATA | 0x504 | 32 | RO | 0x0 | CODE[11:0] | 12-bit conversion result |
| BLK-periph | ADC_IRQ | 0x508 | 32 | RW1C | 0x0 | DONE[0]; OVR[1] | ADC interrupt causes |
| BLK-periph | ADC_RATE | 0x50C | 32 | RW | 0x140 | DIV[15:0] | Sample-rate divider of clk_sys in continuous mode |
| BLK-pilot-hostif | CMD | 0x00 | 8 | WO | 0x0 | OP[7:0] | Pilot command byte (PILOT.LOADW, PILOT.MAC, PILOT.AES, PILOT.TEST) |
| BLK-pilot-hostif | STATUS | 0x01 | 8 | RO | 0x1 | IDLE[0]; DONE[1]; TEST[2] | Pilot state on the output pins |
| BLK-pilot-hostif | TESTSEL | 0x02 | 8 | RW | 0x0 | SEL[3:0] | Read-out select: accumulators or AES state |

## 3. Generated files

The register-map skill's `regmap.py` script writes one SystemRDL `addrmap` per block to `rtl/regs/<block>.rdl` (`app-core.rdl`, `npu.rdl`, `afe.rdl`, `crypto.rdl`, `sec-core.rdl`, `otp-lc.rdl`, `nvm.rdl`, `aon.rdl`, `sys-bus.rdl`, `periph.rdl`, `pilot-hostif.rdl`); they are generated, never edited. PeakRDL turns them into register RTL and C headers in S6; until then `regmap.py --check` and `npu-lint` are the checks (the RDL has not been compiled with a SystemRDL compiler in this program).

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| compiler-engineer | registers | 2026-12-17 | Reviewed for firmware: every ISA command has its registers (NPU listen and decision, front end, AES key words and GCM, OTP programming, NVM program and erase), every interrupt has a cause and an enable, timers, watchdog and the interrupt controller are present; signed by the role agent in the example's rework, to be confirmed by the product owner at G4 |
| rtl-designer | registers | 2026-12-17 | Offsets aligned and non-overlapping; `regmap.py --check` clean |

## Sources

- [S1] Project file `docs/architecture-and-plan/architecture/isa.md` (SECUREIOTMCU-AP-ISA): commands, descriptors and their blocks.
- [S2] Project file `docs/architecture-and-plan/architecture/numerics.md` (SECUREIOTMCU-AP-NUMERICS): requantisation factor range of the front end's output (multiplier in [2^30, 2^31), shift 31 to 62) and the MLPerf Tiny feature settings behind the front end's reset values.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (SECUREIOTMCU-AP-MICROARCH-SPEC), section 4: key slots, interrupt order and pin assignments.

## Assumptions

- [A1] Window sizes and the gaps left for growth (0x100 per peripheral instance group, 0x10 per DMA channel, 0x100 for the secure windows) are the RTL designer's choice; the bus decoder in S6 fixes the base addresses.
- [A2] NVM erase granularity of 4 KB pages (256 pages in 1 MB), a typical embedded-flash page; the foundry's macro fixes it when ADR-0008 is accepted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First register map: 128 registers over 8 blocks, implementing the commands of `isa.md` [S1] |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: 239 registers over 11 blocks; the interrupt controller and machine timer (BLK-app-core), the NPU's listen and decision registers, the audio front end (BLK-afe), the NVM program, erase and staging-region windows (REQ-SW-003), OTP programming and key status, the watchdog, FLL, crystal, PMU, IO-retention and secure always-on registers, the secure-range filter record, GPIO, UART, SPI, I2C and ADC interrupt causes and enables, two timers, AES key words, GCM lengths and tag, 4-bit key slots, TRNG cutoffs; PDM registers moved from BLK-periph to BLK-afe; Sign-off table |
