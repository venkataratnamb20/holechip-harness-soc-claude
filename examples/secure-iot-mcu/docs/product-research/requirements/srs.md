# System requirements specification: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** SIM-1 (consumer and industrial SKUs of one die) and its 2x2-tile pilot.
**Accountable:** chief-architect; author: requirements-engineer.
**Inputs:** `prd.md` (version 0.1), `docs/product-research/concept/mrd.md` (version 1.0, frozen), `docs/product-research/concept/workload-catalogue.md`, ADR-0001 to ADR-0005. Detail lives in `ppa-budget.md` (block budgets), `power-states.md`, `interfaces.md` and `target-spec-sheet.md`; this file keeps the headline numbers.

## 1. Scope and profiles

- Profile `embedded`, business model `commercial`, automotive off (no SAF rows), pilot `open-shuttle` on Sky130 TTSKY27a with the tile fixed at 2x2 (ADR-0001, ADR-0002).
- `[Prod]` rows bind the production die (40 nm [A12] ultra-low-power node with RF and embedded NVM, deferred commercial track). `[Pilot]` rows bind the 2x2 Tiny Tapeout design. `[Both]` rows bind both.
- The FPGA prototype is a verification vehicle; its demonstrations close `[Prod]` rows only where the Verification column says Demonstration or Simulation.

## 2. Conventions

- One `shall` per row; every number tagged; workload conditions by `WL-` ID.
- Verification: Test (measured on silicon), Analysis (calculation or model), Inspection (design documents or layout), Demonstration (shown working), Simulation (RTL or model).
- Currents and energies are at 3.0 V and 25 °C [A26] unless a row says otherwise.
- Status: `Proposed` after the requirements engineer's self-check; `Approved` once the chief architect accepted the row (2026-12-14).

## 3. MVP scale

The MRD declares SIM-1 a minimum viable, scaled-down member of its class [S8]. These rows are set at the declared scale; their Rationale starts with `MVP-scaled:`.

| REQ | Parameter | Market reference | SIM-1 | Scale |
| --- | --- | --- | --- | --- |
| REQ-PERF-003 | NPU MACs per clock | Balletto B1: 128 [S11] | 16 [A2] | One eighth |
| REQ-PERF-009 | Application CPU clock | nRF54L15: 128 MHz Cortex-M33 [S10] | 64 MHz RV32IMC [A3] | Half the clock |
| REQ-MEM-001 | On-chip NVM | nRF54L15: 1.5 MB [S10] | 1 MB [A5] | Two thirds |
| REQ-MEM-002 | On-chip SRAM | nRF54L15: 256 KB [S10] | 128 KB [A5] | Half |
| REQ-IF-003 | Maximum TX power | nRF54L15: +8 dBm [S10] | +6 dBm [A8] | About 2 dB lower [S10][A8] |
| REQ-IF-004 | Bluetooth LE 1M sensitivity | nRF54L15: -96 dBm [S10] | -95 dBm [A8] | 1 dB worse [S10][A8] |
| REQ-SEC-010 | Security certification | STM32U585: PSA Certified Level 3 [S8] | PSA Certified Level 2 [S4] | One level lower |
| REQ-PKG-001 | Packages | nRF54L15: four packages, QFN40 to QFN52 and CSP [S10] | QFN40 only [A9] | One package |
| REQ-REL-001 | Consumer temperature range | nRF54L15: -40 to 105 °C [S10] | -40 to 85 °C [A9] | 20 °C lower top (industrial SKU keeps 105 °C) [S10][A9] |

Not scaled (expected to meet or beat the references): ML latency and energy, security functions, sleep, RX and TX currents (tightened in S3 to parity, ADR-0004), radio protocols.

## 4. Requirements

