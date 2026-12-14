# Workload catalogue: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-WORKLOAD-CATALOGUE | 2.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.

This is a use-case catalogue for an SoC (skill rule for non-NPU products): it leads with the brief's own success criteria and keeps the contract's Workload table. Workload is the use case, Model the network, algorithm or firmware, Params the parameter count or key size, Precision the data width, Seq in and Seq out the input and output sizes, Batch the concurrent streams or sessions.

## Scope

- **Pursued ideas covered:** IDEA-01 (smart-home and consumer SKU: always-on keyword spotting) and IDEA-05 (industrial SKU: sensor anomaly detection), one die. Both SKUs share the security and radio use cases.
- **Success criteria from the brief, ranked:**
  1. Hardware security that passes a recognised certification and supports CRA compliance (secure boot, crypto acceleration, isolated secure processing). Rank 1 because the brief names it as a product pillar and the EU CRA product rules apply from December 2027 [S10].
  2. Always-on ML energy and latency for keyword spotting and anomaly detection (the reason for the NPU).
  3. Battery life in radio duty cycles (Bluetooth LE advertising, Thread reporting).
  4. Unit cost, which follows die area and memory size (`embedded` profile).
  5. CPU benchmark scores such as CoreMark: last. They may not add a CPU feature that ranks 1 to 4 argue against; the reference nRF54L15 lists 503 CoreMark [S5], which SIM-1 does not chase.
