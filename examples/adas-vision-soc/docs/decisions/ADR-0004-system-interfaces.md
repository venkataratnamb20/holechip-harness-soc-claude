# ADR-0004: System interfaces: one 4-lane CSI-2 camera in, Ethernet and CAN-FD out, LPDDR4X x32; byte-stream pilot link

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer; accepted by the example's product owner
- Stage: S3
- Related: REQ-IF-001 to REQ-IF-007, REQ-MEM-001, MR-006, MR-013

## Context

AVS-1 is a camera SoC, not a host accelerator: its "host" side is the vehicle network that receives the object list, and its input is one camera. The reference sensor class outputs 2048 × 1280 pixels on a 4-lane MIPI CSI-2 link [S1]; the TDA4VM receives CSI-2 at 2.5 Gbps per lane and uses a 32-bit LPDDR4 interface with inline ECC [S2]. The Tiny Tapeout GF180 tile offers 8 input, 8 output and 8 bidirectional pins [S3].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | One 4-lane CSI-2 in; 1 Gbit/s Ethernet (RGMII) and two CAN-FD out; LPDDR4/4X x32 | Single camera at 2.6 MP and 30 frames/s; both vehicle networks; one memory channel | No second camera | [S1][S2] |
| B | Two CSI-2 inputs; LPDDR4 x64 | Multi-camera headroom like the TDA4 parts | More pins, PHY area and power than the MVP needs | [S2] |
| C | Pilot with SPI host link | Fewer pins | Slower than the byte-wide parallel stream the tile pins allow | [S3] |

## Decision

Production: option A, matching the MVP's single camera and the MRD's CAN-FD and Ethernet need (MR-013). Pilot: a byte-wide input stream, a byte-wide output stream and handshake and error flags on the bidirectional pins (not option C), because the tile's 24 pins carry eight times SPI's single data bit per clock.

## Consequences

- Positive: smaller package and PHY area (supports MR-015); one LPDDR4X channel.
- Negative: no multi-camera upgrade path in this part (non-goal in the PRD).
- How to revisit: a Tier-1 requires a second camera on the same SoC.

## Sources

- [S1] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280, 4-lane MIPI CSI-2. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S2] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: CSI-2 4-lane RX at 2.5 Gbps per lane; LPDDR4 32-bit with inline ECC. https://www.ti.com/product/TDA4VM-Q1
- [S3] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14: 8 input, 8 output, 8 bidirectional pins. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
