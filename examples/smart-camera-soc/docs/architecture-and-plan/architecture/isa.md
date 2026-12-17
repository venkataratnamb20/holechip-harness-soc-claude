# SCS-1 NPU command and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-ISA | 0.3 | Draft | 2026-12-17 | compiler-engineer |

The contract between the SCS-1 compiler, the Linux runtime and the NPU of CAND-02 at DP-02 (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC), and the pilot slice's SPI commands.

## 1. Programming model

- **Jobs and descriptors.** The compiler turns an ONNX graph (opset 13 or later, REQ-SW-001) into a command stream of 32-byte descriptors in DRAM [S1]. The runtime on `BLK-cpu` writes the stream's 32-bit address and length into `BLK-npu-ctrl`'s registers (`JOB_ADDR`, `JOB_LEN`) and rings a doorbell once per frame; the NPU runs the whole network and raises one interrupt, so the CPU is free during inference (TECH-09) [S2].
- **Addresses.** Every descriptor address is 32 bits, the width of the NPU's AXI4 manager port (SMARTCAMERASOC-PR-INTERFACES); the 2 Gb DDR3L is mapped at 0x80000000 to 0x8FFFFFFF inside the NPU's 4 GiB window, so the NPU reaches all of DRAM [S3][A1]. Buffer addresses are 19-bit byte offsets into the 512 KiB NPU buffer.
- **Three queues.** `BLK-npu-ctrl` splits the stream into load, compute and store queues; `SYNC` descriptors carry dependency tokens between them, so DMA overlaps with compute (TECH-08) [S2].
- **Version.** The first descriptor of every job is `HDR`, which carries the descriptor-format version (2.0 for this document) and the vector-unit microcode version; `BLK-npu-ctrl` refuses a job whose versions differ from its `VERSION` register, and the runtime checks the same register before loading a model [A2]. After G3 a change is an ECO.
- **Formats.** INT8 weights; INT8, UINT8 or two-pass INT16 activations on the array; UINT16 probabilities into the attention-value product in two UINT8 passes; INT32 accumulation; per-channel requantisation to INT8, as SMARTCAMERASOC-AP-NUMERICS specifies (ADR-0010).
- **No weight compression.** `LOAD` copies plain bytes; the first draft's compressed-weight mode is withdrawn (ADR-0010).
- **Pilot.** The WL-14 slice has no descriptor fetch: the dev kit drives five SPI commands on the tile pins (REQ-IF-501, REQ-DBG-501). `BLK-pilot-io` deserialises the SPI frames into bytes; `BLK-npu-ctrl`'s sequencer executes the commands below, so the table names the sequencer and the slice requirements each command serves, and the SPI link itself is allocated to `BLK-pilot-io` (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC). The 2 KiB SRAM holds the 1,152 weight bytes, a three-row line buffer and one output row, not the whole tile, so a layer runs as 16 rounds of PWRITEX, PSTART and PREADY over 16 output rows; the SPI traffic per layer is unchanged (SMARTCAMERASOC-AP-MICROARCH-SPEC).

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x00 | HDR | descriptor | format version, microcode version, job ID, descriptor count | Opens a job and checks the versions | — | BLK-npu-ctrl | REQ-SW-001 |
| 0x01 | LOAD | descriptor | 32-bit DRAM address, buffer address, length, stride | DMA from DRAM into the NPU buffer (plain copy) | — | BLK-npu-ctrl | REQ-MEM-003, REQ-MEM-004 |
| 0x02 | STORE | descriptor | buffer address, 32-bit DRAM address, length, stride | DMA from the NPU buffer to DRAM (spill, detection outputs) | — | BLK-npu-ctrl | REQ-MEM-003, REQ-PERF-014 |
| 0x10 | CONV | descriptor | input, weight and output tiles, kernel size, stride, padding, operand mode (INT8, UINT8 image, INT16 two-pass) | Standard and pointwise convolution on the weight-stationary array into INT32 partial sums | conv2d; conv2d UINT8 image; conv2d INT16 | BLK-npu-array | REQ-PERF-001, REQ-PERF-005, REQ-NUM-001, REQ-NUM-002 |
| 0x11 | GEMM | descriptor | A, B and output tiles, M, K, N, operand mode (INT8, UINT16 two-pass) | Matrix product on the array: C2PSA query-key (INT8) and attention-value (UINT16 probabilities in two UINT8 passes), classifiers | GEMM; GEMM UINT16 x INT8 | BLK-npu-array | REQ-SW-002, REQ-NUM-001, REQ-PERF-005 |
| 0x20 | POST | descriptor | partial-sum tile, per-channel multiplier and shift table, activation (none, ReLU, SiLU, hardswish, sigmoid), pooling (none or max with size, stride, padding), two-pass combine flag | Requantises to INT8 (combining two passes in 40 bits when flagged), applies the activation table and optional max pooling, writes to the buffer | requantize; SiLU; hardswish; sigmoid; max pool | BLK-npu-ppu | REQ-NUM-001, REQ-NUM-002, REQ-SW-002 |
| 0x21 | LUTLD | descriptor | table ID, buffer address of 256 entries | Loads an activation table into the post-processing unit | — | BLK-npu-ppu | REQ-SW-002 |
| 0x30 | DWCONV | descriptor | input, weight and output tiles, kernel size, stride, padding, per-channel factors | Depthwise convolution on the vector unit, then requantisation in the same kernel | depthwise conv2d; requantize | BLK-npu-vector | REQ-PERF-002, REQ-NUM-001 |
| 0x31 | SOFTMAX | descriptor | input tile, row length, input fractional bits, output width (UINT8 or UINT16) | Integer softmax per row: UINT8 for rows up to 127 (distribution focal loss), UINT16 for longer rows (C2PSA attention) | softmax; softmax (long rows) | BLK-npu-vector | REQ-SW-002 |
| 0x32 | ELTWISE | descriptor | two input tiles (or a list for concat), output tile, operation (add, multiply, concat, nearest upsample by 2), one factor per input | Element-wise and data-layout operations of the YOLO11 neck, residual connections and squeeze-and-excitation | element-wise add; element-wise multiply; concat; upsample | BLK-npu-vector | REQ-SW-002 |
| 0x33 | VKERN | descriptor | microcode entry, argument block | Runs a vector-unit microcode kernel by entry point: the shipped kernels behind DWCONV, SOFTMAX, ELTWISE and POOL, and kernels added after tapeout, each with its golden function under an ECO | depthwise conv2d; softmax; softmax (long rows); element-wise add; element-wise multiply; concat; upsample; global average pool | BLK-npu-vector | REQ-SW-001 |
| 0x34 | POOL | descriptor | input tile, output tile, factor (folds 1 / (H x W)) | Global average pooling per channel (ResNet50 head, squeeze-and-excitation) | global average pool | BLK-npu-vector | REQ-SW-002, REQ-PERF-003 |
| 0x40 | SYNC | descriptor | wait-token mask, signal-token mask | Orders the load, compute and store queues | — | BLK-npu-ctrl | — |
| 0x41 | IRQ | descriptor | job ID, status word | Writes the job status and raises the completion interrupt | — | BLK-npu-ctrl | REQ-PERF-014 |
| 0x7F | END | descriptor | — | Closes the job | — | BLK-npu-ctrl | — |
| 0x80 | PWRITEW | SPI frame | byte count, 1,152 weight bytes | Pilot: loads the WL-14 weights into the 2 KiB SRAM | — | BLK-npu-ctrl | REQ-MEM-501, REQ-PERF-501 |
| 0x81 | PWRITEX | SPI frame | byte count, activation rows of 128 bytes (2,048 bytes per layer), per-channel factors with the first row | Pilot: writes input rows into the three-row line buffer of the 2 KiB SRAM; the first frame of a layer also carries the 16 requantisation factors | — | BLK-npu-ctrl | REQ-MEM-501, REQ-NUM-501 |
| 0x82 | PSTART | SPI frame | — | Pilot: computes the output row the line buffer completes (convolution, requantisation, ReLU) into the 256-byte result area; busy, done and error pins report progress | conv layer (pilot WL-14) | BLK-npu-array | REQ-PERF-501, REQ-NUM-501 |
| 0x83 | PREADY | SPI frame | byte count | Pilot: reads the result area, 256 bytes per output row (4,096 bytes per layer) | — | BLK-npu-ctrl | REQ-NUM-501 |
| 0x84 | PREADACC | SPI frame | accumulator bank selected on the debug pins | Pilot: reads raw 24-bit accumulators for bit-exact debug | — | BLK-npu-ctrl | REQ-DBG-501 |