### PERF

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Keyword-spotting latency | The production device shall complete one WL-01 inference in at most 10 ms [A1] with the CPU and NPU at 64 MHz. | Responsive voice control (MR-001) | PR-001 | chief-architect | Must | Latency <= 10 ms on WL-01, single stream, 64 MHz [A1] | Test | Approved |
| REQ-PERF-002 | [Prod] Anomaly-detection latency | The production device shall complete one WL-04 inference in at most 5 ms [A1] with weights read from NVM. | Parity with the EFR32MG24 result (MR-002) [A1] | PR-004 | chief-architect | Must | Latency <= 5 ms on WL-04 [A1] | Test | Approved |
| REQ-PERF-003 | [Prod] NPU compute | The production NPU shall execute 16 [A2] INT8 multiply-accumulates per clock at up to 64 MHz [A3]. | MVP-scaled: Balletto B1 Ethos-U55 has 128 MACs per clock [S11]; 16 meets WL-01 and WL-04 (section 5) | PR-001, PR-004 | chief-architect | Must | pass: 16 MACs per clock in the RTL configuration; peak = 2.048 GOPS at 64 MHz [A2][A3] | Inspection | Approved |
| REQ-PERF-004 | [Prod] Secure-boot time | The production device shall verify a 512 KB [A1] image and start it within 50 ms [A1] of reset release. | Boot without a visible delay (MR-006) | PR-010 | chief-architect | Must | Reset to verified image <= 50 ms [A1] | Test | Approved |
| REQ-PERF-005 | [Prod] Link-encryption throughput | The production crypto engine shall process AES-128-CCM at at least 16 Mbit/s [A1] on 251-byte packets. | Eight times the 2 Mbit/s LE 2M PHY rate [S5] (MR-008) | PR-013 | chief-architect | Must | Throughput >= 16 Mbit/s (WL-09) [A1] | Test | Approved |
| REQ-PERF-006 | [Prod] Key-agreement time | The production public-key engine shall complete one ECDH P-256 scalar multiplication in at most 20 ms [A1]. | Pairing without a visible pause (MR-008) | PR-014 | chief-architect | Must | Time <= 20 ms (WL-10) [A1] | Test | Approved |
| REQ-PERF-007 | [Pilot] NPU-slice bit-exactness | The pilot tile shall produce WL-15 outputs identical to the golden model. | Proves the production MAC, accumulate and requantise datapath (MR-001, MR-003) | PR-032 | chief-architect | Must | pass: 100% of output words equal the golden model [A25] | Test | Approved |
| REQ-PERF-008 | [Pilot] AES bit-exactness | The pilot tile shall produce WL-16 ciphertexts identical to the published AES-128 known-answer vectors. | Proves the AES datapath on silicon (MR-008) | PR-033 | chief-architect | Should | pass: 100% of vectors match [A25] | Test | Approved |
| REQ-PERF-009 | [Prod] Application core | The production device shall implement an RV32IMC application core with the Zicsr extension clocked at up to 64 MHz [A3]. | MVP-scaled: the nRF54L15 runs a Cortex-M33 at 128 MHz [S10]; the NPU carries the ML load (ADR-0005) | PR-001, PR-027 | chief-architect | Must | pass: ISA string RV32IMC_Zicsr and 64 MHz in the RTL configuration [A3] | Inspection | Approved |
| REQ-PERF-010 | [Prod] Secure core | The production device shall implement a separate RV32IMC secure core clocked at up to 32 MHz [A3] with its own private memory. | Isolated secure processing from the brief (MR-007) | PR-012 | chief-architect | Must | pass: separate core, bus master and private SRAM in the RTL configuration | Inspection | Approved |
| REQ-PERF-011 | [Pilot] Pilot layer time | The pilot tile shall complete one WL-15 layer in at most 10 ms [A10] at a 25 MHz clock. | Bounded bring-up test time (MR-001) | PR-032 | chief-architect | Could | Layer time <= 10 ms at 25 MHz [A10] | Test | Approved |

### PWR

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Keyword-spotting energy | The production device shall use at most 60 µJ [A1] of chip energy per WL-01 inference. | Always-on budget (MR-001) | PR-002 | chief-architect | Must | Energy <= 60 µJ per inference (WL-03) [A1] | Test | Approved |
| REQ-PWR-002 | [Prod] Anomaly-detection energy | The production device shall use at most 45 µJ [A1] of chip energy per WL-04 inference. | Parity with the EFR32MG24 result (MR-002) [A1] | PR-005 | chief-architect | Must | Energy <= 45 µJ per inference (WL-05) [A1] | Test | Approved |
| REQ-PWR-003 | [Prod] Always-on listening current | The production device shall draw at most 300 µA [A1] average while listening at 10 inferences per second (WL-07). | Battery budget of a voice node (MR-001, MR-011) | PR-003 | chief-architect | Must | Average current <= 300 µA over 60 s [A1] | Test | Approved |
| REQ-PWR-004 | [Prod] Sleep current | The production device shall draw at most 1.0 µA [A4] in sleep with the RTC running and 16 KB SRAM retained. | Parity with the volume parts (MR-019, ADR-0004) | PR-017 | chief-architect | Must | Sleep current <= 1.0 µA at 25 °C [A4] | Test | Approved |
| REQ-PWR-005 | [Prod] RX current | The production device shall draw at most 3.5 mA [A4] while receiving Bluetooth LE 1M. | Parity with the nRF54L15 (MR-019, ADR-0004) [A4] | PR-018 | chief-architect | Must | RX current <= 3.5 mA [A4] | Test | Approved |
| REQ-PWR-006 | [Prod] TX current | The production device shall draw at most 4.7 mA [A4] while transmitting at 0 dBm. | Parity with the nRF54L15 (MR-019, ADR-0004) [A4] | PR-019 | chief-architect | Must | TX current <= 4.7 mA at 0 dBm [A4] | Test | Approved |
| REQ-PWR-007 | [Prod] Beacon current | The production device shall average at most 15 µA [A1] in the WL-11 beacon. | Coin-cell life (MR-011) | PR-020 | chief-architect | Must | Average <= 15 µA over 10 min [A1] | Test | Approved |
| REQ-PWR-008 | [Prod] Industrial duty-cycle current | The production device shall average at most 30 µA [A1] in the WL-12 duty cycle. | Years between battery changes (MR-002, MR-011) | PR-021 | chief-architect | Must | Average <= 30 µA over 10 min [A1] | Test | Approved |
| REQ-PWR-009 | [Prod] Run current | The production device shall draw at most 30 µA/MHz [A6] running CoreMark from NVM. | Active-energy parity (MR-011, MR-019) | PR-031 | chief-architect | Should | Run current <= 30 µA/MHz at 64 MHz [A6] | Test | Approved |
| REQ-PWR-010 | [Prod] Off current | The production device shall draw at most 0.2 µA [A7] in the off state with no retention and pin wake-up. | Shelf life of sealed products (MR-011) | PR-017 | chief-architect | Should | Off current <= 0.2 µA [A7] | Test | Approved |
| REQ-PWR-011 | [Pilot] Pilot power | The pilot tile shall draw at most 5 mW [A10] from its 1.8 V core supply at 25 MHz. | Fits the demo board's supply (MR-001) | PR-032 | chief-architect | Could | Power <= 5 mW at 25 MHz [A10] | Analysis | Approved |
| REQ-PWR-012 | [Prod] Supply range | The production device shall operate from a single supply between 1.7 V and 3.6 V [A24]. | Direct coin-cell and two-AA operation over the battery's life (MR-011) | MR-011 | chief-architect | Must | pass: all specifications met from 1.7 V to 3.6 V [A24] | Test | Approved |

