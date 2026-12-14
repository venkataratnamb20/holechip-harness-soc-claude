# Example quality report (Phase 1, update 1)

Five example projects were built with the `npu` plugin to test Phase 1 (product research). Each was then scored against a market quality bar drawn from real datasheets. This report gives the method, the results and what the examples taught us about the plugin.

Date: 14 December 2026. Branch: `feat/phase1-decisions-examples`.

## Method

1. **Quality bars.** Two research agents read vendor datasheets and product pages for each product class and wrote `examples/<name>/quality/quality-bar.toml`. Each bar lists the reference products, the parameters their datasheets state with typical ranges, what an MVP must keep and may scale, and how deep each document should go. Every value has a source URL.
2. **Examples.** Five other agents each ran the plugin by hand, as Claude would with it installed: `/npu:init` with preset answers, harness setup, S1 concept, S2 competition, S3 requirements, and gates G0, G1 and G2. Each example is a minimum viable or scaled-down product. The agents researched the market on the web and never opened the quality bars. Each committed and tagged only its own folder.
3. **Reviews.** Five independent reviewer agents read each bar and its example and wrote `quality/quality-review.md`. Each review gives one verdict per bar parameter and a 1–5 rubric per document, and spot-checks at least 8 cited sources by fetching them.
4. **Score.** `evals/score_quality.py` combines the automated checks with the review (see [evals/README.md](../../README.md#example-quality)): gates 20, datasheet completeness 20, plausibility 25, document depth 10, evidence 10, trace 5, versioning 10.

| Example | Product (MVP) | Segment | PDK and shuttle | Tile | Automotive | EDA vendor |
| --- | --- | --- | --- | --- | --- | --- |
| `edge-llm-m2` | Edge LLM M.2 accelerator module | edge | sky130, TTSKY27a | estimate | off | Synopsys |
| `client-npu-ip` | Licensable client PC NPU IP | client | sky130, TTSKY27a | fixed 4x2 | off | Cadence |
| `adas-vision-soc` | ADAS front-camera vision SoC | edge | gf180mcu, TTGF27a | estimate | on | Siemens |
| `secure-iot-mcu` | Secure BLE/802.15.4 MCU with a tiny NPU | embedded | sky130, TTSKY27a | fixed 2x2 | off | Cadence |
| `smart-camera-soc` | Smart-camera vision SoC | edge | ihp-sg13g2, TTIHP27a | estimate | off | Synopsys |

The settings were varied on purpose, so every new init option was exercised: three open PDKs, estimate and fixed tiles, automotive on, and all three EDA vendors.

## Results

| Example | Score | Grade | Reviewer rubric | Bar parameters stated | Verdicts (in range / scaled / justified / unjustified / missing) | Sources confirmed |
| --- | --- | --- | --- | --- | --- | --- |
| `secure-iot-mcu` | 94.1 | datasheet-grade | 4.26 | 26 / 27 | 17 / 5 / 2 / 2 / 1 | 22 of 26 (4 partly) |
| `smart-camera-soc` | 92.3 | datasheet-grade | 4.40 | 25 / 28 | 20 / 3 / 0 / 2 / 3 | 18 of 19 (1 not) |
| `edge-llm-m2` | 91.5 | datasheet-grade | 4.40 | 17 / 19 | 11 / 4 / 1 / 1 / 2 | 22 of 23 (1 partly) |
| `adas-vision-soc` | 89.2 | datasheet-grade | 4.46 | 20 / 23 | 9 / 5 / 4 / 2 / 3 | 17 of 18 (1 partly) |
| `client-npu-ip` | 86.8 | datasheet-grade | 4.35 | 14 / 18 | 7 / 3 / 4 / 0 / 4 | 15 of 18 (3 partly) |

All five pass G0, G1 and G2 and `npu-gate ci`. Every product-research document is versioned, and every gate is tagged `npu/<example>/G<n>`. Every reviewer recomputed the market, NRE, scorecard and budget arithmetic, and the tile-fit arithmetic where the tile was fixed. All of it reproduced. Of 104 spot-checked sources, 94 were confirmed, 9 partly confirmed and 1 not confirmed. None was unreachable.

**How to read the scores.** Once a project passes G2, the automated components are near full marks for every example: gates, depth, trace, evidence and versioning. So the totals cluster between 87 and 94. The differences, and the remaining work, sit in plausibility and in the reviewers' weaknesses below. A datasheet-grade score here means complete, sourced, traceable and versioned. It does not mean "no open issues". Versioning is 0.89 for all five because the G0 gate record held no document versions; this is plugin defect A5, fixed in this round for new projects.

## Per example

### secure-iot-mcu (94.1)

SIM-1 is a Bluetooth LE and 802.15.4 MCU with a 16-MAC INT8 NPU and an isolated RISC-V secure core, targeting PSA Certified Level 2. The owner fixed the pilot at 2x2 tiles, so a ranked fit cut it to a 4-lane NPU slice plus AES-128 (ADR-0001). The EFR32MG24 leads the scorecard, and the documents say so.

- **The pilot layer time doesn't hold up.** With a 32-byte buffer, weight traffic alone takes about 20 ms, which breaks REQ-PERF-011's 10 ms cap. SPEC-511 says 6.92 ms and the SRS says 5.9 ms.
- **The industrial memory footprint (WL-14) leaves out the Bluetooth LE stack.** With the stack added, it exceeds the 1 MB NVM.
- **Rows missing:** ECC, the Zigbee/Matter stack and attestation (despite the PSA Level 2 target). The USD 1.05 unit cost has no derivation.

### smart-camera-soc (92.3)

SCS-1 targets one 4MP sensor at 30 fps with HDR, H.265 encoding, a 1 TOPS INT8 NPU (YOLO11n at 20 fps or more), 2 Gb DDR3L in the package and at most 1.0 W on 22 nm. It is scaled against CV25S, RV1106 and AM62A3. The pilot is a 16-MAC NPU slice on an IHP 4x4 project, which the reviewer confirmed is an offered shape.

- **Security floor missed.** There is no trusted execution environment, and eMMC boot was dropped without a reason.
- **The DRAM budget may be optimistic for HDR.** It has no line for staging the exposures; through DRAM, the pipeline reaches about 81 % of peak against a 70 % cap.
- **Unsupported claims and thin risks.** The "lowest-power of its class" headline lacks support, and image quality has no measurable target. The risk register misses security and image-quality risks. One citation is wrong: SDR50 is 100 MHz and 50 MB/s, not 50 MHz and 25 MB/s.

### edge-llm-m2 (91.5)

The module is half of a Hailo-10H: 10.24 TOPS INT8 (20.48 TOPS with 4-bit weights), 4 GB of memory, M.2 2280, -20 to 70 °C. It keeps market-level memory bandwidth (34.1 GB/s) and PCIe Gen3 x4, because bandwidth sets LLM token rate. The pilot is a Go; production is a No-go as costed, since USD 16.8 M of NRE needs about 100,000 modules a year.

- **Datasheet fields missing:** module and heatsink height, storage temperature and humidity, a TOPS/W line, and TensorFlow import. TensorFlow is dropped without a reason.
- **The CPU baseline is mislabelled.** It names the Pi 5 host, but the cited review ran on a CM5 dev kit. The error is repeated in the brief and the business case.
- **The pilot storage basis contradicts itself.** ADR-0001 says 3,328 flip-flops fit 8x2; ADR-0004 says they need about 10 tiles. Production area rests on unsourced 16/12 nm density.

### adas-vision-soc (89.2)

AVS-1 targets a 4 TOPS INT8 CNN engine as an ISO 26262 ASIL B safety element out of context, with a lockstep CNN datapath, an ASIL D-capable safety island, AEC-Q100 Grade 2, and 2.0 W typical in at most a 15 × 15 mm package. Safety and qualification are not scaled. Renesas R-Car V4M is the stronger product today, and the documents say so.

- **Security is the biggest gap.** There is no HSM, isolated key store or public-key algorithm. The scorecard rates every rival's cybersecurity "not stated", although TDA4VM-Q1 lists an HSM.
- **Rows missing:** cooling, video encode and operating systems. There is no certification target and no ADAS function list.
- **Inconsistencies:** the competition documents say 1.6 TOPS/W, the spec 2 TOPS/W. The spec cites a SPEC-517 that does not exist. PR-020 sits below the TDA4VM rate that MR-020 asks to match.

### client-npu-ip (86.8)

CN-4K is a 4,096-MAC core at 1.25 GHz: 10.24 TOPS INT8, 2 MiB SRAM, 1.5 W and 1.5 mm² on a 5 nm-class node, licensed to SoC vendors. A four-core option targets Copilot+. The owner fixed the pilot at 4x2 tiles: a replica needs 0.308 mm², so ADR-0001 chose a 4x4 array that uses 92.7 % of the usable area.

- **Four bar parameters have no spec row:** sparsity, weight compression, host memory type and host-SoC power class.
- **The four-core Copilot+ option is one row** (SPEC-005). It has no area, power or bandwidth, needs about 256 GB/s, and clears 40 TOPS by only 2.4 %.
- **The "no transformer operator falls back to the host" claim isn't supported.** There is no LayerNorm, RoPE, gather or transpose. Separately, the IDC figure is 87 % NPU PCs in 2029, not the ">90 %" the documents repeat.

## What the examples taught us about the plugin

The five builds and five reviews reported 62 plugin issues. With duplicates merged, they come to about 40; all are listed with severity and status in [examples-findings.md](examples-findings.md). These were hit by three or more examples:

| Issue | Examples |
| --- | --- |
| The validator rejects WL-/MR-/ADR- IDs as the source of our own benchmark rows, which the skill allows | 5 |
| Gate skill commit rules vs `npu-gate record` tagging in projects nested in another repo | 4 |
| The risk register is versioned but never approved by a gate | 4 |
| `business_case_refreshed` passes on the heading alone | 4 |
| Auto-mode gates assume a live user; no convention for unattended runs | 4 |
| No CLI check for untagged numbers | 3 |
| Undated vendor pages warn for ever in the S2 lints | 3 |

Product-class gaps also showed up. The scorecard had no criteria sets for edge LLM modules, wireless MCUs or camera SoCs. Tile shapes were validated as Sky130 only. And the seed landscape had no wireless MCUs or camera SoCs.

The reviews found gaps the gates do not catch: missing security floors (three of five), contradictions between documents, and physical models that don't close (the IoT pilot latency, the camera's HDR traffic). The checks confirm structure, sourcing and arithmetic, not engineering judgement. That is what the `gate-reviewer` role and the human-judgement items exist for, and in these unattended runs they were answered by the authoring agent itself. A real project should have an independent reviewer at G1 and G2.

## Limitations

- Bars, examples and reviews were all written by AI agents with web access. Some pages could not be fetched; every gap is recorded in the documents.
- **Bar blindness was not perfect.** Until 14 December, `docs/dev/phase1-update-1.md` named each bar's reference products, though not its parameters or ranges. Authors following the plugin docs could have seen those names, which are also the obvious market leaders.
- Human-judgement gate items were answered by the authoring agent acting as product owner, and each gate record says so.
- Spot-checks sample at least 8 sources per example (104 in total); most citations were not checked.

## Fix round

Two agents fixed the findings: one in the harness library and CLIs, one in the skills. Of 62 findings, 60 are fixed, 1 is partly fixed (commercial-node density anchors) and 1 is open (owner defaults per segment). [examples-findings.md](examples-findings.md) gives each status, and `docs/dev/phase1-update-1.md` §9 maps each finding to its change. The main changes:

- **Gate versioning:** a new `npu-gate approve-docs` sets each document to Approved at the next major version and adds the revision row. Gates commit path-limited, so projects nested in another repo work, and they commit the gate record afterwards. `npu-gate record` tags the latest commit that touched the project. The risk register is versioned from G0, and gate records list every versioned document.
- **Plugin upgrades:** `npu-gate ci` re-runs the checks each gate recorded. Checks added later are advisory, except `state_valid` and `frozen_intact`, which are always required. A plugin can now gain checks without failing frozen projects.
- **Stricter checks, without false positives:** `npu-trace evidence` lints untagged numbers in prose. `npu-trace validate` warns about dangling IDs cited anywhere in a document. The business-case refresh and MRD differentiator checks look at content, not headings. OURS benchmark rows may cite WL-/MR-/ADR- IDs as their source. "(example)" in prose and quoted "TBD" no longer count as placeholders.
- **Per-PDK tile data** from Tiny Tapeout's own files. Sky130 and IHP offer shapes up to 8x2, and IHP and GF180 also offer four-row shapes; a single tile is 161.00 × 111.52 µm on Sky130, 346.64 × 160.72 µm on GF180 and 202.08 × 154.98 µm on IHP. `tile_fit.py` supports `selected` and `exclusive_group` options in one file.
- **Product-class coverage:** scorecard criteria sets for edge LLM modules, wireless MCUs and camera SoCs. The seed landscape gains secure wireless MCUs and camera SoCs. There are pixel-rate and model-size scaling helpers, licence-fee and royalty modelling for `ip-licensing`, a time-to-silicon shuttle criterion, and Low-confidence commercial-node anchors.
- **Unattended runs:** the reviewer is recorded as `<role> (unattended)`, and every human item is listed as "pending human confirmation".

The five examples were not edited after G2. Their remaining weaknesses, above, would be fixed through ECOs in a later round. After the fix round, 2,674 tests pass with 100 % line and branch coverage, and all five examples and all eight eval runs pass `npu-gate ci`. ADAS shows one `dangling-reference` warning.