## 3. Descriptor format

Every descriptor is 32 bytes, little-endian, aligned to 32 bytes in DRAM [A3]:

| Bytes | Field | Use |
| --- | --- | --- |
| 0 | `opcode` | The ISA table's opcode |
| 1 | `mode` | Bits 1:0 operand mode (0 INT8, 1 UINT8, 2 two-pass INT16, 3 two-pass UINT16); bits 3:2 operation (ELTWISE: 0 add, 1 multiply, 2 concat, 3 upsample; SOFTMAX: 0 UINT8, 1 UINT16); bits 7:4 activation of POST |
| 2 | `wait` | Wait-token mask of the load, compute and store queues (bits 2:0) |
| 3 | `signal` | Signal-token mask (bits 2:0) |
| 4 to 7 | `src0` | 32-bit DRAM address (LOAD) or 19-bit buffer address of the first input |
| 8 to 11 | `src1` | Buffer address of the weights, the second input or the factor table |
| 12 to 15 | `dst` | Buffer address of the output, or 32-bit DRAM address (STORE) |
| 16 to 17 | `h` | Rows of the tile (or M) |
| 18 to 19 | `w` | Columns of the tile |
| 20 to 21 | `cin` | Input channels (or K, the row length of SOFTMAX) |
| 22 to 23 | `cout` | Output channels (or N) |
| 24 | `kernel` | Kernel size (bits 3:0), stride (bits 5:4), padding (bits 7:6) |
| 25 | `frac` | Fractional bits of the softmax logits, or the pooling window |
| 26 to 27 | `len` | DMA length in 32-byte units, or the job's descriptor count in HDR |
| 28 to 31 | `aux` | Stride of LOAD and STORE, job ID and versions of HDR, status of IRQ, microcode entry of VKERN |

