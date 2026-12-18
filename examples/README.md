# Examples

Five projects made with the `soc` plugin. Each one is a minimum viable or scaled-down version of a product class on the market. Each passed G0, G1 and G2 and is scored against a market quality bar drawn from real datasheets. The results are in [evals/reports/phase1/examples-quality.md](../evals/reports/phase1/examples-quality.md).

Each project has also been taken through main stage 2 (architecture and plan) with `/soc:arch` and `/soc:uarch`. It has a state-of-the-art survey, a scored architecture selection, performance-model runs, a golden model, and the micro-architecture documents. Every G3 and G4 check passes (`npu-gate check G3` and `G4`). The gates themselves are recorded only when the user approves them. The Phase 2 results are in [evals/reports/phase2/report.md](../evals/reports/phase2/report.md).

| Example | Product | Settings | Quality score |
| --- | --- | --- | --- |
| [edge-llm-m2](edge-llm-m2/) | Edge LLM accelerator, M.2 2280 module | edge · sky130 TTSKY27a · tile estimate · Synopsys | 91.5 |
| [client-npu-ip](client-npu-ip/) | Licensable client PC NPU IP | client · sky130 TTSKY27a · tile fixed 4x2 · Cadence | 86.8 |
| [adas-vision-soc](adas-vision-soc/) | ADAS front-camera vision SoC | edge · gf180mcu TTGF27a · automotive on · Siemens | 89.2 |
| [secure-iot-mcu](secure-iot-mcu/) | Secure BLE/802.15.4 MCU with a tiny NPU | embedded · sky130 TTSKY27a · tile fixed 2x2 · Cadence | 94.1 |
| [smart-camera-soc](smart-camera-soc/) | Smart-camera vision SoC | edge · ihp-sg13g2 TTIHP27a · tile estimate · Synopsys | 92.3 |

## Layout of each example

```text
examples/<name>/
├── CLAUDE.md                         # project settings, ID prefix, rules
├── .npu/                             # state.json and gate records (written by the CLIs only)
├── .github/workflows/                # CI template; GitHub runs only the plugin repo's ci.yaml
├── config/toolchain.lock
├── docs/
│   ├── product-research/
│   │   ├── concept/                  # ideation, market sizing, workloads, NRE, business case, MRD
│   │   ├── competition/              # competitors, benchmarks, scorecard, competitive brief
│   │   └── requirements/             # PRD, SRS, PPA budget, power states, interfaces, target spec sheet
│   ├── architecture-and-plan/
│   │   ├── architecture/             # S4: survey, selection, workloads, roofline, design space, KPIs, numerics, ISA, spec, golden model
│   │   ├── micro-architecture/       # S5: micro-architecture, registers, clocks and CDC, power intent, block budget, DV, DFT, PD plans
│   │   └── allocation.md             # generated: requirements to blocks, KPIs and verification items
│   ├── program/risk-register.md
│   ├── decisions/                    # ADRs (pilot shuttle, tile fit, number formats, architecture selection …)
│   └── research/                     # research notes; sources/sources.toml pins every downloaded source
├── perf/                             # model.toml, arch.toml, kpis.toml and the run records in perf/runs/
├── model/                            # golden model (npu_golden), its tests and vectors
├── constraints/upf/top.upf           # power-intent draft
├── rtl/regs/                         # SystemRDL written from the register map
└── quality/                          # quality bar and review (Phase 1); phase2-findings.md (harness findings from stage 2)
    ├── quality-bar.toml              # market bar, written blind to the example
    ├── quality-review.md             # independent review: verdicts, rubric, source spot-checks
    ├── quality-score.json
    └── quality-score.md
```

## Versioning

Every document under `docs/product-research/`, and the risk register, starts with a document control table (`<PREFIX>-PR-<FILE>`, version, status, date, owner) and ends with a revision history. At each gate the documents are approved at the next major version and committed, and the gate is tagged `npu/<example>/G<n>`. Each gate record stores the document versions and the commit. After G2 the product-research documents are frozen; any change needs an ECO (`npu-state eco open`).

```bash
git tag --list 'npu/*'                                          # every gate of every example
git show npu/edge-llm-m2/G2 --stat                              # what was approved at G2
bin/npu-gate ci --project-dir examples/edge-llm-m2              # re-check validation and passed gates
python3 evals/score_quality.py examples/edge-llm-m2             # quality score
```

## How they were made

Each example was built by its own agent, which ran the plugin's commands as skills, researched the market on the web and never opened its quality bar. The init questions were answered with preset settings, recorded in each `CLAUDE.md`. The human-judgement items at G1 and G2 were answered by the agent as the example's product owner, and the gate records say so. The plugin defects the builds found are in [evals/reports/phase1/examples-findings.md](../evals/reports/phase1/examples-findings.md).
