# Interfaces: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-INTERFACES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Budget file:** `ppa-budget.md` version 1.0 (DRAM bandwidth and capacity trees); **decisions:** ADR-0003 (host link and memory), ADR-0004 (pilot tile).

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Host link | Serial, endpoint | PCI Express Gen3 | x4, trains at x2 and x1 | 8 Gb/s per lane [S1]; up to about 3.9 GB/s per direction at x4 [S2][A1] | Commands, model download, prompts, tokens and frames | REQ-IF-001 |
| Module connector | Edge connector | M.2 2280 Key M | 22 mm x 80 mm card [S3] | 3.3 V supply, at most 1.6 A average [S4] | Mechanical, PCIe and power | REQ-IF-002, REQ-PKG-001, REQ-PWR-007 |
| DRAM | Parallel, memory controller | LPDDR4X (JEDEC) | 64 bits as two 32-bit channel pairs, 4 GB [S4] | 4266 MT/s [S5]; 34.1 GB/s peak [S6] | Weights, KV cache, activations spill, firmware | REQ-IF-003, REQ-MEM-001, REQ-MEM-002 |
| Debug | Serial, test access | IEEE 1149.1 JTAG | 4 signals plus reset on test pads [A2] | 10 MHz [A2] | Bring-up, boundary scan, failure analysis | REQ-IF-004, REQ-DBG-001 |
| Root key | One-time-programmable memory | Internal | 256-bit public-key hash [A3] | Read at boot | Signed-firmware verification | REQ-SEC-002 |
| Temperature sensor | On-die sensor | Internal | 1 sensor [A2] | Sampled at least every 10 ms [A2] | Throttling to keep the junction at or below 105 °C | REQ-REL-002 |

## 2. Pilot tile interfaces (Tiny Tapeout)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Command inputs | Parallel input | Tiny Tapeout project pins `ui` | 8 inputs [S7] | One word per clock at 20 MHz [S4] | Opcode, address and control | REQ-IF-005 |
| Data port | Parallel bidirectional | Tiny Tapeout project pins `uio` | 8 bidirectional [S7] | One 8-bit word per clock at 20 MHz [S4] | Weight and activation streaming in; register read-back out | REQ-IF-005, REQ-IF-006 |
| Result outputs | Parallel output | Tiny Tapeout project pins `uo` | 8 outputs [S7] | One word per clock at 20 MHz [S4] | Results, status and read-back | REQ-IF-005, REQ-DBG-002 |
| Clock and reset | Control | Tiny Tapeout `clk`, `rst_n` | 2 signals [S7] | 20 MHz or more [S4] | Pilot clock and synchronous reset | REQ-IF-005, REQ-CLK-002 |

### Pin map

| Pin | Direction | Function |
| --- | --- | --- |
| `ui[3:0]` | in | Opcode: load weights, load activations, run layer, read back, status |
| `ui[7:4]` | in | Address or count nibble, sent over several clocks |
| `uio[7:0]` | in or out | 8-bit data: weights and activations in; read-back words out when the read-back opcode is active |
| `uo[7:0]` | out | Result bytes, then a status byte (busy, done, error) |
| `clk` | in | Pilot clock |
| `rst_n` | in | Active-low reset |

## 3. Electrical and timing notes

- PCIe: at 8 Gb/s per lane with 128b/130b encoding, x4 carries about 3.94 GB/s per direction [S1][A1]; the Metis M.2 states up to 4 GB/s for the same link [S2]. The 2.435 GB 3B model loads in about 0.76 s at about 3.2 GB/s effective throughput (Off exit latency in the budget) [S4].
- DRAM: weight streaming needs 19.5 GB/s of the 34.1 GB/s peak at 8 tokens/s; the budget reserves 25% for refresh and turnaround [S4].
- Pilot: weights for WL-18 (about 2,048 4-bit weights, 1,024 bytes) stream in about 1,024 clocks, about 51 µs at 20 MHz, per layer pass [A4].

## 4. Open items

- PCIe controller and PHY and LPDDR4X controller and PHY vendors are chosen on the deferred track (NRE model); S4 confirms their area and power (RISK-015).
- The M.2 slot's current limit is not cited from the PCI-SIG specification in this version; the 1.6 A average comes from the 5 W power cap (REQ-PWR-007).

## Sources

- [S1] Hailo, Hailo-8 M.2 module page, read 2026-12-14: "PCIe Gen-3.0, 4 lanes (up to 32 Gbs)", which is 8 Gb/s per lane. https://hailo.ai/products/ai-accelerators/hailo-8-m2-ai-acceleration-module/
- [S2] Axelera AI, Metis M.2 datasheet issue 9, 2025-07-25, read 2026-12-14: "PCIe Gen. 3.0, 4-lanes", "Up to 4 GB/s"; M.2 2280 M-key. https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf
- [S3] DFRobot, DX-M1 AI Accelerator wiki, read 2026-12-14: M.2 M-Key 2280, 22 mm x 80 mm x 4.1 mm. https://wiki.dfrobot.com/SKU_DFR1252_DX-M1%20AI%20Accelerator
- [S4] Project files `docs/product-research/requirements/srs.md` and `ppa-budget.md`, version 1.0 (approved for G2): REQ-PWR-007 (1.6 A), REQ-MEM-001 (4 GB), REQ-CLK-002 (20 MHz), DRAM bandwidth tree (19.5 GB/s of 34.1 GB/s, 25% reserve), Off exit latency (761 ms model reload at about 3.2 GB/s).
- [S5] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin; x32 per die as 2 channels x 16. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S6] Project file `docs/decisions/ADR-0003-host-link-and-memory.md`: 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s.
- [S7] Tiny Tapeout ttsky-verilog-template `info.yaml`, read 2026-12-14: eight `ui`, eight `uo` and eight `uio` pins per project. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml

## Assumptions

- [A1] Arithmetic: 8 Gb/s × 128 ÷ 130 × 4 lanes ÷ 8 ≈ 3.94 GB/s per direction; 128b/130b is the Gen3 line code (stated from general knowledge, not from a page read in this run).
- [A2] Debug and sensor choices of the requirements engineer: JTAG at 10 MHz on test pads; one junction sensor sampled at least every 10 ms.
- [A3] 256-bit hash of the firmware public key (SHA-256), the size the signed-boot scheme in REQ-SEC-001 needs.
- [A4] Arithmetic: 2,048 weights × 4 bits ÷ 8 = 1,024 bytes at one byte per clock; 1,024 ÷ 20 MHz ≈ 51 µs.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: six production interfaces, four pilot interfaces with a pin map, timing notes |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
