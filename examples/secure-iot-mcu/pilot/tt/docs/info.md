<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

The tile is the pilot of SIM-1, a secure wireless microcontroller with a small neural processing unit. It
holds two datapaths of the product behind a byte-wide command interface:

- **A MAC slice of the NPU.** Four INT8 multiply-accumulate lanes with INT32 accumulators, a 32-byte
  flip-flop buffer for weights and activations, and the requantisation of TensorFlow Lite Micro's reference
  kernels (rounding doubling high multiply, rounding right shift, ReLU). The four lanes take turns on one
  signed 8 x 8 multiplier, one lane per clock cycle.
- **An AES-128 encryption core** with an 8-bit serial datapath and one S-box (the 128-gate circuit of Boyar
  and Peralta), 24 clock cycles per round.

The host sends a command byte and its operand bytes on `ui_in` and takes result bytes from `uo_out`. A byte
moves on a rising clock edge where its valid and ready pins are both high.

| Opcode | Command | Operand bytes | Result bytes |
| --- | --- | --- | --- |
| `0x60` | PILOT.LOADW | count, then count bytes (weight, activation, weight, ...) | none; the rest of the 32-byte buffer is filled with zeros |
| `0x61` | PILOT.MAC | lane count, multiplier (4 bytes, least significant first), shift | lane count bytes |
| `0x62` | PILOT.AES | 16 key bytes, 16 block bytes | 16 ciphertext bytes |
| `0x63` | PILOT.TEST | select: 0 accumulators, 1 AES state, 2 buffer | 16, 16 or 32 bytes |

PILOT.MAC adds the buffer's 16 products to the lanes: pair `p` (bytes `2p` and `2p + 1`) goes to lane `p`
modulo 4. With lane count 0 the sums are kept for the next step. With lane count 1 to 4 the lanes 0 to
count - 1 are requantised with the multiplier (a 31-bit mantissa) and the shift (31 to 62), clamped to 0 to
127, sent out, and all four lanes are cleared. A bias is added as extra products, for example 127 x q and
1 x r. PILOT.TEST reads without changing anything: the four accumulators (least significant byte first), the
AES state or the buffer.

After power-up the buffer holds no defined bytes: send a PILOT.LOADW before the first PILOT.MAC (a count of 0
fills the buffer with zeros). Reset clears the accumulators; the AES state reads as zeros until an encryption
has finished.

`uio[4]`, `uio[5]` and `uio[6]` show the STATUS register: idle, done and test read-out in progress.

## How to test

Set the clock to 25 MHz (slower works too) and hold `uio[7]` low. Pulse `rst_n` low; after eight clock
cycles `uio[4]` (idle) is high.

AES known answer (FIPS 197, appendix B): send `0x62`, the key `2b7e151628aed2a6abf7158809cf4f3c` and the
block `3243f6a8885a308d313198a2e0370734`, one byte per cycle with `uio[0]` high while `uio[1]` is high.
Raise `uio[3]` and take 16 bytes from `uo_out` while `uio[2]` is high: `3925841d02dc09fbdc118597196a0b32`.

MAC: send `0x60 0x02 0x03 0x05` (one pair, 3 x 5), then `0x61 0x01 0x00 0x00 0x00 0x40 0x1f` (one lane,
multiplier 2^30, shift 31: a factor of one half). The result byte is `0x08`: 15 halved and rounded.

The cocotb test in `test/` drives the same protocol and compares the tile with the golden model's vectors of
the project (`model/vectors/`): every pointwise-layer vector, including one whole DS-CNN layer of 125
positions and 64 to 64 channels, and every AES-128 vector.

## External hardware

None. The demo board's RP2040 is the host: it drives `ui_in`, `uio[0]`, `uio[3]` and `uio[7]` and reads
`uo_out`, `uio[1]`, `uio[2]` and `uio[4]` to `uio[6]`.
