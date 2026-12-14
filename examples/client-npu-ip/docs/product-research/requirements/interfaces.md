# Interfaces: client NPU IP (CN-4K)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-INTERFACES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Reads:** `docs/product-research/requirements/ppa-budget.md` (0.1) for widths and bandwidth [S1], `docs/product-research/requirements/srs.md` (0.2) for the IF rows [S2], ADR-0004 for the integration interface choice [S6].

## 1. Production interfaces

CN-4K connects to the licensee's SoC fabric only through standard AMBA interfaces; the licensee owns the memory controller, PHY and host CPU.

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Memory manager ports | Memory | AMBA AXI4 | 2 [S1] ports, each 256-bit [S1] data, 40-bit [A1] address, 8-bit [A1] ID, INCR bursts up to 256 [A1] beats | 1.0 [S1] GHz fabric clock; 64 [S1] GB/s combined | Weight streaming, activations, KV cache and descriptors to and from system memory | REQ-IF-001, REQ-MEM-003, REQ-MEM-004 |
| Control port | Host | AMBA AXI4-Lite | 32-bit [S2] data, 32-bit [A1] address | 1.0 [S1] GHz fabric clock | Host CPU reads and writes the register map and job doorbells | REQ-IF-002 |
| Interrupts | Host | — (level-sensitive wires) | 2 [S2] lines, one per context | — | Job completion and error per context | REQ-IF-003, REQ-SEC-002 |
| Power-state handshake | Clock | — (request and acknowledge pair) | 2 [A2] wires per power domain | — | SoC power controller requests D0-idle, Retention and Off; the core acknowledges | REQ-IF-004, REQ-PWR-005 |
| Core clock and reset | Clock | — | 1 [A2] clock, 1 [A2] asynchronous reset with synchronous release | 1.25 [S1] GHz | Core clock of REQ-CLK-001 | REQ-CLK-001 |
| Debug and counters | Debug | AMBA APB4 | 32-bit [A1] data | 1.0 [S1] GHz fabric clock or slower | Performance counters and trace readout | REQ-DBG-001 |

## 2. Pilot tile interfaces

The pilot uses only the Tiny Tapeout project pins: 8 input-only, 8 output-only and 8 bidirectional [S3], plus the clock and reset the shuttle provides.

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Operand stream in | IO | — (custom, valid-strobe) | 8 [S3] input pins | 50 [S4] MHz, one byte per cycle | Weights and activations streamed into the array | REQ-IF-005, REQ-IF-006, REQ-MEM-005 |
| SPI control and read-back | Host | SPI mode 0 | 4 [A3] bidirectional pins (SCK, CS, MOSI, MISO) | up to 12.5 [A3] MHz | Commands, configuration and register or accumulator read-back | REQ-IF-006, REQ-DBG-002 |
| Result stream out | IO | — (custom, valid-strobe) | 8 [S3] output pins | 50 [S4] MHz | Requantised outputs and status | REQ-IF-005 |
| Handshake and status | IO | — | 4 [A3] bidirectional pins | — | Stream valid, ready, busy and error flags | REQ-IF-005 |
| Clock and reset | Clock | — (Tiny Tapeout harness) | 1 [S3] clock, 1 [S3] reset | 50 [S4] MHz | Pilot clock of REQ-CLK-002 | REQ-CLK-002 |

### Pin map

| Pins | Use |
| --- | --- |
| `ui_in[7:0]` | Operand stream in |
| `uo_out[7:0]` | Result stream out |
| `uio[3:0]` | SPI: SCK, CS, MOSI, MISO |
| `uio[7:4]` | Stream valid, ready, busy, error |

All 24 [S3] pins are used; none is left for growth, which matches the fixed 4x2 fit plan (ADR-0001).

## 3. Electrical and timing notes

- Production: the licensee closes timing between the core and its fabric; the AXI ports are registered at the boundary so the core can sit in its own clock domain with licensee-supplied synchronisers (REQ-PROC-003 covers CDC cleanliness).
- Bandwidth check: the 64 [S1] GB/s port budget holds 40 [S1] GB/s of weight streaming, enough for WL-01's 22.8 [S5] GB/s and WL-05's 24 [S5] GB/s.
- Pilot: the stream port carries 50 [S4] MB/s at one byte per cycle; SPI at 12.5 [A3] MHz is a quarter of the core clock, so the microcontroller on the dev kit can drive it.

## 4. Open items

- OI-01: the 40-bit address width suits current client SoCs; confirm with the first licensee before G3 (owner requirements-engineer).
- OI-02: whether licensees want AXI5 or CHI ports for coherent access is open; the MVP ships AXI4 only (ADR-0004).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: DRAM bandwidth root 64 GB/s from two 256-bit ports at 1.0 GHz, 40 GB/s weight-streaming share; core clock 1.25 GHz.
- [S2] Project file `docs/product-research/requirements/srs.md`, version 0.2: REQ-IF-002 32-bit AXI4-Lite; REQ-IF-003 two interrupt lines.
- [S3] Tiny Tapeout, FAQ, retrieved 2026-12-14: 24 general-purpose IO pins, 8 input-only, 8 output-only and 8 bidirectional; the shuttle supplies clock and reset. https://tinytapeout.com/faq/
- [S4] Tiny Tapeout, `ttsky-verilog-template` `src/config.json`, retrieved 2026-12-14: `CLOCK_PERIOD` 20 ns, 50 MHz. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json
- [S5] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 needs about 22.8 GB/s and WL-05 about 24 GB/s of weight reads.
- [S6] Project file `docs/decisions/ADR-0004-integration-interface.md`: AMBA AXI4 managers and AXI4-Lite control for the IP.

## Assumptions

- [A1] Bus parameters chosen by the requirements engineer for client SoC fabrics: 40-bit physical addresses, 8-bit AXI IDs, bursts up to 256 beats, 32-bit control and APB data.
- [A2] One clock, one reset and one request and acknowledge pair per power domain, the minimum a power controller needs.
- [A3] Pilot bidirectional pins split four for SPI and four for stream handshakes; SPI at a quarter of the 50 MHz clock (12.5 MHz).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: six production interfaces and five pilot interfaces with the pin map, from the PPA budget and SRS |
| 1.0 | 2026-12-14 | example product owner | Approved for G2 (auto) |