### AREA

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Pilot] Pilot footprint | The pilot tile shall fit the 2x2 Tiny Tapeout outline of 72,144 µm² [S1][A11] with at most 43,286 µm² [A11] of standard cells. | Owner-fixed tile size (ADR-0001) | PR-034 | chief-architect | Must | Post-layout cell area <= 43,286 µm² and GDS inside the 2x2 outline [S1][A11] | Inspection | Approved |
| REQ-AREA-002 | [Prod] Die area | The production die shall be at most 5.0 mm² [A12]. | Drives the USD 1.05 unit cost (MR-013) [A12] | PR-023 | chief-architect | Must | Die area <= 5.0 mm² from the floorplan [A12] | Analysis | Approved |

### MEM

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] On-chip NVM | The production device shall integrate 1 MB [A5] of embedded NVM. | MVP-scaled: the nRF54L15 has 1.5 MB [S10]; 1 MB holds each SKU's image with 10% free (WL-13, WL-14) | PR-022 | chief-architect | Must | pass: 1,048,576 bytes of NVM in the memory map [A5] | Inspection | Approved |
| REQ-MEM-002 | [Prod] On-chip SRAM | The production device shall integrate 128 KB [A5] of application SRAM. | MVP-scaled: the nRF54L15 has 256 KB [S10]; 128 KB holds stacks, buffers and activations (MR-012) | PR-022 | chief-architect | Must | pass: 131,072 bytes of application SRAM in the memory map [A5] | Inspection | Approved |
| REQ-MEM-003 | [Prod] NPU weight bandwidth | The production NPU shall read weights from NVM at at least 128 MB/s [A13]. | WL-04 weights (about 264 KB) must stream within its 5 ms (section 5) [A13] | PR-004 | chief-architect | Must | Sustained NVM read >= 128 MB/s to the NPU [A13] | Simulation | Approved |
| REQ-MEM-004 | [Prod] Sleep retention | The production device shall retain at least 16 KB [A4] of SRAM in sleep. | Fast wake without re-initialisation (MR-011) | PR-017 | chief-architect | Must | pass: 16 KB retained across 1,000 sleep cycles [A4] | Test | Approved |
| REQ-MEM-005 | [Prod] Secure-domain memory | The production secure core shall have at least 16 KB [A14] of private SRAM and 4 Kbit [A14] of OTP for keys and lifecycle state. | Isolation and key storage (MR-007) | PR-012 | chief-architect | Must | pass: sizes in the memory map; no application-domain mapping | Inspection | Approved |
| REQ-MEM-006 | [Pilot] Pilot buffer | The pilot tile shall hold a 32-byte [S9] on-tile buffer in flip-flops. | ADR-0001 fit plan | PR-032 | chief-architect | Must | pass: 32 bytes in the netlist [S9] | Inspection | Approved |
| REQ-MEM-007 | [Prod] Firmware footprint margin | The production device shall leave at least 10% [A5] of NVM and SRAM free with each SKU's reference image (WL-13, WL-14). | Room for updates over 8 years (MR-012, MR-010) [A5] | PR-022 | chief-architect | Must | NVM used <= 921,600 bytes and SRAM used <= 117,965 bytes from linker maps [A5] | Analysis | Approved |

