# AVS-1 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-WORKLOAD-ANALYSIS | 0.1 | Draft | 2026-12-16 | performance-modeler |

Operations and external-memory traffic per operator for every workload a `Must` requirement names, computed by `npu-perf workload` from `perf/model.toml` (RUN-182a0807b9). AVS-1 is a vision SoC: none of its workloads is a language model, so there are no prefill or decode phases; every workload is an explicit-operator (`ops`) workload with phase `single`, one inference being one frame (WL-01, WL-03, WL-04, WL-10) or one sign crop (WL-06).

## 1. Method

- Operations: the published operation count of each network. YOLOX-S at 640 x 640 is 26.8 G operations [S2], counted as two operations per MAC by its own tool [S3]; the lane backbone is the catalogue's 16.6 G operations at 288 x 800 [S1], from torchvision's 1.814 G MACs at 224 x 224 [S7] [A3]; the lane head is 34.25 M MACs [S5] [S6] [A5]; the sign CNN is 0.04 G operations per crop [S1] [A7]; ResNet50-v1.5 is 2 x 4.089 G MACs [S7] [A3].
- External traffic (MB, LPDDR4X): INT8 weights read once per inference [A2], activation spill written and read once [A1], and the input image read once [A6]. Weights: YOLOX-S 9.0 M parameters [S2], ResNet-18 backbone 11.18 M [S7] [A2], lane head 33.35 M [S5] [S6] [A5], ResNet-50 25.56 M [S7]; the sign CNN's 0.3 M parameters stay resident in the weight cache [S1] [S8] [A7].
- WL-03 is one camera frame through the whole pipeline: WL-01, WL-04 and ten WL-06 crops on the CNN engine, plus the image pipeline's and the CPUs' DRAM traffic over the same frame period, taken from the PPA budget's DRAM leaves at 30 frames/s [S8] [A4]. Their bytes count against the same LPDDR4X interface, so the WL-03 intensity is the system's, not the engine's alone.
- Intensity is operations per byte; a phase whose intensity is below a design point's ridge is limited by DRAM bandwidth (ADASVISIONSOC-AP-ROOFLINE).

## 2. Operator table

### WL-01: YOLOX-S vehicle, pedestrian and cyclist detection

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | single | YOLOX-S network, 640 x 640 | 26.8 | 44.64 | 600.4 | RUN-182a0807b9 |
| WL-01 | single | total | 26.8 | 44.64 | 600.4 | RUN-182a0807b9 |

### WL-04: Ultra-Fast-Lane-Detection, ResNet-18 backbone

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-04 | single | ResNet-18 backbone, 288 x 800 | 16.6 | 28.46 | 583.3 | RUN-182a0807b9 |
| WL-04 | single | lane classification head (1x1 conv, two FC layers) | 0.06849 | 33.35 | 2.054 | RUN-182a0807b9 |
| WL-04 | single | total | 16.67 | 61.8 | 269.7 | RUN-182a0807b9 |

### WL-06: traffic-sign classification, per crop

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-06 | single | sign CNN, one 32 x 32 crop | 0.04 | 0.003072 | 13020 | RUN-182a0807b9 |
| WL-06 | single | total | 0.04 | 0.003072 | 13020 | RUN-182a0807b9 |

### WL-03: one frame through the whole perception pipeline

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-03 | single | YOLOX-S network (WL-01) | 26.8 | 44.64 | 600.4 | RUN-182a0807b9 |
| WL-03 | single | ResNet-18 lane backbone (WL-04) | 16.6 | 28.46 | 583.3 | RUN-182a0807b9 |
| WL-03 | single | lane classification head (WL-04) | 0.06849 | 33.35 | 2.054 | RUN-182a0807b9 |
| WL-03 | single | sign CNN, 10 crops (WL-06) | 0.4 | 0.03072 | 13020 | RUN-182a0807b9 |
| WL-03 | single | image pipeline frame traffic (HDR exposures and YUV) | 0 | 28.33 | 0 | RUN-182a0807b9 |
| WL-03 | single | CPU and software traffic | 0 | 26.67 | 0 | RUN-182a0807b9 |
| WL-03 | single | total | 43.87 | 161.5 | 271.7 | RUN-182a0807b9 |

