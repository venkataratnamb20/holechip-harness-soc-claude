# SIM-1 command and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-ISA | 0.1 | Draft | 2026-12-16 | compiler-engineer |

SIM-1 has no instruction set of its own: its cores are standard RV32IMC (ADR-0005). Following the skill's rule for other SoCs, this table lists the programming model of its engines: the NPU's command descriptors, the crypto engines' register-triggered commands, the secure mailbox's request descriptors and the pilot's pin commands.

## 1. Programming model

- **NPU (BLK-npu).** The application core's driver writes 32-byte descriptors [A1] into a ring in application SRAM and rings a doorbell register; the engine fetches each descriptor, streams the layer's weights from NVM over its weight port, reads and writes activations in SRAM, and raises an interrupt on `NPU.IRQ`. One inference of WL-01 is 22 descriptors [A1], so the core sleeps during the whole inference, which the energy KPI (KPI-03) and the listening state rely on. Every descriptor carries a 4-bit version; the engine refuses a version it does not implement.
- **Crypto engines (BLK-crypto).** Register-triggered commands (Format `CSR`) issued only by the secure core over the secure bus: a command register with the opcode, operand registers or FIFOs, a status register and an interrupt. The big-number engine runs programs loaded into its own instruction memory [S1].
- **Secure mailbox (BLK-sec-core).** The application domain requests security services with descriptors written into the mailbox registers; the secure core checks the request, runs it on BLK-crypto with keys that never leave the secure domain, and returns a status and the result (ADR-0006).
- **OTP and lifecycle (BLK-otp-lc).** Register commands from the secure core only.
- **Pilot (BLK-pilot-hostif).** Byte commands over the Tiny Tapeout input pins, followed by their operand bytes; results stream back over the output pins (ADR-0001).

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Block | Req |
| --- | --- | --- | --- | --- | --- | --- |
| 0x01 | NPU.CONV2D | descriptor | input and output SRAM addresses, NVM weight address, height, width, input and output channels, kernel size, stride, padding, quantisation table address, ReLU flag | INT8 convolution with INT32 accumulation, per-channel requantisation to INT8 and optional ReLU | BLK-npu | REQ-PERF-001, REQ-NUM-001 |
| 0x02 | NPU.DWCONV | descriptor | as NPU.CONV2D, one filter per channel | INT8 depthwise convolution, INT32 accumulation, requantisation | BLK-npu | REQ-PERF-001, REQ-NUM-001 |
| 0x03 | NPU.PWCONV | descriptor | input and output addresses, NVM weight address, positions, input and output channels, quantisation table address, ReLU flag | INT8 1x1 convolution (the WL-15 layer), INT32 bias and accumulation, per-channel requantisation, ReLU | BLK-npu | REQ-PERF-001, REQ-PERF-007, REQ-NUM-001 |
| 0x04 | NPU.FC | descriptor | input and output addresses, NVM weight address, input and output sizes, quantisation table address, ReLU flag | INT8 dense layer (matrix-vector) with weights streamed from NVM | BLK-npu | REQ-PERF-002, REQ-MEM-003 |
| 0x05 | NPU.QPARAM | descriptor | quantisation table address, channel count | Load per-channel INT32 biases, multipliers and shifts into the engine | BLK-npu | REQ-NUM-001 |
| 0x08 | NPU.FENCE | descriptor | none | Wait until every earlier descriptor has written its outputs | BLK-npu | — |
| 0x09 | NPU.IRQ | descriptor | interrupt cause | Raise the completion interrupt that wakes the application core | BLK-npu | REQ-PWR-003 |
| 0x20 | AES.KEY | CSR | key slot or key words, key length 128 or 256 | Load an AES key from a key slot or registers | BLK-crypto | REQ-SEC-004 |
| 0x21 | AES.CRYPT | CSR | mode (ECB, CBC, CTR, GCM), direction, IV, data words | Encrypt or decrypt one 16-byte block on the masked datapath | BLK-crypto | REQ-SEC-004, REQ-PERF-005 |
| 0x28 | HASH.START | CSR | mode (SHA-256 or HMAC-SHA-256), key slot | Start a digest; message words go to the message FIFO | BLK-crypto | REQ-SEC-005, REQ-PERF-004 |
| 0x29 | HASH.FINAL | CSR | message length in bits | Pad, finish and expose the 256-bit digest | BLK-crypto | REQ-SEC-005 |
| 0x30 | PKE.LOAD | CSR | program and data words | Load a program and its operands into the big-number engine's memories | BLK-crypto | REQ-SEC-006, REQ-SEC-012 |
| 0x31 | PKE.EXEC | CSR | entry point | Run a loaded program (P-256 ECDSA verify or sign, ECDH) and report its status | BLK-crypto | REQ-SEC-006, REQ-PERF-006, REQ-PERF-004 |
| 0x38 | TRNG.READ | CSR | none | Read one 32-bit entropy word with its health-test status | BLK-crypto | REQ-SEC-007 |
| 0x40 | MBX.CCM | descriptor | key slot, nonce, header, payload address and length, tag length, direction | Secure core runs AES-CCM for the application domain | BLK-sec-core | REQ-PERF-005, REQ-SEC-003 |
| 0x41 | MBX.ECDH | descriptor | key slot, peer public point address | Secure core computes a P-256 shared secret into a key slot | BLK-sec-core | REQ-PERF-006, REQ-SEC-003 |
| 0x42 | MBX.VERIFY | descriptor | image address and length, signature address, version | Secure core verifies a signed update and its anti-rollback version | BLK-sec-core | REQ-SEC-001, REQ-SEC-002, REQ-SW-003 |
| 0x43 | MBX.RANDOM | descriptor | output address and length | Secure core returns random bytes from the TRNG | BLK-sec-core | REQ-SEC-007 |
| 0x50 | LC.TRANSITION | CSR | target state, unlock token | Move the lifecycle state; open or close debug | BLK-otp-lc | REQ-SEC-008 |
| 0x51 | OTP.READ | CSR | word address | Read an OTP word to the secure core | BLK-otp-lc | REQ-MEM-005 |
| 0x52 | CTR.INCREMENT | CSR | none | Advance the monotonic anti-rollback counter | BLK-otp-lc | REQ-SEC-002 |
| 0x60 | PILOT.LOADW | pin | byte count, bytes | Load weights or activations into the 32-byte buffer | BLK-pilot-hostif | REQ-IF-010, REQ-MEM-006 |
| 0x61 | PILOT.MAC | pin | lane count, multiplier, shift | Run one MAC, requantise and clamp step on the four lanes | BLK-pilot-mac | REQ-PERF-007, REQ-PERF-011 |
| 0x62 | PILOT.AES | pin | 16 key bytes, 16 block bytes | Encrypt one AES-128 block on the 8-bit serial core | BLK-pilot-aes | REQ-PERF-008 |
| 0x63 | PILOT.TEST | pin | read-out select | Stream accumulators or the AES state to the output pins | BLK-pilot-hostif | REQ-DBG-002 |