- **Classes in scope:** keyword spotting and audio events (MLPerf Tiny keyword spotting), sensing and anomaly detection (MLPerf Tiny anomaly detection), security kernels (hash, signature, symmetric and key agreement), radio duty cycles, and the program-size footprint.
- **Classes left out:** decoder LLMs, encoder NLP, speech recognition, translation and vision. They need far more memory and compute than an `embedded` MCU holds; MLPerf Tiny image classification on the EFR32MG24 already takes 186 ms and 1721 µJ [S4], which no SIM-1 segment needs. Visual wake words is left out for the same reason.
- **Feature pressure.** Keyword spotting stresses always-on power and depthwise and pointwise convolution reuse; anomaly detection stresses weight bandwidth from NVM (its weights do not fit the 128 KB SRAM [S2][A4]); the security kernels stress constant-time datapaths and key isolation; radio duty cycles stress sleep current.
- **Licences:** the MLPerf Tiny reference models and datasets are used for evaluation; product demos use models trained by the device maker or by Nordic-style tools that produce small custom models (Neuton models are typically under 5 KB [S6]).

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Always-on keyword spotting, latency (IDEA-01) | DS-CNN, MLPerf Tiny keyword-spotting reference | 38.6K parameters [S2] | INT8 weights and activations [A1] | 49 x 10 features of a 1 s clip [S2] | One label [S1] | 1, single stream [S1] | Latency per inference | <= 10 ms at 64 MHz [A2] | [S1][S2][A1][A2] |
| WL-02 | Keyword spotting accuracy for WL-01 | DS-CNN, MLPerf Tiny keyword-spotting reference | 38.6K parameters [S2] | INT8 weights and activations [A1] | 49 x 10 features of a 1 s clip [S2] | One label [S1] | 1, single stream [S1] | Top-1 accuracy on Speech Commands | >= 90% top-1 [S1] | [S1][S2][A1] |
| WL-03 | Keyword spotting energy for WL-01 | DS-CNN, MLPerf Tiny keyword-spotting reference | 38.6K parameters [S2] | INT8 weights and activations [A1] | 49 x 10 features of a 1 s clip [S2] | One label [S1] | 1, single stream [S1] | Energy per inference, chip boundary | <= 60 µJ [A3] | [S1][S2][S3][A3] |
| WL-04 | Sensor anomaly detection, latency (IDEA-05) | Dense autoencoder, MLPerf Tiny anomaly-detection reference | About 264K weights [S2][A4] | INT8 weights and activations [A1] | 640 features per frame [S2] | 640 reconstructed features [S2] | 1, single stream [S1] | Latency per inference | <= 5 ms [A5] | [S1][S2][S4][A4][A5] |
| WL-05 | Anomaly detection energy for WL-04 | Dense autoencoder, MLPerf Tiny anomaly-detection reference | About 264K weights [S2][A4] | INT8 weights and activations [A1] | 640 features per frame [S2] | 640 reconstructed features [S2] | 1, single stream [S1] | Energy per inference, chip boundary | <= 45 µJ [A5] | [S1][S2][S4][A4][A5] |
| WL-06 | Anomaly detection quality for WL-04 | Dense autoencoder, MLPerf Tiny anomaly-detection reference | About 264K weights [S2][A4] | INT8 weights and activations [A1] | 640 features per frame [S2] | 640 reconstructed features [S2] | 1, single stream [S1] | AUC on the ToyADMOS toy-car set | >= 0.85 AUC [S1] | [S1][S2][A1] |
| WL-07 | Always-on voice listening (IDEA-01) | WL-01 model plus PDM microphone front end and feature extraction | 38.6K parameters [S2] | INT8 [A1] | Audio stream, 10 inferences per second [A6] | One label per inference [S1] | 1 stream [A6] | Average supply current at 3.0 V | <= 300 µA [A6] | [S1][S2][A6] |
| WL-08 | Secure boot of the application image (IDEA-01, IDEA-05) | SHA-256 hash plus ECDSA P-256 signature check from boot ROM | 256-bit public key [A7] | 32-bit datapath [A7] | 512 KB image [A7] | Pass or fail | 1 [A7] | Time from reset release to verified image | <= 50 ms [A7] | [A7] |
| WL-09 | Link and storage encryption (IDEA-01, IDEA-05) | AES-128 in CCM mode, as used by the Bluetooth LE and 802.15.4 link layers | 128-bit key [A8] | 32-bit bus interface [A8] | 251-byte packet [A8] | 251 bytes plus 4-byte MIC [A8] | 1 session [A8] | Encryption throughput | >= 16 Mbit/s [A8] | [A8] |
| WL-10 | Pairing key agreement (IDEA-01) | ECDH on P-256, Bluetooth LE Secure Connections | 256-bit key [A9] | 32-bit datapath [A9] | 64-byte public key [A9] | 32-byte shared secret [A9] | 1 [A9] | Time per scalar multiplication | <= 20 ms [A9] | [A9] |
| WL-11 | Bluetooth LE sensor beacon (IDEA-01) | Advertising on three channels every 1 s at 0 dBm | n/a | n/a | n/a | 31-byte payload [A10] | 1 [A10] | Average supply current at 3.0 V | <= 15 µA [A10] | [S5][A10] |
| WL-12 | Industrial node duty cycle (IDEA-05) | One WL-04 inference per second plus one Thread report per minute | About 264K weights [S2][A4] | INT8 [A1] | 640 features per second [S2][A11] | One alert or report per minute [A11] | 1 [A11] | Average supply current at 3.0 V | <= 30 µA [A11] | [S2][S5][A11] |
| WL-13 | Program size and memory footprint, consumer SKU (IDEA-01) | Zephyr, Bluetooth LE host and controller, OpenThread end device, secure firmware, application, WL-01 model | About 803 KB code and model [S2][A12] | n/a | n/a | n/a | n/a | NVM and SRAM used, with margin | <= 900 KB of NVM and <= 112 KB of SRAM [A12] | [S2][A12] |
| WL-14 | Program size and memory footprint, industrial SKU (IDEA-05) | Zephyr, OpenThread end device, secure firmware, application, WL-04 model (no Bluetooth LE host) | About 770 KB code and model [S2][A12] | n/a | n/a | n/a | n/a | NVM and SRAM used, with margin | <= 900 KB of NVM and <= 112 KB of SRAM [A12] | [S2][A12] |
| WL-15 | Pilot tile: NPU slice, bit-exact | One DS-CNN pointwise layer, 64 input and 64 output channels over 25 x 5 positions | 4,096 weights [A13] | INT8 weights and activations, 32-bit accumulation [A13] | 125 x 64 activations streamed over the tile IO [S8][A13] | 125 x 64 outputs [A13] | 1 [A13] | Bit-exact agreement with the golden model | 100% of outputs [A14] | [S8][A13][A14] |
| WL-16 | Pilot tile: AES-128 core, bit-exact | AES-128 encryption, 8-bit serial datapath | 128-bit key [A13] | 8-bit datapath [S7] | 128-bit block [A13] | 128-bit block [A13] | 1 [A13] | Bit-exact agreement with the published AES known-answer vectors | 100% of vectors [A14] | [S7][A13][A14] |

