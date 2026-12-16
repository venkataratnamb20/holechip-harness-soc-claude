# SCS-1 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS | 0.1 | Draft | 2026-12-16 | performance-modeler |

What the frozen SCS-1 workloads demand of the NPU and of the shared DRAM, from `perf/model.toml` (RUN-22631e5813) and the pilot workload `perf/model-pilot.toml` (RUN-15e4c7d257).

## 1. Method

- **Workloads modelled.** Every workload a `Must` requirement names: WL-01 (REQ-PERF-001, REQ-SW-002), WL-03 (REQ-PERF-002) and WL-12 (REQ-PERF-012, REQ-PWR-001, REQ-MEM-003), plus WL-05 and WL-07 (`Could` rows REQ-PERF-003 and REQ-PERF-004, cheap to track) and the pilot slice WL-14 (REQ-PERF-501). The workload catalogue SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE gives the models, input sizes and targets [S1].
- **Kind.** SCS-1 runs CNNs and a camera pipeline, not language models, so every workload is `kind = "ops"` with one `single` phase (no prefill or decode). An inference is one frame or one image.
- **Operations.** One multiply-accumulate is two operations. YOLO11n needs 6.5 GFLOPs per frame [S1]; the model file's summary line states 6.6 GFLOPs [S4], 1.5 % more, and the frozen catalogue value is used. Torchvision's GFLOPS column counts multiply-adds, so SSDLite's 0.58 is 1.16 GOP [A1]. The split of each total between operators is in [A2] to [A6].
- **External traffic.** Weights are read once per inference at INT8; the input frame is read once; activations stay in the 512 KiB NPU buffer except the spill the assumptions state [A3] to [A6]. WL-14's traffic is its SPI host link, the pilot's only external path [A8].
- **WL-12.** One second of the concurrent camera pipeline: the NPU operator carries WL-01 at 20 frames/s; the ISP, encoder, scaler and CPU operators carry only their DRAM traffic from the frozen PPA budget's bandwidth tree [S3], because their arithmetic runs in fixed-function blocks the NPU model does not represent [A7].

## 2. Operator table

### Production workloads (RUN-22631e5813)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | single | convolution | 6.42 | 22.5 | 285.3 | RUN-22631e5813 |
| WL-01 | single | attention (C2PSA) | 0.06 | 0 | — | RUN-22631e5813 |
| WL-01 | single | activation (SiLU, sigmoid, softmax) | 0.02 | 0 | — | RUN-22631e5813 |
| WL-01 | single | total | 6.5 | 22.5 | 288.9 | RUN-22631e5813 |
| WL-03 | single | convolution | 1.14 | 7.75 | 147.1 | RUN-22631e5813 |
| WL-03 | single | activation (hardswish, sigmoid) | 0.02 | 0 | — | RUN-22631e5813 |
| WL-03 | single | total | 1.16 | 7.75 | 149.7 | RUN-22631e5813 |
| WL-05 | single | convolution | 8.19 | 33.75 | 242.7 | RUN-22631e5813 |
| WL-05 | single | activation and pooling | 0.01 | 0 | — | RUN-22631e5813 |
| WL-05 | single | total | 8.2 | 33.75 | 243 | RUN-22631e5813 |
| WL-07 | single | convolution | 0.015 | 0.353 | 42.49 | RUN-22631e5813 |
| WL-07 | single | total | 0.015 | 0.353 | 42.49 | RUN-22631e5813 |
| WL-12 | single | NPU detection (WL-01 at 20 frames/s) | 130 | 450 | 288.9 | RUN-22631e5813 |
| WL-12 | single | ISP 3D noise reduction reference | 0 | 368 | 0 | RUN-22631e5813 |
| WL-12 | single | ISP output write | 0 | 184 | 0 | RUN-22631e5813 |
| WL-12 | single | main encoder | 0 | 827 | 0 | RUN-22631e5813 |
| WL-12 | single | scaler (sub-stream and NPU input) | 0 | 220 | 0 | RUN-22631e5813 |
| WL-12 | single | sub-stream and JPEG encoders | 0 | 45 | 0 | RUN-22631e5813 |
| WL-12 | single | application core, network and storage | 0 | 200 | 0 | RUN-22631e5813 |
| WL-12 | single | total | 130 | 2294 | 56.67 | RUN-22631e5813 |

### Pilot workload (RUN-15e4c7d257)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-14 | single | 3x3 convolution, 8 to 16 channels | 0.0005898 | 0.007296 | 80.84 | RUN-15e4c7d257 |
| WL-14 | single | requantisation and ReLU | 0.000008192 | 0 | — | RUN-15e4c7d257 |
| WL-14 | single | total | 0.000598 | 0.007296 | 81.96 | RUN-15e4c7d257 |

## 3. Findings

- **Convolutions dominate.** On WL-01, convolutions are 6.42 of 6.5 GOP; the C2PSA attention block (0.06 GOP) and the activations (0.02 GOP) are small but sit inside the network, so a CPU fallback would add DRAM round trips per frame (RUN-22631e5813). REQ-SW-002 requires them on the NPU.
- **The CNNs are compute-heavy per byte.** WL-01 (288.9 ops/byte), WL-05 (243) and WL-03 (149.7) sit far above the ridge of a 1.2 TOPS array on a 2.612 GB/s DRAM share (`roofline.md`); WL-07 (42.49 ops/byte) is small enough that its weights fit on chip (RUN-22631e5813).
- **The pipeline is DRAM-bound.** WL-12 moves 2294 MB per second at 56.67 ops/byte; the NPU's 450 MB is 19.6 % of it and the main encoder's 827 MB the largest share (RUN-22631e5813). Bytes, not MACs, set the concurrent-pipeline margin (REQ-MEM-003, RISK-010).
- **The pilot is link-bound.** WL-14 moves 0.007296 MB over SPI for 0.000598 GOP (81.96 ops/byte, RUN-15e4c7d257); at the 10 MHz SPI of REQ-IF-501 the transfers take far longer than the compute (`roofline.md`).

