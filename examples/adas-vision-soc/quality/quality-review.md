# Quality review: adas-vision-soc

Reviewed on 2026-12-14 by the independent reviewer agent, which wrote neither the example nor its quality bar. The review read `quality/quality-bar.toml` (meta, 3 references, 23 parameters, 13 document expectations); every Phase 1 document in `docs/product-research/concept/`, `competition/` and `requirements/` except `traceability.md`; the TOML inputs (`market-model.toml`, `nre-inputs.toml`, `shuttle-scores.toml`, `tile-fit.toml`), which are scored with their companion documents; `docs/program/risk-register.md`; ADR-0001 to ADR-0005; `CLAUDE.md`; and `.npu/state.json` (G0 to G2 passed, stage S4). The target spec sheet (`docs/product-research/requirements/target-spec-sheet.md`, version 1.0) is the main object of the parameter verdicts. The review checked 18 cited sources online (section 5) and recomputed the budget roll-ups, the market model, the NRE totals and the scorecard totals. It did not read the other examples or anything under `evals/`.

## Parameter verdicts

| Category | Parameter | Our SPEC | Our value | Market range | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | Deep-learning throughput (INT8) | SPEC-001 | 4 TOPS dense INT8 | 5 to 8 TOPS (INT8) | scaled | Spec section 6 and SRS section 3 declare it MVP-scaled (80% of EyeQ6 Lite, 50% of TDA4VM), and the workload sizing check backs it: 1.31 T ops/s at 40% utilisation needs about 3.3 TOPS. |
| Numerics | Deep-learning precision | SPEC-011, SPEC-012 | INT8 weights and activations, per-channel quantisation, 32-bit accumulators | INT8 | in range | Matches the INT8 basis that both references quote, and ADR-0003 records the choice. |
| Compute | Application CPU cores | SPEC-010, SPEC-009 | 2 x Cortex-A55-class at 1.2 GHz or faster | 2 to 12 cores | in range | Two cores equals the EyeQ6 Lite and TDA4VM count; the lower core class and clock are declared MVP-scaled. |
| Safety | Real-time / lockstep safety CPUs | SPEC-065 | One dual-core lockstep Cortex-R52-class safety island | 6x Cortex-R5F (2 in an isolated MCU domain) to 3 dual-core lockstep Cortex-R52 pairs | justified | One lockstep pair is below the bar's core count and spec section 6 lists the island as not scaled, but REQ-SAF-009 cites the CV2FS's single R52 lockstep pair (confirmed), which matches the TDA4VM's isolated two-core MCU domain. |
| Safety | Chip-level ASIL capability | SPEC-054, SPEC-065 | ASIL B SEooC perception path; island to ASIL D systematic capability | ASIL-B to ASIL-B main domain with ASIL-D safety island / MCU domain | in range | ASIL B with an ASIL D-capable island fits the bar's range, and ADR-0005 gives sourced reasons against ASIL C and Grade 1. |
| Safety | Functional-safety certification | SPEC-066 | Safety manual, FMEDA, DFA and assumptions of use (ISO 26262-11 SEooC); no certificate named | ISO 26262 up to ASIL D to ISO 26262 up to ASIL D and IEC 61508 up to SIL 3 (TUV SUD) | unjustified | No spec row names a certification target, only REQ-SAF-016's external-assessor review; the competitive brief itself calls missing certification a real gap, and no ADR gives a reason. |
| Reliability | AEC-Q100 qualification | SPEC-059 | AEC-Q100 Grade 2 | AEC-Q100 | in range | Names the grade the bar's own TDA4VM source omits, matches CV2FS and Journey 3 (both confirmed), and says the pilot is not qualified. |
| Thermal | Operating temperature range | SPEC-038, SPEC-059 | Tj -40 to 125 °C; ambient -40 to 105 °C | -40 to 125 °C | in range | The junction range equals the TDA4VM-Q1 range and the CV2FS Tj range; the ambient range follows Grade 2. |
| Power | SoC power for ADAS operation | SPEC-031, SPEC-032 | 2.0 W or less typical, 2.5 W or less worst case on WL-03 | 5 to 20 W | justified | Below the TDA4VM-anchored range, but argued against Journey 3 (5 TOPS at 2.5 W) and R-Car V4M (about 5 W in an 8 MP camera), both confirmed, and against the halved compute; still Low confidence until the S4 power model (OI-04). |
| Thermal | Cooling requirement | — | not stated in a spec row | no active cooling | missing | No spec row; "passively cooled" appears only in MR-010, the REQ-PWR-001 rationale and ideation. |
| Interfaces | Front-camera resolution supported | SPEC-025 | 2.6 MP (2048 x 1280) at 30 frames/s | 8 MP | scaled | The MRD MVP scope and SRS section 3 (REQ-IF-001) declare one 2.6 MP sensor, about a third of 8 MP, for entry NCAP and GSR2, though spec section 6 lists SPEC-023, not SPEC-025. |
| Interfaces | Camera input interface | SPEC-023, SPEC-024 | 1 x 4-lane MIPI CSI-2 D-PHY RX, 2.5 Gbps per lane | 2x 4-lane CSI-2 RX to 2x 4-lane CSI-2 RX at 2.5 Gbps per lane | scaled | Spec section 6 declares one camera against the TDA4VM's two inputs, and the lane rate matches the TDA4VM (confirmed). |
| Memory | External DRAM interface | SPEC-017, SPEC-018, SPEC-019 | LPDDR4/4X x32 at 3200 MT/s, inline ECC, 12.8 GB/s peak | LPDDR4-4266, 32-bit | scaled | Declared as 75% of the TDA4VM data rate in spec section 6 and backed by a bandwidth tree that allocates 4.78 of 6.4 GB/s. |
| Memory | On-chip SRAM / L3 | SPEC-022 | 2 MB with SECDED | 8 MB (L3) | scaled | Declared as a quarter of the TDA4VM's 8 MB in spec section 6; the SRAM tree allocates 1792 of 2048 KiB. |
| Reliability | Memory ECC | SPEC-061, SPEC-017, SPEC-022 | SECDED on SRAM, inline ECC on LPDDR4X | ECC on on-chip memories to ECC on L3 and SRAM, inline ECC on DRAM | in range | Meets the bar's upper expectation. |
| Compute | Image signal processor | SPEC-008 | On-chip pipeline, 80 MPixel/s or more, multi-exposure HDR merge | on-chip ISP to on-chip ISP with HDR and low-light processing | in range | An on-chip HDR ISP meets the qualitative bar, with its throughput declared MVP-scaled; low-light processing is not stated. |
| Compute | Video encode | — | none (removed) | H.264 1080p60 to H.264 and H.265 | missing | No spec row, and spec section 6 does not mention it; the removal is declared only in the MRD, ideation and business-case MVP scope and in the PRD non-goals. |
| Interfaces | Vehicle network interfaces | SPEC-026, SPEC-027 | 1 x 1 Gbit/s Ethernet MAC (RGMII), 2 x CAN-FD at 5 Mbit/s | CAN-FD and Ethernet to 16x CAN-FD, 8-port Ethernet switch up to 2.5G SGMII | in range | Meets the bar's minimum of CAN-FD plus Ethernet, at the low end of the counts. |
| Security | Hardware security | SPEC-045, SPEC-046, SPEC-047, SPEC-048, SPEC-049 | Secure boot from a ROM and OTP root of trust, AES-256, SHA-256, TRNG, signed anti-rollback updates, debug lock, ISO/SAE 21434 | HSM to secure boot, root key RSA-4K or ECC-512, embedded HSM, AES/SHA/ECC/RNG accelerators | unjustified | No spec or SRS row has an HSM, an isolated key store or a public-key algorithm and key size, and none gives a reason, although the bar's minimum is an HSM (the TDA4VM-Q1 page lists an embedded HSM). |
| Process | Process node | SPEC-039 | 16 nm FinFET, automotive flow | 16 nm FinFET to 5 nm | in range | Same node as the TDA4VM (ADR-0002); the GF180 pilot sits apart in SPEC-501. |
| Package | Package | SPEC-041 | FCBGA, body 15 mm or less | 827-pin FCBGA, 24 x 24 mm, 0.8 mm pitch | justified | Smaller than the TDA4VM on purpose (MR-015) and sourced to the CV2FS's 14 x 14 mm (confirmed); pin count and ball pitch are not stated. |
| Software | Operating systems supported | — | not stated in a spec row | Linux and an RTOS to FreeRTOS, INTEGRITY, Linux, QNX, SafeRTOS, VxWorks | missing | No spec or SRS row; "Linux or RTOS image" appears only in SRS assumption A15. |
| Software | ADAS functions supported | SPEC-002, SPEC-003, SPEC-004 | AEB detection, lane detection and sign classification (AEB, lane keeping, speed assistance in key features) | AEB, lane keeping, ACC to AEB, lane-keeping assist, automated lane change, ACC, speed-sign reading | justified | The function set follows the sourced EU GSR and FMVSS No. 127 mandates (NHTSA confirmed), but ACC from the bar's minimum is never mentioned and no row lists the functions. |