### NUM

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] NPU numerics | The NPU shall multiply INT8 weights by INT8 activations, accumulate in 32 bits and requantise per output channel to INT8. | One numeric format for pilot and product (ADR-0003; MR-003) | PR-006, PR-007, PR-032 | chief-architect | Must | pass: datapath widths 8 x 8 -> 32 bits and per-channel requantisation in the RTL [A25] | Inspection | Approved |
| REQ-NUM-002 | [Prod] Keyword-spotting accuracy | The production device shall reach at least 90% top-1 [S3] on WL-02 with its INT8 model. | MLPerf Tiny quality target (MR-003) | PR-006 | chief-architect | Must | Top-1 >= 90% on the Speech Commands test set [S3] | Test | Approved |
| REQ-NUM-003 | [Prod] Anomaly-detection quality | The production device shall reach an AUC of at least 0.85 [S3] on WL-06 with its INT8 model. | MLPerf Tiny quality target (MR-003) | PR-007 | chief-architect | Must | AUC >= 0.85 on ToyADMOS toy car [S3] | Test | Approved |

### IF

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] Bluetooth LE | The production device shall operate as a Bluetooth LE 5.4 [A8] device on the 1M, 2M and Coded PHYs [S5]. | Connect to phones and gateways (MR-004) | PR-008 | requirements-engineer | Must | pass: Bluetooth SIG qualification for the three PHYs | Test | Approved |
| REQ-IF-002 | [Prod] IEEE 802.15.4 | The production device shall operate an IEEE 802.15.4 O-QPSK radio at 250 kbit/s [S5] in the 2.4 GHz band. | Thread and Zigbee (MR-005) | PR-009 | requirements-engineer | Should | pass: Thread and Zigbee interoperability tests | Test | Approved |
| REQ-IF-003 | [Prod] TX power | The production device shall transmit at up to +6 dBm [A8]. | MVP-scaled: the nRF54L15 reaches +8 dBm [S10]; indoor range (MR-018) | PR-028 | requirements-engineer | Should | Output power >= +6 dBm at the antenna pin [A8] | Test | Approved |
| REQ-IF-004 | [Prod] Bluetooth LE sensitivity | The production device shall receive Bluetooth LE 1M at -95 dBm [A8] or below at 30.8% PER [A8]. | MVP-scaled: the nRF54L15 reaches -96 dBm [S10]; range (MR-018) | PR-029 | requirements-engineer | Should | Sensitivity <= -95 dBm [A8] | Test | Approved |
| REQ-IF-005 | [Prod] 802.15.4 sensitivity | The production device shall receive IEEE 802.15.4 at -99 dBm [A8] or below at 1% PER [A8]. | Thread range (MR-005, MR-018) | PR-009, PR-029 | requirements-engineer | Should | Sensitivity <= -99 dBm [A8] | Test | Approved |
| REQ-IF-006 | [Prod] Digital microphone | The production device shall capture one PDM microphone at a 16 kHz [A15] output sample rate. | Voice input for WL-07 (MR-016) | PR-026 | requirements-engineer | Should | pass: 16 kHz PCM from a PDM microphone [A15] | Test | Approved |
| REQ-IF-007 | [Prod] ADC | The production device shall sample 8 [A15] analog inputs with a 12-bit [A15] ADC at up to 200 ksps [A15]. | Vibration and sensor input for WL-04 (MR-016) | PR-026 | requirements-engineer | Should | pass: 12-bit codes at 200 ksps on 8 channels [A15] | Test | Approved |
| REQ-IF-008 | [Prod] Serial peripherals | The production device shall provide two SPI, two I2C and two UART instances [A15]. | Sensor and host connections (MR-016) | PR-026 | requirements-engineer | Should | pass: each instance demonstrated | Demonstration | Approved |
| REQ-IF-009 | [Prod] GPIO count | The production device shall bring out at least 24 [A9] GPIOs in QFN40. | Room for sensors and buttons in compact devices (MR-014, MR-016) | PR-024, PR-026 | requirements-engineer | Should | pass: >= 24 GPIOs in the pin-out [A9] | Inspection | Approved |
| REQ-IF-010 | [Pilot] Pilot pins | The pilot tile shall use only the Tiny Tapeout pins: 8 inputs, 8 outputs and 8 bidirectional [S1], plus clock and reset. | Shuttle pin budget (ADR-0001) | PR-034 | requirements-engineer | Must | pass: pin-out within the template's 24 user pins [S1] | Inspection | Approved |

