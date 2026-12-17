# SIM-1 command and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-ISA | 0.2 | Draft | 2026-12-17 | compiler-engineer |

SIM-1 has no instruction set of its own: its cores are standard RV32IMC (ADR-0005). Following the skill's rule for other SoCs, this table lists the programming model of its engines: the NPU's command descriptors, the audio front end's and the crypto engines' register-triggered commands, the secure mailbox's request descriptors and the pilot's pin commands. Each data-transforming command names the Numerics rows (`numerics.md`) it computes; `—` marks a command that only moves, loads or configures.

## 1. Programming model

- **NPU (BLK-npu), run mode.** The application core's driver writes 32-byte descriptors (section 4) into a ring in application SRAM and rings `DOORBELL`; the engine fetches each descriptor, streams the layer's weights and per-channel parameters from NVM over its weight port, reads and writes activations in SRAM, and raises `IRQ.DONE`. One WL-01 inference is 22 descriptors [A1].
- **NPU, listen mode (the Listening state).** The driver writes the WL-01 chain once (at `LISTEN_BASE`, ending in NPU.DETECT and NPU.END), sets the decision registers (`DET_*`), arms the sequencer (`LISTEN_CTRL.ARM`) and the front end, then powers the core down (`power-states.md`: Listening). From then on no core runs: every fifth MFCC frame the audio front end pulses `feat_rdy`, the sequencer runs the chain on the freshly written feature window, NPU.DETECT updates the vote and, on a keyword, drives the wake request to BLK-aon, which powers the application core up (listening exit within 50 µs [S2]). The chain and its parameters stay in the 16 KB retained bank, the weights in NVM.
- **Audio front end (BLK-afe).** Register-configured (AFE.MELLOAD fills the mel and DCT coefficient memory from tables the SDK generates for the model's feature settings; AFE.START enables the PDM clock, the decimator and the frame pipeline). It writes 10 INT8 features per 20 ms frame into a 49-frame window in SRAM by its own DMA and pulses `feat_rdy` every `HOP_FRAMES` frames.
- **Crypto engines (BLK-crypto).** Register-triggered commands (Format `CSR`) issued only by the secure core over the secure bus: a command register with the opcode, operand registers or FIFOs, a status register and an interrupt. The AES engine keeps the CBC chaining value or the CTR counter in its IV registers and computes GHASH for GCM. The big-number engine runs programs loaded into its own instruction memory [S1].
- **Secure mailbox (BLK-sec-core).** The application domain requests security services with descriptors written into the mailbox registers; the secure core checks the request, runs it on BLK-crypto with keys that never leave the secure domain, moves payloads with its own SRAM master, and returns a status and the result (ADR-0006).
- **OTP and lifecycle (BLK-otp-lc).** Register commands from the secure core only.
- **Pilot (BLK-pilot-hostif).** Byte commands over the Tiny Tapeout input pins, followed by their operand bytes; results stream back over the output pins (ADR-0001).

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x01 | NPU.CONV2D | descriptor | input, output and NVM weight addresses, height, width, input and output channels, kernel height and width, stride, padding, ReLU flag | INT8 convolution with INT32 accumulation, per-channel requantisation to INT8 and optional ReLU | convolution; requantize | BLK-npu | REQ-PERF-001, REQ-NUM-001 |
| 0x02 | NPU.DWCONV | descriptor | as NPU.CONV2D, one filter per channel | INT8 depthwise convolution, INT32 accumulation, requantisation | depthwise convolution; requantize | BLK-npu | REQ-PERF-001, REQ-NUM-001 |
| 0x03 | NPU.PWCONV | descriptor | input, output and NVM weight addresses, positions, input and output channels, ReLU flag | INT8 1x1 convolution (the WL-15 layer), INT32 bias and accumulation, per-channel requantisation, ReLU | pointwise convolution layer | BLK-npu | REQ-PERF-001, REQ-PERF-007, REQ-NUM-001 |
| 0x04 | NPU.FC | descriptor | input, output and NVM weight addresses, input and output sizes, ReLU flag | INT8 dense layer (matrix-vector) with weights streamed from NVM | GEMM; requantize | BLK-npu | REQ-PERF-002, REQ-MEM-003 |
| 0x05 | NPU.QPARAM | descriptor | NVM address of the per-channel table, channel count | Load per-channel INT32 biases, 31-bit multipliers and shifts into the engine | — | BLK-npu | REQ-NUM-001 |
| 0x06 | NPU.AVGPOOL | descriptor | input and output addresses, height, width, channels | Global average pool per channel with TFLM rounding | average pooling | BLK-npu | REQ-PERF-001 |
| 0x07 | NPU.DETECT | descriptor | logits address, class count | Arg-max, threshold, class mask and M-of-N vote from the `DET_*` registers; result to `DET_RESULT`; wake request on a keyword | keyword detection | BLK-npu | REQ-PWR-003 |
| 0x08 | NPU.FENCE | descriptor | none | Wait until every earlier descriptor has written its outputs | — | BLK-npu | — |
| 0x09 | NPU.IRQ | descriptor | interrupt cause | Raise the completion interrupt | — | BLK-npu | REQ-PERF-001 |
| 0x0A | NPU.END | descriptor | none | End a listen chain; the sequencer waits for the next `feat_rdy` | — | BLK-npu | REQ-PWR-003 |
| 0x10 | AFE.START | CSR | frame length and hop, mel bands, DCT outputs, output multiplier, shift and zero point, feature address, frames per trigger (the FFT is fixed at 512 points) | Start the front end: PDM decimation to 16 kHz, MFCC per frame, INT8 features to SRAM, `feat_rdy` to the NPU | PDM decimation; MFCC; requantize | BLK-afe | REQ-IF-006, REQ-PWR-003 |
| 0x11 | AFE.MELLOAD | CSR | coefficient address and words | Write the mel-weight and DCT coefficient memory | — | BLK-afe | REQ-SW-002 |
| 0x20 | AES.KEY | CSR | key slot (4 bits) or key words, key length 128 or 256 | Load an AES key into the key register; key expansion runs inside AES.CRYPT | — | BLK-crypto | REQ-SEC-004 |
| 0x21 | AES.CRYPT | CSR | mode (ECB, CBC, CTR, GCM), direction, IV or counter, counter width, GCM phase and lengths, data words | Encrypt or decrypt one 16-byte block on the masked datapath; chain in the IV registers; GHASH for GCM; tag on the final phase | AES encrypt; AES decrypt; AES-CBC encrypt; AES-CBC decrypt; AES-CTR; AES-GCM encrypt; AES-GCM decrypt | BLK-crypto | REQ-SEC-004, REQ-PERF-005 |
| 0x28 | HASH.START | CSR | mode (SHA-256 or HMAC-SHA-256), key slot | Start a digest; message words go to the message FIFO | SHA-256; HMAC-SHA-256 | BLK-crypto | REQ-SEC-005, REQ-PERF-004 |
| 0x29 | HASH.FINAL | CSR | message length in bits | Pad, finish and expose the 256-bit digest | SHA-256; HMAC-SHA-256 | BLK-crypto | REQ-SEC-005 |
| 0x30 | PKE.LOAD | CSR | program and data words | Load a program and its operands into the big-number engine's memories | — | BLK-crypto | REQ-SEC-006, REQ-SEC-012 |
| 0x31 | PKE.EXEC | CSR | entry point | Run a loaded program (P-256 ECDSA verify or sign, ECDH) and report its status | ECDH P-256; ECDSA P-256 verify; ECDSA P-256 sign | BLK-crypto | REQ-SEC-006, REQ-PERF-006, REQ-PERF-004 |
| 0x38 | TRNG.READ | CSR | none | Read one 32-bit entropy word with its health-test status | TRNG health tests | BLK-crypto | REQ-SEC-007 |
| 0x40 | MBX.CCM | descriptor | key slot, nonce, header, payload address and length, tag length, direction | Secure core runs AES-CCM for the application domain | AES-CCM encrypt; AES-CCM decrypt | BLK-sec-core | REQ-PERF-005, REQ-SEC-003 |
| 0x41 | MBX.ECDH | descriptor | key slot, peer public point address | Secure core computes a P-256 shared secret into a key slot | ECDH P-256 | BLK-sec-core | REQ-PERF-006, REQ-SEC-003 |
| 0x42 | MBX.VERIFY | descriptor | image address and length, signature address, version | Secure core verifies a signed update and its anti-rollback version | SHA-256; ECDSA P-256 verify | BLK-sec-core | REQ-SEC-001, REQ-SEC-002, REQ-SW-003 |
| 0x43 | MBX.RANDOM | descriptor | output address and length | Secure core returns health-tested random bytes from the TRNG | TRNG health tests | BLK-sec-core | REQ-SEC-007 |
| 0x44 | MBX.SIGN | descriptor | message address and length, key slot, output address | Secure core signs a message with a device key (attestation) | SHA-256; ECDSA P-256 sign | BLK-sec-core | REQ-SEC-006 |
| 0x45 | MBX.CIPHER | descriptor | key slot, mode, IV, associated data, payload address and length, direction | Secure core runs AES-ECB, CBC, CTR or GCM over a buffer for storage encryption | AES encrypt; AES decrypt; AES-CBC encrypt; AES-CBC decrypt; AES-CTR; AES-GCM encrypt; AES-GCM decrypt | BLK-sec-core | REQ-SEC-004, REQ-SEC-003 |
| 0x46 | MBX.SUSPEND | descriptor | retention-bank blob address | Secure core wraps its session keys with AES-GCM under a device key into the retained bank, then signals that PD_SEC may power down | AES-GCM encrypt | BLK-sec-core | REQ-SEC-003, REQ-PWR-004 |
| 0x50 | LC.TRANSITION | CSR | target state, unlock-token digest | Move the lifecycle state; open or close debug when the token's digest (HASH.START) matches OTP | — | BLK-otp-lc | REQ-SEC-008 |
| 0x51 | OTP.READ | CSR | word address | Read an OTP word to the secure core | — | BLK-otp-lc | REQ-MEM-005 |
| 0x52 | CTR.INCREMENT | CSR | none | Advance the monotonic anti-rollback counter | — | BLK-otp-lc | REQ-SEC-002 |
| 0x53 | OTP.PROGRAM | CSR | word address, data | Program an OTP word in the manufacturing or provisioning lifecycle state only | — | BLK-otp-lc | REQ-MEM-005, REQ-SEC-001 |
| 0x60 | PILOT.LOADW | pin | byte count, bytes | Load weights or activations into the 32-byte buffer | — | BLK-pilot-hostif | REQ-IF-010, REQ-MEM-006 |
| 0x61 | PILOT.MAC | pin | lane count, multiplier, shift | Run one MAC, requantise and clamp step on the four lanes | pointwise convolution layer | BLK-pilot-mac | REQ-PERF-007, REQ-PERF-011 |
| 0x62 | PILOT.AES | pin | 16 key bytes, 16 block bytes | Encrypt one AES-128 block on the 8-bit serial core | AES encrypt | BLK-pilot-aes | REQ-PERF-008 |
| 0x63 | PILOT.TEST | pin | read-out select | Stream accumulators or the AES state to the output pins | — | BLK-pilot-hostif | REQ-DBG-002 |

## 3. Compiler mapping

| Operator (workload-analysis.md) | Commands | Note |
| --- | --- | --- |
| WL-01 first convolution 10x4 | NPU.QPARAM, NPU.CONV2D | Stride 2, same padding, over the 49 × 10 feature window |
| WL-01 depthwise convolutions | NPU.QPARAM, NPU.DWCONV | 16 channels per cycle |
| WL-01 pointwise convolutions, WL-15 layer | NPU.QPARAM, NPU.PWCONV | The golden function `npu_golden.conv.pointwise_layer_i8` |
| WL-01 average pool 25x5 | NPU.AVGPOOL | TFLM rounding |
| WL-01 fully connected and keyword decision | NPU.QPARAM, NPU.FC, NPU.DETECT | Softmax is not computed: the arg-max of the logits equals the arg-max of the probabilities |
| WL-04 dense layers | NPU.QPARAM, NPU.FC | Weights streamed from NVM |
| WL-07 front end | AFE.MELLOAD once, AFE.START | Features land where NPU.CONV2D reads them |
| WL-08 SHA-256 of the image | HASH.START, HASH.FINAL | Issued by the boot ROM |
| WL-08 ECDSA P-256 verify, WL-10 scalar multiplication | PKE.LOAD, PKE.EXEC; MBX.ECDH for the application | |
| WL-09 AES-128 blocks and CCM sequencing | MBX.CCM, then AES.KEY and AES.CRYPT in CBC and CTR passes by the secure core | 35 block operations per 251-byte packet |
| WL-08 boot ROM and lifecycle checks | OTP.READ and secure-core firmware | |

TFLite operators the NPU does not run (any operator outside this table, and a layer whose requantisation factor is one or more) fall back to TFLM's reference kernels on the application core in the Run state; the compiler refuses such a model for listen mode, because no core runs in Listening. WL-01 and WL-04 need no fallback.

## 4. NPU descriptor layout

Every descriptor is 32 bytes, eight little-endian 32-bit words, and the ring is 32-byte aligned (`RING_BASE.ADDR[31:5]`, `LISTEN_BASE.ADDR[31:5]`) [A1]:

| Word | Bits | Field |
| --- | --- | --- |
| 0 | 7:0, 11:8, 12, 15:13, 31:16 | opcode, version (1), ReLU, padding (0 same, 1 valid), stride height and width (2 bits each) |
| 1 | 31:0 | input address (SRAM) |
| 2 | 31:0 | output address (SRAM) |
| 3 | 31:0 | weight or parameter address (NVM) |
| 4 | 15:0, 31:16 | height, width (or positions, or input size) |
| 5 | 15:0, 31:16 | input channels, output channels (or output size, or class count) |
| 6 | 7:0, 15:8 | kernel height, kernel width |
| 7 | 31:0 | reserved, written as 0 |

NPU.DETECT reads its threshold, class mask and vote parameters from registers (`DET_*`), not from the descriptor, so the driver can tune them without rewriting the listen chain. The engine refuses a version it does not implement (`STATUS.VERSION_ERR`).

## Sources

- [S1] lowRISC, OpenTitan OTBN introduction, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn` (own instruction and data memories; programs per algorithm), accessed 2026-12-16.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): listening exit latency tree, 50 µs from a detected keyword to the application core running.

## Assumptions

- [A1] Descriptor size of 32 bytes: one word of opcode, version and flags, three 32-bit addresses, three words of packed shape fields and one reserved word. WL-01 has ten weighted layers (one convolution, four depthwise, four pointwise, one classifier), each needing an NPU.QPARAM and a layer command (20), plus NPU.AVGPOOL and NPU.DETECT: 22 descriptors; the run-mode chain adds NPU.FENCE and NPU.IRQ, the listen chain NPU.END.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First command set: 7 NPU descriptors, 8 crypto commands, 4 mailbox requests, 3 lifecycle commands, 4 pilot commands |
| 0.2 | 2026-12-17 | compiler-engineer | Numerics column on every command; listen mode for the Listening state (NPU.AVGPOOL, NPU.DETECT, NPU.END, AFE.START, AFE.MELLOAD), so no core runs in Listening; AES.CRYPT modes and GHASH named; MBX.SIGN, MBX.CIPHER, MBX.SUSPEND and OTP.PROGRAM added; 4-bit key slots; descriptor layout fixed against the register map (`LISTEN_BASE`, `DET_*`, the front end's `FRAME_CFG`, `MEL_CFG`, `QMULT`, `QSHIFT`, `QZP`, `FEAT_DST`, `HOP_FRAMES` and `COEF_*`, AES `KEY_SLOT[8:5]` and `AES_KEY*`) |
