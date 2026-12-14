# Scoring method: criteria sets, weights, scores, confidence, sensitivity

Reference for the `competitor-scorecard` skill. Written 2026-12-13, revised 2026-12-14 (criteria sets beyond LLMs, project-profile rule). The LLM decoder weights follow the plugin's landscape research (`${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`, "Suggested scorecard"); the other sets, the multipliers and the rubric anchors are this skill's configurable defaults, chosen by judgement, not industry standards. Cite them in the project as an `[A#]`, never as an `[S#]`.

## 1. Pick the criteria set, then the profile column

Choose the set that matches the workload catalogue (the product class), then use the column of the project's profile (`npu-state show --json`: `edge`, `client`, `datacenter` or `embedded`). The profile is the deployment segment, not a power class. **Only the project's own profile column is required**; `scorecard.py` reads it from `.npu/state.json` (or `--profile`) and skips other incomplete columns with a warning. Copy the chosen set into the Scorecard (as rows) and into `## Segment weight profiles` (as `<Profile> weight` columns).

### LLM decoder set

| Criterion | Edge weight | Client weight | Datacenter weight |
| --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | 0.20 | 0.20 | 0.25 |
| Energy efficiency (tokens/J) | 0.20 | 0.20 | 0.15 |
| Memory system (bandwidth, capacity, KV cache) | 0.20 | 0.15 | 0.20 |
| Numerics (INT4/INT8/FP8, accuracy retention) | 0.10 | 0.10 | 0.10 |
| Software and model coverage | 0.15 | 0.20 | 0.15 |
| Integration (host interface, form factor) | 0.10 | 0.05 | 0.10 |
| Cost, area and availability | 0.05 | 0.10 | 0.05 |

For encoder-only or small NLU products (keyword, intent, translation encoders) replace the first criterion with "NLP throughput and latency on the catalogue's reference models".

### Vision/CNN set

| Criterion | Edge weight | Client weight | Embedded weight |
| --- | --- | --- | --- |
| Vision throughput (frames/s on the basis model) | 0.20 | 0.20 | 0.15 |
| Energy efficiency (inferences/s/W) | 0.20 | 0.15 | 0.25 |
| Latency (SingleStream) | 0.10 | 0.10 | 0.10 |
| Memory system (on-chip SRAM, DRAM bandwidth) | 0.15 | 0.10 | 0.10 |
| Numerics (INT8/INT4, accuracy retention) | 0.10 | 0.10 | 0.10 |
| Software and operator coverage | 0.15 | 0.20 | 0.15 |
| Integration (host interface, form factor or IP deliverables) | 0.05 | 0.05 | 0.05 |
| Cost, area and availability | 0.05 | 0.10 | 0.10 |

Basis models: the MLPerf Inference edge vision tasks (ResNet50-v1.5, YOLO11l) or the catalogue's own models; see the benchmark-normalization skill's `references/mlperf-suites.md`.

### Always-on tiny ML set

| Criterion | Embedded weight |
| --- | --- |
| Latency per inference (MLPerf Tiny tasks) | 0.20 |
| Energy per inference (uJ) | 0.25 |
| Always-on and sleep power | 0.15 |
| Memory footprint (on-chip SRAM, flash) | 0.10 |
| Accuracy at the deployed precision | 0.10 |
| Software (tiny ML runtimes, model coverage) | 0.10 |
| Integration (MCU bus, IP deliverables) | 0.05 |
| Cost and area | 0.05 |

### MCU/root of trust set

| Criterion | Embedded weight | Datacenter weight |
| --- | --- | --- |
| Security functions (secure boot, key storage, attestation, tamper response) | 0.25 | 0.25 |
| Certification (for example PSA Certified level, or the scheme the market requires) | 0.15 | 0.20 |
| CPU performance (CoreMark/MHz) | 0.10 | 0.05 |
| Crypto throughput (symmetric MB/s, public-key operations/s) | 0.10 | 0.15 |
| Power (active and sleep current) | 0.15 | 0.05 |
| Memory (flash, SRAM, OTP) | 0.10 | 0.10 |
| Peripherals and interfaces | 0.05 | 0.10 |
| Software, openness and ecosystem | 0.10 | 0.10 |

A datacenter root of trust sits on a server board, so certification and crypto weigh more and power less.

### Automotive ADAS set (state `automotive: true`)

| Criterion | Edge weight |
| --- | --- |
| ASIL capability (highest ISO 26262 ASIL the safety concept supports) | 0.20 |
| AEC-Q100 temperature grade | 0.10 |
| Vision and ISP throughput (frames/s on the basis model, ISP MP/s) | 0.20 |
| Energy efficiency (TOPS/W, inferences/s/W) | 0.15 |
| Camera inputs (camera count and resolution) | 0.10 |
| Software and safety-qualified toolchain | 0.10 |
| Cybersecurity (ISO/SAE 21434 readiness) | 0.05 |
| Cost, area and availability | 0.10 |