### WL-10: ResNet50-v1.5 (MLPerf alignment)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-10 | single | ResNet50-v1.5, 224 x 224 | 8.178 | 33.74 | 242.4 | RUN-182a0807b9 |
| WL-10 | single | total | 8.178 | 33.74 | 242.4 | RUN-182a0807b9 |

## 3. Findings

- The lane network's classification head is small in operations but large in bytes: its two fully connected layers hold 33.35 M INT8 weights [S5] [S6] [A5], more than the 11.18 M of the ResNet-18 backbone, at 2.054 operations per byte (RUN-182a0807b9). The catalogue's sizing check counted the backbone only (11.7 M parameters, about 21 MB of weights for all three networks) [S1]; the model reads 53.52 MB of weights per frame for the three networks [A2] (sign weights resident), 1.61 GB/s at 30 frames/s [A4]. Weight compression (TECH-07 of ADASVISIONSOC-AP-SOTA-SURVEY) or a pruned head would cut it; the S5 block budget re-splits the DRAM tree's CNN leaves accordingly.
- Activation spill is the largest CNN traffic term: 34.41 MB per YOLOX-S frame and 16.59 MB per lane frame, mostly from the 320 x 320 and 160 x 160 stages of the detector [A1]. A larger activation buffer or layer fusion would cut it; the 2 MB SRAM of REQ-MEM-002 is the limit.
- WL-03 moves 161.5 MB per frame at 271.7 operations per byte (RUN-182a0807b9); at 30 frames/s that is 4.84 GB/s of LPDDR4X traffic [A4], within the 6.4 GB/s of REQ-MEM-003 [S8].
- Every workload total is compute-bound at any design point whose ridge is below 242.4 operations per byte, the WL-10 total and the lowest one (WL-04 269.7, WL-03 271.7; RUN-182a0807b9); only the lane head is memory-bound on its own (ADASVISIONSOC-AP-ROOFLINE).

## Not modelled

