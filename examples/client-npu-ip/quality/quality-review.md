# Quality review: client-npu-ip

Reviewed on 2026-12-14 by an independent reviewer agent that wrote neither the example nor its quality bar. I read the bar (`quality/quality-bar.toml`); every markdown document in `docs/product-research/concept/`, `docs/product-research/competition/` and `docs/product-research/requirements/` (the target spec sheet in full, row by row), together with the TOML inputs behind them (`market-model.toml`, `nre-inputs.toml`, `shuttle-scores.toml`, `tile-fit.toml`, `tile-fit-replica.toml`); `docs/program/risk-register.md`; ADR-0001 to ADR-0004 in `docs/decisions/`; `CLAUDE.md`; and `.npu/state.json` (G0 to G2 passed, stage S4). I did not read `traceability.md`, `docs/research/`, other examples or `evals/`. The product is judged as a licensable NPU IP block in a declared MVP configuration: one CN-4K core with a four-core Copilot+ option, plus a Sky130 pilot tile. I fetched 18 cited sources (section 5) and recomputed every derived figure I could find.

## Parameter verdicts

| Category | Parameter | Our SPEC | Our value | Market range | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | NPU peak INT8 throughput | SPEC-001, SPEC-005 | 10.24 TOPS for one core; 40.96 TOPS for four cores | 13 to 50 TOPS (INT8) | scaled | One core gives 4,096 × 2 × 1.25 GHz = 10.24 TOPS, which is below 13. The spec sheet §6 and SRS §3 declare this as an MVP-scaled row (about 1/5 of NPU 4 and XDNA 2) and give the basic-AI-PC reason; the four-core option falls inside the range. |
| Compute | Windows Copilot+ PC NPU threshold | SPEC-005 | 40.96 TOPS INT8 with four cores | 40 to 40 TOPS | in range | The sheet states the scaling path to the full product (four cores, same driver and compiler), and that path clears 40 TOPS. The margin is only 2.4%, and no row gives power, area or bandwidth for that configuration. |
| Compute | MACs per cycle (INT8) | SPEC-004 (pilot SPEC-505: 16) | 4,096 per core | 128 to 2048 MACs/cycle | justified | This is above the bar's maximum, which comes from Ethos-U85. The MRD MVP scope and SRS A9 derive it from Intel NPU 4 (6 × 2,048) and NPU 5 (3 × 4,096, about 12,000 MACs according to PCWorld), so 4,096 is a third of the client references. 48 TOPS from only 2,048 MACs would need an 11.7 GHz clock. |
| Compute | Compute engines / tiles | SPEC-001, SPEC-004, SPEC-005 (core count appears only in the row labels) | 1 core (4 in the Copilot+ option) | 6 to 32 engines or tiles | scaled | The ideation and MRD MVP-scope MAC-array rows declare one 4,096-MAC engine against NPU 4's six, with the reason "smallest array above the basic tier's needs". No dedicated spec row states the engine count. |
| Compute | Concurrent isolated workloads (spatial partitioning) | SPEC-100 | 2 contexts | 8 to 8 streams | scaled | The spec sheet §6 and SRS REQ-SEC-001 declare this as MVP-scaled (1/4 of XDNA 2's eight streams), on the grounds that camera effects plus the assistant need two contexts. |
| Numerics | Integer precisions | SPEC-020, SPEC-021 | INT8 × INT8, INT4 × INT8, INT4 × INT16; 32-bit accumulators | INT8 weights, INT8 activations to INT8 weights, INT8 or INT16 activations | in range | INT8 × INT8 meets the minimum and 4-bit weights go beyond it. However, there is no INT8-weight × INT16-activation mode, although WL-08 specifies exactly that precision. |
| Numerics | 16-bit floating-point support | SPEC-003, SPEC-020 | FP16 at half the INT8 rate (5.12 TOPS) | none (integer only) to FP16 and Block FP16 | in range | FP16 runs at half the INT8 rate, as on Intel NPU 4. ADR-0003 drops block FP and records why. |
| Compute | Sparsity support | — | not stated (SPEC-001 and SPEC-002 peaks are marked "dense") | yes to yes (2/4 structured, doubles throughput) | missing | No row says whether sparsity is supported or deliberately left out. Sparsity appears only in competitors.md (Ethos-U85 2:4, ARC NPX6). |
| Clock | NPU clock for the rated throughput | SPEC-070 (pilot SPEC-508: 50 MHz) | 1.25 GHz | 1 to 1 GHz | justified | This is above Ethos-U85's 1 GHz quoting point. SRS A12 sets it as a 5 nm-class, nominal-voltage target tracked by RISK-015, which is plausible next to Quadric's 1.7 GHz at 3 nm in competitors.md, but no synthesis backs it yet (Medium confidence). |
| Memory | NPU internal SRAM | SPEC-030, SPEC-031 | 2,048 KiB (1,024 and 4,096 KiB options) | 29 to 267 KB | justified | This is above the Ethos-U85 range, but the core has twice U85's largest MAC count and streams LLM weight tiles. SRS A9 sizes it at 0.5 KiB per MAC, against about 0.37 KiB per MAC on Intel NPU 5 (4.5 MB, a figure I confirmed). |
| Memory | Weight compression | — | not stated | standard weight decoder to standard and fast weight decoders, extended compression | missing | No row covers it. INT4 weights reduce traffic but are not compression, and on-the-fly weight decompression appears only in the parked IDEA-04 (ideation.md). |
| Memory | Host-SoC system memory | — (SPEC-032 gives only the port bandwidth) | 64 GB/s read through the AXI ports; host memory type not stated | 8000 to 8533 MT/s (LPDDR5X) | missing | The sheet never names the LPDDR5X class it assumes. A 128-bit LPDDR5X-8533 example appears only in the workload-catalogue sanity checks and in RISK-016. |
| Interfaces | System bus interface | SPEC-040, SPEC-041, SPEC-044 | 2 × AXI4 256-bit manager ports, AXI4-Lite control, APB4 debug | 128-bit AXI5 to up to six 128-bit AXI5 interfaces | justified | The aggregate width (512 bits) falls inside the range, but the protocol is AXI4 rather than AXI5. ADR-0004 bases the choice on Cadence Neo's 128/256/512-bit AXI and on client-fabric practice, and leaves AXI5 and CHI as open item OI-02. |
| Software | Supported AI frameworks and runtimes | SPEC-090, SPEC-091, SPEC-092 | ONNX Runtime execution provider; Windows and Linux drivers; INT4 and INT8 quantising compiler | TensorFlow Lite Micro to OpenVINO, WindowsML, DirectML, ONNX Runtime, WebNN | in range | ONNX Runtime plus a Windows driver falls inside the range. WindowsML, DirectML and WebNN are not named, and the stack is planned, not prototyped (OI-02, RISK-011). |
| Software | Transformer operator support | SPEC-022, SPEC-026, SPEC-027 | Hardware softmax, RMSNorm, GELU and SiLU | native transformer operators to native TRANSPOSE, GATHER, MATMUL, RESIZE BILINEAR, ARGMAX plus elementwise chaining | in range | The fixed-function non-GEMM unit meets "native transformer operators". There is no operator list, though, and no LayerNorm (needed by Whisper in WL-09), RoPE, gather or transpose, so the "no transformer operator falls back to the host" key feature is not supported. |
| Power | Power-management granularity | SPEC-043, SPEC-054, SPEC-055, SPEC-071 | Per-domain power gating (D0-idle, Retention with 64 KiB kept, Off) plus per-sub-block clock gating | NPU-level power gating to per-column power gating | in range | This goes beyond NPU-level gating, with a partial-retention domain and sub-block clock gating. The MRD declares core-level gating in place of XDNA 2's per-column gating. |
| Power | Host-SoC power envelope | — (SPEC-050 is core power only) | 1.5 W core peak; host SoC power class not stated | 8 to 54 W | missing | No row names the laptop SoC power class the 1.5 W core is budgeted against. The CIX P1's 28 W TDP appears only in competitors.md and the ideation. |
| Process | Process node of the host SoC | SPEC-080 (pilot SPEC-501) | 5 nm-class reference node, 6 nm-class supported; Sky130 pilot | TSMC 4 nm to TSMC N3B | in range | The 5 nm-class reference covers the N4/N4P family that XDNA 2 uses. The CIX P1 example justifies the 6 nm option (SRS REQ-PROC-002), and the open-PDK pilot node is stated separately, as the bar asks. |

Verdict counts: in range 7, scaled 3, justified 4, unjustified 0, missing 4, n/a 0.

## Document rubric

| Document | Completeness | Correctness | Evidence | Clarity | Comment |
| --- | --- | --- | --- | --- | --- |
| docs/product-research/concept/ideation.md | 5 | 4 | 4 | 5 | Eight ideas cover the MCU-class (IDEA-03), entry (IDEA-01) and Copilot+ (IDEA-02) scale points and three business models under a clear decision rule. The per-engine MAC reading is attributed to TechPowerUp, which does not say it. |
| docs/product-research/concept/market-sizing.md | 5 | 4 | 3 | 4 | The model reproduces exactly (TAM USD 115.12 M, SOM USD 2.56 M, cross-check 1.17). All four SOM drivers are team assumptions, the text calls Gartner's 143.1 M "higher" than IDC's 148.9 M, and it repeats IDC's ">90% NPU in 2029" although its own chart values give 87%. |
| docs/product-research/concept/workload-catalogue.md | 4 | 4 | 4 | 5 | Fourteen rows with sanity checks that reproduce (1.9 GB per token, 22.8 GB/s, 0.38 s prefill, about 620 inferences/s). Image generation is left out, and every performance target is a product-manager assumption. |
| docs/product-research/concept/nre-cost-model.md | 5 | 4 | 4 | 4 | All scenario totals (USD 269.95 K, 366.19 K, 11.19 M, 2.30 M) and the 4.35/4.25/3.45 shuttle scores reproduce. The release cost rests on 486 estimated people-months, an unquoted EDA rate, and a Sky130 digital tile price assumed from the analog page. |
| docs/product-research/concept/business-case.md | 5 | 5 | 4 | 5 | The payback arithmetic reproduces (4.5, 7.1, 3.3, 16.3 and 5.4 years), the S2 refresh admits that competition weakens the case, and the production Go depends on testable G3 conditions. |
| docs/product-research/concept/mrd.md | 4 | 4 | 4 | 5 | The MVP-scope table against NPU 4, XDNA 2 and Ethos-U85 anchors every scaled row, and the differentiators were honestly cut back after S2. MACs, SRAM and an operator need are not MR rows. |
| docs/product-research/competition/competitors.md | 4 | 4 | 4 | 5 | Fifteen rows with honest confidence levels and a conflicts section, and every value I checked holds. The bar's Arrow Lake 285K reference (13 TOPS) is missing, although it is the shipping NPU closest to CN-4K's 10.24 TOPS. |
| docs/product-research/competition/benchmarks.md | 4 | 4 | 4 | 5 | The decode basis (tokens/s × parameters × bits ÷ 8) compares memory-bound NPUs soundly and shows openly that 12 tokens/s is below every shipping NPU. There is no per-MAC normalisation, and BM-01 assumes a 4-bit precision that the Intel page does not state. |
| docs/product-research/competition/scorecard.md | 4 | 5 | 4 | 4 | Every total reproduces (OURS 4.92 raw, 3.44 adjusted; Intel NPU 4 6.26 and 5.32), and the rubric anchors were fixed before scoring. The bar's operator-coverage and raw-TOPS criteria are not scored. |
| docs/product-research/competition/competitive-brief.md | 5 | 5 | 4 | 5 | Candid: it ranks OURS eighth of nine, separates deliberate MVP gaps from real ones (software −4, memory −5), and makes the Windows claim depend on an FPGA proof. |
| docs/product-research/requirements/prd.md | 5 | 5 | 4 | 5 | Twenty-one testable rows trace every Must MR, including the four-core scaling (PR-011) and the Windows/Linux/ONNX Runtime stack (PR-014), with clear non-goals and release criteria. |
| docs/product-research/requirements/srs.md | 4 | 4 | 4 | 5 | Sixty-three single-shall rows with acceptance criteria and Prod/Pilot tags. The four-core configuration gets only a peak-TOPS row (REQ-PERF-011), and no NUM row covers WL-08's INT8-weight × 16-bit-activation precision. |
| docs/product-research/requirements/ppa-budget.md | 5 | 5 | 3 | 5 | Every tree rolls up (pilot 80,344 of 86,573 µm², production 1.30 of 1.35 mm² and 1,350 of 1,350 mW) on confirmed Sky130, template and N5 anchors. The production power, idle and latency leaves are unsourced estimates, and four roots have zero headroom. |
| docs/product-research/requirements/power-states.md | 5 | 5 | 3 | 5 | Four production states with entry and exit latencies and a host mapping a driver can use. All values come from Low-confidence PPA estimates, and the Retention-to-Off transition is missing. |
| docs/product-research/requirements/interfaces.md | 5 | 5 | 4 | 5 | Covers the manager ports, AXI4-Lite control, interrupts, power handshake, APB4 debug and a full 24-pin pilot map. The bus parameters (40-bit address, 8-bit ID, 256-beat bursts) are assumptions. |
| docs/product-research/requirements/target-spec-sheet.md | 3 | 3 | 4 | 4 | Sixty-eight traced rows, and the arithmetic is exact. Four bar parameters are missing, the four-core option is a single row, the "no transformer operator falls back to the host" claim is unsupported, the Phi Silica INT4 × INT16 rate is never stated, and the control table (1.0, Approved) contradicts the body (Revision 0.1, Status Target). |
| docs/program/risk-register.md | 4 | 5 | 4 | 4 | Sixteen risks with specific triggers that cover software ecosystem (RISK-011), licensing (RISK-010, RISK-013), schedule (RISK-004, RISK-009) and unsynthesised PPA (RISK-015). There is no operator-coverage risk and no explicit score column. |

Rubric mean: 4.35 (296 points over 68 scores).

## Strengths

- **Arithmetic integrity across the chain.** TOPS = 2 × MACs × clock holds in every row: SPEC-001 10.24, SPEC-002 20.48, SPEC-003 5.12, SPEC-005 40.96 and SPEC-506 1.6 GOPS. These also reproduce exactly: SPEC-051 (10.24 ÷ 1.5 = 6.8 TOPS/W), the market model (TAM USD 115.12 M, SAM USD 19.61 M, SOM USD 2.56 M, sensitivity USD 1.66 M to 3.46 M), the NRE totals, the scorecard (OURS 4.92 × 0.70 = 3.44) and every PPA roll-up (ppa-budget.md §5).
- **Rigorous fixed 4x2 tile fit.** ADR-0001 and the nre-cost-model tile fit take the replica from 0.3079 mm² to 0.0803 mm² with itemised savings that sum correctly (132,000 + 49,000 + 37,156 + 9,400 µm²). The roots match the Tiny Tapeout template (167 × 108 µm, 60% density, 20 ns; all three confirmed), and the pilot area tree (80,344 of 86,573 µm²) enforces the fit. A precedent 4 × 4 systolic array on TTSKY26a (project 495) is confirmed.
- **Consistent, declared MVP scaling.** The same scale table appears in the ideation MVP scope, the MRD MVP scope, SRS §3 (MVP-scaled rationales on REQ-PERF-001, -003, -004, REQ-MEM-001, REQ-SEC-001) and spec sheet §6 (SPEC-001, -006, -007, -030, -100, -505). Each scaled row names a market reference and a reason, and SPEC-005 states the Copilot+ scaling path the bar asks for.
- **Real, accurately quoted sources.** Of 18 fetched sources, 15 are confirmed and 3 partly confirmed, with none wrong or unreachable. competitors.md flags its own conflicts (Cadence 80 vs 100 TOPS, NPU 3 at 11 vs 12 TOPS, AMD N4P vs N4X) instead of hiding them.
- **Honest competitive posture.** The scorecard ranks OURS eighth of nine (3.44). The competitive brief separates deliberate MVP gaps from real ones, the MRD dropped the unsupported "transformer operations in hardware" differentiator, and the business case makes the production Go depend on letters of intent and an FPGA Windows-driver proof at G3.
- **Clean production and pilot separation.** SRS rows carry [Prod]/[Pilot]/[Both] tags, the spec sheet has separate production and pilot tables, and RISK-001 forbids setting production targets from pilot-node data.

## Weaknesses

- **Four bar parameters have no spec row.**
  - Sparsity: SPEC-001 and SPEC-002 only say "dense"; the sheet should state "none in MVP" as a declared scaling.
  - Weight compression: no row.
  - Host-SoC memory type and speed: LPDDR5X-8533 appears only in the workload-catalogue sanity checks.
  - Host-SoC power envelope: SPEC-050 gives only the 1.5 W core power.
- **The Copilot+ configuration is under-specified.** SPEC-005 (REQ-PERF-011) is its only row; there is no area, power, SRAM or bandwidth for four cores. Four cores at SPEC-032's 64 GB/s each need 256 GB/s, about 1.9x the 136.5 GB/s of the 128-bit LPDDR5X-8533 system the workload catalogue assumes. 40.96 TOPS clears the 40 TOPS bar by only 2.4%.
- **Overclaim and gaps in the numerics and operator rows.**
  - Spec sheet §1 says "no transformer operator falls back to the host", but SPEC-026 and SPEC-027 cover only softmax, RMSNorm, GELU and SiLU. There is no LayerNorm (Whisper, WL-09), RoPE, gather or transpose, and the MRD had already dropped this claim.
  - The Phi Silica INT4 × INT16 path has no throughput row, although the workload catalogue (A14) assumes 5.12 TOPS for it, a quarter of the 20.48 TOPS "INT4 weights" headline next to it.
  - WL-08's INT8 × 16-bit precision is not in SPEC-020 or ADR-0003.
- **Production PPA is a set of estimates.** SPEC-050 (1,500 mW), SPEC-053 to SPEC-057 (idle, retention, off, latencies), SPEC-060 (1.5 mm²) and SPEC-070 (1.25 GHz) rest on chief-architect assumptions in ppa-budget.md (A7 to A10, A13). Four roots have zero headroom: production peak power, Retention power, SRAM capacity and time to first token. The confidence labels are honest, but SPEC-051's 6.8 TOPS/W has no physical anchor.
- **Small accuracy and consistency slips.**
  - market-sizing.md calls 143.1 M "higher" than 148.9 M.
  - IDC's ">90% NPU in 2029" is quoted although the docs' own chart values give 87% (237.8 of 273.0 M).
  - "Per engine" MAC counts are attributed to TechPowerUp and PCWorld, neither of which says so; PCWorld's 12,000-MAC total does support the reading.
  - Spec sheet §1 says "64 GB/s of weight streaming", but the PPA weight share is 40 GB/s.
  - The SRS revision history counts 63 rows at 0.1 and then adds REQ-PWR-008 at 0.3.
- **Coverage gaps against the bar's document expectations.**
  - competitors.md omits the Arrow Lake 285K NPU (13 TOPS).
  - scorecard.md has no operator-coverage criterion.
  - benchmarks.md has no per-MAC normalisation.
  - risk-register.md has no operator-coverage risk, although the business case names "new operators need a hardware revision or the host" as a trade-off.

## Source spot-checks

| Claim | Document | URL | Result |
| --- | --- | --- | --- |
| Intel NPU 4 has 6 neural compute engines and 48 TOPS, with 2,048 INT8 or 1,024 FP16 MACs per cycle "per engine" and 2x performance per watt over NPU 3 | competitors.md [S2]; srs.md [S16]; ADR-0003 [S2] | https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html | partly confirmed |
| Intel NPU 5: 50 TOPS, three engines, 4,096 INT8 and 2,048 FP16 MACs per cycle per engine, 4.5 MB scratchpad, 256 KB L2, 6 SHAVE DSPs | competitors.md [S4]; srs.md [S13]; target-spec-sheet.md [S15] | https://www.pcworld.com/article/2928765/panther-lake-unveiled-a-deep-dive-into-intels-next-gen-laptop-cpu.html | partly confirmed |
| Phi Silica uses 4-bit weights and 16-bit activations, 230 ms first token, up to 20 tokens/s, 4.8 mWh context processing, token iterator 56% lower power than CPU | ideation.md [S6]; srs.md [S5]; target-spec-sheet.md [S3] | https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/ | confirmed |
| Ethos-U85: 128 to 2,048 MACs, 4 TOPS at 1 GHz, 29 to 267 KB SRAM, up to six 128-bit AXI5, INT8 weights with INT8 or INT16 activations, 2:4 sparsity, 85% utilisation | competitors.md [S13]; ADR-0004 [S2] | https://newsroom.arm.com/blog/ethos-u85 | confirmed |
| XDNA 2: 50 TOPS, 32 AI Engine tiles, up to eight concurrent isolated streams, per-column power gating, 1.6x XDNA 1 on-chip memory, block FP16, 2x XDNA 1 efficiency | competitors.md [S6]; srs.md [S15]; mrd.md [S8][S14] | https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5 | confirmed |
| A Tiny Tapeout tile is about 167 × 108 µm and 4x2 is a valid size | ppa-budget.md [S1]; srs.md [S7]; ADR-0001 [S1] | https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml | confirmed |
| Template clock period 20 ns (50 MHz), placement density 60%, users report up to 80% working | ppa-budget.md [S2]; srs.md [S8]; risk-register.md [S9] | https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json | confirmed |
| MLPerf Client v2.5: base LLMs Qwen3 8B and Phi-4 Mini; 128/256 and 830/256 tokens; TTFT and tokens/s; Intel, AMD and Qualcomm NPU drivers listed | workload-catalogue.md [S3]; benchmarks.md [S1]; mrd.md [S4] | https://mlcommons.org/benchmarks/client/ | confirmed |
| Cadence Neo: 256 to 32K MACs, "up to 80 TOPS" and "GOPs to 100 TOPS", INT4/INT8/INT16/FP16/BF16, UBUF 16 kB to 32 MB, AXI 128, 256 or 512 bits | competitors.md [S14]; ADR-0004 [S3] | https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html | confirmed |
| TSMC N5: 138.2 MTr/mm² logic, 0.021 µm² HD bitcell, about 32 Mib/mm² with about 30% assist overhead | ppa-budget.md [S7] | https://en.wikichip.org/wiki/N5 | confirmed |
| Llama 3 8B w4a16: Snapdragon X Elite 10.623 tokens/s (GENIEX_QAIRT), X2 Elite 22.196 tokens/s (GENIE), TTFT 0.21 to 6.68 s and 0.14 to 4.40 s | benchmarks.md [S4] | https://huggingface.co/qualcomm/Llama-v3-8B-Instruct | confirmed |
| Studio Effects require an NPU; below 40 TOPS only background effects, standard eye contact, automatic framing and voice focus | ideation.md [S5]; mrd.md [S2]; prd.md [S2] | https://support.microsoft.com/en-us/windows/ai/ai-features/windows-studio-effects | confirmed |
| Copilot+ PCs need a 40+ TOPS NPU, 16 GB DDR5/LPDDR5 and 256 GB storage; TOPS precision not stated | ideation.md [S4]; srs.md [S4]; target-spec-sheet.md [S1] | https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364 | confirmed |
| Tiny Tapeout: 24 IO pins (8 in, 8 out, 8 bidirectional), about 1,000 gates per tile, clock at least 50 MHz | srs.md [S9]; target-spec-sheet.md [S13]; nre-cost-model.md [S5] | https://tinytapeout.com/faq/ | confirmed |
| Design IP market USD 9,451.9 M in 2025 (+12.7%), processor IP 52.2% of spend, royalties +16.1%, licensing +10.7% | market-sizing.md [S3] | https://semiwiki.com/ip/arm/373010-the-9-5-billion-design-ip-market-shifting-boundaries-arms-monopoly-and-the-risc-v-response/ | confirmed |
| IDC: 59.8 M GenAI and 89.1 M basic AI PCs in 2026, 133.5 M and 104.3 M in 2029, more than 90% of 2029 PCs with an NPU | market-sizing.md [S1]; business-case.md [S8] | https://www.amd.com/content/dam/amd/en/documents/products/processors/business-systems/idc-2026-ai-pc-analyst-brief.pdf | partly confirmed |
| Quadric: USD 15 M to 20 M licensing revenue in 2025 (about USD 4 M in 2024), nearly 70 staff, a handful of customers, first products in laptops in 2026 | market-sizing.md [S10]; nre-cost-model.md [S10]; competitive-brief.md [S6] | https://finance.yahoo.com/news/quadric-rides-shift-cloud-ai-120000845.html | confirmed |
| TTSKY26a project 495: 16 PEs in a 4 × 4 grid, unsigned 8-bit operands, 20-bit accumulators, 50 MHz, matrices loaded over SPI | ADR-0001 [S4] | https://tinytapeout.com/chips/ttsky26a/495 | confirmed |

Notes on the partial results:

- **TechPowerUp:** the page gives "2048 MAC/cycle INT8, or 1024 MAC/cycle FP16" without saying whether that is per engine or total.
- **PCWorld:** the page gives the 4,096 and 2,048 figures without saying "per engine", but it also says Lunar Lake and Panther Lake both have about 12,000 MACs. That makes the per-engine reading in both documents correct, and it resolves the bar's own open question in the example's favour.
- **IDC:** the chart values match as read by column order, but they give 237.8 of 273.0 M (87%) NPU PCs in 2029, not the more than 90% the brief's text says and the documents repeat.
- **Microsoft Copilot+ page:** the bar could not fetch this page; it was reachable for this review.

Internal consistency checks (recomputed, not fetched):

- **TOPS = 2 × MACs × clock:** holds for SPEC-001, SPEC-002, SPEC-003, SPEC-005 and SPEC-506.
- **Four-core option:** 4 × 64 GB/s = 256 GB/s, which is not addressed anywhere.
- **Tile fit:** 8 × 167 × 108 = 144,288 µm²; at 60% density that is 86,573 µm². The leaves sum to 80,344 µm² (44,000 + 3,844 + 7,000 + 13,100 + 12,400). Fill is 92.8%; the documents write 92.7%, a rounding difference only.
- **PPA roll-ups:** all reproduce.
  - Production power: 800 + 250 + 80 + 120 + 50 + 50 = 1,350 mW.
  - Production area: 0.40 + 0.55 + 0.10 + 0.12 + 0.08 + 0.05 = 1.30 mm².
  - MAC array: 6,500 transistors × 4,096 at 60% of 138.2 MTr/mm² = 0.32 mm².
  - SRAM: 16 Mib ÷ 32 Mib/mm² = 0.50 mm².
  - Time per token: 47.5 + 10 + 5 = 62.5 ms.
  - Time to first token: 0.02 + 0.38 + 0.07 = 0.47 s.
- **MRD vs PRD vs SRS vs spec sheet:** consistent on every workload target (12 tokens/s, 0.5 s, 3.0 s, 30 frames/s, 1 mJ, 0.2, 0.25, 600 inferences/s) and on every budget cap (1,500 mW, 20 mW, 0.5 mW, 1.5 mm², 2,048 KiB, 64 GB/s).

## Verdict

As a target spec for an MVP of a licensable client NPU IP, this nearly passes at datasheet grade. The core rows (MACs, TOPS at a stated clock, formats, SRAM, AXI ports, power states, drivers and runtime) are present, traced to REQ IDs and arithmetically exact, the scaling is declared, and the sources hold up. It falls short on four points:

- Four parameters a licensee reads first are missing: sparsity, weight compression, host memory type and host power class.
- The four-core Copilot+ configuration is one row with no PPA or bandwidth behind it.
- The headline "no transformer operator falls back to the host" claim is not supported by the operator rows.

What would raise it most is a four-core column with area, power, SRAM and memory bandwidth, plus explicit rows for the missing parameters (sparsity "none in MVP" as a declared scaling, the LPDDR5X class assumed, the target SoC power class). After that, the operator claim should become a stated operator list with INT4 × INT16 and INT8 × INT16 throughput rows.
