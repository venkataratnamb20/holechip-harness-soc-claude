# SCS-1 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS | 0.3 | Draft | 2026-12-17 | performance-modeler |

What the frozen SCS-1 workloads demand of the NPU and of the shared DRAM, from `perf/model.toml` (RUN-b1f4cbaeb3), the pilot workload `perf/model-pilot.toml` (RUN-9c95180b7e) and the layer-by-layer count of YOLO11n and ResNet50 in `perf/mapping/array_mapping.py` (import run RUN-c42e428a2f).

## 1. Method

- **Workloads modelled.** Every workload a `Must` requirement names: WL-01 (REQ-PERF-001, REQ-SW-002), WL-03 (REQ-PERF-002) and WL-12 (REQ-PERF-012, REQ-PWR-001, REQ-MEM-003), plus WL-05 and WL-07 (`Could` rows REQ-PERF-003 and REQ-PERF-004, cheap to track) and the pilot slice WL-14 (REQ-PERF-501). The workload catalogue SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE gives the models, input sizes and targets [S1].
- **Kind.** SCS-1 runs CNNs and a camera pipeline, not language models, so every workload is `kind = "ops"` with one `single` phase (no prefill or decode). An inference is one frame or one image.
- **Operations, counted layer by layer.** One multiply-accumulate is two operations. The import run RUN-c42e428a2f walks every layer of YOLO11n at 640 x 640 (from the pinned `yolo11.yaml`, scale n, and the Ultralytics module definitions [S4]) and of ResNet50-v1.5 at 224 x 224 [S2]: YOLO11n has 3.2707 G multiply-accumulates (6.5414 GOP), of which 3.2270 G in standard and pointwise convolutions, 0.0307 G in the C2PSA attention products and 0.0130 G in depthwise convolutions; ResNet50 has 4.0892 G (8.1784 GOP). The YOLO11n count lies between the catalogue's 6.5 GFLOPs [S1] and the model file's 6.6 GFLOPs summary [S4], so the layer list reproduces the published total. SSDLite's torchvision figure of 0.58 G multiply-adds is 1.16 GOP [A1].
- **Where each operator runs.** The operators are split by the engine that runs them in CAND-02 (SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION): convolutions, the attention products and the classifier on the systolic array (`BLK-npu-array`); depthwise convolutions, softmax, element-wise add, upsampling, concatenation and pooling on the vector unit (`BLK-npu-vector`) [A2][A4][A5]. SiLU, hardswish and sigmoid are table look-ups fused into the post-processing unit on the array's output and take no time of their own.
- **Production sizes for the golden model.** Each operator states the longest reduction or softmax row it needs as `dims` in `perf/model.toml`, from the same layer count: a convolution reduction of 3 x 3 x 256 = 2,304 on YOLO11n and 3 x 3 x 512 = 4,608 on ResNet50, a GEMM reduction of 400 tokens (C2PSA attention-value product) and 2,048 (ResNet50 classifier), and softmax rows of 400 tokens (RUN-c42e428a2f). `npu-perf golden` checks the golden vectors against them (SMARTCAMERASOC-AP-GOLDEN-MODEL).
- **Real-time rates.** WL-01 carries `rate = 20` (frames/s), WL-03 `rate = 30` and WL-12 `rate = 1` (one pipeline-second per second), so the engine reports each one's duty cycle and average power at the rate the product runs it [S3].
- **External traffic.** Weights are read once per inference at INT8; the input frame is read once; activations stay in the 512 KiB NPU buffer except the spill the assumptions state [A3] to [A6]. WL-14's traffic is its SPI host link, the pilot's only external path [A9].
- **WL-12.** One second of the concurrent camera pipeline. The NPU runs WL-01 at 20 frames/s while the ISP, the encoders, the application core and the peripheral DMA stream through the same DRAM; these are separate hardware blocks that run at the same time as the NPU's array. The pipeline is therefore modelled as one operator that carries the array's work and every master's DRAM traffic, whose time is the larger of the array's compute time and the total DRAM time (the bandwidths added by hand, as the design-space-exploration skill prescribes for concurrent workloads), plus a second operator for the vector unit's share [A7]. The per-master traffic is in [A7] and includes the two DRAM-traffic changes of ADR-0009 [A8].