- WL-02: accuracy target of WL-01 (mAP relative to FP32); carried by numerics (ADASVISIONSOC-AP-NUMERICS) and the golden model, not a separate load.
- WL-05: accuracy target of WL-04 (CULane F1); carried by numerics and the golden model.
- WL-07: accuracy target of WL-06; carried by numerics and the golden model.
- WL-08: night recall of the WL-01 network; same load as WL-01; carried by numerics.
- WL-09: the fixed-function image pipeline runs outside the CNN engine; its DRAM traffic is part of WL-03 and its pixel rate is sized in ADASVISIONSOC-AP-ARCHITECTURE-SPEC.
- WL-11: accuracy target of WL-10; carried by numerics.
- WL-12: pilot tile layer on GF180MCU, sized by the pilot cycle budget of the PPA budget, not by the production model; its bit-exact numerics are in the golden model.
- WL-13: pilot fault-injection campaign; a verification workload with no performance target.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md` (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE): WL- rows; sizing check (26.8 G and 16.6 G operations per frame, 0.4 G for ten sign crops, about 21 MB of weights); assumption A7 (sign CNN at most 0.3 M parameters, 0.04 G operations per crop, ten crops per frame).
- [S2] Megvii, YOLOX repository `README.md`, https://raw.githubusercontent.com/Megvii-BaseDetection/YOLOX/main/README.md, source pack `yolox-readme`, page 1 (benchmark table), retrieved 2026-12-16: YOLOX-s at 640: 9.0 M parameters, 26.8 GFLOPs.
- [S3] Megvii, YOLOX repository `yolox/utils/model_utils.py`, https://raw.githubusercontent.com/Megvii-BaseDetection/YOLOX/main/yolox/utils/model_utils.py, source pack `yolox-model-utils`, page 1, lines 23 to 32: `flops *= tsize[0] * tsize[1] / stride / stride * 2`, so the GFLOPs figure counts two operations per MAC.
- [S4] Megvii, YOLOX repository `exps/default/yolox_s.py` (depth 0.33, width 0.50) and `yolox/models/yolo_pafpn.py` (`act="silu"`, in_channels 256, 512, 1024), source pack `yolox-s-exp` and `yolox-pafpn`, retrieved 2026-12-16.
- [S5] cfzd, Ultra-Fast-Lane-Detection repository `model/model.py`, https://raw.githubusercontent.com/cfzd/Ultra-Fast-Lane-Detection/master/model/model.py, source pack `ufld-model-py`, retrieved 2026-12-16: `Conv2d(512,8,1)` pool for ResNet-18, `Linear(1800, 2048)`, `Linear(2048, total_dim)`, total_dim the product of cls_dim.
- [S6] cfzd, Ultra-Fast-Lane-Detection repository `configs/culane.py` (griding_num 200, backbone 18, num_lanes 4) and `demo.py` (cls_num_per_lane 18 for CULane, cls_dim (griding_num + 1, cls_num_per_lane, 4), use_aux False at test), source packs `ufld-culane-config` and `ufld-demo-py`, retrieved 2026-12-16.
- [S7] PyTorch, torchvision `torchvision/models/resnet.py`, https://raw.githubusercontent.com/pytorch/vision/main/torchvision/models/resnet.py, source pack `torchvision-resnet`, retrieved 2026-12-16: ResNet-18 11,689,512 parameters and 1.814 G ops; ResNet-50 25,557,032 parameters and 4.089 G ops (IMAGENET1K weights metadata).
- [S8] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): DRAM bandwidth leaves 0.35 GB/s (camera frames), 0.5 GB/s (HDR exposures), 0.8 GB/s (CPUs), root 6.4 GB/s (REQ-MEM-003); SRAM leaves 960 KiB activation buffers and 512 KiB weight cache.

## Assumptions

- [A1] Activation spill: an INT8 layer output larger than 480 KiB (half of the 960 KiB activation buffer [S8], the other half holding the layer input) is written to DRAM and read back once; smaller outputs stay on chip. Counted layer by layer from the network shapes [S4] [S5] [S7]: YOLOX-S has 16 such outputs of 17.20 MB in total (stem at 320 x 320 x 32, dark2 stage at 160 x 160, dark3 and P3 tensors at 80 x 80 x 128, the stride-8 head), so 34.41 MB per frame; ResNet-18 at 288 x 800 has 6 (conv1 144 x 400 x 64, max pool and layer1 at 72 x 200 x 64), 8.29 MB, so 16.59 MB; ResNet-50 at 224 x 224 has 5, 4.01 MB, so 8.03 MB. Layer fusion is not assumed.
- [A2] Weights stream from DRAM once per inference at one byte per INT8 parameter; only the sign CNN fits the 512 KiB weight cache [S8]. ResNet-18 backbone weights: 11,689,512 minus the 513,000 of its ImageNet classifier = 11,176,512 [S7]. Three networks: 9.0 + 11.177 + 33.346 + 0.3 = 53.82 MB; per frame on the CNN engine 53.52 MB with the sign weights resident.
- [A3] torchvision's ops figures count one multiply-accumulate as one operation, as the catalogue's sizing check does [S1]; operations are twice the figure. The lane backbone's 16.6 G operations scale 2 x 1.814 G by (288 x 800) ÷ (224 x 224) ≈ 4.59 [S1].
- [A4] WL-03 frame traffic of the image pipeline and the CPUs: (0.35 + 0.5) GB/s ÷ 30 frames/s = 28.33 MB and 0.8 GB/s ÷ 30 = 26.67 MB [S8]; DRAM rate on WL-03 = 161.5 MB x 30 frames/s = 4.84 GB/s; CNN weights 53.52 MB x 30 = 1.61 GB/s.
- [A5] Lane head for CULane: cls_dim = (200 + 1) x 18 x 4 = 14,472 outputs [S6]; parameters 512 x 8 + 8 + 1800 x 2048 + 2048 + 2048 x 14,472 + 14,472 = 33,345,680; MACs 9 x 25 x 512 x 8 + 1800 x 2048 + 2048 x 14,472 = 34,246,656 [S5].
- [A6] Input images at INT8: 640 x 640 x 3 = 1.229 MB, 288 x 800 x 3 = 0.691 MB, 224 x 224 x 3 = 0.151 MB, 32 x 32 x 3 = 0.003072 MB per crop.
- [A7] The sign CNN (WL-06) is the catalogue's in-house network [S1]; its weights are loaded once into the weight cache and only the crop is read per inference.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from RUN-182a0807b9: five ops workloads (WL-01, WL-03, WL-04, WL-06, WL-10); eight catalogue rows not modelled with reasons |
