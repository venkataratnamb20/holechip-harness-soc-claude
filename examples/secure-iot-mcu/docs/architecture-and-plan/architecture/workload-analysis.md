# SIM-1 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-WORKLOAD-ANALYSIS | 0.2 | Draft | 2026-12-17 | performance-modeler |

Operations and external-memory traffic per operator for every workload a `Must` requirement names, computed by `npu-perf workload` from `perf/model.toml` (RUN-7939d46eb3, engine version 3). SIM-1 is a microcontroller, so every workload is an `ops` workload with phase `single` and explicit operator counts.

## 1. Method

- **External memory is the embedded NVM.** SIM-1 has no DRAM; the bytes the model counts as external traffic are the bytes read from the 1 MB NVM (REQ-MEM-001): network parameters streamed once per inference [A1] and, for secure boot, the 512 KB image [S1]. Activations, feature buffers and crypto buffers stay in on-chip SRAM; their energy is in the per-operation energy of `design-space.md` (its A4).
- **ML workloads count real operations.** One INT8 MAC is two operations; a pooling add is one. WL-01 uses the DS-CNN layer shapes of the workload catalogue [S1][A2]; WL-04 the dense autoencoder [S1][S2][A3]; WL-15 the pilot's pointwise layer, here on the production NPU [A4]. Each layer's NVM bytes are its INT8 weights plus 9 bytes per output channel (INT32 bias, 31-bit multiplier, shift) after batch-norm folding [A1].
- **Production dimensions.** Each ML operator states its reduction length (`dims` in `perf/model.toml`): 40 for the first convolution (1 × 10 × 4), 9 for the depthwise layers (3 × 3), 64 for the pointwise layers and the classifier, 640 for the autoencoder's first layer and 128 for its decoder (RUN-7939d46eb3). The golden model's first vectors reach them (`golden-model.md`, RUN-ac1cffa268).
- **Crypto workloads count engine cycles.** WL-08, WL-09 and WL-10 run on the secure subsystem's engines, which `perf/arch.toml` models as engines of their own (`[[point.engine]]`) with one operation per engine cycle at their own clock. Their GOP column is therefore engine cycles ÷ 10^9, taken from published cycle counts [S3][S5] or firmware estimates [S4][A7][A8][A9]; the model returns their time at the engine's clock and never at the NPU's roof.
- Intensity is operations per byte: GOP divided by MB, scaled from giga and mega to units. A dash means no NVM traffic.

## 2. Operator table

### ML workloads

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | single | first convolution 10x4, 64 ch | 0.00064 | 0.003136 | 204.1 | RUN-7939d46eb3 |
| WL-01 | single | depthwise convolutions, 4 layers | 0.000576 | 0.004608 | 125 | RUN-7939d46eb3 |
| WL-01 | single | pointwise convolutions, 4 layers | 0.004096 | 0.01869 | 219.2 | RUN-7939d46eb3 |
| WL-01 | single | average pool 25x5 | 0.000008 | 0 | — | RUN-7939d46eb3 |
| WL-01 | single | fully connected and keyword decision | 0.000001536 | 0.000876 | 1.753 | RUN-7939d46eb3 |
| WL-01 | single | total | 0.005322 | 0.02731 | 194.9 | RUN-7939d46eb3 |
| WL-04 | single | encoder dense layers | 0.0002642 | 0.1368 | 1.932 | RUN-7939d46eb3 |
| WL-04 | single | decoder dense layers | 0.0002642 | 0.1425 | 1.854 | RUN-7939d46eb3 |
| WL-04 | single | total | 0.0005284 | 0.2792 | 1.892 | RUN-7939d46eb3 |
| WL-15 | single | pointwise layer 64x64 over 125 positions | 0.001024 | 0.004672 | 219.2 | RUN-7939d46eb3 |
| WL-15 | single | total | 0.001024 | 0.004672 | 219.2 | RUN-7939d46eb3 |

