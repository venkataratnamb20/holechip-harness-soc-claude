# SIM-1 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-WORKLOAD-ANALYSIS | 0.1 | Draft | 2026-12-16 | performance-modeler |

Operations and external-memory traffic per operator for every workload a `Must` requirement names, computed by `npu-perf workload` from `perf/model.toml` (RUN-c2c058e432). SIM-1 is a microcontroller, so every workload is an `ops` workload with phase `single` and explicit operator counts.

## 1. Method

- **External memory is the embedded NVM.** SIM-1 has no DRAM; the bytes the model counts as external traffic are the bytes read from the 1 MB NVM (REQ-MEM-001): network weights streamed once per inference [A1] and, for secure boot, the 512 KB image [S1]. Activations, feature buffers and crypto buffers stay in on-chip SRAM and are not counted.
- **ML workloads count real operations.** One INT8 MAC is two operations. WL-01 uses the DS-CNN layer shapes of the workload catalogue [S1][A2]; WL-04 the dense autoencoder [S1][S2][A3]; WL-15 the pilot's pointwise layer, here on the production NPU [A4].
- **Crypto workloads are cycle-equivalents, not operations.** WL-08, WL-09 and WL-10 run on the secure subsystem's engines, not on the NPU, and the builtin engine has one compute roof per design point. Their `GOP` is therefore T × 2.048 GOPS × 0.5 [A5], where T is the engine time from published cycle counts [S3][S5] at the engine clock [A6] plus the firmware time [S4][A7][A8][A9], so that the model's latency equals T. Their GOP and intensity are bookkeeping, not work; the roofline does not apply to them (see `roofline.md`). This is a harness limitation, recorded in `quality/phase2-findings.md`.
- Intensity is operations per byte: GOP divided by MB, scaled from giga and mega to units. A dash means no NVM traffic.

## 2. Operator table

### ML workloads

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | single | first convolution 10x4, 64 ch | 0.00064 | 0 | — | RUN-c2c058e432 |
| WL-01 | single | depthwise convolutions, 4 layers | 0.000576 | 0 | — | RUN-c2c058e432 |
| WL-01 | single | pointwise convolutions, 4 layers | 0.004096 | 0 | — | RUN-c2c058e432 |
| WL-01 | single | fully connected | 0.000001536 | 0 | — | RUN-c2c058e432 |
| WL-01 | single | weight stream from NVM | 0 | 0.0386 | 0 | RUN-c2c058e432 |
| WL-01 | single | total | 0.005314 | 0.0386 | 137.7 | RUN-c2c058e432 |
| WL-04 | single | encoder dense layers | 0.0002642 | 0.1321 | 2 | RUN-c2c058e432 |
| WL-04 | single | decoder dense layers | 0.0002642 | 0.1321 | 2 | RUN-c2c058e432 |
| WL-04 | single | total | 0.0005284 | 0.2642 | 2 | RUN-c2c058e432 |
| WL-15 | single | pointwise layer 64x64 over 125 positions | 0.001024 | 0.004096 | 250 | RUN-c2c058e432 |
| WL-15 | single | total | 0.001024 | 0.004096 | 250 | RUN-c2c058e432 |

### Crypto workloads (cycle-equivalent GOP, see section 1)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-08 | single | SHA-256 of the 512 KB image | 0.01049 | 0.5243 | 20 | RUN-c2c058e432 |
| WL-08 | single | ECDSA P-256 verify | 0.006724 | 0 | — | RUN-c2c058e432 |
| WL-08 | single | boot ROM and lifecycle checks | 0.004096 | 0 | — | RUN-c2c058e432 |
| WL-08 | single | total | 0.02131 | 0.5243 | 40.64 | RUN-c2c058e432 |
| WL-09 | single | masked AES-128 blocks, 35 per packet | 0.00003136 | 0 | — | RUN-c2c058e432 |
| WL-09 | single | CCM sequencing and driver | 0.0000128 | 0 | — | RUN-c2c058e432 |
| WL-09 | single | total | 0.00004416 | 0 | — | RUN-c2c058e432 |
| WL-10 | single | P-256 scalar multiplication | 0.01072 | 0 | — | RUN-c2c058e432 |
| WL-10 | single | point checks and transfers | 0.000512 | 0 | — | RUN-c2c058e432 |
| WL-10 | single | total | 0.01123 | 0 | — | RUN-c2c058e432 |

## 3. Findings

- **Keyword spotting is compute-bound.** WL-01 needs 0.005314 GOP for 0.0386 MB of weights, an intensity of 137.7 operations per byte (RUN-c2c058e432); the 16-MAC engine, not the NVM port, sets its latency. Pointwise convolutions carry 77 % of its operations (0.004096 of 0.005314 GOP, RUN-c2c058e432), so an engine that runs 1x1 convolutions well matters more than depthwise support.
- **Anomaly detection is bandwidth-bound.** WL-04 reads every weight once for two operations per byte (RUN-c2c058e432); its 0.2642 MB of weights must stream from NVM, so the NVM weight port (REQ-MEM-003) sets its latency, whatever the MAC count.
- **Secure boot is dominated by hashing.** Hashing the image is half of WL-08's time (0.01049 of 0.02131 GOP-equivalents, RUN-c2c058e432); the image read itself needs only 4.1 ms at 128 MB/s [A6], so the hash engine's rate, not the NVM, bounds it.
- **ECDH depends on the public-key engine's clock.** WL-10 is 670,089 engine cycles [S5]; at the secure core's 32 MHz that is 20.9 ms [A6], above REQ-PERF-006's 20 ms, which is why the selected architecture clocks the engine at 64 MHz (ADR-0007).