### SEC

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Secure boot | The production device shall execute only firmware whose ECDSA P-256 signature verifies against a root-key hash in immutable OTP. | Boot integrity (MR-006) | PR-010 | chief-architect | Must | pass: unsigned and tampered images refused in 100% of 1,000 trials [A25] | Test | Approved |
| REQ-SEC-002 | [Prod] Anti-rollback | The production device shall refuse firmware whose version is below a monotonic counter of at least 64 [A16] steps. | Signed but vulnerable old images must not return (MR-006, MR-010) | PR-011 | chief-architect | Must | pass: rolled-back images refused in 100% of trials [A16] | Test | Approved |
| REQ-SEC-003 | [Prod] Domain isolation | The production device shall block every application-domain access to secure-core memory, key registers and crypto key slots. | Isolated secure processing (MR-007) | PR-012 | chief-architect | Must | pass: 100% of illegal accesses fault in a directed test suite [A25] | Test | Approved |
| REQ-SEC-004 | [Prod] Symmetric crypto | The production crypto engine shall provide AES-128 and AES-256 in ECB, CBC, CTR, CCM and GCM modes with first-order masking. | Link and storage encryption with side-channel resistance (MR-008, MR-009) | PR-013 | chief-architect | Must | pass: NIST known-answer tests for every mode and key size | Test | Approved |
| REQ-SEC-005 | [Prod] Hash and MAC | The production crypto engine shall provide SHA-256 and HMAC-SHA-256. | Boot hashing and message authentication (MR-006, MR-008) | PR-010 | chief-architect | Must | pass: NIST known-answer tests | Test | Approved |
| REQ-SEC-006 | [Prod] Public-key engine | The production device shall provide a programmable big-number engine that runs ECDSA and ECDH on P-256. | Pairing and signatures; programmable for algorithm changes (MR-008, MR-010) | PR-014 | chief-architect | Must | pass: P-256 sign, verify and ECDH known-answer tests | Test | Approved |
| REQ-SEC-007 | [Prod] TRNG | The production device shall provide a true random number generator with continuous health tests in the style of NIST SP 800-90B. | Keys and nonces (MR-007) | PR-012 | chief-architect | Must | pass: health tests active; entropy assessment report | Analysis | Approved |
| REQ-SEC-008 | [Prod] Debug lock | The production device shall disable debug access after lifecycle lock unless an authenticated unlock token is presented. | Keys must not leak through debug (MR-007) | PR-012 | chief-architect | Must | pass: debug closed after lock in 100% of trials; opens only with a valid token [A25] | Test | Approved |
| REQ-SEC-009 | [Prod] Glitch detection | The production device shall reset when its supply-voltage or clock glitch detectors trigger. | Fault-injection resistance for certification (MR-009) | PR-015 | chief-architect | Should | pass: injected glitches cause reset in 100% of detector trials [A25] | Test | Approved |
| REQ-SEC-010 | [Prod] Certification | The production device shall be certified to PSA Certified Level 2 [S4]. | MVP-scaled: the STM32U585 holds Level 3 [S8]; Level 2 needs a lab vulnerability assessment against software attacks [S4] (MR-009) | PR-015 | chief-architect | Should | pass: Level 2 certificate issued [S4] | Inspection | Approved |
| REQ-SEC-011 | [Prod] Side-channel leakage | The production AES engine shall show no first-order leakage in a fixed-versus-random TVLA test with 1,000,000 [A17] traces at the threshold of 4.5 [A17]. | Masking must work before the certification lab tests it (MR-009) | PR-015 | chief-architect | Should | max abs(t) < 4.5 over 1,000,000 traces [A17] | Test | Approved |
| REQ-SEC-012 | [Prod] Crypto-agility | The production device shall accept a signed secure-core firmware update that adds a post-quantum signature check (FIPS 204 or FIPS 205 [S6]) to secure boot. | NIST approved the first post-quantum standards on 2024-08-13 [S6]; the boot signature may change within the 8-year support period (MR-010) | PR-011, PR-016 | chief-architect | Could | pass: FIPS 204 verify of a test image demonstrated in secure-core firmware | Demonstration | Approved |

### SW

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] RTOS and stacks | The production SDK shall provide a Zephyr board port with the Bluetooth LE host and OpenThread running on SIM-1. | Mainstream RTOS (MR-017) | PR-027 | product-manager | Should | pass: Zephyr Bluetooth LE peripheral and Thread end-device samples run | Demonstration | Approved |
| REQ-SW-002 | [Prod] Model path | The production SDK shall compile INT8 TensorFlow Lite Micro models of WL-01 and WL-04 to the NPU. | Standard path from trained model to device (MR-017) | PR-027 | product-manager | Should | pass: WL-01 and WL-04 compiled and run from the SDK | Demonstration | Approved |
| REQ-SW-003 | [Prod] Secure update | The production SDK shall provide signed firmware update over Bluetooth LE and over Thread. | CRA obligations over the support period (MR-010) | PR-016 | product-manager | Must | pass: update campaign over both radios demonstrated | Demonstration | Approved |
| REQ-SW-004 | [Prod] Support period | The production device's security firmware shall receive updates for at least 8 years [A18] after launch. | Support period stated to buyers (MR-010) | PR-016 | product-manager | Must | pass: support period >= 8 years in the product longevity statement [A18] | Inspection | Approved |
| REQ-SW-005 | [Prod] Published ML results | The production device's MLPerf Tiny keyword-spotting and anomaly-detection latency and energy results shall be published with the full setup. | Buyers compare before design-in (MR-020) | PR-030 | product-manager | Should | pass: results published | Inspection | Approved |

