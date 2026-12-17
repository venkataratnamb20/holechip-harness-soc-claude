# SIM-1 clocks, resets and clock-domain crossings

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-CLOCK-RESET | 0.2 | Draft | 2026-12-17 | rtl-designer |

Every clock, reset and crossing of the selected architecture (DP-02, ADR-0007) and its core-free Listening loop (ADR-0010). Clock and domain names here are the ones `microarch-spec.md` and `power-intent.md` use.

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_sys | 64 MHz RC oscillator in BLK-aon, trimmed by an FLL against the 32 MHz crystal when the radio runs and against the 32.768 kHz clock otherwise [A1] | 64 | BLK-app-core, BLK-npu, BLK-afe, BLK-sram, BLK-sys-bus, BLK-periph, BLK-debug, BLK-io, BLK-aon, BLK-sec-core, BLK-radio | REQ-PERF-009, REQ-PERF-001 |
| clk_afe | clk_sys divided by 16, synchronous, gated when the front end is idle [A1] | 4 | BLK-afe | REQ-PWR-003 |
| clk_pdm | clk_sys divided by 80 (clk_afe divided by 5), synchronous; leaves the chip as the microphone clock (ADR-0010) [A1] | 0.8 | BLK-afe, BLK-io | REQ-IF-006 |
| clk_sec | clk_sys divided by 2, synchronous [A1] | 32 | BLK-sec-core, BLK-otp-lc, BLK-aon | REQ-PERF-010 |
| clk_crypto | clk_sys through a dedicated clock gate (ADR-0007) [A1] | 64 | BLK-crypto | REQ-PERF-004, REQ-PERF-006 |
| clk_nvm | clk_sys divided by 2, synchronous, shared divider with clk_sec [A1] | 32 | BLK-nvm, BLK-npu | REQ-MEM-003 |
| clk_xo32m | 32 MHz crystal oscillator in BLK-aon [S1] | 32 | BLK-radio, BLK-aon | REQ-CLK-001 |
| clk_lf | 32.768 kHz crystal or RC oscillator in BLK-aon [S1] | 0.032768 | BLK-aon | REQ-CLK-002 |
| clk_tck | cJTAG clock from the debug probe [A2] | 10 | BLK-debug | REQ-DBG-001 |
| clk_pilot | Tiny Tapeout demo-board clock pin [S2] | 25 | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | REQ-CLK-003 |

clk_afe, clk_pdm, clk_sec, clk_nvm and clk_crypto are synchronous divisions or gates of clk_sys with edges aligned to it [A1]; crossings between them are synchronous integer ratios, marked `other` below. In Listening the RC oscillator keeps running for the front end (51.8 µW at the supply, `performance-model.md`) and is trimmed against the 32.768 kHz clock; clk_nvm and the NPU's clock gate open only for each inference.

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| rst_por_n | por | Power-on reset and brown-out detector in BLK-aon | — | BLK-aon |
| rst_lf_n | async-assert-sync-deassert | rst_por_n | clk_lf | BLK-aon |
| rst_aon_n | async-assert-sync-deassert | rst_por_n | clk_sys | BLK-aon |
| rst_sys_n | async-assert-sync-deassert | rst_por_n, reset pin, watchdog, clock and voltage glitch detectors (REQ-SEC-009) | clk_sys | BLK-npu, BLK-afe, BLK-sram, BLK-sys-bus, BLK-periph, BLK-io |
| rst_afe_n | async-assert-sync-deassert | rst_sys_n | clk_afe | BLK-afe |
| rst_pdm_n | async-assert-sync-deassert | rst_afe_n | clk_pdm | BLK-afe |
| rst_sec_n | async-assert-sync-deassert | rst_sys_n, lifecycle escalation | clk_sec | BLK-sec-core, BLK-otp-lc |
| rst_crypto_n | async-assert-sync-deassert | rst_sec_n, secure-core request | clk_crypto | BLK-crypto |
| rst_nvm_n | async-assert-sync-deassert | rst_sys_n | clk_nvm | BLK-nvm |
| rst_app_n | async-assert-sync-deassert | rst_sys_n; released by BLK-aon's sequencer only while the sticky secure-boot-done flag is set (REQ-SEC-001) | clk_sys | BLK-app-core |
| rst_radio_n | async-assert-sync-deassert | rst_sys_n, radio power-up | clk_xo32m | BLK-radio |
| rst_dbg_n | async-assert-sync-deassert | rst_por_n, cJTAG reset escape | clk_tck | BLK-debug |
| rst_pilot_n | async-assert-sync-deassert | Tiny Tapeout rst_n pin | clk_pilot | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif |

Release order after power-on: rst_por_n, rst_lf_n and rst_aon_n, rst_sys_n and rst_nvm_n, rst_afe_n then rst_pdm_n, rst_sec_n, rst_crypto_n. The secure core runs the boot ROM, verifies the image (WL-08, 20.81 ms modelled in RUN-d7dfb43097, KPI-05), sets boot_ok, and only then does the sequencer release rst_app_n. The boot-done flag is cleared only by rst_sys_n, so a wake from Listening or Sleep releases rst_app_n without waiting for the secure domain's warm restore (ADR-0012). rst_radio_n follows the crystal's start-up. The watchdog resets through rst_sys_n; a debug reset never resets the secure domain. Each power domain's resets are held while its isolation is active (`power-intent.md`).

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_sys | clk_sec | Mailbox request registers and doorbell | handshake | BLK-sec-core |
| clk_sec | clk_sys | Mailbox response registers and interrupt | handshake | BLK-sec-core |
| clk_sec | clk_sys | Payload-master requests into the system-side bridge | other | BLK-sec-core |
| clk_sys | clk_sec | Payload-master responses | other | BLK-sec-core |
| clk_sec | clk_crypto | Secure-bus requests and the sideloaded key | other | BLK-crypto |
| clk_crypto | clk_sec | Secure-bus responses, engine interrupts and the key-slot select | other | BLK-crypto |
| clk_nvm | clk_sys | Weight words from the weight port into the engine buffer | other | BLK-npu |
| clk_sys | clk_nvm | Weight-port addresses from the layer sequencer | other | BLK-npu |
| clk_sys | clk_nvm | System-bus read and program requests | other | BLK-nvm |
| clk_nvm | clk_sys | System-bus read data and the program-done interrupt | other | BLK-nvm |
| clk_sec | clk_nvm | Program, erase and region commands from the secure core | other | BLK-nvm |
| clk_nvm | clk_sec | Program and erase responses to the secure core | other | BLK-nvm |
| clk_pdm | clk_afe | CIC integrator outputs at the comb rate | other | BLK-afe |
| clk_afe | clk_pdm | Front-end enable and capture-edge select | other | BLK-afe |
| clk_afe | clk_sys | Feature bytes, PCM samples and frame events | other | BLK-afe |
| clk_sys | clk_afe | Register settings and coefficient-memory writes | other | BLK-afe |
| clk_sys | clk_xo32m | Bus requests and packet data | async-fifo | BLK-radio |
| clk_xo32m | clk_sys | Packet data and responses | async-fifo | BLK-radio |
| clk_xo32m | clk_sys | Radio event interrupt | pulse | BLK-radio |
| clk_sys | clk_lf | RTC, wake, watchdog and power-control writes; watchdog kick | handshake | BLK-aon |
| clk_lf | clk_sys | RTC count and watchdog count reads | handshake | BLK-aon |
| clk_lf | clk_sys | RTC, watchdog-warning and wake interrupt levels; FLL reference window | 2-flop | BLK-aon |
| clk_xo32m | clk_sys | FLL reference window from the crystal while the radio runs | 2-flop | BLK-aon |
| clk_sec | clk_sys | Secure-boot-done flag to the sequencer | other | BLK-aon |
| clk_lf | clk_sec | Glitch, brown-out and debug-unlock alert | 2-flop | BLK-aon |
| clk_tck | clk_sys | Debug-module requests from the transport | handshake | BLK-debug |
| clk_sys | clk_tck | Debug-module responses | handshake | BLK-debug |
| clk_sec | clk_sys | Debug enable from the lifecycle controller | 2-flop | BLK-debug |