## Not modelled

- WL-02: accuracy of WL-01 (mAP), set by quantisation; covered by `numerics.md` and the S6 quantisation study, not by throughput.
- WL-04: accuracy of WL-03; as WL-02.
- WL-06: accuracy of WL-05; as WL-02.
- WL-08: accuracy of WL-07; as WL-02.
- WL-09: ISP pixel rate; its DRAM traffic is two operators of WL-12, and the fixed-function ISP throughput is sized in `architecture-spec.md`.
- WL-10: main-stream encoding; its DRAM traffic is the main-encoder operator of WL-12, and the encoder throughput is sized in `architecture-spec.md`.
- WL-11: sub-stream and JPEG encoding; its DRAM traffic is an operator of WL-12.
- WL-13: wake to first frame; dominated by boot, sensor start-up and 3A settling, budgeted in the PPA transition-latency tree, not by NPU or DRAM throughput.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md` (SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE): WL-01 YOLO11n 2.6 M parameters, 6.5 GFLOPs, 640 x 640; WL-03 SSDLite320 MobileNetV3-Large 3.44 M parameters, 0.58 GFLOPS, 320 x 320; WL-05 ResNet50-v1.5 224 x 224; WL-07 MobileNet visual wake words; WL-12 pipeline; WL-14 pilot slice 3 x 3 x 8 x 16 = 1,152 weights on a 16 x 16 tile.
- [S2] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS), assumption A9: ResNet50-v1.5 at about 4.1 G multiply-accumulates per image; A12: one WL-14 layer is 294,912 MACs.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): DRAM bandwidth tree leaves 368, 184, 827, 220, 45, 450 and 200 MB/s (total 2,294 MB/s); assumption A13: NPU traffic of 2.6 MB of weights and about 20 MB of activation spill per frame at 20 frames/s.
- [S4] Ultralytics, `ultralytics/cfg/models/11/yolo11.yaml`, https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/11/yolo11.yaml, source pack `yolo11-yaml`, page 1: scale n [0.50, 0.25, 1024], 6.6 GFLOPs summary; C2PSA attention at P5/32. Accessed 2026-12-16.
- [S5] C. Banbury et al., "MLPerf Tiny benchmark", https://arxiv.org/abs/2106.07597, Sec. 4.1 and Table 1: visual wake words MobileNetV1 with alpha 0.25, 96 x 96 input, 325 KB model. Accessed 2026-12-16. Not pinned (download refused by the session's network policy).

## Assumptions

- [A1] Torchvision's GFLOPS column counts multiply-adds (its ResNet50 entry of 4.09 matches the SRS's 4.1 G multiply-accumulates [S2]); SSDLite320 is therefore 0.58 x 2 = 1.16 GOP. The catalogue's own arithmetic (A8 there: 17.4 GOPS at 30 frames/s) counts it once; the frames/s target is unaffected.
- [A2] WL-01 split: the C2PSA block at 20 x 20 tokens with 128 attention channels needs about 0.06 GOP for its score and value products; activation look-ups (SiLU on every convolution output, sigmoid and the detection softmax) about 0.02 G operations for the roughly 16 M activation values of a frame; convolutions are the remaining 6.42 GOP of 6.5 [S1][S4].
- [A3] WL-01 traffic: 22.5 MB per frame, the PPA budget's NPU leaf (450 MB/s) divided by 20 frames/s; it holds 2.6 MB of weights and about 20 MB of activation spill [S3], which also covers reading the 1.23 MB input frame. Layer fusion in the selected architecture can lower it; the budget value is kept as the conservative case.
- [A4] WL-03 traffic: 3.44 MB of INT8 weights, 0.31 MB of input (320 x 320 x 3) and 4.0 MB of activation spill from the 160 x 160 inverted-residual expansions, 7.75 MB per frame; operator split 1.14 GOP convolutions and 0.02 G activation look-ups (hardswish and the squeeze-and-excitation sigmoid).
- [A5] WL-05: 8.2 GOP from the SRS's 4.1 G multiply-accumulates [S2], 0.01 GOP of it in activations, pooling and the classifier; traffic 25.6 MB of INT8 weights (about 25.6 M parameters, torchvision's ResNet50 count, not re-read in this run), 0.15 MB of input and 8.0 MB of spill from the 56 x 56 stages, 33.75 MB per image.
- [A6] WL-07: the 0.25 MobileNet-224 needs about 41 M multiply-adds (Howard et al., MobileNets, 2017, recalled, not re-read); at 96 x 96 that scales by (96/224)² to about 7.5 M, 0.015 GOP; traffic 0.325 MB of model [S5] plus 0.028 MB of input, 0.353 MB per image.
- [A7] WL-12 represents one second of the concurrent pipeline: the NPU at 20 frames/s (20 x 6.5 = 130 GOP, 450 MB) plus the other blocks' DRAM traffic at their target rates [S3]. ISP, encoder and scaler arithmetic runs in fixed-function blocks sized by pixel rate, so their operators carry 0 GOP; the model tests the shared DRAM and the NPU, not the fixed-function datapaths.
- [A8] WL-14: 16 x 16 outputs x 16 channels x 9 x 8 = 294,912 MACs (589,824 operations) [S2]; requantisation and ReLU about two operations per output for 4,096 outputs; SPI traffic 1,152 weight bytes plus 2,048 activation bytes in and 4,096 result bytes out, 7,296 bytes [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First analysis: five production workloads and the pilot slice, RUN-22631e5813 and RUN-15e4c7d257 |
