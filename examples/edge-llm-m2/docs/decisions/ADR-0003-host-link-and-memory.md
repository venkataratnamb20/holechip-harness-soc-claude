# ADR-0003: PCIe Gen3 x4 host link and 4 GB of 64-bit LPDDR4X

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer; accepted by the example's product owner
- Stage: S3
- Related: REQ-IF-001, REQ-IF-003, REQ-MEM-001, REQ-MEM-002, MR-001, MR-006

## Context

The module must fit an M.2 2280 Key M slot (MR-006) and decode a 3B model at 8 tokens/s or more (MR-001). The LLM-capable M.2 references use PCIe Gen3 x4 (Hailo-10H, Metis, DX-M1) and 4 to 16 GB of LPDDR4, LPDDR4X or LPDDR5 [S1][S2][S3]. Decode speed is set by DRAM bandwidth [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | PCIe Gen3 x4; 4 GB LPDDR4X, 64-bit at 4266 MT/s (34.1 GB/s) | Same host link as the references; decode bound about 14 tokens/s on 3B | Two DRAM packages and a wider PHY | [S1][S4][A1] |
| B | PCIe Gen3 x4; 4 GB LPDDR4X, 32-bit (17.1 GB/s) | One DRAM package, smaller PHY | Decode bound about 7 tokens/s on 3B, below the 8 tokens/s target | [S4][A1] |
| C | PCIe Gen4 x4; 8 GB LPDDR5 | More headroom, larger models | More cost and power than an MVP needs; Gen4 adds PHY cost | [S5] |

## Decision

We choose option A, because option B cannot meet WL-01 and option C exceeds the declared MVP scale; PCIe Gen3 x4 matches the references and an M.2 slot.

## Consequences

- Positive: meets the decode target with margin; the host link is the standard of the class.
- Negative and accepted trade-offs: 4 GB caps the model size at the 3B class; the module needs room for two DRAM packages, so the 2242 length is dropped.
- Follow-ups: REQ-IF-001, REQ-IF-003, REQ-MEM-001 to REQ-MEM-003; RISK-010 (DRAM price).
- How to revisit: LPDDR5 pricing at parity with LPDDR4X, or a buyer need for 7-8B models.

## Assumptions

- [A1] Arithmetic: 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s; × 32 bits ÷ 8 = 17.1 GB/s; divided by 2.435 GB per token for Llama 3.2 3B at 4-bit.

## Sources

- [S1] Hailo, Hailo-10H M.2 module page, read 2026-12-14: PCIe Gen3 x4; 4 or 8 GB LPDDR4/4X. https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/
- [S2] Axelera AI, Metis M.2 datasheet issue 9, 2025-07-25: PCIe Gen3 x4; 1 GB LPDDR4X. https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf
- [S3] DigiKey, DEEPX DX-M1 M.2 module, 2025-10-17: PCIe Gen3 x4; 4 GB LPDDR5. https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module
- [S4] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023: 4266 Mb/s per pin; x32 per die. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S5] NXP, Ara240 fact sheet: PCIe Gen4 x4, up to 16 GB LPDDR4. https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
