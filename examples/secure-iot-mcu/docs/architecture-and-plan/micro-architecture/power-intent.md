# SIM-1 power intent

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-POWER-INTENT | 0.1 | Draft | 2026-12-16 | rtl-designer |

Power domains of the production die and the pilot, derived from the S3 power states (`power-states.md`: Run, Radio RX, Radio TX, Listening, Sleep, Off; Active (pilot)). The UPF draft `constraints/upf/top.upf` is generated from the table below.

## 1. Power domains

Voltages: the production core and always-on supplies at 1.1 V [A1], the pad ring at the 3.0 V reference supply of the specification [S1], the pilot at its 1.8 V core supply [S1]. The domains follow what each power state keeps on [S1]: Listening keeps the NPU, the bus, the NVM and the SRAM powered with the application core off; Sleep keeps only the always-on logic and the 16 KB retention bank; Off keeps only the PMU and the wake-pin comparator.

| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_AON | VDD_AON | 1.1 | Run, Radio RX, Radio TX, Listening, Sleep, Off | No | — | — | BLK-aon | REQ-PWR-004, REQ-PWR-010, REQ-CLK-002 |
| PD_IO | VDDIO | 3.0 | Run, Radio RX, Radio TX, Listening, Sleep, Off | No | — | — | BLK-io | REQ-PWR-012 |
| PD_SYS | VDD_SYS | 1.1 | Run, Radio RX, Radio TX, Listening | Yes | clamp 0 on every output into PD_AON and PD_IO | none: the bus, peripherals and NVM controller are re-initialised by firmware after wake | BLK-sys-bus, BLK-periph, BLK-nvm, BLK-debug | REQ-PWR-003, REQ-PWR-004 |
| PD_SRAM | VDD_SRAM | 1.1 | Run, Radio RX, Radio TX, Listening | Yes | clamp 0 on read data and ready | 16 KB bank held in retention mode in Sleep; the other banks lose their contents | BLK-sram | REQ-MEM-004, REQ-PWR-004 |
| PD_CORE | VDD_CORE | 1.1 | Run, Radio RX, Radio TX | Yes | clamp 0 on bus requests | none: firmware saves the core context into the retention bank before power-down | BLK-app-core | REQ-PWR-003, REQ-PWR-004 |
| PD_NPU | VDD_NPU | 1.1 | Run, Radio RX, Radio TX, Listening | Yes | clamp 0 on bus requests and the interrupt | none: the driver re-arms the command queue after power-up | BLK-npu | REQ-PWR-001, REQ-PWR-003 |
| PD_RADIO | VDD_RADIO | 1.1 | Radio RX, Radio TX | Yes | clamp 0 on bus responses and the interrupt | none: the link layer restarts from the host stack; its wake timer is the RTC in PD_AON | BLK-radio | REQ-PWR-005, REQ-PWR-006, REQ-PWR-007 |
| PD_SEC | VDD_SEC | 1.1 | Run, Radio RX, Radio TX | Yes | clamp 0 on mailbox responses; key-slot outputs forced to 0 | none: the secure core restarts from its boot ROM; keys are never retained in switchable logic | BLK-sec-core, BLK-crypto, BLK-otp-lc | REQ-SEC-003, REQ-PWR-004 |
| PD_PILOT | VDD_PILOT | 1.8 | Active (pilot) | No | — | — | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | REQ-PWR-011 |

PD_AON is the UPF top domain. Every switchable domain is switched from its supply by a header switch in BLK-aon; isolation cells sit in the receiving always-on or IO logic. "none" retention is a deliberate choice: SIM-1 keeps state in the one retention bank, not in retention flops, so the sleep budget's 1.2 µW for 16 KB [S2] is the only retention cost.

## 2. Sequences

- **Power-down (each switchable domain).** Firmware drains the domain (bus idle, DMA stopped, engine idle), saves what the next wake needs into the retention bank, asserts `<domain>_iso`, asserts the domain reset, then clears `<domain>_en`. Sleep entry is budgeted at 20 µs [S2].
- **Power-up.** Set `<domain>_en`, wait for the supply to settle (part of the 15 µs PMU ramp [S2]), release the reset through its synchronizer, release `<domain>_iso`, restore from the retention bank. Sleep exit is budgeted at 40 µs [S2].
- **Listening.** PD_CORE and PD_SEC go down; PD_NPU, PD_SYS and PD_SRAM stay up; the NPU interrupt powers PD_CORE up when a keyword is found (listening exit budget 50 µs [S2]).
- **Off.** Every switchable domain and the retention bank go down; wake by pin is a full boot through PD_SEC first (rst_app_n is released only after secure boot, `clock-reset.md`).
- **PD_SEC.** On power-down the secure core zeroes the crypto engines' key registers and its private SRAM before isolation; on power-up it reboots from ROM.

## 3. UPF draft

The low-power-upf skill's `upf_draft.py` script writes `constraints/upf/top.upf` from the table: one `create_power_domain` per domain, the supplies, a power switch, `set_isolation` and `set_retention` for each switchable domain. Instance names `u_<block slug>` and the `<domain>_en`, `_iso`, `_save` and `_restore` signals are placeholders S6 confirms against the RTL. For the domains with `none` retention the script writes `set_retention` with an empty element list and the reason as a comment, which satisfies the gate without retaining anything. Two points for S6: the draft retains the whole of PD_SRAM, while only the 16 KB bank is retained [S2], so S6 narrows its element list; and PD_PILOT belongs to the separate Tiny Tapeout design, so S6 splits it into the pilot's own UPF (a single-domain design needs none).

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (SECUREIOTMCU-PR-POWER-STATES): device states, what each keeps powered, reference supply 3.0 V, pilot core supply 1.8 V.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): retention power of the 16 KB bank 1.2 µW; sleep entry 20 µs, sleep exit 40 µs with a 15 µs PMU ramp, listening exit 50 µs.

## Assumptions

- [A1] 1.1 V nominal core supply for a 40 nm ultra-low-power process, the value the S4 energy estimates assume (`design-space.md`); replaced by the foundry's value when ADR-0008 is accepted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First power intent: 9 domains, 6 switchable, sequences, UPF draft |
