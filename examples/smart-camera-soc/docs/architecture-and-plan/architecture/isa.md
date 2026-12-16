# SCS-1 NPU command and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-ISA | 0.1 | Draft | 2026-12-16 | compiler-engineer |

The contract between the SCS-1 compiler, the Linux runtime and the NPU of CAND-02 at DP-03 (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC), and the pilot slice's SPI commands.

## 1. Programming model

- **Jobs and descriptors.** The compiler turns an ONNX graph (opset 13 or later, REQ-SW-001) into a command stream of 32-byte descriptors in DRAM [S1][A1]. The runtime on `BLK-cpu` writes the stream's address and length into `BLK-npu-ctrl`'s registers and rings a doorbell once per frame; the NPU runs the whole network and raises one interrupt, so the CPU is free during inference (TECH-09) [S2].
- **Three queues.** `BLK-npu-ctrl` splits the stream into load, compute and store queues; `SYNC` descriptors carry dependency tokens between them, so DMA overlaps with compute (TECH-08) [S2].
- **Version.** The first descriptor of every job is `HDR`, which carries the descriptor-format version (1.0 for this document) and the vector-unit microcode version; `BLK-npu-ctrl` refuses a job whose versions differ from its `VERSION` register, and the runtime checks the same register before loading a model [A2]. After G3 a change is an ECO.
- **Formats.** INT8 operands, INT32 accumulators, per-channel requantisation to INT8 and INT16 activations in two passes, as SMARTCAMERASOC-AP-NUMERICS specifies.
- **Pilot.** The WL-14 slice has no descriptor fetch: the dev kit drives five SPI commands on the tile pins (REQ-IF-501, REQ-DBG-501).

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Block | Req |
| --- | --- | --- | --- | --- | --- | --- |
| 0x00 | HDR | descriptor | format version, microcode version, job ID, descriptor count | Opens a job and checks the versions | BLK-npu-ctrl | REQ-SW-001 |
| 0x01 | LOAD | descriptor | DRAM address, buffer address, length, stride, mode (plain or compressed weights) | DMA from DRAM into the NPU buffer, decompressing weights when the mode asks | BLK-npu-ctrl | REQ-MEM-003, REQ-MEM-004 |
| 0x02 | STORE | descriptor | buffer address, DRAM address, length, stride | DMA from the NPU buffer to DRAM (spill, detection outputs) | BLK-npu-ctrl | REQ-MEM-003, REQ-PERF-014 |
| 0x10 | CONV | descriptor | input, weight and output tiles, kernel size, stride, padding, dataflow (weight- or output-stationary), activation width (INT8 or INT16 two-pass) | Standard and pointwise convolution on the systolic array into INT32 partial sums | BLK-npu-array | REQ-PERF-001, REQ-PERF-005, REQ-NUM-001, REQ-NUM-002 |
| 0x11 | GEMM | descriptor | A, B and output tiles, M, K, N | Matrix product on the array (C2PSA query-key and attention-value products) | BLK-npu-array | REQ-SW-002, REQ-NUM-001 |
| 0x20 | POST | descriptor | partial-sum tile, per-channel multiplier and shift table, activation (none, ReLU, SiLU, hardswish, sigmoid), pooling (none or max with size, stride, padding), INT16 combine flag | Requantises to INT8, applies the activation table and optional max pooling, writes to the buffer | BLK-npu-ppu | REQ-NUM-001, REQ-NUM-002, REQ-SW-002 |
| 0x21 | LUTLD | descriptor | table ID, buffer address of 256 entries | Loads an activation table into the post-processing unit | BLK-npu-ppu | REQ-SW-002 |
| 0x30 | DWCONV | descriptor | input, weight and output tiles, kernel size, stride, padding | Depthwise convolution on the vector unit, then requantisation in the same kernel | BLK-npu-vector | REQ-PERF-002, REQ-NUM-001 |
| 0x31 | SOFTMAX | descriptor | input tile, row length, input fractional bits | Integer softmax per row to UINT8 probabilities (C2PSA attention, distribution focal loss) | BLK-npu-vector | REQ-SW-002 |
| 0x32 | ELTWISE | descriptor | two input tiles, output tile, operation (add, multiply, concat, nearest upsample by 2), requantisation factors | Element-wise and data-layout operations of the YOLO11 neck and residual connections | BLK-npu-vector | REQ-SW-002 |
| 0x33 | VKERN | descriptor | microcode entry, argument block | Runs a vector-unit kernel for an operator added after tapeout | BLK-npu-vector | REQ-SW-001 |
| 0x40 | SYNC | descriptor | wait-token mask, signal-token mask | Orders the load, compute and store queues | BLK-npu-ctrl | — |
| 0x41 | IRQ | descriptor | job ID, status word | Writes the job status and raises the completion interrupt | BLK-npu-ctrl | REQ-PERF-014 |
| 0x7F | END | descriptor | — | Closes the job | BLK-npu-ctrl | — |
| 0x80 | PWRITEW | SPI frame | byte count, 1,152 weight bytes | Pilot: loads the WL-14 weights into the 2 KiB SRAM | BLK-npu-ctrl | REQ-IF-501 |
| 0x81 | PWRITEX | SPI frame | byte count, 2,048 activation bytes, per-channel factors | Pilot: loads the activation tile and the requantisation factors | BLK-npu-ctrl | REQ-IF-501 |
| 0x82 | PSTART | SPI frame | — | Pilot: starts one WL-14 layer; busy, done and error pins report progress | BLK-npu-array | REQ-PERF-501, REQ-NUM-501 |
| 0x83 | PREADY | SPI frame | byte count | Pilot: reads the 4,096 result bytes | BLK-npu-ctrl | REQ-IF-501, REQ-NUM-501 |
| 0x84 | PREADACC | SPI frame | accumulator bank selected on the debug pins | Pilot: reads raw 24-bit accumulators for bit-exact debug | BLK-npu-ctrl | REQ-DBG-501 |

