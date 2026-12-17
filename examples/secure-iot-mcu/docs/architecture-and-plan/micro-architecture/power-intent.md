# SIM-1 power intent

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-POWER-INTENT | 0.2 | Draft | 2026-12-17 | rtl-designer |

Power domains of the production die and of the pilot die, derived from the S3 power states [S1] (`power-states.md`: Run, Radio RX, Radio TX, Listening, Sleep, Off; Active (pilot)). The UPF draft `constraints/upf/top.upf` is generated from the production table, `constraints/upf/pilot.upf` from the pilot table of section 4.

## 1. Power domains

Voltages: the production core and always-on supplies at 1.1 V [A1], the pad ring at the 3.0 V reference supply of the specification [S1], the pilot at its 1.8 V core supply [S1]. The domains follow what each power state keeps on [S1]: Listening keeps the NPU and its audio front end, the bus, the NVM and the SRAM powered with the application core and the secure domain off; Sleep keeps only the always-on logic and the 16 KB retention bank; Off keeps only the PMU and the wake-pin comparator.

| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_AON | VDD_AON | 1.1 | Run, Radio RX, Radio TX, Listening, Sleep, Off | No | — | — | BLK-aon | REQ-PWR-004, REQ-PWR-010, REQ-CLK-002 |
| PD_IO | VDDIO | 3.0 | Run, Radio RX, Radio TX, Listening, Sleep, Off | No | — | — | BLK-io | REQ-PWR-012 |
| PD_SYS | VDD_SYS | 1.1 | Run, Radio RX, Radio TX, Listening | Yes | clamp 0 on every output into PD_AON, PD_SRAM and the application core; io-retention@VDDIO: BLK-periph/pin_o, BLK-periph/pin_oe_o, BLK-periph/pad_ctl_o | none: the bus, peripherals and NVM controller are re-initialised by firmware after wake; the GPIO pads keep their levels in BLK-io's retention latches until firmware releases them (`IO_RET`) | BLK-sys-bus, BLK-periph, BLK-nvm, BLK-debug | REQ-PWR-003, REQ-PWR-004 |
| PD_SRAM | VDD_SRAM | 1.1 | Run, Radio RX, Radio TX, Listening | Yes | clamp 0 on read data and ready | the 16 KB bank (sub-block `ret`) in its macro retention mode in Sleep; the other seven banks lose their contents | BLK-sram | REQ-MEM-004, REQ-PWR-004 |
| PD_CORE | VDD_CORE | 1.1 | Run, Radio RX, Radio TX | Yes | clamp 0 on bus requests | none: firmware saves the core context into the retention bank before power-down | BLK-app-core | REQ-PWR-003, REQ-PWR-004 |
| PD_NPU | VDD_NPU | 1.1 | Run, Radio RX, Radio TX, Listening | Yes | clamp 0 on bus requests, interrupts, the keyword wake and the PDM clock and select | none: the listen chain lives in the retention bank and the weights and parameters in NVM; the driver re-arms the engine and the front end after power-up | BLK-npu, BLK-afe | REQ-PWR-001, REQ-PWR-003, REQ-IF-006 |
| PD_RADIO | VDD_RADIO | 1.1 | Radio RX, Radio TX | Yes | clamp 0 on bus responses, the DMA requests and the interrupt; no-isolation: BLK-radio/rf_io | none: the link layer restarts from the host stack; its wake timer is the RTC in PD_AON | BLK-radio | REQ-PWR-005, REQ-PWR-006, REQ-PWR-007 |
| PD_SEC | VDD_SEC | 1.1 | Run, Radio RX, Radio TX | Yes | clamp 0 on every output: mailbox responses and interrupt, payload-master requests, the always-on register bus and the boot-done flag | none in the domain: MBX.SUSPEND wraps the session keys with AES-GCM into the retention bank and the warm flag, blob address and counter stay in BLK-aon's secure registers (ADR-0012); the boot ROM restores them after power-up | BLK-sec-core, BLK-crypto, BLK-otp-lc | REQ-SEC-003, REQ-PWR-004 |

PD_AON is the UPF top domain. Every switchable domain is switched from its supply by a header switch that BLK-aon's sequencer drives (pwr_ctl_o); isolation cells sit on the switched domain's outputs and are powered by the always-on supply, the GPIO retention cells by VDDIO. The antenna port of PD_RADIO is an analog net with no logic level, so it is not isolated. "none" retention is deliberate: SIM-1 keeps state in the one retention bank, not in retention flops, so the sleep budget's 1.2 µW for 16 KB [S2] is the only retention cost. The 16 KB bank keeps the core context (Sleep and Listening), the NPU's listen chain and parameters (Listening), and the secure session blob [A2].

## 2. Sequences

