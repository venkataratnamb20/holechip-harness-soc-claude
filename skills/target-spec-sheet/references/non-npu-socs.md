# Target spec sheets for SoCs other than NPUs

How to fill the same Spec table (contract §4) for a microcontroller, a root of trust, a teaching or research SoC, configurable soft IP or any other chip. The Categories stay the same; only the parameters change. Source tags [S#] refer to the list at the end of this file. Example rows carry the marker EXAMPLE and `[A#]` tags that a project must replace with its own.

## 1. Start from the brief's success criteria

Before choosing any benchmark, list the success criteria the brief and the MRD state in their own words (for example "small and readable enough to teach with", "fits a free shuttle seat", "boots only signed firmware", "lasts a year on a coin cell") and turn each into a SPEC row through its REQ. Benchmark rows come after, and only when the brief names that kind of performance. A benchmark target chosen by habit can override the real goal: a CPU-score floor, for example, can force ISA extensions that a teaching chip meant to leave out.

| Typical success criterion | Category | Parameter to state |
| --- | --- | --- |
| Small, readable design | Area, Software | logic size in kGE (thousands of two-input NAND equivalents); RTL lines per module; documentation hours to onboard |
| Fits a shuttle or die budget | Area, Package | die or tile area; pad count |
| Fast open flow | Process | RTL-to-GDS runtime on a named machine |
| Open release | Software | licence of RTL, software and documents |
| Battery life or always-on use | Power | average power over a duty cycle; sleep current; wake time |
| Security target | Security | boot policy, crypto engines, crypto-agility, certification level |

## 2. Parameter map by category

| Category | Microcontroller or general SoC parameters |
| --- | --- |
| Compute | CPU core, ISA and extensions (for example RV32I, RV32IMC, Cortex-M33), instruction encoding (compressed or not), pipeline, maximum clock (MHz), CoreMark score and CoreMark/MHz when the brief asks for CPU performance, DSP or FPU options, accelerators |
| Numerics | FPU precision, DSP MAC width, fixed-point formats |
| Memory | Flash (KB), SRAM (KB) with bank count, always-on or retention SRAM, ROM, OTP, cache and its organisation, ECC, external memory interface |
| Interfaces | Peripheral instances by role (UART, SPI host and device, I2C, USB, CAN, Ethernet, SDIO); GPIO count; ADC/DAC channels; bus data and address widths |
| Power | Run current per MHz (µA/MHz), average power over the duty cycle, sleep and deep-sleep current, wake-up time, supply range |
| Thermal | Operating ambient or junction range |
| Process | Node and PDK; flow and its runtime |
| Package | Package type, pin and pad count, body size |
| Area | Die area, logic size in kGE, tile count (shuttle pilot) |
| Clock | Oscillators (RC, crystal), PLL range, clock domains and their frequencies, debug clock |
| Software | SDK, RTOS ports, toolchains and `-march` target, debug probes supported, licences |
| Security | Secure boot, debug lock, crypto engines (AES, SHA-2, SHA-3, public key, TRNG), key storage, lifecycle states, crypto-agility, certification target |
| Reliability | Temperature grade, AEC-Q100 grade if automotive, data retention, endurance |
| Debug | JTAG, two-pin cJTAG (IEEE 1149.7) or Arm SWD; trace port |

## 3. Configurable soft IP

Soft IP is delivered as RTL and configured by the licensee, so the spec sheet describes a configuration space:

- **Default and maximum configuration.** For each parameter the customer chooses (array geometry, vector length VLEN, buffer and memory sizes and banking, optional engines enabled or disabled, bus widths), give a row with the default in Typ and the range in Min and Max, or two rows. State which configurations are verified.
- **Size and speed per configuration.** Logic size in kGE and memory in KiB, and the clock reached in a named reference node; mark node-dependent numbers with the node in Conditions.
- **Interfaces.** Every bus port with role (manager or subordinate), data width, address width, ID width and burst support; interrupt lines and their polarity.
- **Categories that do not apply.** Thermal, Package and Reliability usually belong to the chip that integrates the IP; list them as not applicable in the spec sheet's "Categories not covered" section instead of forcing rows.

## 4. CoreMark rules for Compute rows

Use these only when the brief names CPU performance as a success criterion.

- A valid CoreMark result runs for at least 10 seconds [S1].
- The report format is `CoreMark 1.0 : N / C [/ P] [/ M]`: N iterations per second, C compiler version and flags, P parameters such as data and code allocation, M parallel execution type and contexts [S1].
- CoreMark/MHz is reported as `CoreMark/MHz 1.0 : N / C / P [/ M]`; P may not be omitted and must give the memory-to-core frequency ratio [S1].
- So a Compute row for CoreMark puts the compiler, flags and memory placement in `Conditions`.

## 5. Security certification targets

| Scheme | What it assesses | Source |
| --- | --- | --- |
| PSA Certified Level 1 | Questionnaire reviewed by a lab: good security principles | [S2] |
| PSA Certified Level 2 | Lab vulnerability assessment: the PSA Root of Trust protects against software attacks | [S2] |
| PSA Certified Level 3 | Lab evaluation: the PSA Root of Trust protects against substantial hardware and software attacks | [S2] |
| FIPS 140-3 | Security requirements for cryptographic modules, four increasing qualitative security levels; references ISO/IEC 19790 | [S3] |

A certification target is a `Security` row with the scheme and level in `Typ`, Unit `—`, and Confidence `Low` until a lab has been engaged.

## 6. Power rows for a microcontroller

- Name the low-power modes the way the core does. On Arm Cortex-M the SLEEPDEEP bit selects sleep or deep sleep as the mode entered with WFI or WFE [S4].
- Give each mode a current at stated conditions (supply, temperature, which clocks and memories stay on, how much retention SRAM) and a wake-up time, and give the average over the duty cycle when the product is always on.

## 7. Example rows (teaching microcontroller)

Success-criteria rows come first; the benchmark row only applies when the brief asks for CPU performance.

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Area | EXAMPLE: Logic size of the SoC without memories | — | — | 100 [A1] | kGE | default configuration | REQ-AREA-001 | [A1] | Medium |
| SPEC-002 | Software | EXAMPLE: Licence of RTL and software | — | Apache License 2.0 [S6] | — | — | — | REQ-SW-001 | [S6] | High |
| SPEC-003 | Compute | EXAMPLE: CPU core and ISA | — | RV32EC, 2-stage pipeline | — | — | — | REQ-PERF-001 | [A2] | High |
| SPEC-004 | Memory | EXAMPLE: On-chip SRAM | 16 [A3] | — | — | KiB | two banks | REQ-MEM-001 | [A3] | Medium |
| SPEC-005 | Power | EXAMPLE: Deep-sleep current | — | 2 [A4] | 5 [A4] | µA | 25 °C [A4], RTC on, 2 KiB [A4] retention SRAM | REQ-PWR-002 | [A4] | Low |
| SPEC-006 | Security | EXAMPLE: Certification target | — | PSA Certified Level 2 [S2] | — | — | — | REQ-SEC-003 | [S2] | Low |
| SPEC-007 | Debug | EXAMPLE: Debug port | — | Arm SWD, two pins [S5] | — | — | — | REQ-DBG-001 | [S5] | High |
| SPEC-008 | Compute | EXAMPLE: CoreMark/MHz, only if the brief names CPU performance | 1.0 [A5] | — | — | CoreMark/MHz | GCC version and flags, code and data placement, run >= 10 s [S1] | REQ-PERF-002 | [A5] | Low |

## Sources

- [S1] EEMBC CoreMark readme, run and reporting rules (copy in the OpenTitan book), https://opentitan.org/book/sw/vendor/eembc_coremark/docs/html/files/readme-txt.html
- [S2] PSA Certified, "What are the PSA Certified Levels?", https://psacertified.org/getting-certified/
- [S3] NIST, FIPS 140-3 "Security Requirements for Cryptographic Modules", https://csrc.nist.gov/pubs/fips/140-3/final
- [S4] Microchip, SmartFusion 2 Microcontroller Subsystem User Guide, 2.7.2.6 System Control Register, https://onlinedocs.microchip.com/oxy/GUID-199548F4-607C-436B-80C7-E4F280C1CAD2-en-US-1/GUID-5F7243D9-E9FA-47BC-808F-91204CAE6552.html
- [S5] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009, https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf
- [S6] Apache License, Version 2.0, https://www.apache.org/licenses/LICENSE-2.0

## Assumptions

- [A1] EXAMPLE: Logic-size cap from the brief's readability goal.
- [A2] EXAMPLE: Core and ISA from the readability goal; extensions only where a requirement needs them.
- [A3] EXAMPLE: SRAM from the firmware memory map, with the macro density from the PDK anchors in the PPA budget.
- [A4] EXAMPLE: Deep-sleep current and retention size from leakage estimates at 25 °C.
- [A5] EXAMPLE: CoreMark/MHz floor for a small in-order RV32 core; replace with the project's measured or simulated value.