## Metric definitions

- **Latency per inference:** time from the last input feature written to the NPU until the label or reconstruction is readable by the CPU, single stream, at the stated clock.
- **Energy per inference, chip boundary:** supply energy of the whole chip over one inference minus the idle energy over the same time, in the MLPerf Tiny energy-mode style [S1]; the measurement boundary is the chip, not the board.
- **Top-1 accuracy and AUC:** the MLPerf Tiny quality metrics on the benchmark datasets [S1].
- **Average supply current:** total charge drawn from a 3.0 V supply over a long duty cycle divided by its duration, radio and sleep included.
- **Boot-verification time:** reset release to the first instruction of the verified application image.
- **Encryption throughput:** payload bits encrypted and authenticated per second by the crypto accelerator, excluding DMA set-up.
- **Bit-exact agreement:** every output word of the pilot silicon equals the golden model's output.
- **NVM and SRAM used:** bytes of the linked image (code, read-only data and model) and of the run-time data from the linker map.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01, WL-02, WL-03 | MLPerf Tiny, keyword spotting (DS-CNN, Speech Commands) | v1.3 [S1] | Single stream; quality target 90% top-1; energy measurement is optional in MLPerf Tiny [S1]. Published anchors: Syntiant NDP120 1.80 ms and 49.59 µJ [S3]. |
| WL-04, WL-05, WL-06 | MLPerf Tiny, anomaly detection (dense autoencoder, ToyADMOS toy car) | v1.3 [S1] | Quality target 0.85 AUC [S1]. Published anchor: EFR32MG24 5 ms and 45 µJ [S4]. |
| WL-07 | MLPerf Tiny, streaming wakeword (1D DS-CNN) | v1.3 [S1] | Closest benchmark to always-on listening; its quality target is at most 8 false positives and 8 false negatives [S1]. WL-07 measures current, which the benchmark does not. |
| WL-08 to WL-10 | No ML benchmark applies | — | Security kernels; S3 sets requirements from the certification target. A public crypto benchmark for MCUs was not confirmed in this round, so none is cited. |
| WL-11, WL-12 | No benchmark applies | — | Radio duty cycles; compared with the reference parts' published currents [S5]. |

## Pilot workload

The pilot tile is fixed at 2x2 Tiny Tapeout tiles on Sky130 (`CLAUDE.md`; fit plan in `nre-cost-model.md` and ADR-0001). It runs two bit-exact workloads:

- **WL-15:** one DS-CNN pointwise layer on a 4-lane INT8 MAC slice of the NPU, with weights and activations streamed in and results streamed out over the tile's 8 input, 8 output and 8 bidirectional pins [S8], clocked well below the 66 MHz the Tiny Tapeout IO pads allow [S9][A13]. It proves the MAC, accumulate, requantise and clamp datapath of the production NPU, not its speed or energy.
- **WL-16:** AES-128 encryption on an 8-bit serial core of the compact class published at about 2,400 to 2,645 gate equivalents and 226 cycles per block [S7]. It proves the crypto datapath, not masking or side-channel resistance, which S3 verifies by simulation and on the FPGA prototype.

