# Product requirements document: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-PRD | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** edge-llm-m2, an M.2 2280 accelerator module for 1-3B language models and vision models
**Accountable:** chief-architect
**Inputs:** `docs/product-research/concept/mrd.md` (version 1.0, frozen at G1), `docs/product-research/concept/workload-catalogue.md` (version 1.0), `docs/product-research/competition/competitive-brief.md` (version 1.0)

## 1. Product overview and scope

**Problem.** Edge boxes, industrial PCs and installed PCs need a local 1 to 3B-parameter assistant next to their camera analytics, offline and inside a fanless M.2 slot; vision-only modules cannot hold the weights, and the first LLM-capable module measured 2.60 tokens/s on a 3B model [S1][S2].

**Product.** An M.2 2280 Key M module with a PCIe Gen3 x4 host link, one NPU die and 4 GB of LPDDR4X on a 64-bit bus, sold to OEMs and system integrators (IDEA-01, IDEA-02) [S1]. Before the production die, a pilot of the same engine blocks at small scale is built on the SkyWater Sky130 open PDK through Tiny Tapeout run TTSKY27a (deadline planned for May 2027) [S3][S4].

**MVP scale.** The MRD declares the product a scaled-down version of the LLM-capable M.2 modules on the market: half the Hailo-10H compute (10 TOPS INT8 against 20), 4 GB instead of the 8 GB option, M.2 2280 only, -20 to 70 °C instead of -40 to 85 °C, Linux hosts only [S1][A1]. Rows set at the declared scale say so; the SRS marks them `MVP-scaled:`.

| Scope | In | Out |
| --- | --- | --- |
| Production (deferred commercial track) | M.2 2280 module, NPU die on a 16nm/12nm FinFET node, 4 GB LPDDR4X, Linux driver, runtime, model compiler, signed firmware | Training, Windows and Android hosts, M.2 2242, industrial temperature range, 7-8B models |
| Pilot (Sky130, TTSKY27a) | The engine's MAC slice, softmax, RMSNorm and SiLU units and control at small scale in Tiny Tapeout tiles, running WL-18 bit-exact | DRAM and PCIe interfaces, production speed, power and area, qualification |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Operator assistant | Machine operator at an edge box | WL-01, WL-02 | Operator asks about an alarm code | First words in about a second and a half; the answer streams at reading speed, offline |
| UC-02 Small assistant fleet | System integrator | WL-04, WL-05, WL-07 | Integrator deploys a 1-2B model across many boxes | Fast answers from a smaller, permissively licensed model |
| UC-03 Document summary | Maintenance technician | WL-08 | Technician pastes a shift log of about 3,900 tokens [S5] | Summary starts within six seconds [S5] |
| UC-04 Camera analytics | Edge-box OEM | WL-11, WL-13, WL-14 | Up to four cameras stream into the box [S5] | Detections at 30 frames/s per camera on the module [S5] |
| UC-05 Assistant with cameras | Edge-box OEM | WL-17 | Operator chats while a camera runs detection | Both run on the module; the chat keeps a usable speed |
| UC-06 PC add-in | IT fleet manager | WL-01, WL-04 | A Linux desktop without an NPU gets the module in a free M.2 slot | The desktop runs the assistant locally |
| UC-07 Pilot bring-up | Bring-up engineer | WL-18 | Pilot chips arrive on the Tiny Tapeout dev kit | Outputs match the golden model bit for bit |

## 3. Non-goals