### Crypto workloads (GOP = engine cycles ÷ 10^9, see section 1)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-08 | single | SHA-256 of the 512 KB image | 0.0006554 | 0.5243 | 1.25 | RUN-7939d46eb3 |
| WL-08 | single | ECDSA P-256 verify | 0.0004202 | 0 | — | RUN-7939d46eb3 |
| WL-08 | single | boot ROM and lifecycle checks | 0.000128 | 0 | — | RUN-7939d46eb3 |
| WL-08 | single | total | 0.001204 | 0.5243 | 2.296 | RUN-7939d46eb3 |
| WL-09 | single | AES-128 blocks | 0.00000196 | 0 | — | RUN-7939d46eb3 |
| WL-09 | single | CCM sequencing and data transfers | 0.000002 | 0 | — | RUN-7939d46eb3 |
| WL-09 | single | total | 0.00000396 | 0 | — | RUN-7939d46eb3 |
| WL-10 | single | P-256 scalar multiplication | 0.0006701 | 0 | — | RUN-7939d46eb3 |
| WL-10 | single | point checks and transfers | 0.000016 | 0 | — | RUN-7939d46eb3 |
| WL-10 | single | total | 0.0006861 | 0 | — | RUN-7939d46eb3 |

## 3. Findings

- **Keyword spotting is compute-bound.** WL-01 needs 0.005322 GOP for 0.02731 MB of parameters, an intensity of 194.9 operations per byte (RUN-7939d46eb3); the 16-MAC engine, not the NVM port, sets its latency. Pointwise convolutions carry 77 % of its operations (0.004096 of 0.005322 GOP, RUN-7939d46eb3), so an engine that runs 1x1 convolutions at full lane occupancy matters most; the depthwise layers need 16 activations per cycle to keep all lanes busy, which sets the NPU buffer's read width (`architecture-spec.md`, section 4). Only the classifier (1.753 operations per byte, RUN-7939d46eb3) is bandwidth-bound, and it is 0.03 % of the operations.
- **Anomaly detection is bandwidth-bound.** WL-04 reads every weight once for 1.892 operations per byte (RUN-7939d46eb3); its 0.2792 MB must stream from NVM, so the NVM weight port (REQ-MEM-003) sets its latency, whatever the MAC count.
- **Secure boot is dominated by hashing.** Hashing the image takes 655,360 of WL-08's 1,203,580 engine cycles (RUN-7939d46eb3) [A6]; the image read itself needs 4.1 ms at 128 MB/s [A6] and overlaps the hash, so the hash engine's rate, not the NVM, bounds it.
- **ECDH depends on the public-key engine's clock.** WL-10 is 670,089 engine cycles [S5]; at the secure core's 32 MHz that is 20.9 ms [A6], above REQ-PERF-006's 20 ms, which is why the selected architecture clocks the engine at 64 MHz (ADR-0007).
- **The always-on path is mostly feature extraction and idle time.** WL-07 is WL-01 ten times a second plus the audio front end; it is analysed in `performance-model.md` section 3, from this table's WL-01 rows and the front end's own operation count.

## Not modelled

- WL-02: accuracy target of WL-01 (top-1), not a load; covered by REQ-NUM-002 and `numerics.md` section 4.
- WL-03: energy target of WL-01; KPI-03 evaluates it on the WL-01 rows at the supply.
- WL-05: energy target of WL-04; KPI-04 evaluates it on the WL-04 rows at the supply.
- WL-06: accuracy target of WL-04 (AUC), not a load.
- WL-07: always-on listening is a duty cycle of WL-01 plus the audio front end, whose idle power the engine cannot model with one static term per point; its supply current is derived in `performance-model.md` section 3 from KPI-03's run.
- WL-11: Bluetooth LE beacon current is set by the radio and the sleep floor, not by a compute engine; carried by the radio and PMU blocks of `architecture-spec.md`.
- WL-12: industrial duty cycle of WL-04 plus the Thread radio; derived like WL-07 from KPI-04 and the radio and sleep budgets.
- WL-13: firmware and model footprint (consumer SKU), a linker-map analysis, not a throughput load (VP-056).
- WL-14: firmware and model footprint (industrial SKU), as WL-13.
- WL-16: pilot AES bit-exactness, proven by the golden model (`golden-model.md`), not a throughput target.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md` (SECUREIOTMCU-PR-WORKLOAD-CATALOGUE): WL-01 to WL-16, the DS-CNN layer shapes and about 2.66 million MACs (its A2), 264,192 autoencoder weights (its A4), 38.6K DS-CNN parameters, 512 KB boot image, 251-byte packets, WL-15 layer of 125 × 64 × 64.
- [S2] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597, https://ar5iv.arxiv.org/html/2106.07597, as cited in [S1]: autoencoder input and output of 640, 128-unit layers, bottleneck of 8.
- [S3] lowRISC, OpenTitan AES and HMAC theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md and https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/hmac/doc/theory_of_operation.md, source pack `opentitan-aes` p. 1 (56 cycles per masked AES-128 block) and `opentitan-hmac` p. 1 (80 cycles per SHA-256 block), accessed 2026-12-16.
- [S4] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS), its A23: about 4 ms of boot ROM and lifecycle checks.
- [S5] lowRISC, OpenTitan OTBN benchmark table, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn` p. 1 (P-256 scalar multiplication 670,089 cycles; ECDSA-P256 verify 420,220 cycles), accessed 2026-12-16.