Radio, NVM, PMU, the RISC-V cores and the full-size NPU are not on the pilot; they are proven on the FPGA prototype and in simulation (MVP scope in `ideation.md`).

## Sources

- [S1] MLCommons, MLPerf Tiny benchmark page, read 2026-12-14 (stored copy of 2026-12-14): tasks, datasets, reference models and quality targets of v1.3: keyword spotting (Speech Commands, DS-CNN, 90% top-1, single stream and offline), anomaly detection (ToyADMOS toy car, dense model, 0.85 AUC), streaming wakeword (1D DS-CNN, at most 8 false positives and 8 false negatives). https://mlcommons.org/benchmarks/inference-tiny/
- [S2] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597 (ar5iv rendering), read 2026-12-14: keyword-spotting DS-CNN with 38.6K parameters, 52.5 KB TFLite model, 49 x 10 input; anomaly-detection autoencoder with input and output of 640, four 128-unit FC layers in encoder and decoder, bottleneck 8, 270 KB TFLite model. https://ar5iv.arxiv.org/html/2106.07597
- [S3] EE Times Asia, "Syntiant Leads TinyML Benchmark Results", 2022-04-17, read 2026-12-14: MLPerf Tiny keyword spotting, NDP120 1.80 ms and 49.59 µJ at 1.1 V and 100 MHz; next-nearest latency 19.50 ms on an Arm Cortex-M7 device. https://www.eetasia.com/syntiant-leads-tinyml-benchmark-results/
- [S4] eeNews Europe, "Silicon Labs details hardware ML on wireless chip", undated (stored copy), read 2026-12-14: MLPerf Tiny anomaly detection 45 µJ and 5 ms, image classification 1721 µJ and 186 ms on the MG24 accelerator. Confidence lowered one step: the page is undated. https://www.eenewseurope.com/en/silicon-labs-details-hardware-ml-on-wireless-chip
- [S5] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14 (stored copy of 2026-12-13): 503 CoreMark; 3.4 mA RX and 4.8 mA TX at 3 V and 0 dBm; 0.7 µA to 2.9 µA sleep. https://www.nordicsemi.com/Products/nRF54L15
- [S6] Nordic Semiconductor news, 2026-01-06, read 2026-12-14: Neuton models "typically under 5 KB"; Axon NPU workloads sound classification, keyword spotting and image-based detection. https://www.nordicsemi.com/Nordic-news/2026/01/nRF54L-Series-SoC-with-NPU-and-Nordic-Edge-AI-Lab-make-on-device-intelligence-easily-accessible
- [S7] Banik, Bogdanov and Regazzoni, "Atomic-AES: A Compact Implementation of the AES Encryption/Decryption Core", IACR ePrint 2016/927, read 2026-12-14: 8-bit serial AES encryption and decryption in about 2645 GE with 226 cycles latency; Moradi et al. (Eurocrypt 2011) encryption-only in about 2400 gates. https://eprint.iacr.org/2016/927
- [S8] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14 (stored copy of 2026-11-04): 8 inputs, 8 outputs and 8 bidirectional pins per design; a tile is about 167 × 108 µm. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S9] Tiny Tapeout, clock specification page, read 2026-12-14: the IO pad macro is documented for a maximum input of 66 MHz, so designs top out at about 66 MHz; the demo board's RP2040 sets the clock from 1 Hz to 66.5 MHz. https://www.tinytapeout.com/specs/clock/
- [S10] National Cyber Security Centre Ireland, EU Cyber Resilience Act page, read 2026-12-14: full product rules from December 2027. https://ncsc.gov.ie/cra/

## Assumptions

