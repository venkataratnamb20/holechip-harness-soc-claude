# Claims hygiene for competitor specs

Reference for the `datasheet-mining` skill (and for `benchmark-normalization`). Written 2026-12-13. Worked examples use figures checked against the cited vendor pages on that date; they are examples, not current data for your project.

## 1. Compute: peak, dense, precision

| Claim on the page | What it means | What goes in the row |
| --- | --- | --- |
| "N TOPS (INT8)" | Dense peak at INT8, unless the page says sparse | Peak TOPS `N`, Precision `INT8` |
| "40\|20 TOPS (INT4\|8)" | Two peaks for two precisions | Peak TOPS `20`, Precision `INT8; INT4 (40)` (INT8 first as the comparison basis) |
| "N TOPS" with no precision | Not comparable | Peak TOPS `N`, Precision `n/a`; lint warns; Confidence at most Medium |
| "N sparse TOPS", "with sparsity" | Counts skipped zero operations | Dense figure if stated, else Peak TOPS `n/a` and the claim in Precision as text |
| "N eTOPS", "equivalent TOPS", "effective TOPS" | Vendor-defined equivalence, not an operation count | Peak TOPS `n/a`; Precision `not stated; vendor quotes N eTOPS` |
| "Platform TOPS", "total AI TOPS" | CPU + GPU + NPU summed | NPU-only figure, or `n/a` |
| "Up to N TOPS" (IP) | Largest configuration | `N`, with the configuration in parentheses in Product (`Neo NPU (32K MACs)`); the ID omits it or adds a short suffix (see `finding-competitors.md` §4) |
| MACs and clock only | Peak can be derived | `competitors.py tops --macs M --clock-ghz F` = M × 2 × F ÷ 1000 TOPS, tagged `[A#]` |

Peak TOPS is a ceiling. Sustained or achieved throughput on a model belongs in `benchmarks.md`, where utilisation = achieved ÷ peak is computed.

## 2. Power and efficiency

| Wording | Basis | Write |
| --- | --- | --- |
| "typical", "typ" | Vendor-chosen workload, usually unstated | `2.5 typ` |
| "max", "TDP" | Thermal or electrical limit | `45 TDP` |
| Module or board power | Includes DRAM, regulators | `6 board` and say so in Gaps and conflicts |
| MLPerf power | Average AC wall power of the whole system during the run [S1] | Not a chip figure; use it in `benchmarks.md` only |

- TOPS/W stated by the vendor: copy it with the row's Source.
- TOPS/W derived as Peak ÷ Power: tag `[A#]`; when Power is `typ`, say the result is optimistic, because peak compute and typical power are not measured together.
- Never mix precisions: INT4 peak ÷ power is not INT8 TOPS/W.

## 3. Memory and interfaces

- Separate on-chip SRAM from external DRAM: `8 MB SRAM; LPDDR5 128-bit`.
- Capacity: decimal GB as the vendor writes it; say "on module" when the DRAM sits on the module, not the chip.
- Bandwidth in GB/s (decimal). If only the interface and data rate are given, derive bandwidth = bus width (bits) ÷ 8 × data rate (MT/s) ÷ 1000 GB/s and tag it `[A#]`.
- Interfaces: standard, generation and lanes (`PCIe Gen4 x4`), plus form factor (`M.2 Key M`).

## 4. Units

| Quantity | Unit in the table | Convert with |
| --- | --- | --- |
| Compute | TOPS (10^12 operations per second, 1 MAC = 2 operations) | `competitors.py tops` |
| Power | W | `competitors.py watts VALUE mW` |
| Memory capacity | GB or MB as stated | — |
| Bandwidth | GB/s | `normalize.py convert` in the benchmark-normalization skill |
| Process | foundry name and node as stated | — |

## 5. Worked examples (checked 2026-12-13)

**Hailo-10H.** The product page states "40|20 TOPS (INT4|8)" and 2.5 W typical [S2]; the M.2 module page adds 4 or 8 GB LPDDR4/4X on the module and PCIe Gen3 x4 [S3]. Row: Peak TOPS `20`, Precision `INT8; INT4 (40)`, Power `2.5 typ`, TOPS/W `8.0 [A1]` with A1 = 20 ÷ 2.5 from typical power, Confidence Medium (vendor pages without conditions).

**NXP Ara240.** The fact sheet states "up to 40 eTOPS", defined only as "equivalent TOPS", and 6.5 W typical [S4]. Row: Peak TOPS `n/a`, Precision `not stated; vendor quotes 40 eTOPS`, Power `6.5 typ`, TOPS/W `n/a`, Confidence Medium. Do not compute 40 ÷ 6.5: eTOPS is not an operation count.

## Sources

- [S1] MLCommons, "MLPerf Inference: Edge" results page, power section, https://mlcommons.org/benchmarks/inference-edge/ (accessed 2026-12-13)
- [S2] Hailo, "Hailo-10H AI accelerator" product page, https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/ (accessed 2026-12-13)
- [S3] Hailo, "Hailo-10H M.2 generative AI acceleration module" product page, https://hailo.ai/products/ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/ (accessed 2026-12-13)
- [S4] NXP, "Ara240 discrete NPU" fact sheet, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-13)