## Document rubric

| Document | Completeness | Correctness | Evidence | Clarity | Comment |
| --- | --- | --- | --- | --- | --- |
| docs/product-research/concept/ideation.md | 5 | 5 | 4 | 5 | Has seven ideas covering single-camera, multi-camera surround, co-processor and IP alternatives, a safety scope and a sourced MVP scope table, and its TDA4VM, CV2FS and FMVSS 127 claims check out. |
| docs/product-research/concept/workload-catalogue.md | 3 | 5 | 4 | 5 | Its 13 rows carry resolution and frame rate and the sizing arithmetic is right (YOLOX-S 26.8 G, TI 11.50 ms confirmed), but segmentation, depth or optical flow, and tracking from the bar's list have no rows. |
| docs/product-research/concept/market-sizing.md | 5 | 4 | 4 | 5 | The arithmetic recomputes and the Yole and Mobileye anchors are confirmed, but the 0.97 top-down agreement rests on an unsourced 30% scope share (A10), as the document admits. |
| docs/product-research/concept/nre-cost-model.md | 5 | 4 | 3 | 4 | The totals and break-even recompute (USD 31.03 M, 2,585,917 units), but only the 16 nm mask set is sourced; IP, EDA, qualification and people costs are all estimates. |
| docs/product-research/concept/business-case.md | 5 | 5 | 4 | 5 | Says plainly that the base case does not pay back in one platform life, and its five gate conditions are specific and checkable. |
| docs/product-research/concept/mrd.md | 5 | 5 | 4 | 5 | Its 20 MRs cover NCAP and GSR functions, ASIL B, Grade 2, camera, power, security and cost, with a sourced MVP scope table, but ACC and OS needs are absent. |
| docs/product-research/competition/competitors.md | 4 | 5 | 5 | 5 | Every competitor fact spot-checked (TDA4VM, EyeQ6 Lite, CV2FS, R-Car V4M, Journey 3) is confirmed, but TDA4VM power is n/a although TI's Jacinto 7 launch release states 5 to 20 W. |
| docs/product-research/competition/benchmarks.md | 4 | 4 | 5 | 5 | SPRACZ2 and SDK figures are confirmed and normalised transparently, but BM-12 still states 1.6 TOPS/W while SPEC-033 sets 2 TOPS/W. |
| docs/product-research/competition/scorecard.md | 4 | 4 | 3 | 5 | Totals recompute, but there is no CPU criterion, and cybersecurity scores every product "not stated" although the TDA4VM-Q1 page lists secure boot, an embedded HSM and crypto accelerators. |
| docs/product-research/competition/competitive-brief.md | 5 | 5 | 4 | 5 | Separates deliberate MVP gaps from real gaps (efficiency, certification, availability) and names the R-Car V4M as the reference threat; the default-weight check (3.15) recomputes. |
| docs/product-research/requirements/prd.md | 5 | 4 | 4 | 5 | Traces every Must MR, safety and cybersecurity included, but PR-020's 15 frames/s per TOPS on ResNet-50 is below the TDA4VM's 20.25 that MR-020 asks to match. |
| docs/product-research/requirements/srs.md | 5 | 4 | 4 | 5 | Has 82 single-shall rows over all bar areas, with 18 REQ-SAF rows (safety goals, ASIL allocation, island, ECC, FTTI), but no HSM or key-storage requirement, and the 20 °C junction rise at 2.5 W (A29) is unsupported. |
| docs/product-research/requirements/ppa-budget.md | 5 | 4 | 3 | 5 | All 16 trees roll up as printed, but every 16 nm leaf is an unanchored estimate, and A11's "written once, read three times" YUV traffic works out to about 0.47 GB/s, not 0.35. |
| docs/product-research/requirements/power-states.md | 5 | 5 | 4 | 5 | Five production states, including standby with the safety island alive and D-Safe, match the budget trees, and the duty-cycle average (1940 mW) recomputes. |
| docs/product-research/requirements/interfaces.md | 5 | 5 | 4 | 5 | Covers CSI-2, LPDDR4X, CAN-FD, Ethernet, octal-SPI boot, JTAG, the PMIC watchdog and the error pin with rates and requirement links; display and PCIe are excluded by the PRD non-goals. |
| docs/product-research/requirements/target-spec-sheet.md | 4 | 4 | 4 | 5 | Has 84 rows with Safety rows naming ASIL B and AEC-Q100 Grade 2 and a clear MVP-scale table, but cooling, video encode, OS and HSM rows are absent, and its key features cite a nonexistent SPEC-517. |
| docs/program/risk-register.md | 3 | 4 | 4 | 4 | Has 16 risks with triggers, but none for thermal, camera bandwidth, the compiler and toolchain, or supply that the bar asks for, and RISK-013 still quotes the superseded 1.6 TOPS/W target. |

