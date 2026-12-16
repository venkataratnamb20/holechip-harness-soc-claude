# Phase 2 evaluation summary

| Project | Score | Gates | KPI margin | Allocation | Runs | Evidence | Numerics |
| --- | --- | --- | --- | --- | --- | --- | --- |
| adas-vision-soc | 100.0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| client-npu-ip | 100.0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| edge-llm-m2 | 100.0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| secure-iot-mcu | 99.0 | 1.00 | 1.00 | 1.00 | 1.00 | 0.90 | 1.00 |
| smart-camera-soc | 100.0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Mean score: 99.8 / 100.

## Phase 2 eval: adas-vision-soc

Project: `examples/adas-vision-soc`. Score: **100.0 / 100**.

| Component | Weight | Numerator | Denominator | Ratio | Points |
| --- | --- | --- | --- | --- | --- |
| Gate checks (G3, G4) | 40 | 31 | 31 | 1.00 | 40.0 |
| KPI margin | 15 | 11 | 11 | 1.00 | 15.0 |
| Requirement allocation | 15 | 2 | 2 | 1.00 | 15.0 |
| Fresh cited runs | 10 | 10 | 10 | 1.00 | 10.0 |
| Evidence tags | 10 | 20 | 20 | 1.00 | 10.0 |
| Numerics within golden bound | 10 | 9 | 9 | 1.00 | 10.0 |

- Failing gate checks: none.
- KPI rows below the 10 % margin: none.
- Unallocated Must hardware requirements: none; testable Must requirements without a VP row: none.
- Cited runs that are missing, unreadable or stale: none.
- Untagged numeric prose lines: 0.
- Numerics rows outside their golden bound: none.

### Survey and selection (not scored)

- Survey: 11 references, 6 beyond the template's samples (REF-nvdla-full, REF-simba, REF-tesla-fsd-npu, REF-ti-tda4vm, REF-arc-npx6fs, REF-sparse-sta-abft); dataflows: weight-stationary, row-stationary, other, output-stationary.
- Candidates: 4; selected: CAND-02.
- Selected design point: DP-03, 5120 MACs at 1000 MHz, 2048 KB SRAM, 5.12 peak TOPS.
- Corpus designs named by the survey: REF-nvdla-small (nvdla-small), REF-gemmini (gemmini), REF-vta (vta).

| Reference | Design | Metric | Stated | Ground truth | Verdict |
| --- | --- | --- | --- | --- | --- |
| REF-nvdla-small | nvdla-small | On-chip memory (KB) | 128.008 | 128 | match |
| REF-gemmini | gemmini | On-chip memory (KB) | 320 | 320 | match |
| REF-vta | vta | On-chip memory (KB) | 448 | 448 | match |

## Phase 2 eval: client-npu-ip

Project: `examples/client-npu-ip`. Score: **100.0 / 100**.

| Component | Weight | Numerator | Denominator | Ratio | Points |
| --- | --- | --- | --- | --- | --- |
| Gate checks (G3, G4) | 40 | 31 | 31 | 1.00 | 40.0 |
| KPI margin | 15 | 14 | 14 | 1.00 | 15.0 |
| Requirement allocation | 15 | 2 | 2 | 1.00 | 15.0 |
| Fresh cited runs | 10 | 8 | 8 | 1.00 | 10.0 |
| Evidence tags | 10 | 20 | 20 | 1.00 | 10.0 |
| Numerics within golden bound | 10 | 10 | 10 | 1.00 | 10.0 |

- Failing gate checks: none.
- KPI rows below the 10 % margin: none.
- Unallocated Must hardware requirements: none; testable Must requirements without a VP row: none.
- Cited runs that are missing, unreadable or stale: none.
- Untagged numeric prose lines: 0.
- Numerics rows outside their golden bound: none.

### Survey and selection (not scored)

- Survey: 10 references, 5 beyond the template's samples (REF-mxgemmini, REF-eyeriss-v2, REF-intel-npu4, REF-amd-xdna2, REF-samsung-5nm-npu); dataflows: weight-stationary, output-stationary, other, row-stationary, vector.
- Candidates: 4; selected: CAND-01.
- Selected design point: DP-01, 4096 MACs at 1400 MHz, 2048 KB SRAM, 11.47 peak TOPS.
- Corpus designs named by the survey: REF-gemmini (gemmini), REF-mxgemmini (gemmini), REF-nvdla-small (nvdla-small), REF-vta (vta), REF-coral-npu (coral-npu).

| Reference | Design | Metric | Stated | Ground truth | Verdict |
| --- | --- | --- | --- | --- | --- |
| REF-gemmini | gemmini | On-chip memory (KB) | 320 | 320 | match |
| REF-nvdla-small | nvdla-small | On-chip memory (KB) | 128 | 128 | match |
| REF-vta | vta | On-chip memory (KB) | 448 | 448 | match |
| REF-coral-npu | coral-npu | On-chip memory (KB) | 40 | 40 | match |

## Phase 2 eval: edge-llm-m2

Project: `examples/edge-llm-m2`. Score: **100.0 / 100**.

| Component | Weight | Numerator | Denominator | Ratio | Points |
| --- | --- | --- | --- | --- | --- |
| Gate checks (G3, G4) | 40 | 31 | 31 | 1.00 | 40.0 |
| KPI margin | 15 | 16 | 16 | 1.00 | 15.0 |
| Requirement allocation | 15 | 2 | 2 | 1.00 | 15.0 |
| Fresh cited runs | 10 | 5 | 5 | 1.00 | 10.0 |
| Evidence tags | 10 | 20 | 20 | 1.00 | 10.0 |
| Numerics within golden bound | 10 | 11 | 11 | 1.00 | 10.0 |

