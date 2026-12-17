# SIM-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-ARCHITECTURE-SPEC | 0.3 | Draft | 2026-12-17 | chief-architect |

**Selected design point:** DP-02 (CAND-01, ADR-0007): a command-driven 16-MAC INT8 engine at 64 MHz with a 4 KB buffer and a dedicated 32-bit NVM weight port of 0.128 GB/s (RUN-66408c2f42), an always-on audio front end and listen sequencer that run keyword spotting with every core off (ADR-0010), and an OpenTitan-class secure subsystem whose crypto engines run at 64 MHz.

## 1. Overview

- SIM-1 is a production die of at most 5.0 mm² on a 40 nm ultra-low-power node (REQ-AREA-002, REQ-PROC-002) and a pilot in a fixed 2x2 Tiny Tapeout tile on Sky130 (REQ-AREA-001, ADR-0001). The first 14 blocks of the Block table are the production die; the last 3 are the pilot.
- Application domain: an RV32IMC application core at 64 MHz (ADR-0005), the NPU, the audio front end, 128 KB of SRAM, the NVM, the radio and the peripherals on a 32-bit system bus with DMA.
- Secure domain: an RV32IMC secure core at 32 MHz with its boot ROM and private 16 KB SRAM, the crypto engines (masked AES with CBC, CTR and GCM, SHA-2 and HMAC, the programmable big-number engine, the TRNG) and the OTP and lifecycle controller, on a separate secure bus reachable only through a register mailbox (ADR-0006).
- **Listening without a core.** The S3 Listening state powers the application core off while keyword spotting runs ten times a second (`power-states.md`). The audio front end (BLK-afe) decimates the PDM microphone and computes the MLPerf Tiny MFCC features in hardware, the NPU's listen sequencer starts the WL-01 descriptor chain on every fifth frame, and the NPU's keyword decision (NPU.DETECT) raises the wake request: every function of the Listening state sits in a powered block (section 5, `power-intent.md`).
- Every S4 KPI passes at DP-02 with at least 34 % margin at the 3.0 V supply (RUN-d7dfb43097); `performance-model.md` lists them and derives the listening current, 122.8 µA against 300 µA.

## 2. Block diagram