## 2. Operator table

### Production workloads (RUN-b1f4cbaeb3)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | single | convolution | 6.454 | 22.5 | 286.8 | RUN-b1f4cbaeb3 |
| WL-01 | single | attention (C2PSA) | 0.0614 | 0 | — | RUN-b1f4cbaeb3 |
| WL-01 | single | vector-unit operators | 0.04 | 0 | — | RUN-b1f4cbaeb3 |
| WL-01 | single | total | 6.555 | 22.5 | 291.4 | RUN-b1f4cbaeb3 |
| WL-03 | single | convolution | 1.06 | 7.75 | 136.8 | RUN-b1f4cbaeb3 |
| WL-03 | single | depthwise convolution | 0.08 | 0 | — | RUN-b1f4cbaeb3 |
| WL-03 | single | squeeze-and-excitation and activations | 0.02 | 0 | — | RUN-b1f4cbaeb3 |
| WL-03 | single | total | 1.16 | 7.75 | 149.7 | RUN-b1f4cbaeb3 |
| WL-05 | single | convolution | 8.174 | 33.75 | 242.2 | RUN-b1f4cbaeb3 |
| WL-05 | single | classifier | 0.0041 | 0 | — | RUN-b1f4cbaeb3 |
| WL-05 | single | activation and pooling | 0.01 | 0 | — | RUN-b1f4cbaeb3 |
| WL-05 | single | total | 8.188 | 33.75 | 242.6 | RUN-b1f4cbaeb3 |
| WL-07 | single | convolution | 0.015 | 0.353 | 42.49 | RUN-b1f4cbaeb3 |
| WL-07 | single | total | 0.015 | 0.353 | 42.49 | RUN-b1f4cbaeb3 |
| WL-12 | single | NPU array work at 20 frames/s with every master's DRAM traffic | 130.3 | 1925 | 67.69 | RUN-b1f4cbaeb3 |
| WL-12 | single | NPU vector-unit operators at 20 frames/s | 0.8 | 0 | — | RUN-b1f4cbaeb3 |
| WL-12 | single | total | 131.1 | 1925 | 68.11 | RUN-b1f4cbaeb3 |

### Pilot workload (RUN-9c95180b7e)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-14 | single | 3x3 convolution, 8 to 16 channels | 0.0005898 | 0.007296 | 80.84 | RUN-9c95180b7e |
| WL-14 | single | requantisation and ReLU | 0.000008192 | 0 | — | RUN-9c95180b7e |
| WL-14 | single | total | 0.000598 | 0.007296 | 81.96 | RUN-9c95180b7e |

## 3. Findings

- **Convolutions dominate.** On WL-01, the array's convolutions are 6.454 of 6.555 GOP; the C2PSA attention products (0.0614 GOP) and the vector-unit operators (0.04 GOP) are small but sit inside the network, so a CPU fallback would add DRAM round trips per frame (RUN-b1f4cbaeb3). REQ-SW-002 requires them on the NPU.
- **The CNNs are compute-heavy per byte.** WL-01 (291.4 ops/byte), WL-05 (242.6) and WL-03 (149.7) sit far above the ridge of a 1.024 TOPS array on a 2.612 GB/s DRAM share (`roofline.md`); WL-07 (42.49 ops/byte) is small enough that its weights fit on chip (RUN-b1f4cbaeb3).
- **The pipeline is DRAM-bound.** WL-12 moves 1,925 MB per second at 68.11 ops/byte; the NPU's 450 MB is 23.4 % of it and the main encoder's 827 MB the largest share (RUN-b1f4cbaeb3, [A7]). Bytes, not MACs, set the concurrent-pipeline margin (REQ-MEM-003, RISK-010). Before ADR-0009 the same second moved 2,294 MB; the two changes remove 368 MB [A8].
- **Small layers.** The layer count shows where a 32 x 32 array loses: YOLO11n's layer 0 (27-term reduction onto 32 rows, 16 output channels onto 32 columns) runs at 0.4216 of the array and the 8-channel bottleneck of layer 2 at 0.2249; they are a small part of the work, so the whole network maps at 0.8951 (RUN-c42e428a2f, `design-space.md`).
- **The pilot is link-bound.** WL-14 moves 0.007296 MB over SPI for 0.000598 GOP (81.96 ops/byte, RUN-9c95180b7e); at the 10 MHz SPI of REQ-IF-501 the transfers take far longer than the compute (`roofline.md`).

