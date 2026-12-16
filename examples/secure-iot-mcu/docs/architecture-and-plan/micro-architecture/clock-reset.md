# SIM-1 clocks, resets and clock-domain crossings

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-CLOCK-RESET | 0.1 | Draft | 2026-12-16 | rtl-designer |

Every clock, reset and crossing of the selected architecture (DP-02, ADR-0007). Clock and domain names here are the ones `microarch-spec.md` and `power-intent.md` use.

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_sys | 64 MHz RC oscillator in BLK-aon, trimmed against the crystal [A1] | 64 | BLK-app-core, BLK-npu, BLK-sram, BLK-sys-bus, BLK-periph, BLK-debug, BLK-io | REQ-PERF-009, REQ-PERF-001 |
| clk_sec | clk_sys divided by 2, synchronous [A1] | 32 | BLK-sec-core, BLK-otp-lc | REQ-PERF-010 |
| clk_crypto | clk_sys through a dedicated clock gate (ADR-0007) [A1] | 64 | BLK-crypto | REQ-PERF-004, REQ-PERF-006 |
| clk_nvm | clk_sys divided by 2, synchronous, shared divider with clk_sec [A1] | 32 | BLK-nvm, BLK-npu | REQ-MEM-003 |
| clk_xo32m | 32 MHz crystal oscillator in BLK-aon [S1] | 32 | BLK-radio | REQ-CLK-001 |
| clk_lf | 32.768 kHz crystal or RC oscillator in BLK-aon [S1] | 0.032768 | BLK-aon, BLK-sram | REQ-CLK-002 |
| clk_tck | cJTAG clock from the debug probe [A2] | 10 | BLK-debug | REQ-DBG-001 |
| clk_pilot | Tiny Tapeout demo-board clock pin [S2] | 25 | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | REQ-CLK-003 |

clk_sec and clk_nvm come from one divide-by-2 of clk_sys and are the same edge-aligned 32 MHz clock with separate gates [A1]; crossings between them and clk_sys or clk_crypto are synchronous 2:1 ratios, marked `other` below.

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| rst_por_n | por | Power-on reset and brown-out detector in BLK-aon | — | BLK-aon |
| rst_lf_n | async-assert-sync-deassert | rst_por_n | clk_lf | BLK-aon |
| rst_sys_n | async-assert-sync-deassert | rst_por_n, reset pin, watchdog, clock and voltage glitch detectors (REQ-SEC-009) | clk_sys | BLK-npu, BLK-sram, BLK-sys-bus, BLK-periph, BLK-io |
| rst_sec_n | async-assert-sync-deassert | rst_sys_n, lifecycle escalation | clk_sec | BLK-sec-core, BLK-otp-lc |
| rst_crypto_n | async-assert-sync-deassert | rst_sec_n, secure-core request | clk_crypto | BLK-crypto |
| rst_nvm_n | async-assert-sync-deassert | rst_sys_n | clk_nvm | BLK-nvm |
| rst_app_n | async-assert-sync-deassert | Released by the secure core after secure boot verifies the image (REQ-SEC-001) | clk_sys | BLK-app-core |
| rst_radio_n | async-assert-sync-deassert | rst_sys_n, radio power-up | clk_xo32m | BLK-radio |
| rst_dbg_n | async-assert-sync-deassert | rst_por_n, cJTAG reset escape | clk_tck | BLK-debug |
| rst_pilot_n | async-assert-sync-deassert | Tiny Tapeout rst_n pin | clk_pilot | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif |

Release order: rst_por_n, rst_lf_n, rst_sys_n and rst_nvm_n, rst_sec_n, rst_crypto_n; the secure core runs the boot ROM, verifies the image (WL-08, 20.81 ms modelled in RUN-82124d5b61) and only then releases rst_app_n. rst_radio_n follows the crystal's start-up. A debug reset never resets the secure domain.

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_sys | clk_sec | Mailbox request registers and doorbell | handshake | BLK-sec-core |
| clk_sec | clk_sys | Mailbox response registers and interrupt | handshake | BLK-sec-core |
| clk_sec | clk_crypto | Secure-bus requests and key-slot data | other | BLK-crypto |
| clk_crypto | clk_sec | Secure-bus responses and engine interrupts | other | BLK-crypto |
| clk_nvm | clk_sys | Weight words from the NVM weight port into the engine buffer | other | BLK-npu |
| clk_sys | clk_nvm | System-bus read requests | other | BLK-nvm |
| clk_nvm | clk_sys | System-bus read data | other | BLK-nvm |
| clk_sec | clk_nvm | Program and erase commands from the secure core | other | BLK-nvm |
| clk_lf | clk_sys | Retention-bank control | 2-flop | BLK-sram |
| clk_sys | clk_xo32m | Bus requests and packet data | async-fifo | BLK-radio |
| clk_xo32m | clk_sys | Packet data and responses | async-fifo | BLK-radio |
| clk_xo32m | clk_sys | Radio event interrupt | pulse | BLK-radio |
| clk_sys | clk_lf | RTC, wake and power-control configuration writes | handshake | BLK-aon |
| clk_lf | clk_sys | Wake interrupt | 2-flop | BLK-aon |
| clk_tck | clk_sys | Debug-module requests from the transport | handshake | BLK-debug |
| clk_sys | clk_tck | Debug-module responses | handshake | BLK-debug |
| clk_sec | clk_sys | Debug enable from the lifecycle controller | 2-flop | BLK-debug |

`other` marks a synchronous 2:1 interface: both clocks come from clk_sys, the slow side's data is captured on the fast clock with an enable that marks the aligned edge, and STA times the path; no metastability can occur [A1]. The pilot has a single clock, so it has no crossing.

## 4. Rules

- A single-bit level crosses through two flops; an event through a pulse or handshake synchronizer; a multi-bit value through a handshake with stable data or an asynchronous FIFO with Gray-coded pointers. Never a multi-bit bus through parallel flops.
- Every crossing above becomes a formal property or a directed test in `verification-plan.md` (VP rows on BLK-sec-core, BLK-crypto, BLK-radio, BLK-aon and BLK-debug).
- Resets assert asynchronously and release through a two-flop synchronizer in their own clock; each power domain's reset is held while its isolation is active (`power-intent.md`).
- The `other` crossings depend on the shared divider: if S6 replaces it with an independent clock, the row becomes an asynchronous FIFO and this document changes under the G4 freeze only by an ECO.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS): REQ-CLK-001 (32 MHz crystal) and REQ-CLK-002 (32.768 kHz crystal or RC).
- [S2] Project file `docs/product-research/requirements/srs.md`: REQ-CLK-003 (pilot timing at 25 MHz) and ADR-0001.

## Assumptions

- [A1] clk_sys is a 64 MHz RC oscillator trimmed against the 32 MHz crystal (the S3 budget's wake path restarts "the 64 MHz RC clock", `ppa-budget.md`); the 32 MHz clocks are one synchronous divide-by-2 of it; the crypto clock is a gated branch of it (ADR-0007).
- [A2] cJTAG clock of 10 MHz, a common upper limit for two-wire debug probes; the debug transport works at any lower rate.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First clock and reset plan: 8 clocks, 10 resets, 17 crossings |