ISO 26262 levels run QM (no safety requirement) and ASIL A to ASIL D, the most stringent, set by severity, exposure and controllability [S2]. AEC-Q100 temperature grades are Grade 0 (−40 °C to +150 °C), Grade 1 (−40 °C to +125 °C), Grade 2 (−40 °C to +105 °C) and Grade 3 (−40 °C to +85 °C) [S1]. Score ASIL and grade from the vendor's safety manual or qualification report; a bare "automotive grade" claim is Medium at best. If the project profile is not `edge`, copy this column under the project profile's name. `scorecard.py check` warns when the automotive profile is on and no criterion names ASIL or AEC-Q100.

### Datacenter

Use the LLM decoder set's Datacenter column (or the MCU/root of trust set's Datacenter column for a server root of trust). Add "Scale-out interconnect" when the MRD targets multi-chip serving, taking weight from Integration.

### Licensable or open IP (any set)

Replace "Integration" with "IP deliverables and configurability" and move 0.05 from "Cost" to a new criterion "Licence terms and openness". Open-source competitors come from the datasheet-mining skill's `references/open-ip-landscape.md`.

## 2. Scores (0–10)

**Quantitative criteria** (a Normalized value exists for every product on the same basis):

- Higher is better: score = 10 × value ÷ best (`scorecard.py score VALUE BEST`).
- Lower is better (latency, energy, power, price): score = 10 × best ÷ value (`--lower-is-better`).
- When one criterion combines two metrics (for example tokens/s and TTFT), score each and average, and say so.

**Qualitative criteria** use anchors agreed before scoring; example anchors:

| Score | Software and model coverage | Integration | Certification |
| --- | --- | --- | --- |
| 0 | No public toolchain | Custom interface only | None planned |
| 5 | Vendor compiler with ONNX import and a runtime | Standard interface, vendor driver for one OS | Certification in progress or lower level |
| 10 | Upstream support in the main open runtimes, model zoo | Standard interface and form factor, drivers for every target OS | Highest level the market asks for, certificate published |

**OURS** is scored from the MRD and workload-catalogue targets, with the `MR-`/`WL-` row named in `## Score basis`.

## 3. Evidence confidence

| Level | Typical evidence | Default multiplier |
| --- | --- | --- |
| High | MLPerf-audited result; datasheet with stated conditions | 1.00 |
| Medium | Vendor claim without conditions | 0.85 |
| Low | Third party, estimate, pre-silicon, or our own target | 0.70 |

The multiplier applies to the product's weighted total (equivalently to every score of that product). Change it in the scorecard's `## Confidence multipliers` table; values must lie in (0, 1], so the adjustment can only lower a total. The generated `## Weighted totals` section cites the `## Assumptions` item that mentions "multiplier" and keeps every number inside its tables. A per-cell confidence is not modelled: when a product's key benchmark is weaker than its datasheet row, lower the product's level and say why in Basis.

## 4. Sensitivity checks

1. **Profiles:** the generated `### Adjusted totals by segment profile` table shows whether the leader changes with segment weights (only for the profile columns that are filled).
2. **Evidence:** run `scorecard.py totals PATH --multipliers Medium=1,Low=1` (without `--write`) for the raw ranking. If `OURS` leads raw but not adjusted, the lead depends on unproven targets: the S4 performance model must confirm it.
3. **Band:** `scorecard.py gaps PATH --band 0.5` and `--band 2` show which differentiators are marginal.

## 5. Worked example (template data)

With the template's sample scores, `OURS` has the highest raw total but ranks third after the Low multiplier, behind two Medium-confidence competitors (see the template's generated table). The brief should then say: the target leads on performance, efficiency and numerics, but the lead does not yet survive the evidence discount. These are sample scores, not an assessment of the named products.

## 6. MVP comparisons

When the MRD declares an MVP scale (a pilot or scaled-down product that keeps the architecture but shrinks the array, memory, interfaces or clock), score the Scorecard on absolute values as usual, then list the criteria the MVP scales on purpose in the scorecard's `## MVP comparison` table (`| Criterion | MVP scaled | Normalised basis |`). Compare those criteria on the normalised basis as well (per mm², per W, per dollar, with `normalize.py derive`): an MVP that trails on absolute throughput but matches the best competitor per mm² is on track. `scorecard.py gaps` marks such gaps `Gap (MVP scale)`; the brief's `### Deliberate MVP scaling` says which gaps are deliberate and which are real.

## Sources

- [S1] Infineon, "What is the meaning and purpose of AEC-Q100?" (AEC-Q100 temperature grades; the standard is published by the Automotive Electronics Council), https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018 (accessed 2026-12-14)
- [S2] Wikipedia, "Automotive Safety Integrity Level" (ISO 26262 QM and ASIL A to D; severity, exposure, controllability), https://en.wikipedia.org/wiki/Automotive_Safety_Integrity_Level (accessed 2026-12-14)