- Training or fine-tuning on the module.
- Windows and Android host drivers, the M.2 2242 form factor and the -40 to 85 °C range in the MVP (MRD out of scope; MR-016 is a later SKU).
- Models above the 3B class except the Phi-4-mini stretch workload (WL-09); vision-language models; speech and translation.
- Functional safety (ISO 26262) and AEC-Q100: the automotive profile is off.
- Production performance, power or area from the Sky130 pilot.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The module shall decode Llama 3.2 3B Instruct at 8 tokens/s or more per user on WL-01 [S5] | MR-001 | Must | Decode rate >= 8 tokens/s, measured on the host over 256 output tokens |
| PR-002 | The module shall return the first token of a 1024-token prompt on Llama 3.2 3B within 1.5 s on WL-02 [S5] | MR-002 | Must | TTFT <= 1.5 s |
| PR-003 | The module shall return the first token of a 1024-token prompt on Llama 3.2 1B within 0.6 s on WL-05 [S5] | MR-002 | Must | TTFT <= 0.6 s |
| PR-004 | The module shall keep the MMLU score of quantised Llama 3.2 3B at 97% or more of the BF16 score and of 1B at 95% or more (WL-03, WL-06) [S5][S6] | MR-003 | Must | MMLU 5-shot >= 97% (3B) and >= 95% (1B) of BF16 |
| PR-005 | The module shall keep quantised YOLO11m mAP and ResNet50-v1.5 top-1 at 99% or more of FP32 (WL-12, WL-15) [S5] | MR-003 | Must | Relative accuracy >= 99% on each |
| PR-006 | The module shall run YOLO11m on 640 x 640 frames at 50 frames/s or more (WL-11) [S5] | MR-004 | Must | >= 50 frames/s single stream |
| PR-007 | The module shall run YOLO11s on four 640 x 640 camera streams at 30 frames/s or more each (WL-13) [S5] | MR-004 | Must | >= 30 frames/s on the slowest of four streams |
| PR-008 | The module shall hold a 3B-class 4-bit model and a 4096-token context in on-module memory, without host memory (WL-08) [S5][A2] | MR-005 | Must | pass: WL-08 runs with host memory use by the runtime <= 64 MB |
| PR-009 | The module shall be an M.2 2280 Key M card with a PCIe Gen3 x4 host link [S1] | MR-006 | Must | pass: inspection of the outline and link training at Gen3 x4 in a reference host |
| PR-010 | The module shall draw at most 5 W from the M.2 supply under any workload, and at most 3 W on average on WL-01, with a passive heatsink [S1][A1] | MR-006 | Must | Maximum power <= 5.0 W; WL-01 average <= 3.0 W |
| PR-011 | The module shall ship a Linux driver and runtime for x86-64 and Arm64 hosts [S1] | MR-007 | Must | pass: WL-01 and WL-11 run on one x86-64 and one Arm64 reference host |
| PR-012 | The module shall decode Llama 3.2 3B at 6 tokens/s or more while YOLO11s runs at 30 frames/s on one stream (WL-17) [S5] | MR-008 | Should | >= 6 tokens/s with detection at >= 30 frames/s |
| PR-013 | The module shall decode Llama 3.2 1B at 18 tokens/s or more per user (WL-04) [S5] | MR-009 | Should | >= 18 tokens/s |
| PR-014 | The module shall import models from PyTorch export and ONNX and run Qwen3-1.7B at 15 tokens/s or more (WL-07) [S5] | MR-010 | Should | pass: ONNX and PyTorch-exported models compile; Qwen3-1.7B >= 15 tokens/s |
| PR-015 | The module shall sell at an ASP of USD 90 or less to OEMs at volume, with a unit cost of USD 48 or less [S7] | MR-011 | Should | Quoted ASP <= USD 90 and costed bill of materials <= USD 48 |
| PR-016 | The module shall deliver 2.5 tokens/J or more on WL-10 and 15 frames/s per W or more on WL-16 [S5] | MR-012 | Should | >= 2.5 tokens/J and >= 15 frames/s per W at the module boundary |
| PR-017 | The module shall operate over -20 °C to 70 °C ambient [S1] | MR-013 | Should | pass: WL-01 and WL-11 meet their targets at -20 °C and 70 °C ambient |
| PR-018 | The module shall boot only firmware signed with the company's key | MR-014 | Should | pass: an unsigned or altered firmware image is rejected in 100% of injection tests |
| PR-019 | The module shall draw 0.4 W or less when idle, so an add-in module does not burden a desktop or thin client [A3] | MR-015 | Should | Idle power <= 0.4 W with PCIe in L1 |
| PR-020 | An industrial variant of the module shall operate over -40 °C to 85 °C ambient [S1] | MR-016 | Could | pass: WL-01 and WL-11 meet targets at -40 °C and 85 °C |
| PR-021 | The runtime shall report TTFT and tokens/s on the MLPerf Client v2.5 task shapes (WL-08, WL-09) [S8] | MR-017 | Could | pass: a report lists both metrics for each task shape |
| PR-022 | The module shall run models through an open runtime backend (llama.cpp or ONNX Runtime) as well as the vendor runtime [S8] | MR-018 | Should | pass: WL-01 runs through the open backend at >= 90% of the vendor runtime's tokens/s |
| PR-023 | A pilot tile shall run the transformer kernels of WL-18 bit-exact against the golden model [S5] | MR-001, MR-003 | Must | 100% of output words equal the golden model |
| PR-024 | A pilot tile shall fit one Tiny Tapeout Sky130 slot of at most 8x2 tiles [S4] | MR-001 | Must | pass: the TTSKY27a precheck accepts the GDS at 8x2 or smaller |