`other` marks a synchronous integer-ratio interface: both clocks come from clk_sys, the slow side's data is captured on the fast clock with an enable that marks the aligned edge, and STA times the path; no metastability can occur [A1]. clk_sec and clk_nvm are the same divided clock with separate gates, so their crossing is 1:1. The pilot has a single clock, so it has no crossing.

## 4. Rules

- A single-bit level crosses through two flops; an event through a pulse or handshake synchronizer; a multi-bit value through a handshake with stable data or an asynchronous FIFO with Gray-coded pointers. Never a multi-bit bus through parallel flops. The SRAM retention controls (ret_i) are now driven by the sequencer on clk_sys, BLK-sram's own clock, so they no longer cross from clk_lf.
- **Asynchronous inputs.** Pin levels (pin_in_o into BLK-periph and BLK-aon, rst_pin_o) are single-bit levels, each through its own two-flop synchronizer in the receiving block; the serial receivers oversample their synchronised inputs. A wake event sets an asynchronous-set latch in BLK-aon's `wake` sub-block (the clocks may be stopped), whose output reaches the sequencer through two flops on clk_sys once the RC oscillator runs. The reset pin goes through the reset synchronizers of section 2. The cJTAG pins are clocked by clk_tck itself. The PDM data pin is captured by the clock the chip sends out (source-synchronous on clk_pdm), with the microphone's data-valid window inside the 625 ns half period [A3].
- Every crossing above becomes a formal property or a directed test in `verification-plan.md` (VP-016 crypto, VP-020 mailbox, VP-024 debug, VP-032 always-on, VP-036 radio, VP-062 NVM and weight port, VP-063 front end).
- Resets assert asynchronously and release through a two-flop synchronizer in their own clock; each power domain's reset is held while its isolation is active (`power-intent.md`).
- The `other` crossings depend on the shared dividers: if S6 replaces one with an independent clock, the row becomes an asynchronous FIFO or handshake and this document changes under the G4 freeze only by an ECO.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS): REQ-CLK-001 (32 MHz crystal) and REQ-CLK-002 (32.768 kHz crystal or RC).
- [S2] Project file `docs/product-research/requirements/srs.md`: REQ-CLK-003 (pilot timing at 25 MHz) and ADR-0001.

## Assumptions

- [A1] clk_sys is a 64 MHz RC oscillator trimmed by an FLL (the S3 budget's wake path restarts "the 64 MHz RC clock", `ppa-budget.md`); the 32 MHz clocks are one synchronous divide-by-2 of it, the 4 MHz front-end clock a divide-by-16 and the 800 kHz PDM clock a divide-by-80; the crypto clock is a gated branch of it (ADR-0007).
- [A2] cJTAG clock of 10 MHz, a common upper limit for two-wire debug probes; the debug transport works at any lower rate.
- [A3] Half period of the 800 kHz PDM clock: 1 ÷ (2 × 0.8 MHz) = 625 ns, against a microphone data delay of the order of 100 ns (a typical datasheet range, not pinned).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First clock and reset plan: 8 clocks, 10 resets, 17 crossings |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: clk_afe and clk_pdm for the audio front end, the FLL trim in Listening, resets of the front end and the always-on sequencer, rst_app_n released from the sticky secure-boot flag; a CDC row for every connected pair of ports on different clocks (crypto key select and interrupts, NVM interrupt, payload master, front end, FLL); ret_i moved to clk_sys (the old 2-bit two-flop crossing broke the multi-bit rule); asynchronous pin inputs and their synchronizers listed; boot time from RUN-d7dfb43097 |
