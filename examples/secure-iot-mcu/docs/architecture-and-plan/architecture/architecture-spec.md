# SIM-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-ARCHITECTURE-SPEC | 0.2 | Draft | 2026-12-16 | chief-architect |

**Selected design point:** DP-02 (CAND-01, ADR-0007): a command-driven 16-MAC INT8 engine at 64 MHz with a 4 KB buffer and a dedicated 32-bit NVM weight port of 0.128 GB/s (RUN-92c7ddcbfb), and an OpenTitan-class secure subsystem whose crypto engines run at 64 MHz.

## 1. Overview

- SIM-1 is a production die of at most 5.0 mm² on a 40 nm ultra-low-power node (REQ-AREA-002, REQ-PROC-002) and a pilot in a fixed 2x2 Tiny Tapeout tile on Sky130 (REQ-AREA-001, ADR-0001). The first 13 blocks of the Block table are the production die; the last 3 are the pilot.
- Application domain: an RV32IMC application core at 64 MHz (ADR-0005), the NPU, 128 KB of SRAM, the NVM, the radio and the peripherals on a 32-bit system bus with DMA.
- Secure domain: an RV32IMC secure core at 32 MHz with its boot ROM and private 16 KB SRAM, the crypto engines (masked AES, SHA-2 and HMAC, the programmable big-number engine, the TRNG) and the OTP and lifecycle controller, on a separate secure bus reachable only through a register mailbox (ADR-0006).
- Every S4 KPI passes at DP-02 with at least 15 % margin (RUN-82124d5b61); `performance-model.md` lists them.

## 2. Block diagram