- [A1] Production numerics: INT8 weights and activations with 32-bit accumulation for both ML workloads, the MLPerf Tiny reference precision class; S4 numerics work confirms the accuracy rows.
- [A2] Latency target set by the product manager for responsive voice control, about half of the 19.50 ms Cortex-M7 result in [S3]. Sanity check (arithmetic, not a measurement): the DS-CNN layer shapes of the reference (a 10 x 4 first convolution with 64 channels and four depthwise-separable layers on 25 x 5 positions) give about 2.66 million MACs; at 16 MACs per clock, 64 MHz and 50% utilisation that is about 5.2 ms.
- [A3] Energy target set at about 1.2 times the NDP120's 49.59 µJ [S3], because SIM-1 is a general-purpose wireless MCU rather than a dedicated audio part; the chip boundary includes the CPU and SRAM leakage during the inference.
- [A4] Arithmetic from the layer sizes in [S2]: 640×128 + 3×128×128 + 128×8 + 8×128 + 3×128×128 + 128×640 = 264,192 weights, which at INT8 is consistent with the 270 KB model size in [S2]. The weights exceed the 128 KB SRAM, so the NPU reads them from NVM.
- [A5] Anomaly-detection targets kept equal to the EFR32MG24 result of 5 ms and 45 µJ [S4], so the industrial SKU is at least at parity with the reference.
- [A6] Always-on listening at 10 inferences per second: 10 × 60 µJ [A3] = 600 µW, or 200 µA at 3.0 V, plus about 100 µA for the PDM front end, feature extraction and leakage; product-manager estimate.
- [A7] Secure-boot target: a 512 KB image hashed with SHA-256 and checked with one ECDSA P-256 verification within 50 ms, so boot stays well under a user-visible delay; image size is half the 1 MB NVM.
- [A8] AES-128-CCM link encryption: the 251-byte maximum Bluetooth LE data payload with a 4-byte MIC; 16 Mbit/s gives eight times the 2 Mbit/s LE 2M PHY rate, leaving room for storage encryption.
- [A9] ECDH P-256 within 20 ms so that LE Secure Connections pairing completes without a visible pause.
- [A10] Beacon: three advertising packets of 31 bytes each second at 0 dBm; about 0.4 ms of TX per packet at about 5 mA (the nRF54L15 lists 4.8 mA TX at 0 dBm [S5]) plus wake-up overhead, plus 2 µA sleep, gives about 10 µA; target 15 µA with margin.
- [A11] Industrial duty cycle: one WL-04 inference per second at 45 µJ is 45 µW, or 15 µA at 3.0 V; one Thread report per minute plus parent polling is estimated at 5 µA to 10 µA; the sleep floor is 1 µA to 2 µA; total about 21 µA to 27 µA, inside the 30 µA target.
- [A12] Footprint estimates (product-manager estimates from typical open-source builds, to be replaced by linker maps in S4): Bluetooth LE host and controller about 250 KB, OpenThread end device about 250 KB, Zephyr kernel and application about 150 KB, secure firmware about 100 KB, WL-01 model 52.5 KB [S2] (consumer total about 803 KB); the industrial SKU drops the Bluetooth LE host and carries the 270 KB WL-04 model [S2] (total about 770 KB). Target: at most 900 KB of the 1 MB NVM (10% margin) and 112 KB of the 128 KB SRAM.
- [A13] Pilot workloads sized to the fixed 2x2 tile (ADR-0001): one pointwise layer of 64 × 64 = 4,096 INT8 weights and 125 × 64 activations, streamed over the tile pins, clocked at or below 25 MHz; and one 128-bit AES block per encryption.
- [A14] Method: a pilot workload passes only on exact agreement with the golden model or the published known-answer vectors.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: use-case catalogue with ranked success criteria, MLPerf Tiny aligned ML rows, security, radio, footprint and pilot rows |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
| 1.1 | 2026-12-14 | product-manager | S3 back-propagation: corrected the WL-12 arithmetic in A11 (the anomaly-detection share is 15 µA, not 5 µA); the WL-12 target of 30 µA is unchanged |
| 2.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