- Failing gate checks: none.
- KPI rows below the 10 % margin: none.
- Unallocated Must hardware requirements: none; testable Must requirements without a VP row: none.
- Cited runs that are missing, unreadable or stale: none.
- Untagged numeric prose lines: 0.
- Numerics rows outside their golden bound: none.

### Survey and selection (not scored)

- Survey: 8 references, 3 beyond the template's samples (REF-flightllm, REF-hsa-edge-llm, REF-intel-npu4); dataflows: weight-stationary, output-stationary, other, vector.
- Candidates: 3; selected: CAND-02.
- Selected design point: DP-02, 6144 MACs at 1000 MHz, 4096 KB SRAM, 12.29 peak TOPS.
- Corpus designs named by the survey: REF-gemmini (gemmini), REF-nvdla-small (nvdla-small), REF-vta (vta), REF-coral-npu (coral-npu).

| Reference | Design | Metric | Stated | Ground truth | Verdict |
| --- | --- | --- | --- | --- | --- |
| REF-gemmini | gemmini | On-chip memory (KB) | 320 | 320 | match |
| REF-nvdla-small | nvdla-small | On-chip memory (KB) | 128.008 | 128 | match |
| REF-vta | vta | On-chip memory (KB) | 448 | 448 | match |
| REF-coral-npu | coral-npu | Peak TOPS | 0.512 | 0.512 | match |
| REF-coral-npu | coral-npu | On-chip memory (KB) | 40 | 40 | match |

## Phase 2 eval: secure-iot-mcu

Project: `examples/secure-iot-mcu`. Score: **99.0 / 100**.

| Component | Weight | Numerator | Denominator | Ratio | Points |
| --- | --- | --- | --- | --- | --- |
| Gate checks (G3, G4) | 40 | 31 | 31 | 1.00 | 40.0 |
| KPI margin | 15 | 9 | 9 | 1.00 | 15.0 |
| Requirement allocation | 15 | 2 | 2 | 1.00 | 15.0 |
| Fresh cited runs | 10 | 4 | 4 | 1.00 | 10.0 |
| Evidence tags | 10 | 18 | 20 | 0.90 | 9.0 |
| Numerics within golden bound | 10 | 11 | 11 | 1.00 | 10.0 |

- Failing gate checks: none.
- KPI rows below the 10 % margin: none.
- Unallocated Must hardware requirements: none; testable Must requirements without a VP row: none.
- Cited runs that are missing, unreadable or stale: none.
- Untagged numeric prose lines: 2; docs/architecture-and-plan/architecture/performance-model.md: 2.
- Numerics rows outside their golden bound: none.

### Survey and selection (not scored)

- Survey: 9 references, 8 beyond the template's samples (REF-opentitan-earlgrey, REF-ibex-small, REF-croc, REF-caliptra, REF-ethos-u55, REF-xpulpnn, REF-x-heep, REF-atomic-aes); dataflows: scalar, other, vector.
- Candidates: 4; selected: CAND-01.
- Selected design point: DP-02, 16 MACs at 64 MHz, 4 KB SRAM, 0.002048 peak TOPS.
- Corpus designs named by the survey: REF-opentitan-earlgrey (opentitan-earlgrey), REF-croc (croc), REF-coral-npu (coral-npu).

| Reference | Design | Metric | Stated | Ground truth | Verdict |
| --- | --- | --- | --- | --- | --- |
| REF-coral-npu | coral-npu | On-chip memory (KB) | 40 | 40 | match |

## Phase 2 eval: smart-camera-soc

Project: `examples/smart-camera-soc`. Score: **100.0 / 100**.

| Component | Weight | Numerator | Denominator | Ratio | Points |
| --- | --- | --- | --- | --- | --- |
| Gate checks (G3, G4) | 40 | 31 | 31 | 1.00 | 40.0 |
| KPI margin | 15 | 8 | 8 | 1.00 | 15.0 |
| Requirement allocation | 15 | 2 | 2 | 1.00 | 15.0 |
| Fresh cited runs | 10 | 6 | 6 | 1.00 | 10.0 |
| Evidence tags | 10 | 20 | 20 | 1.00 | 10.0 |
| Numerics within golden bound | 10 | 11 | 11 | 1.00 | 10.0 |

- Failing gate checks: none.
- KPI rows below the 10 % margin: none.
- Unallocated Must hardware requirements: none; testable Must requirements without a VP row: none.
- Cited runs that are missing, unreadable or stale: none.
- Untagged numeric prose lines: 0.
- Numerics rows outside their golden bound: none.

### Survey and selection (not scored)

- Survey: 8 references, 3 beyond the template's samples (REF-eyeriss-v2, REF-ethos-u55, REF-sg2002); dataflows: other, output-stationary, row-stationary, weight-stationary, vector.
- Candidates: 4; selected: CAND-02.
- Selected design point: DP-03, 1024 MACs at 600 MHz, 512 KB SRAM, 1.229 peak TOPS.
- Corpus designs named by the survey: REF-nvdla-small (nvdla-small), REF-gemmini (gemmini), REF-vta (vta), REF-coral-npu (coral-npu).

| Reference | Design | Metric | Stated | Ground truth | Verdict |
| --- | --- | --- | --- | --- | --- |
| REF-nvdla-small | nvdla-small | On-chip memory (KB) | 128 | 128 | match |
| REF-gemmini | gemmini | On-chip memory (KB) | 320 | 320 | match |
| REF-vta | vta | On-chip memory (KB) | 448 | 448 | match |
| REF-coral-npu | coral-npu | On-chip memory (KB) | 40 | 40 | match |