### PKG

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] Package | The production device shall be packaged in a QFN40 of 5 × 5 mm [A9]. | MVP-scaled: the nRF54L15 comes in four packages [S10]; one keeps test cost down (MR-014) | PR-024 | requirements-engineer | Should | pass: outline drawing 5 × 5 mm, 40 leads [A9] | Inspection | Approved |
| REQ-PKG-002 | [Pilot] Pilot package | The pilot tile shall use the Tiny Tapeout chip package and demo board of TTSKY27a. | Shuttle standard (ADR-0002) | PR-034 | requirements-engineer | Must | pass: pilot runs on the TTSKY27a demo board [A25] | Inspection | Approved |

### REL

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] Consumer temperature range | The consumer SKU shall meet every specification from -40 °C to 85 °C [A9] ambient. | MVP-scaled: the nRF54L15 is rated -40 to 105 °C [S10]; consumer nodes stay indoors (MR-015) | PR-025 | requirements-engineer | Should | pass: characterisation from -40 °C to 85 °C [A9] | Test | Approved |
| REQ-REL-002 | [Prod] Industrial temperature range | The industrial SKU shall meet every specification from -40 °C to 105 °C [A9] ambient. | Industrial condition monitoring (MR-015) | PR-025 | requirements-engineer | Should | pass: characterisation from -40 °C to 105 °C [A9] | Test | Approved |
| REQ-REL-003 | [Prod] ESD | The production device shall withstand 2 kV [A19] human-body-model and 500 V [A19] charged-device-model discharges on every pin. | Handling robustness | PR-025 | requirements-engineer | Should | HBM >= 2 kV and CDM >= 500 V [A19] | Test | Approved |
| REQ-REL-004 | [Prod] NVM endurance and retention | The production NVM shall endure at least 10,000 [A20] program-erase cycles and retain data for at least 10 years [A20] at 85 °C. | Field updates over 8 years (MR-010) [A20] | PR-016, PR-022 | requirements-engineer | Should | pass: qualification report meets both limits | Test | Approved |

### CLK

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Radio reference | The production device shall run its radio from a 32 MHz [A21] crystal oscillator. | Radio frequency accuracy (MR-004, MR-005) | PR-008 | chief-architect | Must | pass: radio locks with a 32 MHz crystal of ±40 ppm [A21] | Test | Approved |
| REQ-CLK-002 | [Prod] Low-frequency clock | The production device shall run its RTC from a 32.768 kHz [A21] crystal or an internal RC oscillator. | Sleep timing at low current (MR-011) | PR-017 | chief-architect | Must | pass: RTC runs from both sources | Test | Approved |
| REQ-CLK-003 | [Pilot] Pilot clock | The pilot tile shall meet timing at 25 MHz [A10], below the 66 MHz Tiny Tapeout pad limit [S2]. | Clock from the demo board (ADR-0001) | PR-032 | chief-architect | Must | pass: static timing clean at 25 MHz, typical corner [A10][S2] | Simulation | Approved |

### PROC

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] Pilot process and flow | The pilot tile shall be built on SkyWater Sky130 with the open-source flow and submitted to TTSKY27a. | Owner-preset shuttle (ADR-0002) | PR-034 | cad-engineer | Must | pass: GDS accepted by the TTSKY27a precheck [A25] | Inspection | Approved |
| REQ-PROC-002 | [Prod] Production process | The production die shall be built on a 40 nm [A12] ultra-low-power process with RF devices and embedded NVM. | Radio, NVM and leakage targets (MR-019) | PR-023 | chief-architect | Must | pass: node decision recorded in an ADR at G3 with foundry quotes | Inspection | Approved |
| REQ-PROC-003 | [Prod] Unit cost | The production device shall cost at most USD 1.05 [S7] per unit at 1 million units a year, die, package and test included. | Price below the references (MR-013) | PR-023 | chief-architect | Must | Unit-cost model <= USD 1.05 [S7] | Analysis | Approved |