## Strengths

- MVP scaling is declared once and carried consistently: the same aspects, reference values and ratios appear in `ideation.md`, the `mrd.md` MVP scope, SRS section 3 and spec section 6 (SPEC-001, SPEC-008 to SPEC-010, SPEC-018, SPEC-022, SPEC-023), each with a reason tied to one camera's workload.
- The automotive fields that gate this market are present and correct: ASIL B SEooC with SG-01 and SG-02 (SPEC-054), SPFM 90%, LFM 60% and PMHF from ISO 26262-5 (SPEC-055 to SPEC-057, confirmed in SLOA294A), AEC-Q100 Grade 2 (SPEC-059), ESD (SPEC-050, SPEC-051), a lockstep island (SPEC-065), and a 10 ms safe-state tree in `ppa-budget.md`. The pilot's relation to qualification is stated (spec section 5, MRD constraints).
- The sources are accurate: 17 of 18 spot checks match the cited page exactly, including detailed vendor figures (TDA4VM-Q1, CV2FS brief, R-Car V4M release, Journey page, Mobileye 8-K shipments and prices, SPRACZ2, TI SDK latencies).
- The numbers hold together: every PPA tree, the market model (TAM USD 1.16 B, SOM USD 9.53 M), the NRE total (USD 31.03 M), break-even, the pilot area and cycle trees, and the scorecard totals (OURS 4.60 raw, 3.22 adjusted) recompute.
- The competitive picture is honest: OURS ranks last on adjusted totals, `competitive-brief.md` separates real gaps from MVP gaps, RISK-012 records the R-Car V4M threat, and the business case says plainly that the base case does not pay back within one platform life.
- Traceability is spec-grade: every SPEC row carries a Req ID, a Basis and a Confidence, and the open items (OI-01 to OI-05) are each linked to a risk.