## Assumptions

- [A1] INT8 weights (ADR-0003) are streamed from NVM once per inference and activations stay in SRAM, as the S3 energy budgets assume (`ppa-budget.md`, "NVM weight reads"); the NVM port delivers 128 MB/s (REQ-MEM-003). Per output channel the NPU also reads an INT32 bias, a 31-bit multiplier and a shift (9 bytes, `numerics.md`). WL-01: 22,016 weight bytes plus 588 output channels × 9 bytes = 27,308 bytes, below the catalogue's 38.6K parameters, which count the batch-norm parameters that conversion folds into the biases and multipliers. WL-04: 264,192 weights plus 1,672 output channels × 9 bytes = 279,240 bytes.
- [A2] WL-01 split from the catalogue's layer shapes: first convolution 25 × 5 × 64 × 40 = 320,000 MACs; four depthwise layers 4 × 25 × 5 × 64 × 9 = 288,000; four pointwise layers 4 × 25 × 5 × 64 × 64 = 2,048,000; classifier 64 × 12 = 768; total 2,656,768 MACs; the 25 × 5 average pool is 8,000 adds. The keyword decision (12 compares) is negligible. Softmax is not computed: the arg-max of the logits equals the arg-max of the probabilities (`numerics.md`).
- [A3] WL-04 split into encoder (640 × 128 + 3 × 128 × 128 + 128 × 8 = 132,096 MACs) and decoder (the mirror, 132,096 MACs); weights equal MACs at batch 1.
- [A4] WL-15 on the production NPU reads its 4,096 weights and 64 channels' parameters from NVM like the other networks; on the pilot the host streams them over the pins instead (ADR-0001).
- [A5] Engine clocks of the selected architecture: AES, SHA-2 and the big-number engine at 64 MHz, the secure core at 32 MHz (REQ-PERF-010, ADR-0007).
- [A6] SHA-256 of 512 KB = 8,192 blocks × 80 cycles = 655,360 cycles; the final padding block is left out. The NVM read of 0.524288 MB at 0.128 GB/s takes 4.1 ms and overlaps the hashing. ROM and lifecycle checks take 4 ms [S4], 128,000 secure-core cycles at 32 MHz; WL-08 totals 655,360 + 420,220 + 128,000 = 1,203,580 engine cycles. 670,089 cycles at 32 MHz is 20.9 ms.
- [A7] ROM and lifecycle checks take 4 ms, the SRS estimate [S4].
- [A8] AES-128-CCM on 251 bytes: 35 block operations (CBC-MAC over B0, one header block and 16 payload blocks; CTR over 16 payload blocks and the tag block, after NIST SP 800-38C) at 56 cycles [S3], plus 2,000 secure-core cycles for the mailbox, key-slot selection, mode sequencing and the 35 blocks' word transfers (8 bus words per block at about 6 cycles each, plus about 300 cycles of set-up), an estimate.
- [A9] ECDH: one P-256 scalar multiplication of 670,089 cycles [S5] plus 0.5 ms (16,000 secure-core cycles) of firmware for point validation and transfers, an estimate.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First analysis (an engine-version-1 run, superseded): three ML and three crypto workloads, ten catalogue workloads not modelled with reasons |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-7939d46eb3): per-layer NVM bytes with the quantisation parameters, production reductions (`dims`), average pool and keyword decision; crypto workloads as engine cycles on their own engines instead of NPU cycle-equivalents; CCM firmware re-estimated at 2,000 cycles; no reference to the authors' findings file |