```mermaid
flowchart LR
  subgraph APP["Application domain"]
    BLK-app-core --- BLK-sys-bus
    BLK-npu --- BLK-sys-bus
    BLK-afe --- BLK-sys-bus
    BLK-sram --- BLK-sys-bus
    BLK-periph --- BLK-sys-bus
    BLK-radio --- BLK-sys-bus
    BLK-nvm --- BLK-sys-bus
    BLK-nvm -->|weight port| BLK-npu
    BLK-afe -->|feat_rdy| BLK-npu
  end
  subgraph SEC["Secure domain"]
    BLK-sec-core --- BLK-crypto
    BLK-sec-core --- BLK-otp-lc
  end
  BLK-sys-bus <-->|mailbox| BLK-sec-core
  BLK-sec-core -->|SRAM master| BLK-sys-bus
  BLK-debug -->|gated by lifecycle| BLK-sys-bus
  BLK-otp-lc -->|debug enable| BLK-debug
  BLK-npu -->|keyword wake| BLK-aon
  BLK-aon --- APP
  BLK-aon --- SEC
  BLK-io --- APP
  subgraph PILOT["Pilot, 2x2 Tiny Tapeout tile"]
    BLK-pilot-hostif --- BLK-pilot-mac
    BLK-pilot-hostif --- BLK-pilot-aes
  end
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-app-core | Application core | RV32IMC_Zicsr core at 64 MHz running Zephyr, the radio host stacks, the NPU driver and the anomaly-detection feature preparation; interrupt controller and machine timer | Instruction and data masters on the system bus; register slave for the interrupt controller; interrupt inputs; RISC-V debug | REQ-PERF-009, REQ-PERF-001, REQ-SW-001 |
| BLK-sec-core | Secure core complex | RV32IMC secure core at 32 MHz with boot ROM, 16 KB private SRAM, secure bus, the mailbox to the application domain and a filtered SRAM master for mailbox payloads; runs secure boot, key management, crypto sequencing and the warm restore of its session keys | Mailbox slave on the system bus; payload master on the system bus; secure-bus master to BLK-crypto and BLK-otp-lc; NVM program port; secure always-on registers in BLK-aon | REQ-PERF-010, REQ-PERF-004, REQ-SEC-001, REQ-SEC-003, REQ-SEC-010, REQ-MEM-005 |
| BLK-crypto | Crypto engines | First-order masked AES-128/256 (ECB, CBC, CTR and GCM with a GHASH unit; CCM sequenced by the secure core), SHA-256 and HMAC engine, programmable 256-bit big-number engine for P-256 ECDSA and ECDH, TRNG with SP 800-90B health tests; clocked at 64 MHz | Secure-bus slave; key-slot port from BLK-otp-lc; entropy to the big-number engine and the masking | REQ-SEC-004, REQ-SEC-005, REQ-SEC-006, REQ-SEC-007, REQ-SEC-011, REQ-PERF-005, REQ-PERF-006, REQ-SEC-012 |
| BLK-otp-lc | OTP and lifecycle controller | 4 Kbit OTP for root-key hashes, device keys and lifecycle state, with a programming controller for provisioning; monotonic anti-rollback counter; debug enable by lifecycle state and unlock token | Secure-bus slave; debug-enable output to BLK-debug; key-slot output to BLK-crypto | REQ-MEM-005, REQ-SEC-001, REQ-SEC-002, REQ-SEC-008 |
| BLK-npu | Neural engine | 16 INT8 MAC lanes with INT32 accumulators, per-channel requantisation (TFLM rounding) and ReLU, average pooling, the keyword decision, a 4 KB buffer with 128-bit read ports, a command queue with a listen sequencer, and a weight DMA | Command and status slave on the system bus; 32-bit weight-read master on the NVM weight port; activation master on the system bus; feature-ready input from BLK-afe; completion interrupt; keyword wake output to BLK-aon | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-PWR-001, REQ-PWR-002, REQ-PWR-003, REQ-MEM-003 |
| BLK-afe | Audio front end | Always-on PDM interface at 800 kHz, CIC and half-band decimation to 16 kHz, a DC blocker, and the MFCC pipeline (Hann window, 512-point FFT, magnitude, 40 mel bands, logarithm, DCT, INT8 requantisation) writing a 49-frame feature window to SRAM by DMA; a 16 kHz PCM path for firmware | Register slave and DMA master on the system bus; PDM clock and data pins through BLK-io; feature-ready output to BLK-npu; interrupt | REQ-IF-006, REQ-PWR-003, REQ-NUM-002 |
| BLK-nvm | Embedded NVM | 1 MB of embedded NVM with its controller, a system read port, a dedicated 32-bit weight read port at 32 MHz and a program and erase port for the secure core | System-bus slave; weight-port slave to BLK-npu; program and erase from the secure core | REQ-MEM-001, REQ-MEM-003, REQ-MEM-007, REQ-REL-004, REQ-PROC-002 |
| BLK-sram | Application SRAM | 128 KB of SRAM in eight 16 KB banks, one 16 KB bank retained in sleep; idle banks in light sleep | System-bus slave; retention control from BLK-aon | REQ-MEM-002, REQ-MEM-004, REQ-MEM-007 |
| BLK-sys-bus | System interconnect and DMA | 32-bit crossbar for the application domain with a secure-range filter, a four-channel DMA engine and the bridge to the peripheral bus | Masters: application core (instruction, data), NPU, audio front end, DMA, debug, radio DMA, secure-core payload port; slaves: SRAM, NVM, mailbox, NPU, audio front end, radio, interrupt controller, peripherals, always-on registers | REQ-IF-008, REQ-SEC-003 |
| BLK-periph | Peripherals | Two SPI, two I2C and two UART instances, GPIO with interrupts, two 32-bit timers and the 12-bit ADC controller | Peripheral-bus slave; pins through BLK-io; DMA requests; interrupts | REQ-IF-007, REQ-IF-008, REQ-IF-009 |
| BLK-radio | Radio | Licensed Bluetooth LE 5.4 and IEEE 802.15.4 radio: RF front end, synthesizer, modem and link layer at up to +6 dBm | System-bus slave and DMA master; RF pins; 32 MHz crystal reference | REQ-IF-001, REQ-IF-002, REQ-IF-003, REQ-IF-004, REQ-IF-005, REQ-PWR-005, REQ-PWR-006, REQ-PWR-007, REQ-CLK-001 |
| BLK-aon | Always-on and power management | PMU with an integrated buck converter (1.7 to 3.6 V in, 1.1 V core rail) and an LDO for sleep, power switches, the 32 MHz crystal, 32.768 kHz and 64 MHz RC oscillators, RTC and radio wake timer, watchdog, wake logic, brown-out and clock and voltage glitch detectors, and the secure always-on registers | Supply and wake pins; power-switch, isolation and retention controls to every domain; clocks and resets to every block; wake inputs from BLK-npu, BLK-io and its own timers | REQ-PWR-004, REQ-PWR-008, REQ-PWR-010, REQ-PWR-012, REQ-CLK-001, REQ-CLK-002, REQ-SEC-009 |
| BLK-debug | Debug access | Two-wire cJTAG (IEEE 1149.7) port carrying RISC-V external debug, closed unless the lifecycle state or an unlock token opens it | cJTAG pins; debug master on the system bus; halt request to the application core; enable input from BLK-otp-lc | REQ-DBG-001, REQ-SEC-008 |
| BLK-io | IO ring | Pad ring for the QFN40 package with ESD protection, level shifters, the supply and DC-DC pads and the seal ring; it sets the die outline | 40 package pins; pad controls from BLK-periph and BLK-aon; pin levels to the wake logic | REQ-PKG-001, REQ-REL-003, REQ-IF-009, REQ-AREA-002, REQ-PROC-003 |
| BLK-pilot-mac | Pilot MAC slice | Four INT8 MAC lanes with INT32 accumulators, per-channel requantisation (TFLM rounding) and ReLU, a 32-byte flip-flop buffer and accumulator read-out in test mode | Byte stream from BLK-pilot-hostif; results back to it | REQ-PERF-007, REQ-PERF-011, REQ-MEM-006, REQ-AREA-001, REQ-NUM-001 |
| BLK-pilot-aes | Pilot AES core | 8-bit serial AES-128 encryption core with state read-out in test mode | Byte stream from BLK-pilot-hostif | REQ-PERF-008, REQ-AREA-001 |
| BLK-pilot-hostif | Pilot host interface | Command decoder, byte-wide streaming over the 8 input, 8 output and 8 bidirectional Tiny Tapeout pins, test-mode multiplexer, clock and reset from the demo board | Tiny Tapeout pins at 25 MHz | REQ-IF-010, REQ-DBG-002, REQ-CLK-003, REQ-PKG-002, REQ-PROC-001, REQ-AREA-001 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 NPU buffer | BLK-npu | 4 | 2.048 | Two 1 KB weight halves (one 16-channel group computing, the next streaming in) and a 2 KB activation tile; two 128-bit read ports | REQ-PERF-001, REQ-PERF-003 |
| L0 front-end buffers | BLK-afe | 8.7 | 0.034 | FFT working store (512 complex 34-bit values), PCM ring of 800 samples, window, mel and DCT coefficients, a 49-frame feature ring | REQ-IF-006, REQ-PWR-003 |
| L1 application SRAM | BLK-sram | 128 | 0.256 | Stacks, packet buffers, the feature window, ML activations; the 16 KB retention bank holds core context, the listen chain and the wrapped secure-session blob | REQ-MEM-002, REQ-MEM-004, REQ-MEM-007 |
| L1 secure SRAM | BLK-sec-core | 16 | 0.128 | Secure firmware data, crypto buffers, key cache | REQ-MEM-005 |
| NVM | BLK-nvm | 1024 | 0.128 | Code, models, weights and per-channel parameters; weight port to the NPU | REQ-MEM-001, REQ-MEM-003, REQ-MEM-007 |
| OTP | BLK-otp-lc | 0.5 | 0.004 | Root-key hashes, device keys, key-wrapping key, lifecycle state | REQ-MEM-005, REQ-SEC-001 |
| Pilot buffer | BLK-pilot-mac | 0.03125 | 0.025 | Weights and activations of one pilot step | REQ-MEM-006 |

Arithmetic [A1]: the NPU buffer reads 16 weight bytes and up to 16 activation bytes per cycle at 64 MHz (2.048 GB/s), so the depthwise layers keep all 16 lanes busy; the front end's FFT store moves two 68-bit complex reads and two writes (34 bytes) per butterfly, one butterfly every four cycles of its 4 MHz clock (34 bytes × 1 MHz = 0.034 GB/s), and its DMA writes the features over the 32-bit system bus; the application SRAM is 32 bits at 64 MHz; the secure SRAM 32 bits at 32 MHz; the NVM weight port 32 bits at 32 MHz (REQ-MEM-003, DP-02); the OTP is read 32 bits per microsecond; the pilot buffer one byte per 25 MHz cycle. The S3 SRAM split holds 20 KB of ML activations and feature buffers, enough for the largest DS-CNN activation map of 25 × 5 × 64 = 8,000 bytes [A2] double-buffered plus the 490-byte feature window.

## 5. Hardware and software partition

States are the S3 power states (`power-states.md`) in which the function runs; `power-intent.md` keeps every listed block's domain on in each of them.

| Function | Partition | Block | States | Rationale |
| --- | --- | --- | --- | --- |
| PDM capture and decimation to 16 kHz PCM | HW | BLK-afe | Run, Radio RX, Radio TX, Listening | Always-on audio path without a core (REQ-IF-006); 800 kHz PDM clock (`numerics.md`) |
| MFCC feature extraction, 50 frames per second, INT8 feature window to SRAM | HW | BLK-afe | Run, Radio RX, Radio TX, Listening | The Listening state turns the core off (`power-states.md`); hardware features cost 17.6 µW (`performance-model.md`) |
| Listen trigger: start the armed WL-01 chain on every fifth feature frame | HW | BLK-npu | Run, Radio RX, Radio TX, Listening | Replaces the core's re-arming in the always-on loop (ADR-0010) |
| Convolutions, dense layers, requantisation and ReLU of WL-01 and WL-04 | HW | BLK-npu | Run, Radio RX, Radio TX, Listening | Every operation of WL-01 and WL-04 (`workload-analysis.md`, RUN-7939d46eb3); the core sleeps or is off meanwhile |
| Average pooling and the keyword decision (arg-max, threshold, M-of-N vote, wake request) | HW | BLK-npu | Run, Radio RX, Radio TX, Listening | The decision must run without a core in Listening; bit-exact goldens `avgpool_i8` and `kws_detect` |
| Weight and parameter streaming for every inference | HW | BLK-nvm | Run, Radio RX, Radio TX, Listening | Weights stay in NVM (REQ-MEM-003); the NVM wakes from standby per inference |
| Feature window, activations and the listen chain | HW | BLK-sram | Run, Radio RX, Radio TX, Listening | 20 KB of the S3 SRAM split [A2] |
| Bus transfers of the NPU and the front end | HW | BLK-sys-bus | Run, Radio RX, Radio TX, Listening | The NPU and front-end masters reach SRAM through the crossbar |
| Keyword wake: power up the application core and hand over the result | HW | BLK-aon | Listening | Listening exit within 50 µs (`ppa-budget.md`) |
| Wake from RTC, GPIO, comparator and radio timer; RTC and low-frequency clock | HW | BLK-aon | Listening, Sleep | Wake sources of `power-states.md` |
| Pin wake from Off | HW | BLK-aon | Off | Off keeps only the PMU and the wake-pin comparator |
| PDM clock and data pins, wake-pin levels | HW | BLK-io | Run, Radio RX, Radio TX, Listening, Sleep, Off | The pad ring is always powered |
| NPU driver: descriptor chains, arming the listen sequencer and the front end | FW | BLK-app-core | Run, Radio RX, Radio TX | Runs before the core powers down |
| Anomaly-detection feature preparation (128 log-mel bands of the ADC signal) | FW | BLK-app-core | Run | WL-04 runs in Run; 5 µJ per inference in the S3 budget |
| AES-128/256 blocks, CBC and CTR chaining, GCM with GHASH | HW | BLK-crypto | Run, Radio RX, Radio TX | Masked datapath (REQ-SEC-004) |
| CCM mode sequencing (CBC-MAC and CTR passes) | FW | BLK-sec-core | Run, Radio RX, Radio TX | 2,000 cycles per packet keep WL-09 at 10,740 packets per second (RUN-d7dfb43097) |
| SHA-256 and HMAC | HW | BLK-crypto | Run, Radio RX, Radio TX | Boot hashing at 80 cycles per block [S1] |
| P-256 ECDSA and ECDH | FW | BLK-crypto | Run, Radio RX, Radio TX | Programs on the big-number engine (REQ-SEC-006), replaceable in the field |
| TRNG with its health tests | HW | BLK-crypto | Run, Radio RX, Radio TX | SP 800-90B health tests in hardware (REQ-SEC-007) |
| Post-quantum signature verify (REQ-SEC-012) | FW | BLK-sec-core | Run | ML-DSA (FIPS 204) verify added by a signed secure-core update: SHAKE128 and SHAKE256 (Keccak) in secure-core firmware, polynomial arithmetic on the big-number engine; no SHA-3 hardware, so it is slower but needs no silicon change [A3] |
| Secure boot flow and anti-rollback | FW | BLK-sec-core | Run | Boot ROM; reads the counter in BLK-otp-lc |
| Secure-domain suspend and warm restore of session keys | FW | BLK-sec-core | Run, Radio RX, Radio TX | Keys wrapped with AES-GCM under an OTP key into the retained bank before PD_SEC powers down, unwrapped on power-up (`power-intent.md`) |
| Lifecycle, key storage, OTP provisioning and debug enable | HW | BLK-otp-lc | Run, Radio RX, Radio TX | Immutable root of trust (REQ-SEC-001, REQ-SEC-008) |
| Bluetooth LE and 802.15.4 link layer | HW | BLK-radio | Radio RX, Radio TX | Timing-critical; part of the licensed radio IP |
| Bluetooth LE host, OpenThread, Zephyr | SW | BLK-app-core | Run, Radio RX, Radio TX | REQ-SW-001 |
| Power-state control | FW | BLK-app-core | Run, Radio RX, Radio TX | Zephyr power management drives BLK-aon (`power-states.md`) |
| Watchdog | HW | BLK-aon | Run, Radio RX, Radio TX | Paused in Listening and Sleep, where no firmware runs to kick it |
| Serial interfaces, GPIO, timers and ADC | HW | BLK-periph | Run, Radio RX, Radio TX | REQ-IF-007, REQ-IF-008, REQ-IF-009 |
| Two-wire debug | HW | BLK-debug | Run | REQ-DBG-001, gated by the lifecycle state |
| Pilot MAC, requantisation and read-out | HW | BLK-pilot-mac | Active (pilot) | ADR-0001 |
| Pilot AES encryption | HW | BLK-pilot-aes | Active (pilot) | ADR-0001 |
| Pilot command decoding and pin streaming | HW | BLK-pilot-hostif | Active (pilot) | ADR-0001 |
| Model conversion from TensorFlow Lite Micro to NPU commands and front-end tables | Host | — | — | Runs on the developer's computer in the SDK (REQ-SW-002) |
| Pilot stimulus and result capture | Host | — | — | The demo board's RP2040 streams bytes to the tile (ADR-0001) |

## 6. Interconnect and interfaces

- **System bus.** 32-bit crossbar at 64 MHz, 0.256 GB/s per port [A1], following the single-cycle OBI crossbar of the Croc and X-HEEP references (`sota-survey.md`, TECH-08). Masters: application core (instruction and data), NPU activation port, audio front end DMA, DMA engine, debug, radio DMA and the secure core's payload port; the crossbar's filter refuses every application-domain master's access to the secure range (REQ-SEC-003) and lets the secure core's payload port reach only the application SRAM.
- **NVM weight port.** A second 32-bit read port of the NVM at 32 MHz, 0.128 GB/s (REQ-MEM-003, DP-02), used only by the NPU; WL-04's 0.2792 MB stream in 2.182 ms (RUN-d7dfb43097) without touching the system bus.
- **Listen path.** `feat_rdy` from BLK-afe to BLK-npu and the keyword wake from BLK-npu to BLK-aon are wires inside always-on-during-Listening domains, no bus transaction or core involved.
- **Secure bus and mailbox.** 32-bit secure bus at 32 MHz; the crypto engines sit behind a synchronous 2:1 bridge into their 64 MHz clock (ADR-0007); the application domain reaches the secure domain only through the mailbox's registers (ADR-0006, REQ-SEC-003).
- **External interfaces.** Radio RF pins, 24 GPIOs with SPI, I2C, UART, PDM and ADC functions (REQ-IF-009), two cJTAG pins (REQ-DBG-001), crystals, supply, DC-DC and reset, all in a QFN40 (REQ-PKG-001), as listed in `interfaces.md`.

## Sources

- [S1] lowRISC, OpenTitan AES and HMAC documentation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md and https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/hmac/doc/theory_of_operation.md, source pack `opentitan-aes` and `opentitan-hmac` (modes ECB, CBC, CFB, OFB, CTR and GCM; 80 cycles per SHA-256 block), accessed 2026-12-16.

## Assumptions

- [A1] Bandwidth = bus width × clock: 32 bytes × 64 MHz = 2.048 GB/s for the NPU buffer's two 128-bit ports; 4 bytes × 64 MHz = 0.256 GB/s; 4 bytes × 32 MHz = 0.128 GB/s; the OTP read of 4 bytes per microsecond is 0.004 GB/s; 1 byte × 25 MHz = 0.025 GB/s. The front end's 8.7 KB of RAM: 512 × 68 bits = 4,352 bytes of FFT store, 800 × 2 = 1,600 bytes of PCM ring, 2,458 bytes of coefficients the SDK loads (240 × 21 bits = 630 bytes for half the symmetric window, 257 × 2 × 2 = 1,028 bytes for two 16-bit mel weights per bin, 400 × 2 = 800 bytes of DCT coefficients) and 49 × 10 = 490 bytes of feature ring: 8,900 bytes. The FFT twiddles (a quarter-wave table of 129 × 21 bits) and the 257-entry logarithm table are ROM.
- [A2] Largest DS-CNN activation map from the catalogue's shapes: 25 × 5 positions × 64 channels at one byte; the feature window is 49 frames × 10 MFCCs at one byte.
- [A3] A FIPS 204 verify needs a few thousand Keccak-f[1600] permutations for its matrix expansion and hashing; in RV32IMC firmware each permutation costs on the order of 10^4 cycles, so a verify takes on the order of a second at 32 MHz, acceptable for a boot-time check added later (REQ-SEC-012 is `Could`). An estimate; the demonstration of REQ-SEC-012 measures it.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First architecture spec for CAND-01 at DP-02: 12 production and 3 pilot blocks, memory hierarchy, partition, interconnect |
| 0.2 | 2026-12-16 | chief-architect | Added BLK-io for the pad and seal ring, so the S3 area leaf of the IO ring has a block in the S5 block budget |
| 0.3 | 2026-12-17 | chief-architect | Listening without a core (ADR-0010): new BLK-afe (PDM decimation and MFCC in hardware), the NPU's listen sequencer, average pooling and keyword decision; Partition gains the States column, every Listening function on a block powered in Listening; REQ-SEC-010 (certification of the secure domain) on BLK-sec-core, REQ-SEC-011 (masked-AES leakage) on BLK-crypto, REQ-PROC-002 on BLK-nvm (the node is chosen for its embedded NVM) and REQ-PROC-003 on BLK-io (the die outline sets the unit cost); post-quantum verify with SHAKE in firmware; secure-core SRAM master, warm restore, OTP provisioning, timers, watchdog and GHASH named; NPU buffer bandwidth from its 128-bit ports and the front end's from its 4 MHz FFT; REQ-AREA-002 carried by BLK-io; KPIs at the supply plane (RUN-d7dfb43097) |