```mermaid
flowchart LR
  subgraph APP["Application domain"]
    BLK-app-core --- BLK-sys-bus
    BLK-npu --- BLK-sys-bus
    BLK-sram --- BLK-sys-bus
    BLK-periph --- BLK-sys-bus
    BLK-radio --- BLK-sys-bus
    BLK-nvm --- BLK-sys-bus
    BLK-nvm -->|weight port| BLK-npu
  end
  subgraph SEC["Secure domain"]
    BLK-sec-core --- BLK-crypto
    BLK-sec-core --- BLK-otp-lc
  end
  BLK-sys-bus <-->|mailbox| BLK-sec-core
  BLK-debug -->|gated by lifecycle| BLK-app-core
  BLK-otp-lc -->|debug enable| BLK-debug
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
| BLK-app-core | Application core | RV32IMC_Zicsr core at 64 MHz running Zephyr, the radio host stacks, feature extraction and the NPU driver | Instruction and data masters on the system bus; interrupt inputs; RISC-V debug | REQ-PERF-009, REQ-PERF-001, REQ-SW-001 |
| BLK-sec-core | Secure core complex | RV32IMC secure core at 32 MHz with boot ROM, 16 KB private SRAM, secure bus and the mailbox to the application domain; runs secure boot, key management and crypto sequencing | Mailbox slave on the system bus; secure-bus master to BLK-crypto and BLK-otp-lc; NVM read through the mailbox DMA | REQ-PERF-010, REQ-PERF-004, REQ-SEC-001, REQ-SEC-003, REQ-MEM-005 |
| BLK-crypto | Crypto engines | First-order masked AES-128/256 (ECB, CBC, CTR, CCM, GCM), SHA-256 and HMAC engine, programmable 256-bit big-number engine for P-256 ECDSA and ECDH, TRNG with health tests; clocked at 64 MHz | Secure-bus slave; key-slot port from BLK-otp-lc; entropy to the big-number engine and the masking | REQ-SEC-004, REQ-SEC-005, REQ-SEC-006, REQ-SEC-007, REQ-PERF-005, REQ-PERF-006, REQ-SEC-012 |
| BLK-otp-lc | OTP and lifecycle controller | 4 Kbit OTP for root-key hashes, device keys and lifecycle state; monotonic anti-rollback counter; debug enable by lifecycle state and unlock token | Secure-bus slave; debug-enable output to BLK-debug; key-slot output to BLK-crypto | REQ-MEM-005, REQ-SEC-001, REQ-SEC-002, REQ-SEC-008 |
| BLK-npu | Neural engine | 16 INT8 MAC lanes in a weight-stationary array with INT32 accumulators, per-channel requantisation and ReLU, a 4 KB buffer, a command queue and a weight DMA | Command and status slave on the system bus; 32-bit weight-read master on the NVM weight port; activation master on the system bus; completion interrupt | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-PWR-001, REQ-PWR-002, REQ-PWR-003, REQ-MEM-003 |
| BLK-nvm | Embedded NVM | 1 MB of embedded NVM with its controller, a system read port and a dedicated 32-bit weight read port at 32 MHz | System-bus slave; weight-port slave to BLK-npu; program and erase from the secure core | REQ-MEM-001, REQ-MEM-003, REQ-MEM-007, REQ-REL-004 |
| BLK-sram | Application SRAM | 128 KB of SRAM in banks, one 16 KB bank retained in sleep | System-bus slave; retention control from BLK-aon | REQ-MEM-002, REQ-MEM-004, REQ-MEM-007 |
| BLK-sys-bus | System interconnect and DMA | 32-bit crossbar for the application domain, a DMA engine and the bridge to the peripherals | Masters: application core, NPU, DMA, debug; slaves: SRAM, NVM, peripherals, radio, mailbox | REQ-IF-008, REQ-SEC-003 |
| BLK-periph | Peripherals | Two SPI, two I2C and two UART instances, GPIO, the PDM microphone interface with decimation, the 12-bit ADC controller and timers | Peripheral-bus slaves; external pins; DMA requests | REQ-IF-006, REQ-IF-007, REQ-IF-008, REQ-IF-009 |
| BLK-radio | Radio | Licensed Bluetooth LE 5.4 and IEEE 802.15.4 radio: RF front end, synthesizer, modem and link layer at up to +6 dBm | System-bus slave and DMA master; RF pins; 32 MHz crystal reference | REQ-IF-001, REQ-IF-002, REQ-IF-003, REQ-IF-004, REQ-IF-005, REQ-PWR-005, REQ-PWR-006, REQ-PWR-007, REQ-CLK-001 |
| BLK-aon | Always-on and power management | PMU with regulators for 1.7 to 3.6 V, power switches, the 32 MHz crystal, 32.768 kHz and 64 MHz RC oscillators, RTC, wake logic, brown-out and clock and voltage glitch detectors | Supply and wake pins; power-switch, isolation and retention controls to every domain; clocks and resets to every block | REQ-PWR-004, REQ-PWR-008, REQ-PWR-010, REQ-PWR-012, REQ-CLK-001, REQ-CLK-002, REQ-SEC-009 |
| BLK-debug | Debug access | Two-wire cJTAG (IEEE 1149.7) port carrying RISC-V external debug, closed unless the lifecycle state or an unlock token opens it | cJTAG pins; debug master on the system bus; enable input from BLK-otp-lc | REQ-DBG-001, REQ-SEC-008 |
| BLK-io | IO ring | Pad ring for the QFN40 package with ESD protection, level shifters, the supply pads and the seal ring | 40 package pins; pad controls from BLK-periph and BLK-aon | REQ-PKG-001, REQ-REL-003, REQ-IF-009 |
| BLK-pilot-mac | Pilot MAC slice | Four INT8 MAC lanes with INT32 accumulators, per-channel requantisation and ReLU, a 32-byte flip-flop buffer and accumulator read-out in test mode | Byte stream from BLK-pilot-hostif; results back to it | REQ-PERF-007, REQ-PERF-011, REQ-MEM-006, REQ-AREA-001, REQ-NUM-001 |
| BLK-pilot-aes | Pilot AES core | 8-bit serial AES-128 encryption core with state read-out in test mode | Byte stream from BLK-pilot-hostif | REQ-PERF-008, REQ-AREA-001 |
| BLK-pilot-hostif | Pilot host interface | Command decoder, byte-wide streaming over the 8 input, 8 output and 8 bidirectional Tiny Tapeout pins, test-mode multiplexer, clock and reset from the demo board | Tiny Tapeout pins at 25 MHz | REQ-IF-010, REQ-DBG-002, REQ-CLK-003, REQ-PKG-002, REQ-PROC-001, REQ-AREA-001 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 NPU buffer | BLK-npu | 4 | 0.256 | One weight tile and the activation row in flight | REQ-PERF-001, REQ-PERF-003 |
| L1 application SRAM | BLK-sram | 128 | 0.256 | Stacks, packet and feature buffers, ML activations; 16 KB retention bank | REQ-MEM-002, REQ-MEM-004, REQ-MEM-007 |
| L1 secure SRAM | BLK-sec-core | 16 | 0.128 | Secure firmware data, crypto buffers, key cache | REQ-MEM-005 |
| NVM | BLK-nvm | 1024 | 0.128 | Code, models and weights; weight port to the NPU | REQ-MEM-001, REQ-MEM-003, REQ-MEM-007 |
| OTP | BLK-otp-lc | 0.5 | 0.004 | Root-key hashes, device keys, lifecycle state | REQ-MEM-005, REQ-SEC-001 |
| Pilot buffer | BLK-pilot-mac | 0.03125 | 0.025 | Weights and activations of one pilot step | REQ-MEM-006 |

Arithmetic [A1]: the NPU buffer delivers 4 bytes per cycle at 64 MHz (0.256 GB/s), enough for one activation byte broadcast to the 16 lanes and the weight refill; the application SRAM is 32 bits at 64 MHz; the secure SRAM 32 bits at 32 MHz; the NVM weight port 32 bits at 32 MHz (REQ-MEM-003, DP-02); the OTP is read 32 bits per microsecond; the pilot buffer one byte per 25 MHz cycle. The S3 SRAM split holds 20 KB of ML activations, enough for the largest DS-CNN activation map of 25 × 5 × 64 = 8,000 bytes [A2] double-buffered.

## 5. Hardware and software partition

| Function | Partition | Block | Rationale |
| --- | --- | --- | --- |
| Convolutions, dense layers, requantisation and ReLU of WL-01 and WL-04 | HW | BLK-npu | 99.9 % of the operations (`workload-analysis.md`, RUN-c2c058e432); the core sleeps meanwhile |
| Pooling, the final argmax and feature extraction (MFCC) | FW | BLK-app-core | Under 0.1 % of the operations [A3]; flexible per model |
| PDM decimation to 16 kHz PCM | HW | BLK-periph | Always-on audio path without waking the core (REQ-IF-006) |
| AES-128/256 block operations, GHASH | HW | BLK-crypto | Masked datapath (REQ-SEC-004) |
| CCM mode sequencing (CBC-MAC and CTR passes) | FW | BLK-sec-core | The engine has no native CCM mode [S1]; 400 cycles of sequencing per packet keep WL-09 at 23,190 packets per second (RUN-82124d5b61) |
| SHA-256 and HMAC | HW | BLK-crypto | Boot hashing at 80 cycles per block [S1] |
| P-256 ECDSA and ECDH | FW | BLK-crypto | Programs on the big-number engine (REQ-SEC-006), replaceable in the field |
| Post-quantum signature verify (REQ-SEC-012) | FW | BLK-sec-core | Added by a signed secure-core update, using the SHA-2 engine and the big-number engine |
| Secure boot flow and anti-rollback | FW | BLK-sec-core | Boot ROM; reads the counter in BLK-otp-lc |
| Lifecycle, key storage and debug enable | HW | BLK-otp-lc | Immutable root of trust (REQ-SEC-001, REQ-SEC-008) |
| Bluetooth LE and 802.15.4 link layer | HW | BLK-radio | Timing-critical; part of the licensed radio IP |
| Bluetooth LE host, OpenThread, Zephyr | SW | BLK-app-core | REQ-SW-001 |
| Power-state control | FW | BLK-app-core | Zephyr power management drives BLK-aon (`power-states.md`) |
| Model conversion from TensorFlow Lite Micro to NPU commands | Host | — | Runs on the developer's computer in the SDK (REQ-SW-002) |
| Pilot stimulus and result capture | Host | — | The demo board's RP2040 streams bytes to the tile (ADR-0001) |

## 6. Interconnect and interfaces

- **System bus.** 32-bit crossbar at 64 MHz, 0.256 GB/s per port [A1], following the single-cycle OBI crossbar of the Croc and X-HEEP references (`sota-survey.md`, TECH-08); masters: application core, NPU activation port, DMA, debug; the radio DMA is a further master.
- **NVM weight port.** A second 32-bit read port of the NVM at 32 MHz, 0.128 GB/s (REQ-MEM-003, DP-02), used only by the NPU; WL-04's 0.2642 MB stream in 2.064 ms (RUN-82124d5b61) without touching the system bus.
- **Secure bus and mailbox.** 32-bit secure bus at 32 MHz; the crypto engines sit behind a synchronous 2:1 bridge into their 64 MHz clock (ADR-0007); the application domain reaches the secure domain only through the mailbox's registers (ADR-0006, REQ-SEC-003).
- **External interfaces.** Radio RF pins, 24 GPIOs with SPI, I2C, UART, PDM and ADC functions (REQ-IF-009), two cJTAG pins (REQ-DBG-001), crystals, supply and reset, all in a QFN40 (REQ-PKG-001), as listed in `interfaces.md`.

## Sources

- [S1] lowRISC, OpenTitan AES and HMAC documentation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md and https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/hmac/doc/theory_of_operation.md, source pack `opentitan-aes` and `opentitan-hmac` (modes ECB, CBC, CFB, OFB, CTR and GCM; 80 cycles per SHA-256 block), accessed 2026-12-16.

## Assumptions

- [A1] Bandwidth = bus width × clock: 4 bytes × 64 MHz = 0.256 GB/s; 4 bytes × 32 MHz = 0.128 GB/s; the OTP read of 4 bytes per microsecond is 0.004 GB/s; 1 byte × 25 MHz = 0.025 GB/s.
- [A2] Largest DS-CNN activation map from the catalogue's shapes: 25 × 5 positions × 64 channels at one byte.
- [A3] Pooling and the argmax are under 0.1 % of WL-01's operations (`workload-analysis.md`, its A2).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First architecture spec for CAND-01 at DP-02: 12 production and 3 pilot blocks, memory hierarchy, partition, interconnect |
| 0.2 | 2026-12-16 | chief-architect | Added BLK-io for the pad and seal ring, so the S3 area leaf of the IO ring has a block in the S5 block budget |