Shape fields are 16 bits because YOLO11n's largest tile dimension is 640 pixels and its widest layer 512 channels; K reaches 4,608 on ResNet50 [S3].

## 4. Compiler mapping

| Operator (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS) | Commands | Note |
| --- | --- | --- |
| WL-01 convolution (6.454 GOP per frame) | LOAD, CONV, POST, STORE | Layer 0 in the UINT8 operand mode on the scaler's RGB image; fused layer groups keep activations in the buffer; spill uses STORE and LOAD (RUN-b1f4cbaeb3) |
| WL-01 attention (C2PSA, 0.0614 GOP) | GEMM, SOFTMAX, GEMM, POST, ELTWISE | Query-key product (INT8), row softmax to UINT16 over 400 tokens, attention-value product (two UINT8 passes, combined in POST), residual add |
| WL-01 vector-unit operators (0.04 GOP) | DWCONV, SOFTMAX, ELTWISE | Depthwise convolutions of the Detect class branch and the C2PSA positional encoding; distribution focal loss by SOFTMAX (UINT8, 16 bins); neck upsample, concat and shortcut adds by ELTWISE |
| WL-01 activation (SiLU, sigmoid) and SPPF max pooling | POST | Tables and pooling fused on the array output; no CPU round trip (REQ-SW-002) |
| WL-03 convolution, depthwise and squeeze-and-excitation | CONV, DWCONV, POST, POOL, ELTWISE | Global pooling by POOL, channel scaling by ELTWISE multiply, hardswish and sigmoid by POST |
| WL-05 convolution, pooling and classifier | CONV, POST, ELTWISE, POOL, GEMM | Residual adds by ELTWISE, global average pooling by POOL, the 2,048 x 1,000 classifier by GEMM |
| WL-07 convolution | CONV, DWCONV, POST | Weights stay resident in the buffer |
| WL-14 pilot layer | PWRITEW, PWRITEX, PSTART, PREADY | CONV and POST fused in the pilot sequencer |