### DBG

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Prod] Debug port | The production device shall provide RISC-V external debug over a 2-wire cJTAG (IEEE 1149.7) port. | Development with standard probes in a pin-limited package (MR-017, MR-014) | PR-027 | requirements-engineer | Should | pass: halt, step and NVM programming over 2 wires [A25] | Demonstration | Approved |
| REQ-DBG-002 | [Pilot] Pilot observability | The pilot tile shall expose its accumulators and AES state through a test mode on the Tiny Tapeout output pins. | Bring-up visibility (ADR-0001) | PR-032 | requirements-engineer | Must | pass: every accumulator and AES state byte readable in test mode | Demonstration | Approved |

## 5. Sizing

Arithmetic behind the headline numbers (inputs tagged; S4 refines them with a performance model):

- **NPU peak:** 16 MACs × 2 operations × 64 MHz = 2.048 GOPS [A2][A3].
- **WL-01 latency:** about 2.66 million MACs per DS-CNN inference [A1] ÷ (16 MACs per clock × 64 MHz × 50% utilisation [A22]) ≈ 5.2 ms, inside 10 ms (REQ-PERF-001).
- **WL-04 bandwidth:** about 264 KB of weights [A1] read once per inference in at most 5 ms needs at least 52.8 MB/s; 128 MB/s [A13] (a 32-bit NVM read port at 32 MHz) leaves a 2.4 times margin and about 2.1 ms of weight streaming (REQ-MEM-003).
- **WL-07 current:** 10 inferences per second × 60 µJ = 600 µW, plus about 150 µW for the PDM front end and features [A1], plus about 3 µW of sleep floor, is about 753 µW, or 251 µA at 3.0 V, inside 300 µA (REQ-PWR-003).
- **WL-11 beacon:** three 31-byte packets of about 0.4 ms each per second at 4.7 mA [A4] is about 5.6 µC, plus about 2 µC of wake-up and radio ramp [A1], plus 1.0 µA of sleep [A4], gives about 8.6 µA, inside 15 µA (REQ-PWR-007).
- **Secure boot:** 512 KB hashed at about 32 MB/s [A23] is about 16 ms, plus about 12 ms for one P-256 verify [A23] and about 4 ms of ROM and lifecycle checks [A23], is about 32 ms, inside 50 ms (REQ-PERF-004).
- **Pilot layer:** 125 positions × 64 × 64 = 512,000 MACs ÷ 4 lanes = 128,000 cycles, plus about 20,096 byte transfers over the 8-bit pins [A10], is about 148,096 cycles, or 5.9 ms at 25 MHz (REQ-PERF-011).

## 6. Change control

After G2 passes, `docs/product-research/**` is frozen. A change to any row needs a user-approved ECO (`npu-state eco open --path docs/product-research/requirements/srs.md --reason "<why>"`), the changed rows set to `Proposed`, the dependent files (`ppa-budget.md`, `power-states.md`, `interfaces.md`, `target-spec-sheet.md`) updated under the same ECO, a revision row naming the ECO, and `npu-state eco close ECO-NNN`.

## 7. Withdrawn requirements

None.

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a tile is about 167 × 108 µm; sizes 1x1 to 8x2; 8 inputs, 8 outputs and 8 bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] Tiny Tapeout, clock specification page, read 2026-12-14: project clock up to about 66 MHz, limited by the IO pad. https://www.tinytapeout.com/specs/clock/
- [S3] MLCommons, MLPerf Tiny benchmark page, read 2026-12-14: keyword spotting 90% top-1; anomaly detection 0.85 AUC. https://mlcommons.org/benchmarks/inference-tiny/
- [S4] PSA Certified, "What are the PSA Certified Levels?", read 2026-12-14: Level 2 needs a lab vulnerability assessment showing the PSA Root of Trust resists software attacks; Level 3 adds substantial hardware attacks. https://psacertified.org/getting-certified/
- [S5] Silicon Labs, EFR32MG24 product page, read 2026-12-14: Bluetooth LE GFSK at 125 kbit/s, 1 Mbit/s and 2 Mbit/s; 802.15.4 250 kbit/s O-QPSK DSSS. https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs
- [S6] NIST Computer Security Resource Center, "Post-quantum cryptography FIPS approved", 2024-08-13, read 2026-12-14: FIPS 203 (key encapsulation), FIPS 204 and FIPS 205 (digital signatures). https://csrc.nist.gov/news/2024/postquantum-cryptography-fips-approved
- [S7] Project file `docs/product-research/requirements/prd.md`, version 0.1, and `docs/product-research/concept/nre-cost-model.md`, version 1.0: unit cost USD 1.05.
- [S8] Project file `docs/product-research/concept/mrd.md`, version 1.0: MVP scope and market references (STM32U585 PSA Certified Level 3).
- [S9] ADR-0001 (`docs/decisions/ADR-0001-pilot-fit-in-fixed-2x2-tiles.md`): 4-lane MAC slice, 32-byte buffer, AES-128 core.
- [S10] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14: Cortex-M33 at 128 MHz, 1.5 MB NVM, 256 KB RAM, +8 dBm, -96 dBm (1M LE), four packages, -40 to 105 °C, 1.7 V to 3.6 V supply. https://www.nordicsemi.com/Products/nRF54L15
- [S11] Alif Semiconductor, Balletto product page, read 2026-12-14: Ethos-U55 with 128 MACs per clock. https://alifsemi.com/products/balletto

