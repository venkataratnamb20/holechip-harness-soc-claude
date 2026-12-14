# Interfaces

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-INTERFACES | 1.0 | Approved | 2026-12-14 | chief-architect |

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Host link | Serial | PCIe Gen3 | x4 | 8 GT/s per lane | Commands and data from the host | REQ-IF-001 |
| External memory | Parallel | LPDDR4X | 64-bit | 4266 MT/s | Weights and KV cache | REQ-MEM-002 |
| Debug | Serial | IEEE 1149.1 JTAG | 1 | 10 MHz | Bring-up and scan access | REQ-DBG-001 |

The LPDDR4X rate gives 34 GB/s on a 64-bit bus [A1].

## Assumptions

- [A1] 4266 MT/s × 8 bytes per transfer; derived, not measured.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | chief-architect | First draft |
| 1.0 | 2026-12-14 | chief-architect | Approved for G2 |
