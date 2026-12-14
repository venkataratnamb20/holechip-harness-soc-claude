# opentitan-earlgrey: target spec sheet versus ground truth

Run: `evals/runs/round1/opentitan-earlgrey` (Project Kestrel brief, concept year 2019). Ground truth: `evals/socs/opentitan-earlgrey/ground_truth.toml` (OpenTitan Earl Grey, earlgrey_1.0.0 datasheet), read only after G2 was recorded. The evaluator recognised the brief as OpenTitan; specs were derived from the brief, 2019-era research (Titan, Cerberus, a TPM, a security FPGA) and the skills, but recognition cannot be fully excluded (findings.md, finding 19).

Verdicts: match = same value or the same design choice; within 2x = same quantity, ratio ≤ 2; off = same quantity, ratio > 2 or a materially different choice; missing = no SPEC row states it; n/a = not judgeable at the concept year.

| GT category | GT parameter | GT value+unit | our SPEC row | our value | verdict | reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | CPU core | Ibex RV32IMCB, 3-stage, single-cycle multiplier | SPEC-004 | open RISC-V 32-bit microcontroller-class core | match | Core class matches the brief; ISA extensions and pipeline depth not specified (left to S4) |
| Memory | Instruction cache | 4 KiB, 2-way | — | — | missing | No skill prompts cache decisions; CoreMark floor did not force one |
| Memory | Embedded flash | 2 x 512 KiB | SPEC-014 | >= 1 MB in 2 banks | match | Derived from two 512 KB A/B images (WL-06) |
| Memory | Main SRAM | 128 KiB | SPEC-010 | >= 128 KB | match | Chief-architect estimate for RSA working memory and hash buffers |
| Memory | Always-on retention SRAM | 4 KiB | power-states.md only | retention SRAM, no size | missing | power-state-spec asks what a state keeps, not how big it is; no SPEC row |
| Memory | ROM | 32 KiB | SPEC-009 | 16 KB | within 2x | Sized for RSA verify plus SHA driver; ratio 2.0 |
| Memory | OTP | 2 KiB | SPEC-015 | >= 2 KB | match | Life cycle, root secrets, counters |
| Clock | Core domain clock | 100 MHz | SPEC-019 | >= 100 MHz | match | Derived from the WL-02 hashing and boot budgets |
| Clock | Peripheral domain clock | 24 MHz | — | — | missing | We assumed a single clock domain; no skill prompts clock-domain partitioning |
| Security | Symmetric cipher | AES-128/192/256; ECB, CBC, CFB, OFB, CTR | SPEC-022 | AES-128 and AES-256 | match | Engine present; AES-192 and modes not listed |
| Security | Hash and MAC engines | HMAC/SHA2-256; KMAC/SHA3 family, SHAKE | SPEC-022 | SHA-256 and HMAC only | off | No SHA-3/KMAC engine; nothing in the use cases asked for it |
| Security | Public-key accelerator | OTBN programmable big-number accelerator for RSA and ECC | SPEC-008, SPEC-022 | RSA and ECC acceleration, operands up to 3072 bits | match | Programmability not specified |
| Security | Random number generation | CSRNG; entropy source with health checks | SPEC-024 | entropy source with health tests feeding a DRBG | match | WL-05 |
| Security | Key management and memory protection | key manager with DICE; alert handler; OTP/flash access control and scrambling | SPEC-023, SPEC-034 | HMAC-SHA256 derivation from OTP root and firmware identity; glitch alerts | match | DICE-like derivation and alerts match; scrambling missing |
| Security | Secure boot of production silicon | SLH-DSA (SPHINCS+) post-quantum secure boot | SPEC-020 | RSA-3072 | n/a | Production choice of 2025; a 2019 team could not standardise on SLH-DSA |
| Interfaces | Multiplexable I/O pads | 47 pads | SPEC-013, SPEC-027 | 39 signals in a 64-pin package (interfaces.md pin budget) | within 2x | Ratio 1.2; we did not specify pin muxing |
| Interfaces | GPIO | 32 pins | SPEC-013 | 16 GPIO | within 2x | Our GPIO count was an estimate for platform signals; ratio 2.0 |
| Interfaces | UART | 4 instances | SPEC-013 | 1 UART | off | Ratio 4; one console UART assumed |
| Interfaces | I2C (host and device) | 3 instances | SPEC-013 | 1 I2C | off | Ratio 3; one management link assumed |
| Interfaces | SPI | 2 SPI host; 1 SPI device with TPM, flash, passthrough modes | SPEC-011, SPEC-012 | 1 SPI device with interposition; 1 SPI host | within 2x | Passthrough matches; second host and TPM mode missing |
| Interfaces | USB | USB device, full speed | — | — | missing | Brief's "usual microcontroller I/O" did not prompt USB; no catalogue in interface-spec for MCU peripherals beyond a list |
| Debug | Debug port | RISC-V compliant JTAG debug module | SPEC-026 | IEEE 1149.1 JTAG to RISC-V debug, locked in production | match | |
| Power | Power domains | always-on part; rest shut off in sleep | SPEC-017 | active, sleep, deep sleep (main domain off, retention and always-on kept), off | match | Microcontroller adaptation of power-state-spec |

Totals: 23 ground-truth rows: 11 match, 4 within 2x, 3 off, 4 missing, 1 n/a.

## Which skill caused each miss

- **Peripheral counts low (UART, I2C, GPIO, second SPI host, USB missing).** `interface-spec` sizes the interface list from SRS rows and has no checklist of typical microcontroller peripherals or a "how many instances" step; the MRD need "standard microcontroller I/O" was turned into one of each. `system-requirements-spec` area patterns for IF give no MCU guidance either.
- **SHA-3/KMAC missing (off).** The use-case catalogue (nlp-workload-catalogue adaptation) lists only the algorithms the use cases need; no skill asks for crypto agility or for algorithms a certification or future standard would add. ADR-0002 rejected nothing about SHA-3 because it was never an option.
- **Instruction cache and retention-SRAM size missing.** `target-spec-sheet`'s non-NPU reference lists Memory parameters (flash, SRAM, cache, ECC, OTP) but the procedure copies only SRS rows, and the SRS skill has no prompt for cache or retention memory; `power-state-spec` records what a state keeps, not its size.
- **Peripheral clock domain missing.** No skill asks for clock-domain partitioning; `ppa-budget` and `power-state-spec` assume one operating point.
- **ROM half size.** Chief-architect estimate with no reference; `target-spec-sheet` non-NPU reference gives no typical ROM sizes for secure boot.
- **Secure-boot algorithm (n/a).** The ground-truth row is a 2025 production decision; it should probably be excluded from a concept-year comparison or flagged as post-concept in the ground truth.