## Weaknesses

- Hardware security falls below the bar's minimum. SPEC-045 to SPEC-048 and REQ-SEC-001 to REQ-SEC-006 give secure boot, AES-256, SHA-256, a TRNG and a debug lock, but no HSM, no isolated key store and no public-key algorithm or key size. `scorecard.md` also scores every competitor "not stated" on cybersecurity, although the TDA4VM-Q1 page lists an embedded HSM and RSA-4K or ECC-512 root keys.
- Three bar parameters have no spec row and two are only partly stated. Cooling appears only in MR-010 and the REQ-PWR-001 rationale. Video-encode removal appears only in the MRD MVP scope and the PRD non-goals, not in spec section 6. OS support appears only in SRS A15. SPEC-066 names no certification target, and no row lists the ADAS functions; ACC is never mentioned.
- The documents disagree with each other in places. BM-12, the scorecard, `competitive-brief.md` and RISK-013 keep 1.6 TOPS/W while SPEC-033 sets 2 TOPS/W. PR-020 and REQ-PERF-006 target 15 frames/s per TOPS on ResNet-50, below the TDA4VM's 20.25 that MR-020 asks to match. The spec's key features cite SPEC-517, which does not exist. The YUV traffic in `ppa-budget.md` A11 is about 0.47 GB/s by its own description, not 0.35.
- The thermal and power basis is weak. SPEC-038 relies on a 20 °C junction rise at 2.5 W in a sealed module (SRS A29, about 8 °C/W), with no source and no thermal risk. SPEC-031 to SPEC-033 and SPEC-040 rest on unanchored 16 nm leaf estimates (RISK-015), so 2 TOPS/W is a target with Low confidence.
- `risk-register.md` lacks the thermal, camera-bandwidth, toolchain or compiler, and supply risks the bar asks for, although MR-007 makes an open ONNX compiler a Must and staffs it with 80 people-months in the NRE plan.
- SPEC-008 is ambiguous. It asks for 80 MPixel/s "RAW in, up to 3 exposures merged", while the DRAM tree buffers three exposures, which implies about 236 MPixel/s of RAW input if the merge happens on chip. Separately, `workload-catalogue.md` omits segmentation, depth or optical flow, and tracking.