## 3. Compiler mapping

| Operator (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS) | Commands | Note |
| --- | --- | --- |
| WL-01 convolution (6.42 GOP per frame) | LOAD, CONV, POST, STORE | Fused layer groups keep activations in the buffer; spill uses STORE and LOAD (RUN-22631e5813) |
| WL-01 attention (C2PSA, 0.06 GOP) | GEMM, SOFTMAX, GEMM, ELTWISE | Query-key product, row softmax, attention-value product, residual add |
| WL-01 activation (SiLU, sigmoid, softmax) | POST, SOFTMAX | SiLU and sigmoid from tables in POST; detection-head distribution focal loss by SOFTMAX |
| WL-01 SPPF max pooling, neck upsample and concat | POST (max pool), ELTWISE | No CPU round trip (REQ-SW-002) |
| WL-01 detection-head depthwise convolutions | DWCONV | YOLO11's class branch uses depthwise convolutions [S3] |
| WL-03 convolution and activation (hardswish, sigmoid) | CONV, DWCONV, POST, ELTWISE | Squeeze-and-excitation: global pooling and multiply by ELTWISE, sigmoid by POST |
| WL-05 convolution, pooling and classifier | CONV, POST, GEMM | Global average pooling by ELTWISE accumulation |
| WL-07 convolution | CONV, DWCONV, POST | Weights stay resident in the buffer |
| WL-14 pilot layer | PWRITEW, PWRITEX, PSTART, PREADY | CONV and POST fused in the pilot sequencer |

**Host fallback.** No operator of WL-01, WL-03, WL-05 or WL-07 falls back to the CPU, which meets REQ-SW-002's zero-fallback acceptance [S1]. Box decoding and non-maximum suppression run on `BLK-cpu` after the network, outside the frames/s metric of WL-01; for at most 8,400 candidate boxes of YOLO11n at 640 x 640 they cost about 0.5 ms of a 1 GHz core per frame [A3], within the 33 ms of REQ-PERF-014 [S1].

**Counts.** 14 descriptor commands (6 on `BLK-npu-ctrl`: HDR, LOAD, STORE, SYNC, IRQ, END; 2 on `BLK-npu-array`; 2 on `BLK-npu-ppu`; 4 on `BLK-npu-vector`) and 5 pilot SPI commands (4 on `BLK-npu-ctrl`, 1 on `BLK-npu-array`), from the ISA table above.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-SW-001 (ONNX opset 13 or later), REQ-SW-002 (0 CPU-fallback operators on WL-01), REQ-PERF-014 (33 ms), REQ-IF-501, REQ-DBG-501.
- [S2] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): TECH-08 (decoupled access-execute, REF-vta), TECH-09 (autonomous command stream, REF-ethos-u55).
- [S3] Ultralytics, `yolo11.yaml`, https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/11/yolo11.yaml, source pack `yolo11-yaml`: Detect head on P3, P4 and P5; C2PSA; SPPF. Accessed 2026-12-16.

## Assumptions

- [A1] 32-byte descriptors (one opcode byte, flags, three 32-bit addresses and the shape fields), compiler-engineer choice; S5 fixes the field layout with the register map.
- [A2] Version 1.0 is the first descriptor format; a minor version adds commands, a major version changes a field.
- [A3] YOLO11n at 640 x 640 produces 80 x 80 + 40 x 40 + 20 x 20 = 8,400 candidate boxes; decoding and NMS of the few hundred above the score threshold take about 0.5 ms on one in-order 64-bit core at 1 GHz; to be measured on the reference application.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First command set for CAND-02: 14 descriptor commands and 5 pilot SPI commands; every WL-01 operator mapped, no CPU fallback |