## Not modelled

- WL-02: accuracy of WL-01 (mAP), set by quantisation; covered by `numerics.md` and the S6 quantisation study, not by throughput.
- WL-04: accuracy of WL-03; as WL-02.
- WL-06: accuracy of WL-05; as WL-02.
- WL-08: accuracy of WL-07; as WL-02.
- WL-09: ISP pixel rate; its DRAM traffic is part of WL-12 [A7], and the fixed-function ISP throughput is sized in `architecture-spec.md`.
- WL-10: main-stream encoding; its DRAM traffic is part of WL-12 [A7], and the encoder throughput is sized in `architecture-spec.md`.
- WL-11: sub-stream and JPEG encoding; its DRAM traffic is part of WL-12 [A7].
- WL-13: wake to first frame; dominated by boot, sensor start-up and 3A settling, budgeted in the PPA transition-latency tree, not by NPU or DRAM throughput.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md` (SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE): WL-01 YOLO11n 2.6 M parameters, 6.5 GFLOPs, 640 x 640; WL-03 SSDLite320 MobileNetV3-Large 3.44 M parameters, 0.58 GFLOPS, 320 x 320; WL-05 ResNet50-v1.5 224 x 224; WL-07 MobileNet visual wake words; WL-12 pipeline; WL-14 pilot slice 3 x 3 x 8 x 16 = 1,152 weights on a 16 x 16 tile.
- [S2] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS), assumption A9: ResNet50-v1.5 at about 4.1 G multiply-accumulates per image; A12: one WL-14 layer is 294,912 MACs.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): DRAM bandwidth tree leaves 368, 184, 827, 220, 45, 450 and 200 MB/s (total 2,294 MB/s); assumption A13: NPU traffic of 2.6 MB of weights and about 20 MB of activation spill per frame at 20 frames/s; the frame rates of WL-01 (20 frames/s) and of the camera pipeline.
- [S4] Ultralytics, `ultralytics/cfg/models/11/yolo11.yaml`, https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/11/yolo11.yaml, source pack `yolo11-yaml`, page 1: scale n [0.50, 0.25, 1024], 6.6 GFLOPs summary; C2PSA attention at P5/32; Detect on P3, P4 and P5. Accessed 2026-12-16.
- [S5] C. Banbury et al., "MLPerf Tiny benchmark", https://arxiv.org/abs/2106.07597, Sec. 4.1 and Table 1: visual wake words MobileNetV1 with alpha 0.25, 96 x 96 input, 325 KB model. Accessed 2026-12-16. Not pinned (download refused by the session's network policy).
- [S6] Project file `docs/decisions/ADR-0009-operating-point-and-dram-traffic.md`: the ISP writes its scaled outputs in the same pass as its main output, and the 3D noise reduction uses the previous YUV output frame as its reference.

## Assumptions

- [A1] Torchvision's GFLOPS column counts multiply-adds (its ResNet50 entry of 4.09 matches the SRS's 4.1 G multiply-accumulates [S2] and the layer count of RUN-c42e428a2f); SSDLite320 is therefore 0.58 x 2 = 1.16 GOP. The catalogue's own arithmetic (A8 there: 17.4 GOPS at 30 frames/s) counts it once; the frames/s target is unaffected.
- [A2] WL-01 split from RUN-c42e428a2f: convolutions 3.2270 G multiply-accumulates (6.454 GOP), the C2PSA query-key and attention-value products 0.0307 G (0.0614 GOP); the vector unit's 0.04 G operations are the depthwise convolutions of the Detect class branch and the C2PSA positional encoding (0.0259 GOP), the softmax over 2 heads of 400 x 400 scores and the 16-bin distribution focal loss over 4 x 8,400 boxes (about 0.009 G operations at about 10 operations per element), and the element-wise adds, upsampling and concatenation of the neck (about 0.005 G).
- [A3] WL-01 traffic: 22.5 MB per frame, the PPA budget's NPU leaf (450 MB/s) divided by 20 frames/s; it holds 2.6 MB of weights and about 20 MB of activation spill [S3], which also covers reading the 1.23 MB input frame. Layer fusion in the selected architecture can lower it; the budget value is kept as the conservative case.
- [A4] WL-03 traffic: 3.44 MB of INT8 weights, 0.31 MB of input (320 x 320 x 3) and 4.0 MB of activation spill from the 160 x 160 inverted-residual expansions, 7.75 MB per frame; operator split 1.06 GOP of standard and pointwise convolutions on the array, 0.08 GOP of depthwise convolutions (about 7 % of the network) and 0.02 G operations of squeeze-and-excitation pooling and scaling on the vector unit, hardswish and sigmoid by table in the post-processing unit; Low confidence until the network is counted layer by layer like WL-01.
- [A5] WL-05 from RUN-c42e428a2f: convolutions 4.0871 G multiply-accumulates (8.174 GOP), the 2,048 x 1,000 classifier 0.0020 G (0.0041 GOP); 0.01 G operations of residual adds and global average pooling on the vector unit; traffic 25.6 MB of INT8 weights (about 25.6 M parameters, torchvision's ResNet50 count, not re-read in this run), 0.15 MB of input and 8.0 MB of spill from the 56 x 56 stages, 33.75 MB per image.
- [A6] WL-07: the 0.25 MobileNet-224 needs about 41 M multiply-adds (Howard et al., MobileNets, 2017, recalled, not re-read); at 96 x 96 that scales by (96/224)² to about 7.5 M, 0.015 GOP; traffic 0.325 MB of model [S5] plus 0.028 MB of input, 0.353 MB per image.
- [A7] WL-12 is one second of the concurrent pipeline. Array work: 20 frames x (6.454 + 0.0614) = 130.31 GOP; vector-unit work 20 x 0.04 = 0.8 GOP. DRAM traffic per master (MB per second, 2688 x 1520 at 30 frames/s, 6.13 MB per YUV 4:2:0 frame [S3]): NPU 450; ISP main output write 184; ISP 3D noise-reduction reference read 184 (the previous output frame, [A8]); ISP scaled outputs write 35 (640 x 360 sub-stream 10 and 640 x 640 RGB NPU input 25); main encoder 827 (source 184, about 2.5 reference frames 460, reconstruction 184); sub-stream and JPEG encoders 45; application core, network and storage 200; total 1,925 MB. The ISP, encoder, scaler and CPU arithmetic runs in fixed-function blocks and the core, which run at the same time as the NPU; the model tests the shared DRAM and the NPU, not the fixed-function datapaths. If the NPU's array never computed while another master used DRAM, the second would take the NPU's own time plus the other masters' DRAM time, 0.4242 + 0.05 + 1,475 / 2,612 = 1.039 s; `performance-model.md` shows why that is not the case.
- [A8] The two traffic changes of ADR-0009 [S6]: (1) the ISP's backend scaler writes the sub-stream and the NPU input from the pixel stream of its own pass, so the PPA budget's separate scaler read of the 184 MB/s output frame [S3] disappears (220 MB/s becomes 35 MB/s); (2) the 3D noise reduction filters in the YUV domain against the previous output frame, which the ISP already writes, instead of a separate 12-bit RAW reference that it read and wrote (368 MB/s becomes 184 MB/s of read). Both savings are frame bytes not moved, not a compression ratio.
- [A9] WL-14: 16 x 16 outputs x 16 channels x 9 x 8 = 294,912 MACs (589,824 operations) [S2]; requantisation and ReLU about two operations per output for 4,096 outputs; SPI traffic 1,152 weight bytes plus 2,048 activation bytes in and 4,096 result bytes out, 7,296 bytes [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First analysis: five production workloads and the pilot slice (engine version 1 runs, since deleted) |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-b1f4cbaeb3, RUN-9c95180b7e); WL-01 and WL-05 counted layer by layer (RUN-9c638aa0d2) and split by engine; production `dims` and real-time rates; WL-12 as one concurrent operator with the ADR-0009 traffic (2,294 to 1,925 MB per second) |
| 0.3 | 2026-12-17 | performance-modeler | Layer-count citations moved to the re-recorded import run RUN-c42e428a2f (replaces RUN-9c638aa0d2 after a ruff format clean-up of `perf/mapping/array_mapping.py`; identical output file and results); no other change |