## Not modelled

- WL-02: accuracy target of WL-01 (top-1), not a load; covered by REQ-NUM-002 and the numerics work.
- WL-03: energy target of WL-01; KPI-03 evaluates it on the WL-01 rows.
- WL-05: energy target of WL-04; KPI-04 evaluates it on the WL-04 rows.
- WL-06: accuracy target of WL-04 (AUC), not a load.
- WL-07: always-on listening is a duty cycle of WL-01 plus the PDM front end; its current is derived in `performance-model.md` from KPI-03.
- WL-11: Bluetooth LE beacon current is set by the radio and the sleep floor, not by a compute engine; carried by the radio and PMU blocks of `architecture-spec.md`.
- WL-12: industrial duty cycle of WL-04 plus Thread radio; derived like WL-07 from KPI-04 and the radio and sleep budgets.
- WL-13: firmware and model footprint (consumer SKU), a linker-map analysis, not a throughput load.
- WL-14: firmware and model footprint (industrial SKU), as WL-13.
- WL-16: pilot AES bit-exactness, proven by the golden model (`golden-model.md`), not a throughput target.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md` (SECUREIOTMCU-PR-WORKLOAD-CATALOGUE): WL-01 to WL-16, the DS-CNN layer shapes and about 2.66 million MACs (its A2), 264,192 autoencoder weights (its A4), 38.6K DS-CNN parameters, 512 KB boot image, 251-byte packets, WL-15 layer of 125 × 64 × 64.
- [S2] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597, https://ar5iv.arxiv.org/html/2106.07597, as cited in [S1]: autoencoder input and output of 640, 128-unit layers, bottleneck of 8.
- [S3] lowRISC, OpenTitan AES and HMAC theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md and https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/hmac/doc/theory_of_operation.md, source pack `opentitan-aes` p. 1 (56 cycles per masked AES-128 block) and `opentitan-hmac` p. 1 (80 cycles per SHA-256 block), accessed 2026-12-16.
- [S4] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS), its A23: about 4 ms of boot ROM and lifecycle checks.
- [S5] lowRISC, OpenTitan OTBN benchmark table, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/otbn/doc/otbn_intro.md, source pack `opentitan-otbn` p. 1 (P-256 scalar multiplication 670,089 cycles; ECDSA-P256 verify 420,220 cycles), accessed 2026-12-16.

## Assumptions

- [A1] INT8 weights (ADR-0003) are streamed from NVM once per inference and activations stay in SRAM, as the S3 energy budgets assume (`ppa-budget.md`, "NVM weight reads"); the NVM port delivers 128 MB/s (REQ-MEM-003).
- [A2] WL-01 split from the catalogue's layer shapes: first convolution 25 × 5 × 64 × 40 = 320,000 MACs; four depthwise layers 4 × 25 × 5 × 64 × 9 = 288,000; four pointwise layers 4 × 25 × 5 × 64 × 64 = 2,048,000; classifier 64 × 12 = 768; total 2,656,768 MACs. Pooling and the final softmax (under 0.1 % of the operations) are left out. The NVM bytes are the full 38.6K parameter count, biases and normalisation folded in, at one byte each (conservative).
- [A3] WL-04 split into encoder (640 × 128 + 3 × 128 × 128 + 128 × 8 = 132,096 MACs) and decoder (the mirror, 132,096 MACs); weights equal MACs at batch 1.
- [A4] WL-15 on the production NPU reads its 4,096 weights from NVM like the other networks; on the pilot the host streams them over the pins instead (ADR-0001).
- [A5] Cycle-equivalent convention for crypto workloads: GOP = T × 2.048 × 0.5, with 2.048 GOPS = 16 MACs × 2 × 64 MHz the peak of every design point and 0.5 the model's utilisation; the model's latency then equals T. The convention holds only while every design point has the same peak and utilisation, which REQ-PERF-003 and REQ-PERF-009 fix.
- [A6] Engine clocks of the selected architecture: AES, SHA-2 and the big-number engine at 64 MHz, the secure core at 32 MHz (REQ-PERF-010). SHA-256 of 512 KB = 8,192 blocks × 80 cycles = 655,360 cycles; the final padding block is left out. The NVM read of 0.524288 MB at 0.128 GB/s takes 4.1 ms and overlaps the hashing.
- [A7] ROM and lifecycle checks take 4 ms, the SRS estimate [S4].
- [A8] AES-128-CCM on 251 bytes: 35 block operations (CBC-MAC over B0, one header block and 16 payload blocks; CTR over 16 payload blocks and the tag block, after NIST SP 800-38C) at 56 cycles [S3], plus 400 secure-core cycles at 32 MHz for key-slot selection, mode sequencing and the mailbox, an estimate.
- [A9] ECDH: one P-256 scalar multiplication of 670,089 cycles [S5] plus 0.5 ms of firmware for point validation and transfers, an estimate.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First analysis from RUN-c2c058e432: three ML and three crypto workloads, ten catalogue workloads not modelled with reasons |