## Assumptions

- [A1] Workload targets and their arithmetic carried from the workload catalogue (WL-01 to WL-12, version 1.0); see its assumptions for the reasoning.
- [A2] NPU size of 16 INT8 MACs per clock from the MRD MVP scope; S4 confirms it with a performance model.
- [A3] Clocks: application core and NPU at up to 64 MHz, secure core at up to 32 MHz; ISA RV32IMC with Zicsr (ADR-0005).
- [A4] Parity targets of ADR-0004: sleep 1.0 µA with 16 KB retained, RX 3.5 mA, TX 4.7 mA at 0 dBm.
- [A5] Memory sizes from the MRD MVP scope; the 10% free margin from WL-13 and WL-14.
- [A6] Run-current target between the EFR32MG24 (33.4 µA/MHz) and the Balletto B1 (22 µA/MHz) published figures (PRD sources).
- [A7] Off-state current set by the chief architect, a fifth of the sleep target, for shelf life.
- [A8] Radio targets from the MRD MVP scope; Bluetooth LE 5.4 as qualification baseline; 30.8% PER (Bluetooth LE) and 1% PER (802.15.4) as the usual sensitivity test conditions, not read from the standards in this round.
- [A9] Package, GPIO count and temperature grades from the MRD MVP scope; 24 GPIOs leave 16 QFN40 pins for supplies, radio, crystals, reset and debug.
- [A10] Pilot clock 25 MHz, pilot power 5 mW and pilot layer time from ADR-0001 and the workload catalogue (WL-15); byte transfers = 4,096 weights + 8,000 activations + 8,000 outputs.
- [A11] 2x2 outline = 4 × 167 µm × 108 µm = 72,144 µm² [S1]; cells at most 60% of it (43,286 µm²), the utilisation of ADR-0001. Tiny Tapeout's multi-tile outlines may be slightly larger than the sum of tiles; using the sum is the conservative choice.
- [A12] Production die cap of 5.0 mm² on a 40 nm node, from the unit-cost estimate of the NRE model (die of about 5 mm²); see `ppa-budget.md` for the block split.
- [A13] NPU weight port: 32-bit NVM read at 32 MHz = 128 MB/s.
- [A14] Secure-domain sizes set by the chief architect: 16 KB private SRAM for the secure firmware's data, 4 Kbit OTP for root-key hashes, device keys and lifecycle state.
- [A15] Peripheral set by the requirements engineer from the use cases: one PDM microphone at 16 kHz, 8-channel 12-bit ADC at 200 ksps for vibration sensing, two each of SPI, I2C and UART.
- [A16] Anti-rollback counter of 64 steps, enough for quarterly security releases over 8 years (32) with a factor-of-two margin.
- [A17] TVLA fixed-versus-random test with 1,000,000 traces and the customary |t| threshold of 4.5, set by the chief architect for pre-certification testing.
- [A18] Support period of 8 years equal to the product life in the NRE model.
- [A19] ESD levels of 2 kV HBM and 500 V CDM set as common MCU targets by the requirements engineer; not read from a qualification standard in this round.
- [A20] NVM endurance of 10,000 cycles and 10-year retention at 85 °C set by the requirements engineer as common embedded-NVM targets; confirm against the foundry's NVM data at G3.
- [A21] 32 MHz radio crystal at ±40 ppm and 32.768 kHz RTC clock, the usual choices for Bluetooth LE MCUs; confirm with the radio-IP vendor.
- [A22] NPU utilisation of 50% on the DS-CNN layers, a planning value for S4 to replace.
- [A23] Secure-boot timing estimate: hardware SHA-256 at about 32 MB/s from NVM, one P-256 verify in about 12 ms on the big-number engine, about 4 ms of ROM and lifecycle checks.
- [A24] Supply range equal to the nRF54L15's 1.7 V to 3.6 V [S10], so SIM-1 drops into the same battery designs.
- [A25] Pass thresholds of the test plan (100% of trials or vectors, 1,000 trials for secure boot) set by the requirements engineer.
- [A26] Reference conditions of 3.0 V (a fresh coin cell) and 25 °C chosen for every current and energy target, as the reference datasheets state them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 75 requirements in 13 areas from the 34 PR rows, MVP-scale table, sizing |
| 0.2 | 2026-12-14 | requirements-engineer | Rows accepted by the chief architect set to Approved after the budget, power-state and interface review |
| 0.3 | 2026-12-14 | requirements-engineer | REQ-PWR-012 (supply range) added; evidence tags carried into rationale and acceptance cells; A25 and A26 added |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