## 3. Compiler mapping

| Operator (workload-analysis.md) | Commands | Note |
| --- | --- | --- |
| WL-01 first convolution 10x4 | NPU.QPARAM, NPU.CONV2D | One descriptor per layer |
| WL-01 depthwise convolutions | NPU.QPARAM, NPU.DWCONV | |
| WL-01 pointwise convolutions, WL-15 layer | NPU.QPARAM, NPU.PWCONV | The golden function `npu_golden.conv.pointwise_layer_i8` |
| WL-01 fully connected, WL-04 dense layers | NPU.QPARAM, NPU.FC | Weights streamed from NVM |
| WL-01 weight stream from NVM | implied by the NVM weight address of each descriptor | |
| WL-08 SHA-256 of the image | HASH.START, HASH.FINAL | Issued by the boot ROM |
| WL-08 ECDSA P-256 verify, WL-10 scalar multiplication | PKE.LOAD, PKE.EXEC; MBX.ECDH for the application | |
| WL-09 AES-128 blocks and CCM sequencing | MBX.CCM, then AES.KEY and AES.CRYPT in CBC and CTR passes by the secure core | 35 block operations per 251-byte packet |
| WL-08 boot ROM and lifecycle checks | OTP.READ and secure-core firmware | |

Host and core fallbacks: average pooling, the final argmax and MFCC feature extraction run on the application core. They are under 0.1 % of WL-01's operations (`workload-analysis.md`, its A2) and the S3 budget already carries the feature extraction (150 µW in the listening budget) [S2]; no KPI depends on them. A WL-01 inference uses 22 descriptors [A1].

## Sources

- [S1] lowRISC, OpenTitan OTBN introduction, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn` (own instruction and data memories; programs per algorithm), accessed 2026-12-16.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET), listening-power tree: PDM front end and feature extraction 150 µW.

## Assumptions

- [A1] Descriptor size of 32 bytes: opcode and version (one byte), five 32-bit addresses or sizes and packed shape fields. WL-01 has ten weighted layers (one convolution, four depthwise, four pointwise, one classifier), each needing an NPU.QPARAM and a layer command, plus NPU.FENCE and NPU.IRQ: 22 descriptors; the compiler engineer confirms the layout against the register map in S5.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First command set: 7 NPU descriptors, 8 crypto commands, 4 mailbox requests, 3 lifecycle commands, 4 pilot commands |