## Source spot-checks

| Claim | Document | URL | Result |
| --- | --- | --- | --- |
| TDA4VM-Q1: 8 TOPS (8b) at 1.0 GHz, 2 x Cortex-A72 at 2.0 GHz, two 4-lane CSI-2 RX at 2.5 Gbps per lane, LPDDR4-4266 x32 with inline ECC, 8 MB L3, ASIL D MCU and ASIL B main, AEC-Q100, -40 to 125 °C, 16 nm, 827-pin 24 x 24 mm FCBGA | target-spec-sheet.md [S8] | https://www.ti.com/product/TDA4VM-Q1 | confirmed |
| EyeQ 6 Lite 5 DL TOPS (int8), 7 nm, ADAS front camera | mrd.md [S18] | https://www.mobileye.com/technology/eyeq-chip/ | confirmed |
| EyeQ6 Lite: 8 MP camera, 120-degree field of view, ASIL-B, two CPU cores, 4.5x EyeQ4M at similar power, 46 million vehicles | competitors.md [S2] | https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/ | confirmed |
| CV2FS: 10 nm, 4 x Cortex-A53 at 1 GHz, Cortex-R52 dual-core lockstep, ISP 480 MPixel/s, three CSI-2 ports, ASIL C, AEC-Q100 Grade 2, Tj -40 to 125 °C, 14 x 14 mm | competitors.md [S7] | https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf | confirmed |
| R-Car V4M: up to 17 TOPS, 9 TOPS/W, about 5 W in an 8 MP smart camera, 7 nm, up to three lockstep R52 for ASIL D, mass production Q1 2026; dated 2024-09-24 | competitors.md [S11] | https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs | confirmed |
| Journey 3: 5 TOPS, 2.5 W, AEC-Q100 Grade 2, no ASIL listed; Journey 2: 2 W | mrd.md [S10] | https://en.horizon.auto/en/solutions/horizon-journey | confirmed |
| ISO 26262-5 targets: ASIL B SPFM 90% or more, LFM 60% or more, PMHF 100 FIT or less (ASIL C 97/80/100, ASIL D 99/90/10) | srs.md [S1] | https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99 | confirmed |
| AEC-Q100 Grade 2 is -40 to 105 °C "ambient" | srs.md [S2] | https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/ | partly confirmed |
| AR0233AT: 2048 x 1280, 2.6 MP, more than 140 dB HDR, 4-lane MIPI CSI-2, ASIL-B design | workload-catalogue.md [S9] | https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf | confirmed |
| Mobileye 2025: 8.5, 9.7, 9.2 and 8.3 M systems; average system price USD 49.0 to 51.7; revenue USD 1,894 M | market-sizing.md [S4] | https://www.sec.gov/Archives/edgar/data/1910139/000110465926005578/tm263599d1_ex99-1.htm | confirmed |
| Yole: ADAS processors about USD 4 B in 2024, USD 12.3 B by 2030 at 19% CAGR, Mobileye 36% | market-sizing.md [S3] | https://www.edge-ai-vision.com/2025/10/ai-drives-the-wheel-how-computing-power-is-reshaping-the-automotive-industry/ | confirmed |
| TSMC 16 nm: USD 5,500 per wafer, USD 1.8 M mask set (28 nm USD 1 M); last updated Aug 2026 | nre-cost-model.md [S9] | https://siliconanalysts.com/data/wafer-pricing | confirmed |
| TTGF27a deadline April 2027 and shipping October 2027; TTGF27b July 2027 and January 2028; dates are estimates | nre-cost-model.md [S1] | https://www.tinytapeout.com/runs | confirmed |
| GF180 tile about 340 x 160 µm; 3x2 is valid; 8 in, 8 out, 8 bidirectional pins | srs.md [S9] | https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml | confirmed |
| TDA4VM ResNet-50 162 FPS (20.29 FPS/TOPS), SSD MobileNet-V1 385 FPS (48.08) | benchmarks.md [S1] | https://www.ti.com/document-viewer/lit/html/SPRACZ2/GUID-116AAD0C-5B72-44BE-B2BD-749DA179FA88 | confirmed |
| TI SDK 08.05: YOLOX-S-lite 640 at 11.50 ms with 2485 MB/s DDR; SSDLite-MobileDet 5.01 ms; MobileNetV1 1.04 ms | benchmarks.md [S2] | https://software-dl.ti.com/jacinto7/esd/processor-sdk-linux-sk-tda4vm/08_05_00/exports/docs/datasheet.html | confirmed |
| YOLOX-s at 640: 40.5 mAP, 9.0 M parameters, 26.8 GFLOPs, Apache-2.0 | workload-catalogue.md [S1] | https://github.com/Megvii-BaseDetection/YOLOX | confirmed |
| FMVSS No. 127: stop for a vehicle ahead up to 62 mph, brake for pedestrians up to 45 mph, day and dark, all light vehicles by September 2029; dated 2024-04-29 | mrd.md [S2] | https://www.nhtsa.gov/press-releases/nhtsa-fmvss-127-automatic-emergency-braking-reduce-crashes | confirmed |

