# PPA budget: Kestrel open silicon root of trust

**Product:** Kestrel open root-of-trust chip and IP
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` value is one tree; scope `pilot` (FPGA prototype) or `production` (partner chip in a 40 nm-class reference process with embedded flash [A1]).
- At every parent: children sum ≤ parent budget − parent margin. Latency is budgeted only for the serial WL-02 path.

## 2. Pilot budgets (FPGA prototype)

### LUTs (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| RoT on FPGA | LUTs (pilot) | 200000 [A2] | LUTs | 20% [A3] | — | REQ-AREA-002 |
| RISC-V core and debug | LUTs (pilot) | 15000 [A4] | LUTs | 0 | RoT on FPGA | REQ-AREA-002, REQ-PERF-004 |
| Crypto engines | LUTs (pilot) | 90000 [A4] | LUTs | 0 | RoT on FPGA | REQ-AREA-002, REQ-SEC-005 |
| Peripherals and interconnect | LUTs (pilot) | 35000 [A4] | LUTs | 0 | RoT on FPGA | REQ-AREA-002, REQ-IF-002 |

### Latency (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-09 boot flow | Latency (pilot) | 500 [A5] | ms | 10% [A3] | — | REQ-PERF-007 |
| Load and hash image | Latency (pilot) | 250 [A6] | ms | 0 | WL-09 boot flow | REQ-PERF-007, REQ-IF-002 |
| RSA-3072 verify | Latency (pilot) | 100 [A6] | ms | 0 | WL-09 boot flow | REQ-PERF-007, REQ-NUM-001 |
| Report over UART | Latency (pilot) | 50 [A6] | ms | 0 | WL-09 boot flow | REQ-PERF-007 |

## 3. Production budgets

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Die | Area (production) | 10 [A7] | mm² | 10% [A3] | — | REQ-AREA-001 |
| Embedded flash 1 MB | Area (production) | 3.5 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-003 |
| IO ring and pads | Area (production) | 1.5 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-PKG-001 |
| Crypto engines | Area (production) | 1.45 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-SEC-005 |
| SRAM 128 KB | Area (production) | 0.8 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-002 |
| Analog: oscillator, POR, entropy source, sensors | Area (production) | 0.5 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-SEC-006 |
| Peripherals and interconnect | Area (production) | 0.5 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-003 |
| RISC-V core and debug | Area (production) | 0.3 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-PERF-004 |
| OTP 2 KB | Area (production) | 0.2 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-004 |
| Boot ROM 16 KB | Area (production) | 0.1 [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-001 |

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Device | Power (production) | 150 [A9] | mW | 10% [A3] | — | REQ-PWR-001 |
| Crypto engines | Power (production) | 50 [A10] | mW | 0 | Device | REQ-PWR-001 |
| Embedded flash | Power (production) | 25 [A10] | mW | 0 | Device | REQ-PWR-001 |
| RISC-V core | Power (production) | 25 [A10] | mW | 0 | Device | REQ-PWR-001 |
| SRAM | Power (production) | 10 [A10] | mW | 0 | Device | REQ-PWR-001 |
| Peripherals and SPI pads | Power (production) | 15 [A10] | mW | 0 | Device | REQ-PWR-001 |
| Analog and always-on | Power (production) | 5 [A10] | mW | 0 | Device | REQ-PWR-001 |

### Latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Power-good to host reset release | Latency (production) | 2000 [A11] | ms | 10% [A3] | — | REQ-PERF-002 |
| RoT own verified boot | Latency (production) | 50 [A12] | ms | 0 | Power-good to host reset release | REQ-PERF-001 |
| Read and hash 32 MB host image | Latency (production) | 1350 [A13] | ms | 0 | Power-good to host reset release | REQ-PERF-002, REQ-IF-002, REQ-PERF-005 |
| Host image signature verify | Latency (production) | 20 [A14] | ms | 0 | Power-good to host reset release | REQ-PERF-002, REQ-NUM-001 |
| Supply ramp and release | Latency (production) | 10 [A14] | ms | 0 | Power-good to host reset release | REQ-PERF-002 |

## 4. Roll-up summary

Output of `budget_rollup.py --srs docs/requirements/srs.md --strict` (numbers carry the tags of the rows above):

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
LUTs (pilot) [LUTs]
  ✓ RoT on FPGA: allocated 140000 of 160000 available (budget 200000, margin 40000), headroom 20000
Latency (pilot) [ms]
  ✓ WL-09 boot flow: allocated 400 of 450 available (budget 500, margin 50), headroom 50
Area (production) [mm²]
  ✓ Die: allocated 8.85 of 9 available (budget 10, margin 1), headroom 0.15
Power (production) [mW]
  ✓ Device: allocated 130 of 135 available (budget 150, margin 15), headroom 5
Latency (production) [ms]
  ✓ Power-good to host reset release: allocated 1430 of 1800 available (budget 2000, margin 200), headroom 370
Result: PASS (0 errors, 0 warnings)
```

## 5. Change log

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS 0.2 | none |

## Sources

None; every leaf is a chief-architect estimate.

## Assumptions

- [A1] 40 nm-class process with embedded flash for analysis; partners choose the node.
- [A2] Pilot LUT cap of REQ-AREA-002.
- [A3] Margins: 20% of pilot LUTs for FPGA packing; 10% at every other root because every leaf is an estimate. Set by the chief-architect.
- [A4] Pilot LUT split from comparable open crypto cores; Low confidence.
- [A5] Pilot boot-flow cap of REQ-PERF-007.
- [A6] Pilot stage split at 50 MHz; Low confidence.
- [A7] Die cap of REQ-AREA-001.
- [A8] Area leaves from typical 40 nm-class embedded-flash, SRAM and logic densities; Low confidence until a partner's data.
- [A9] Active power cap of REQ-PWR-001.
- [A10] Power split at 100 MHz with engines active; Low confidence.
- [A11] Host release cap of REQ-PERF-002.
- [A12] RoT boot cap of REQ-PERF-001.
- [A13] 32 MB at 25 MB/s quad SPI is about 1342 ms, rounded up.
- [A14] Signature verify and release estimates with the big-number accelerator.