## 5. Release criteria

| Release | Gate | Evidence that the PRD is met |
| --- | --- | --- |
| Pilot tapeout | G8 Tapeout readiness | PR-023 passes in RTL and gate-level simulation; PR-024 passes the TTSKY27a precheck |
| Pilot validated | G10 Validated samples | PR-023 passes on pilot silicon on the Tiny Tapeout dev kit |
| Production tapeout | G8 (deferred track) | PR-001 to PR-019 met in the S4 performance model and pre-silicon emulation; business-case production conditions met |
| Production release | G11, G12 (deferred track) | PR-001 to PR-019 measured on production modules; PR-017 over temperature |

## 6. Requirement quality review

- Each row has one `shall`, an MR source and a measurable criterion; design choices (array size, memory width) stay in the SRS, except the M.2 and PCIe form the market imposes (MR-006).
- Every `Must` MR (MR-001 to MR-007) has at least one PR; MR-008 to MR-018 are covered by Should and Could rows.
- Checked for conflicts: PR-001 (8 tokens/s) and PR-012 (6 tokens/s with detection) are consistent; PR-010 (3 W average on WL-01) and PR-016 (2.5 tokens/J) are consistent: 8 tokens/s at 3 W is 2.7 tokens/J [A4].
- PR-015 is a business requirement; it is verified by quote and bill of materials, not on the module.

## 7. Open issues

| Issue | Owner | Due gate | Risk |
| --- | --- | --- | --- |
| No volume price evidence from OEMs for PR-015 | product-manager | G3 | RISK-007 |
| PR-022 depends on an open-runtime backend that does not exist yet | product-manager | G4 | RISK-013 |
| Production PPA rests on estimates at an unchosen 16nm/12nm node | chief-architect | G3 | RISK-001 |

## Sources

- [S1] Project file `docs/product-research/concept/mrd.md`, version 1.0: MR-001 to MR-018, MVP scope (Hailo-10H 20 TOPS INT8 and 4 or 8 GB; -40 to 85 °C; M.2 2242 and 2280; Linux, Windows and Android), Hailo-10H measured at 2.60 tokens/s on Llama 3.2 3B.
- [S2] CNX Software, Raspberry Pi AI HAT+ 2 review, 2026-01-20, read 2026-12-14: Hailo-10H 2.60 tokens/s on Llama3.2 3B. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/
- [S3] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0, and `docs/decisions/ADR-0001-pilot-shuttle-ttsky27a.md`: pilot on TTSKY27a, 8x2 tiles.
- [S4] Tiny Tapeout, runs page and ttsky-verilog-template `info.yaml`, read 2026-12-14: TTSKY27a planned for May 2027; tiles of about 167 x 108 µm, 1x1 to 8x2. https://www.tinytapeout.com/runs and https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S5] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 to WL-18 targets.
- [S6] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU 63.4 (BF16) and 62 (SpinQuant) for 3B; 49.3 and 47.3 for 1B. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- [S7] Project files `docs/product-research/concept/market-sizing.md` and `nre-cost-model.md`, version 1.0: ASP USD 90; unit cost USD 48.
- [S8] MLCommons, MLPerf Client page, read 2026-12-14: version 2.5 task shapes, TTFT and tokens/s metrics, runtime paths including llama.cpp and ONNX Runtime GenAI. https://mlcommons.org/benchmarks/client/

## Assumptions

- [A1] MVP scale declared in the MRD and ideation by the product manager (the example's product owner): half the Hailo-10H compute, 4 GB, M.2 2280 only, at most 3 W typical and 5 W maximum, -20 to 70 °C, Linux hosts.
- [A2] Host memory limit of 64 MB for the runtime: enough for the tokenizer, prompt and output buffers, so the model and its KV cache live on the module; set by the requirements engineer.
- [A3] Idle power target of 0.4 W, set by the product manager so the module adds little to a desktop's idle power; the PPA budget splits it.
- [A4] Arithmetic: 8 tokens/s ÷ 3 W ≈ 2.7 tokens/J.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 24 product requirements covering MR-001 to MR-018, pilot rows PR-023 and PR-024 |
| 0.2 | 2026-12-14 | requirements-engineer | Pre-gate review: evidence tags added to the use-case table |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