**Host fallback.** No operator of WL-01, WL-03, WL-05 or WL-07 falls back to the CPU, which meets REQ-SW-002's zero-fallback acceptance [S1]. Box decoding and non-maximum suppression run on `BLK-cpu` after the network, outside the frames/s metric of WL-01; for at most 8,400 candidate boxes of YOLO11n at 640 x 640 they cost about 0.5 ms of a 1 GHz core per frame [A4], within the 33 ms of REQ-PERF-014 [S1].

**Counts.** 15 descriptor commands (6 on `BLK-npu-ctrl`: HDR, LOAD, STORE, SYNC, IRQ, END; 2 on `BLK-npu-array`; 2 on `BLK-npu-ppu`; 5 on `BLK-npu-vector`) and 5 pilot SPI commands (4 on `BLK-npu-ctrl`, 1 on `BLK-npu-array`), from the ISA table above. Every command that transforms data names its Numerics rows; the 11 commands with `—` move, configure or synchronise data.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-SW-001 (ONNX opset 13 or later), REQ-SW-002 (0 CPU-fallback operators on WL-01), REQ-PERF-014 (33 ms), REQ-IF-501, REQ-DBG-501.
- [S2] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): TECH-08 (decoupled access-execute, REF-vta), TECH-09 (autonomous command stream, REF-ethos-u55).
- [S3] Project files `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES: NPU DMA port 128-bit data, 32-bit address) and `docs/architecture-and-plan/architecture/workload-analysis.md` (layer shapes, RUN-c42e428a2f).

## Assumptions

- [A1] Address map by the compiler engineer and the rtl-designer: DRAM at 0x80000000 for 256 MiB, inside the 4 GiB the 32-bit NPU port addresses; the application core's 40-bit port sees the same window.
- [A2] Version 2.0 is the second descriptor format (the first draft's 1.0 had a compression mode and no operand modes); a minor version adds commands, a major version changes a field.
- [A3] 32-byte descriptors, compiler-engineer choice: three 32-bit addresses, four 16-bit shape fields and one word of command-specific data fit with an opcode, a mode and two token masks.
- [A4] YOLO11n at 640 x 640 produces 80 x 80 + 40 x 40 + 20 x 20 = 8,400 candidate boxes; decoding and NMS of the few hundred above the score threshold take about 0.5 ms on one in-order 64-bit core at 1 GHz; to be measured on the reference application.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First command set for CAND-02: 14 descriptor commands and 5 pilot SPI commands; every WL-01 operator mapped, no CPU fallback |
| 0.2 | 2026-12-17 | compiler-engineer | Review round 2: Numerics column; operand modes (UINT8 image, UINT16 attention-value in two passes); POOL for global average pooling; descriptor field layout with 32-bit addresses matching the NPU port and JOB_ADDR; weight compression withdrawn (ADR-0010); format version 2.0; pilot SPI commands cite the slice requirements they serve, the SPI link itself moves to BLK-pilot-io; pilot layer runs row by row because the 2 KiB SRAM holds weights, a three-row line buffer and one output row, not the whole tile |
| 0.3 | 2026-12-17 | compiler-engineer | Layer-shape citation moved to the re-recorded import run RUN-c42e428a2f (replaces RUN-9c638aa0d2 after a ruff format clean-up of `perf/mapping/array_mapping.py`; identical output file and results); no other change |