- **Power-down (each switchable domain).** Firmware drains the domain (bus idle, DMA stopped, engine idle), saves what the next wake needs into the retention bank and writes `STATE_REQ`; the sequencer asserts `<domain>_iso`, asserts the domain's resets, then clears `<domain>_en`. Sleep entry is budgeted at 20 µs [S2].
- **Power-up.** The sequencer sets `<domain>_en`, waits for the supply to settle (part of the 15 µs PMU ramp [S2]), releases the resets through their synchronizers, then `<domain>_iso`; firmware restores from the retention bank. Sleep exit is budgeted at 40 µs [S2].
- **Listening entry.** The driver writes the WL-01 chain at `LISTEN_BASE` (retention bank), sets `DET_*`, arms the listen sequencer and starts the front end (AFE.START); MBX.SUSPEND wraps the secure session and PD_SEC goes down; the core saves its context and requests Listening; the sequencer isolates and switches off PD_CORE. PD_NPU, PD_SYS and PD_SRAM stay up; the RC oscillator keeps running for the front end.
- **Listening exit.** NPU.DETECT raises kws_wake_o when the vote passes; the sequencer switches PD_CORE on, releases its reset and isolation; the core restores its context and reads `DET_RESULT`: 41 µs of the 50 µs budget [S2] (`block-budget.md`, section 8).
- **Sleep.** Every switchable domain goes down except PD_SRAM's 16 KB bank [S2], which enters its retention mode (`SRAM_RET`, ret_o); before PD_SYS goes down the sequencer latches the GPIO pads (io_ret_o); after wake, firmware restores the peripherals and clears `IO_RET` to release them.
- **Off.** Every switchable domain and the retention bank go down; the pads stay latched; wake by the pin comparator on the wake pin [A3] is a full boot through PD_SEC first (rst_app_n waits for the secure-boot flag, `clock-reset.md`).
- **PD_SEC.** Before power-down the secure core wraps its session keys (MBX.SUSPEND), then zeroes the crypto engines' key registers and its private SRAM before isolation. On power-up the boot ROM takes the warm path when `SEC_WARM` is set: about 79 µs (ADR-0012), in parallel with the application core's wake and hidden behind the 32 MHz crystal start-up of any radio event; a failed tag or stale counter falls back to a cold boot.

| Path | Blocks | States |
| --- | --- | --- |
| Keyword wake | BLK-io, BLK-afe, BLK-sys-bus, BLK-sram, BLK-nvm, BLK-npu, BLK-aon | Listening |
| RTC, GPIO, comparator and radio-timer wake | BLK-io, BLK-aon | Listening, Sleep |
| Pin wake from Off | BLK-io, BLK-aon | Off |
| Glitch and brown-out reset | BLK-aon | Run, Radio RX, Radio TX, Listening, Sleep |
| Watchdog reset | BLK-aon | Run, Radio RX, Radio TX |
| Secure warm restore | BLK-aon, BLK-sec-core, BLK-sys-bus, BLK-sram | Run, Radio RX, Radio TX |
| Mailbox doorbell and response | BLK-app-core, BLK-sys-bus, BLK-sec-core | Run, Radio RX, Radio TX |

## 3. UPF draft

The low-power-upf skill's `upf_draft.py` script writes `constraints/upf/top.upf` from the production table: one `create_power_domain` per domain, the supplies, a power switch, the default `set_isolation` of each switchable domain with the exceptions of the Isolation cells (IO retention of the GPIO pads on VDDIO, no isolation for the antenna), and `set_retention` for PD_SRAM. Instance names `u_<block slug>` and the `<domain>_en`, `_iso`, `_ioret`, `_save` and `_restore` signals are placeholders S6 confirms against the RTL. For the domains with `none` retention the script writes no `set_retention`. One point for S6: the draft retains the whole of PD_SRAM, while only the 16 KB bank is retained [S2], so S6 narrows its element list to `u_sram/ret`.

## 4. Pilot die

The pilot is a separate Tiny Tapeout design without power switches (`power-states.md`, Active (pilot)); `constraints/upf/pilot.upf` is drafted from this table with `upf_draft.py --pilot`, linted, and not gated.

| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_PILOT | VDD_PILOT | 1.8 | Active (pilot) | No | — | — | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | REQ-PWR-011 |

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (SECUREIOTMCU-PR-POWER-STATES): device states, what each keeps powered, reference supply 3.0 V, pilot core supply 1.8 V.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): retention power of the 16 KB bank 1.2 µW; sleep entry 20 µs, sleep exit 40 µs with a 15 µs PMU ramp, listening exit 50 µs.

## Assumptions

- [A1] 1.1 V nominal core supply for a 40 nm ultra-low-power process, the value the S4 energy estimates assume (`design-space.md`); replaced by the foundry's value when ADR-0008 is accepted.
- [A2] Retention-bank use: core context of about 2 KB, the 23-descriptor listen chain of 736 bytes (its weights and per-channel parameters stay in NVM), the 64-byte wrapped secure blob, leaving the rest of the 16 KB for the RTOS's retained data; S6 checks it against the linker map (VP-056).
- [A3] Pin choices of the RTL designer (`microarch-spec.md`): GPIO 0 is the wake pin from Off, GPIO 1 the comparator input, GPIO 8 to 15 the ADC inputs and GPIO 22 and 23 the PDM microphone; `interfaces.md` lets GPIOs serve as wake pins and S6 fixes the pin-out.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First power intent: 9 domains, 6 switchable, sequences, UPF draft |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: BLK-afe joins PD_NPU, so every Listening function sits in a powered domain (ADR-0010); PD_PILOT moved from the production table to the pilot-die table of section 4 and `pilot.upf`; GPIO IO retention and the antenna's no-isolation exception; Listening entry and exit, PD_SEC suspend and warm restore (ADR-0012) and Sleep IO retention sequences; Path table for the wake, reset, warm-restore and mailbox paths |