Notes on the checks:

- **AEC-Q100 Grade 2 (partly confirmed):** the article gives the grade ranges but does not say they are ambient temperatures.
- **TI SDK latency:** 11.50 ms is the USB-camera row; the other input sources list 11.00 to 11.36 ms.

Internal checks the review recomputed and found consistent:

- every `ppa-budget.md` roll-up;
- the market model (79.22 M x 0.70 x USD 20 = USD 1.11 B);
- the NRE subtotal (USD 23.87 M x 1.3 = USD 31.03 M) and break-even;
- the cumulative 7-year volume (about 2.55 M);
- the scorecard totals;
- the pilot NAND2 and cycle arithmetic.

The inconsistencies the review found are listed under Weaknesses.

## Verdict

As an MVP target spec for an ADAS front-camera SoC this mostly passes. It states every automotive field that gates the market (ASIL B with an ASIL D-capable island, AEC-Q100 Grade 2, -40 to 125 °C junction, ECC on SRAM and DRAM, secure boot), it declares and reasons its scaling, and its external sources check out. It is not yet datasheet-grade. The changes that would raise it most, under an ECO because the documents are frozen at G2:

- Add HSM and key-storage rows with a public-key algorithm and key size.
- Add the missing rows: passive cooling, OS support, no video encoder, the ADAS function list with an ACC decision, and a certification or assessment target.
- Reconcile the efficiency figures across the competition documents and RISK-013.
- Anchor the 16 nm power, area and thermal numbers in S4.
