# Power states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | Prefill or decode running | 2.5 | W | — | — | — | REQ-PWR-001 |
| Idle | Clocks gated, SRAM powered | 0.3 | W | 10 µs | 10 µs | Host doorbell | REQ-PWR-001 |
| Retention | Core power-gated, SRAM in retention | 10 | mW | 1 ms | 2 ms | PCIe wake, GPIO | REQ-PWR-002 |
| Off | All rails off | 0 | mW | — | 50 ms | Host power-on | REQ-PWR-002 |

Latencies are planning values [A1].

## Assumptions

- [A1] Latencies assumed from common power-gating practice; the S5 UPF work confirms them.
