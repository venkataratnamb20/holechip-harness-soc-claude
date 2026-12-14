# Product requirements document: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-PRD | 0.1 | Draft | 2026-12-14 | requirements-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Accountable:** chief-architect
**Inputs:** `docs/product-research/concept/mrd.md`, `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/competition/competitive-brief.md`

> Template from the `prd-writer` skill. Every row, use case and assumption marked EXAMPLE shows the format only: replace it with the project's own and delete the marker. Keep the PRD table header exactly, trace every row to `MR-` IDs, and give every number an `[S#]` or `[A#]` tag. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Product overview and scope

**Problem.** EXAMPLE: Laptops and edge boxes cannot run 1–8B-parameter language models [A1] locally at interactive speed within a module power budget; today's client NPUs list CNN and LSTM operators but no hardware for transformer nonlinear operators (MRD differentiators).

**Product.** EXAMPLE: NX-1 is an inference NPU for on-device language, speech and translation models, sold as an M.2 module for the production track. A pilot tile of the same architecture is built first on the SkyWater SKY130 open PDK [S1] through a Tiny Tapeout shuttle to prove the design flow and bring-up path.

**MVP scale.** EXAMPLE: The MRD declares the product a minimum viable product at half the market references' context length and on-chip memory [A6]; rows scaled for the MVP say so.

**Scope.** Rows follow the project state: the pilot row only when the project has a pilot; the production row only when there is a production target.

| Scope | In | Out |
| --- | --- | --- |
| EXAMPLE: Production (deferred commercial track) | Edge and client inference module, host software stack, firmware | Training, datacenter cards |
| EXAMPLE: Pilot tile | Same blocks at small scale, tiny transformer workload WL-03, SPI host link | Production PPA, qualification |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| EXAMPLE: UC-01 Offline chat assistant | Laptop user | WL-01 | User sends a prompt | Answer streams at reading speed with no network |
| EXAMPLE: UC-02 Live dictation | Edge-box integrator | WL-02 | Microphone stream starts | Transcript keeps up with speech |
| EXAMPLE: UC-03 Pilot bring-up | Bring-up engineer | WL-03 | First silicon arrives | Output matches the golden model bit for bit |

## 3. Non-goals

These are the MoSCoW "won't have this time" items; they are not rows in the PRD table.

- EXAMPLE: Model training or fine-tuning on the device.
- EXAMPLE: A datacenter card; the datacenter profile stays off.
- EXAMPLE: Automotive functional-safety certification (the automotive profile is off).
- EXAMPLE: Production power, performance or reliability from the pilot tile; the pilot proves the flow only.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | EXAMPLE: The product shall generate at least 20 [A2] output tokens/s on WL-01. | MR-001 | Must | >= 20 [A2] tokens/s on WL-01 |
| PR-002 | EXAMPLE: The product shall return the first output token of WL-01 within 1.0 [A3] s of the prompt. | MR-001 | Should | TTFT <= 1.0 [A3] s on WL-01 |
| PR-003 | EXAMPLE: The product shall run WL-01 within 5 [A4] W average power so that a passively cooled M.2 module can carry it. | MR-002 | Must | average power <= 5 [A4] W on WL-01 |
| PR-004 | EXAMPLE: The product shall keep quantized model quality within 1.0 [A5] percentage point of the FP16 reference. | MR-003 | Must | accuracy delta <= 1.0 [A5] point on the WL-01 benchmark |
| PR-005 | EXAMPLE: The product shall plug into a host PC or edge box as an M.2 module. | MR-004 | Must | pass: enumerates and runs WL-01 on a reference host |
| PR-006 | EXAMPLE: The product shall run ONNX exports of the catalogue's models without hand-written kernels. | MR-005 | Must | pass: every WL- model in the catalogue imports and runs |
| PR-007 | EXAMPLE: The product shall run only firmware signed by the vendor. | MR-006 | Should | pass: unsigned and modified firmware images are rejected |
| PR-008 | EXAMPLE: A pilot tile of the same architecture shall run WL-03 on open-PDK silicon, bit-exact with the golden model. | MR-007 | Must | pass: silicon output matches the golden model on every WL-03 vector |
| PR-009 | EXAMPLE: The product shall execute the transformer nonlinear operators of WL-01 (softmax, normalisation, activations, RoPE) on chip. | MR-008 | Must | pass: no WL-01 operator falls back to the host |
| PR-010 | EXAMPLE: The product shall give bring-up engineers debug and test access to the chip. | MR-007 | Should | pass: debug access demonstrated at bring-up on pilot and production parts |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| EXAMPLE: Pilot tapeout | G8 approved; every pilot-scope `Must` PR traced to verified REQ rows in simulation | Gate record G8, traceability matrix |
| EXAMPLE: Pilot validated | PR-008 met on silicon; errata published | Gate record G10, validation report |
| EXAMPLE: Production release (deferred) | Every `Must` PR verified on qualified silicon; datasheet limits from measured data | Gate records G11 and G12 |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| EXAMPLE: Every row has one `shall` and one measurable acceptance criterion | pass |
| EXAMPLE: Every `Must` MR is covered by a PR (`npu-trace matrix`) | pass |
| EXAMPLE: No design choices in the PRD (appropriate level) | pass |
| EXAMPLE: Every number tagged `[S#]` or `[A#]` | pass |

## 7. Open issues

- EXAMPLE: OI-01: confirm the WL-01 accuracy benchmark with the ml-numerics owner before G2; owner product-manager; linked risk RISK-003.

## Sources

- [S1] SkyWater SKY130 open-source PDK README, https://github.com/google/skywater-pdk

## Assumptions

- [A1] EXAMPLE: Target model size range from the MRD's segment definition.
- [A2] EXAMPLE: Throughput target set above the best normalized competitor in `docs/product-research/competition/benchmarks.md`.
- [A3] EXAMPLE: First-token target from the MRD's user-experience need.
- [A4] EXAMPLE: Module power from the M.2 thermal envelope assumed in the business case.
- [A5] EXAMPLE: Accuracy tolerance agreed with the product-manager for the WL-01 benchmark.
- [A6] EXAMPLE: MVP scale as declared in the MRD.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | EXAMPLE: First draft from the MRD |
