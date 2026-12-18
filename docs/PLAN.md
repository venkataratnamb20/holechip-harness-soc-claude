# NLP NPU chip design plugin: harness plan

Dec 13, 2026 · @Venkata Ratnam Bhumireddy

## Summary

The plugin (working name `holes-plugin-nlp-npu-silicon`) runs an NLP inference NPU from idea to silicon in seven main stages: product research, architecture and plan, design, layout and PnR, test and verification, release with GDS, and post-silicon validation. The main stages group all 17 original sub-stages (S0 to S16) and 13 gate reviews (G0 to G12). Every stage runs on open-source tools; commercial production is a deferred track that keeps its place in the plan. Each stage is one slash command, each team role is one subagent, and each repeatable engineering task is one skill. Hooks enforce the gates, and MCP servers connect the EDA tools, trackers and document sources.

The design principles are:

- **Gate-driven.** A stage can't start until the previous gate passes. After a freeze, hooks block edits to frozen artifacts unless there is an ECO ticket.
- **Traceable.** Every requirement carries an ID in the style of ISO/IEC/IEEE 29148. That ID is traced through the architecture, RTL, tests, coverage and silicon results.
- **Proven by bits.** A Python golden model is the reference. RTL, gate-level netlist and silicon must all match it, bit for bit.
- **Open-source first, commercial later.** Every main stage runs on open tools (Verilator, cocotb, Yosys, LibreLane/OpenROAD, KLayout) and an open PDK. Commercial tools, a commercial PDK, qualification and volume production wait in a deferred track.
- **Human in the loop where it counts.** Each gate runs in one of three modes: auto, review or approve. Tapeout always needs approve, and so will production release when the deferred track starts.
- **Claude Code only.** S0 sets up the harness and dev environment for Claude Code alone, not for other agent tools.

The plan reads top-down:

1. Target chip, stage map, and the seven main stages with their open-source tools
2. Teams and roles
3. Stage-by-stage plan
4. Harness architecture and component lists
5. Build roadmap, risks and sources

## Target chip envelope

The production target is an edge or client NPU for on-device language models with 1 to 8 billion parameters, plus speech and translation. The first silicon is a pilot tile of the same architecture on an open PDK, which proves the flow before the deferred commercial production. A datacenter profile can be switched on in `config/flow.yaml`. Edge and client parts sit at 20 to 85 TOPS today. Of the NPUs in the attached and linked references, only Coral NPU names transformers as a target, and none documents hardware for softmax or normalisation. That gap is the room to differentiate.

| Product | Segment | Peak compute | Power / efficiency | Memory | Precisions | LLM claim |
| --- | --- | --- | --- | --- | --- | --- |
| [Arm Ethos-N78](https://developer.arm.com/ethos) (attached brief) | IP | 1–10 TOPS, 512–4096 MACs/cycle | up to 5 TOPS/W | 384 KB–4 MB SRAM, AXI4 128-bit | INT8, INT16 | none; CNN and RNN only |
| [Intel Core Ultra 200S NPU](https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/) (attached datasheet) | Client | 4 TOPS INT8 per tile at 1 GHz, 2 tiles | not stated | 2 MB SRAM per tile | INT8, FP16 | none; CNN, LSTM, LRN listed |
| [Coral NPU](https://developers.google.com/coral/guides/hardware/datasheet) | IP | 256 MACs/cycle | not stated | 8 KB ITCM, 32 KB DTCM | INT8, INT16, FP16, BF16, FP32 | transformers listed as a target |
| [Hailo-10H](https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/) | Edge module | 20 TOPS INT8, 40 TOPS INT4 | 2.5 W typical | LPDDR4/4X, 4–8 GB | INT4, INT8 | 2B models above 10 tokens/s, first token under 1 s |
| [NXP Ara240](https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf) | Edge module | 40 eTOPS | 6.5 W typical | up to 16 GB LPDDR4 | not stated | Llama2-7B at 14 tokens/s |
| [Intel Panther Lake NPU 5](https://www.jonpeddie.com/techwatch/intel-npu5-in-panther-lake/) | Client | up to 50 TOPS | not stated | shared LPDDR5x | adds native FP8 | not stated |
| [AMD Ryzen AI 400 (XDNA 2)](https://www.tomshardware.com/pc-components/cpus/amds-ryzen-ai-400-series-includes-the-first-copilot-desktop-cpu-team-red-refreshes-zen-5-apus-and-strix-halo) | Client | up to 60 TOPS | up to 2× XDNA 1 efficiency | LPDDR5X up to 8533 MT/s | INT8, Block FP16 | not stated |
| [Qualcomm Snapdragon X2 Elite](https://www.qualcomm.com/laptops/products/snapdragon-x2-elite) | Client | 80–85 TOPS | not stated | LPDDR5x, 152–228 GB/s | not stated | not stated |
| [Cadence Neo NPU](https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html) | IP | up to 80 TOPS, 256–32K MACs | not stated | 16 KB–32 MB local buffer | INT4/8/16, FP16, BF16 | LLM support claimed, no figures |
| [d-Matrix Corsair](https://www.servethehome.com/d-matrix-corsair-in-memory-computing-for-ai-inference-at-hot-chips-2025/) | Datacenter reference | not stated | 38 TOPS/W, about 275 W | 2 GB SRAM + 256 GB LPDDR5X | block FP, INT8, INT4 | Llama3-70B at about 2 ms per output token |

The strawman below is the starting point for S3. Each line becomes a `REQ-*` entry with a number set from the S2 scorecard:

- **Compute:** 40–60 INT8 TOPS class, matching the client NPUs above, with INT4 weights doubling effective throughput.
- **Numerics:** INT4 and INT8 weights; INT8, FP8 and FP16 activations; OCP MX formats as an option.
- **Non-GEMM engines:** softmax, LayerNorm/RMSNorm, GELU/SiLU and RoPE in hardware, rather than on a DSP or host. This is the gap in every reference. TI's [NPU guide](https://www.ti.com/lit/an/sdaa185/sdaa185.pdf) says transformers are less well supported, and the [CSEM NPU](https://yoda.csem.ch/server/api/core/bitstreams/956a75f5-83d2-4405-8ef4-f82bca633c27/content) sends softmax to the host.
- **Memory:** LPDDR5X bandwidth sized from the decode roofline. An 8B model at INT4 reads about 4 GB of weights per token, so 100 GB/s caps decode near 25 tokens/s before KV-cache traffic. Add MB-class on-chip SRAM and weight compression.
- **Power:** tokens/J and TOPS/W targets at named workloads. Define D0, D0-idle, D3hot and D3cold states mapped to host S0ix, with LTR reporting, DVFS tables and stated wake latency. The model follows the [Intel datasheet](https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/) power-state chapter.
- **Host independence:** an on-chip scheduler so the host CPU can sleep during inference. [NXP AN14700](https://www.nxp.com/docs/en/application-note/AN14700.pdf) shows the cost of an always-on host.
- **Interfaces:** PCIe Gen4/5 x4 for a module, or AXI for an IP; JTAG and IJTAG debug access.
- **Software:** ONNX and PyTorch import; a compiler with CPU fallback; a version-locked runtime; llama.cpp, ONNX Runtime GenAI and vLLM paths.
- **Proof:** [MLPerf Inference Edge](https://mlcommons.org/benchmarks/inference-edge/) llama3.1-8b (edge category) and [MLPerf Client](https://mlcommons.org/benchmarks/client/) v2.5 (Qwen3-8B, Phi-4-mini), with TTFT, tokens/s and tokens/J reported at fixed settings.

**Pilot target on an open PDK.** The first tapeout is a scaled tile of the production architecture. Stage 1 sizes it to the shuttle's area and the PDK's speed.

- **Blocks:** the same blocks at small scale: an INT8/INT4 MAC array, softmax, norm and GELU units, a small SRAM, DMA and a simple host interface such as SPI.
- **Workload:** a tiny transformer model, chosen at stage 1, run bit-exact against the golden model.
- **PDK and shuttle:** sky130 through Tiny Tapeout by default, using the [ttsky Verilog template](https://github.com/TinyTapeout/ttsky-verilog-template) and its GitHub Actions. No Sky130 run is open on 14 December 2026; the next, TTSKY27a, has an estimated May 2027 deadline and November 2027 delivery ([runs](https://www.tinytapeout.com/runs)). IHP SG13G2 (TTIHP27a, open until 8 March 2027) and GF180MCU are the alternates, chosen at `/soc:init`.
- **What it proves:** the gates, hooks, open flow and bring-up path, not production PPA. The 40–60 TOPS envelope above stays the target for the deferred commercial track.

## Stage map

![Seven main stages carry all 17 sub-stages; commercial production waits](images/stage-map.png)

Editable Mermaid version:

```mermaid
flowchart TB
  subgraph M1["1 Product research"]
    direction LR
    S0["S0 Setup"] --> G0{"G0"} --> S1["S1 Concept"] --> S2["S2 Competitors"] --> G1{"G1"} --> S3["S3 Requirements"] --> G2{"G2"}
  end
  subgraph M2["2 Architecture and plan"]
    direction LR
    S4["S4 Architecture"] --> G3{"G3"} --> S5["S5 Micro-arch"] --> G4{"G4"}
  end
  subgraph M3["3 Design"]
    direction LR
    S6["S6 RTL"] --> S8["S8 DFT"] --> G5{"G5"}
    S7a["S7 Verification starts with RTL"]
  end
  subgraph M4["4 Layout and PnR"]
    direction LR
    S9["S9 Synthesis"] --> G7{"G7"} --> S10["S10 PnR"] --> S11["S11 Signoff"]
  end
  subgraph M5["5 Test and verification"]
    direction LR
    S7b["S7 Closure: coverage, GLS, final LEC"] --> G6{"G6"}
  end
  subgraph M6["6 Release with GDS"]
    direction LR
    G8{"G8 approve"} --> S12["S12 Tapeout: GDS to shuttle"]
  end
  subgraph M7["7 Post-silicon validation"]
    direction LR
    S13["S13 Board and firmware prep"] --> G9{"G9"} --> S14["S14 Bring-up and validation"] --> G10{"G10"} --> S15["S15 Characterize"]
  end
  subgraph DEF["Deferred commercial track"]
    direction LR
    Q15["S15 Qualification"] --> G11{"G11"} --> S16["S16 Production ramp"] --> G12{"G12"}
  end
  subgraph PAR["In parallel"]
    direction LR
    SW["Software and firmware track: compiler, runtime, driver, firmware (S4 to S15)"]
    DOC["Documentation track: datasheet and reference manual (S3 onward)"]
  end
  G2 --> S4
  G4 --> S6
  S6 -.-> S7a
  S7a -.-> S7b
  G5 --> S9
  S11 --> S7b
  G6 --> G8
  S12 --> S13
  S15 -.-> Q15
  classDef approve fill:#1f6feb,color:#ffffff,stroke:#1f6feb
  classDef deferred stroke-dasharray:4 4,color:#6e7781
  class G8 approve
  class Q15,G11,S16,G12 deferred
```

Each row is one main stage, and each diamond is a gate review that the next step waits on. S7 verification starts with RTL in stage 3 and closes in stage 5 on the frozen netlist. Tapeout readiness (G8) always needs a human approver, and the dashed row is the deferred commercial track.

## Main stages and open-source tools

The seven main stages run all 17 sub-stages on open-source tools only. Commercial tools, a commercial PDK, qualification and volume production sit in a deferred track that starts after pilot silicon passes G10.

Sub-stage and gate IDs stay as they were, so commands, hooks and skills keep working. One sub-stage runs across main stages: S7 verification starts with RTL in stage 3 and closes in stage 5 on the frozen netlist, so netlist freeze (G7) comes before verification complete (G6).

| Main stage | Sub-stages and gates | What happens | Open-source tools | Deferred to the commercial track |
| --- | --- | --- | --- | --- |
| 1. Product research | S0 harness setup (G0), S1 concept, S2 competitors (G1), S3 requirements (G2) | Harness and dev environment; market and workloads; competitor scorecard; MRD → PRD → SRS | Claude Code and this plugin; paper-search, arXiv and pdf MCP servers; MLPerf Inference reference workloads; requirements in markdown and YAML with `npu-trace`; Mermaid and draw.io; Linear (hosted) or local markdown | Paid market data; requirements tools such as Jama or Polarion |
| 2. Architecture and plan | S4 architecture and performance model (G3), S5 micro-architecture (G4) | Workload analysis, roofline, design-space exploration, golden model, ISA; block specs, register map, verification, DFT and PD plans | Timeloop/Accelergy, ZigZag, SCALE-Sim v3, LLMCompass, ONNXim, gem5; Python golden model with pytest and Hypothesis; TVM, MLIR, IREE, ONNX Runtime; PeakRDL for registers | Platform Architect; commercial HLS (Catapult, Stratus) |
| 3. Design | S6 RTL and IP integration (G5), S8 DFT; S7 starts here | SystemVerilog RTL, lint, CDC review, SDC, UPF; scan and JTAG insertion; unit tests beside the RTL | Verilator lint, Verible, svlint, pyslang; Yosys for quick synthesis checks; OpenROAD `dft`, Fault, Difetto; cocotb. No mature open CDC tool exists, so CDC is checked by review and formal properties | SpyGlass or Questa CDC; Tessent, TestMAX or Modus for DFT |
| 4. Layout, PnR etc. | S9 synthesis and LEC (G7), S10 physical design, S11 signoff | Synthesis, equivalence, floorplan to route, STA, IR drop, DRC and LVS | Yosys and ABC; EQY; LibreLane 3 (full-chip flow with pad ring and seal ring) or OpenROAD-flow-scripts; OpenSTA; OpenROAD PSM; KLayout, Magic, Netgen; IHP SG13G2, GF180MCU or sky130 PDK; IIC-OSIC-TOOLS container | Fusion Compiler or Innovus; PrimeTime or Tempus; Voltus or RedHawk; Calibre; commercial PDK under NDA |
| 5. Test & verification | S7 functional verification closes (G6) | Coverage closure on frozen RTL; gate-level simulation of the routed netlist; formal; final LEC; ATPG pattern simulation; FPGA prototype for software | cocotb, pyuvm and cocotb-coverage on Verilator or Icarus; SymbiYosys; EQY; GTKWave and wave-mcp; Yosys and nextpnr on Lattice ECP5 or iCE40 for the FPGA prototype | VCS, Xcelium or Questa with SystemVerilog UVM; JasperGold; emulation (Palladium, ZeBu, Veloce) |
| 6. Release (with GDS) | G8 tapeout readiness (approve), S12 tapeout and GDS handoff | Final DRC and LVS; GDS/OASIS export; SHA-256 checksum; shuttle submission; release tag with draft datasheet | KLayout checks and export; the shuttle's own precheck; `sha256sum`; Tiny Tapeout or Europractice IHP open-source runs; git tag and release notes | Full-mask tapeout at a commercial foundry |
| 7. Post-silicon validation | S13 board, firmware and test prep (G9), S14 bring-up and validation (G10), S15 characterization | Board design; bring-up firmware and runtime; lab automation; power-on; reference models end to end; performance and power against the model; shmoo; errata | KiCad 9 for boards; RISC-V GCC or LLVM and OpenOCD for firmware and JTAG; sigrok and PulseView for logic capture; PyVISA and pytest for lab automation; golden model and MLPerf harness for validation | ATE (V93000, UltraFLEX); probe cards; OSAT packaging |
| Deferred commercial track | S15 qualification (G11), S16 production ramp and release (G12), roadmap phase 6 | JESD47 and AEC-Q100 qualification; volume test; yield and DPPM; commercial EDA adapters and PDK; production datasheet | Not applicable | Kept in the plan; starts after pilot silicon passes G10 |

Tools added in this revision: [nextpnr](https://github.com/YosysHQ/nextpnr), [pyuvm](https://pypi.org/project/pyuvm), [cocotb-coverage](https://github.com/mciepluc/cocotb-coverage), [PeakRDL](https://github.com/SystemRDL/PeakRDL), [OpenOCD](https://openocd.org/doc/html/index.html), [sigrok and PulseView](https://sigrok.org/wiki/Pulseview), [PyVISA](https://pyvisa.readthedocs.io/en/latest/) and [KiCad 9](https://docs.kicad.org/9.0/en/introduction/introduction.html). Sources for the rest are in the research note on EDA tools.

## Teams, roles and responsibilities

Thirteen teams cover the lifecycle. Each role is one subagent, named in `code`, plus an independent `gate-reviewer` that checks every gate with fresh eyes. The team list follows standard ASIC practice, and the RACI follows the lifecycle research ([Siemens SLcM](https://blogs.sw.siemens.com/wp-content/uploads/sites/25/2025/10/Siemens-SW-Accelerated-semiconductor-lifecycle-management-WP-86492-D3.pdf), [OpenTitan stages](https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/303543449838578c1e95b3ef6ef7afdef411142d/doc/project_governance/development_stages.md)).

| Team | Roles → subagent | Core responsibilities |
| --- | --- | --- |
| Product & strategy | Product manager → `product-manager`; competitive-intelligence analyst → `competitive-analyst` | Market and use cases, business case and NRE, MRD, competitor teardown and scorecard, pricing, go-to-market |
| Program office | Program manager → `program-manager` | Schedule and critical path, gate reviews, risk register, cross-team dependencies, status reports |
| Systems & architecture | Chief architect → `chief-architect`; requirements engineer → `requirements-engineer`; performance modeler → `performance-modeler` | PRD and system spec (29148 IDs, traceability), PPA budget, HW/SW partition, dataflow and memory hierarchy, roofline and design-space exploration, architecture decision records |
| Security & safety | Security architect → `security-architect`; functional-safety engineer → `safety-engineer` (automotive only) | Threat model, root of trust, secure debug; safety plan, FMEDA, SPFM/LFM targets, safety manual |
| ML software & numerics | Numerics engineer → `ml-numerics-engineer`; compiler and runtime engineer → `compiler-engineer` | Workload catalogue, quantization (INT8/INT4/FP8), bit-exact Python golden model, test vectors, graph compiler, ISA co-design, runtime, driver, SDK, MLPerf runs |
| Front-end design | Micro-architect and RTL designer → `rtl-designer` | Micro-architecture spec, register map, clock/reset/power domains, SystemVerilog RTL, IP integration (AXI, PCIe, LPDDR), lint, CDC/RDC, UPF power intent, SDC |
| Verification | DV engineer → `dv-engineer`; formal engineer → `formal-engineer`; emulation and FPGA engineer → `prototyping-engineer` | Verification plan, cocotb/UVM benches, golden-model comparison, coverage closure, SVA proofs, FPGA prototype for software bring-up |
| DFT & test | DFT engineer → `dft-engineer`; ATE test engineer → `test-engineer` | Scan, compression, ATPG, MBIST, JTAG/IJTAG; test program, wafer sort, final test, yield and test cost |
| Physical design & signoff | PD engineer → `physical-design-engineer`; STA engineer → `sta-engineer`; power-integrity engineer → `power-integrity-engineer`; PV engineer → `pv-engineer` | Synthesis, LEC, floorplan, power grid, place, CTS, route, ECOs; MCMM timing signoff; power, IR-drop and EM signoff; DRC, LVS, ERC, antenna, fill, DFM |
| AMS, IO & package | AMS engineer → `ams-engineer`; package engineer → `package-engineer` | PLL, LDO, PVT sensors, IO/ESD, PHY integration; package choice, SI/PI, thermal, OSAT liaison |
| CAD & infrastructure | CAD/flow engineer → `cad-engineer` | Tool and PDK install, flow scripts, CI regressions, compute and licences, run data management |
| Silicon operations | Foundry and OSAT ops → `silicon-ops` | Shuttle or mask booking, GDS delivery, wafer starts, packaging and test logistics, supply chain |
| Post-silicon & quality | Validation engineer → `validation-engineer`; reliability/quality engineer → `quality-engineer`; technical writer → `tech-writer` | Bring-up, validation, silicon debug, errata; characterization, JEDEC/AEC qualification, failure analysis; datasheet, reference manual, app notes |

RACI by stage (R = responsible, A = accountable, S = supports):

| Stage | R | A | S |
| --- | --- | --- | --- |
| S0 Harness & program setup | `cad-engineer` | `program-manager` | all |
| S1 Concept & business case | `product-manager` | `product-manager` | `chief-architect`, `program-manager` |
| S2 Competitor analysis | `competitive-analyst` | `product-manager` | `chief-architect`, `performance-modeler` |
| S3 Requirements | `requirements-engineer` | `chief-architect` | `product-manager`, `security-architect`, `compiler-engineer` |
| S4 Architecture & performance model | `chief-architect`, `performance-modeler`, `ml-numerics-engineer` | `chief-architect` | `compiler-engineer`, `package-engineer` |
| S5 Micro-architecture | `rtl-designer` | `chief-architect` | `dv-engineer`, `dft-engineer`, `physical-design-engineer` |
| S6 RTL & IP integration | `rtl-designer` | `chief-architect` | `dv-engineer`, `security-architect` |
| S7 Functional verification | `dv-engineer`, `formal-engineer`, `prototyping-engineer` | `dv-engineer` (lead) | `rtl-designer`, `compiler-engineer` |
| S8 DFT | `dft-engineer` | `dft-engineer` | `physical-design-engineer`, `test-engineer` |
| S9 Synthesis & LEC | `physical-design-engineer` | `physical-design-engineer` (lead) | `rtl-designer`, `sta-engineer` |
| S10 Physical design | `physical-design-engineer` | `physical-design-engineer` (lead) | `power-integrity-engineer`, `cad-engineer` |
| S11 Signoff | `sta-engineer`, `power-integrity-engineer`, `pv-engineer` | `physical-design-engineer` (lead) | `package-engineer` |
| S12 Tapeout & fab handoff | `pv-engineer`, `silicon-ops` | `program-manager` | every team signs the readiness review |
| S13 Package, board & test prep | `package-engineer`, `test-engineer` | `package-engineer` | `ams-engineer`, `validation-engineer`, `silicon-ops` |
| S14 Bring-up & validation | `validation-engineer` | `validation-engineer` | `compiler-engineer`, `rtl-designer`, `test-engineer` |
| S15 Characterization (qualification deferred) | `test-engineer`, `quality-engineer` | `quality-engineer` | `package-engineer`, `safety-engineer` |
| S16 Production ramp & release (deferred) | `silicon-ops`, `quality-engineer` | `program-manager` | `product-manager`, `tech-writer` |

Two tracks run alongside the stages. Software and firmware (compiler, runtime, driver, bring-up firmware, SDK) start at S4 and sign off with the hardware. Documentation starts at S3 and drafts the datasheet from pilot silicon at S15; the production datasheet waits for the deferred track. Roles that serve only the deferred track (qualification, volume test, production operations) stay defined but idle until G10.

## Stage-by-stage plan

Each sub-stage below, grouped by main stage, has one command, named artifacts, and an exit check that a hook can score. A stage's entry criterion is the previous gate passing. Thresholds marked (typ.) are common industry defaults, not standards. They live in `config/gates.yaml` so a project can tighten them.

| Main stage | Sub-stage | Command | Key activities | Artifacts | Exit check → gate |
| --- | --- | --- | --- | --- | --- |
| 1. Product research | S0 Harness & program setup | `/soc:init` | Scaffold the repo for Claude Code; install the open PDK and tools in the IIC-OSIC-TOOLS container; set up CI and the tracker | `.npu/state.json`, `CLAUDE.md`, tool-version lockfile | Tool doctor passes; CI green on a sample flow → **G0 Kickoff** |
| 1. Product research | S1 Concept & business case | `/soc:concept` | Segment and use cases (on-device LLM, speech, translation); workload catalogue; TAM/SAM; shuttle vs full-mask cost; node and package shortlist | Business case, draft MRD, workload catalogue | Business case complete (judged at G1 with S2) |
| 1. Product research | S2 Competitor analysis | `/soc:compete` | Datasheet mining, MLPerf normalisation, positioning matrix, KPI gap analysis, weighted scorecard | Competitive brief, scorecard, gap table | Differentiators agreed and written into the MRD → **G1 Concept approval** |
| 1. Product research | S3 Requirements | `/soc:requirements` | MRD → PRD → system requirements spec; PPA budget for the pilot and the production target; power-state model; interfaces; software support; security goals | PRD, SRS with `REQ-*` IDs, PPA budget, traceability matrix | Every requirement has an ID, owner, acceptance criterion and verification method; change control on → **G2 Spec freeze** |
| 2. Architecture and plan | S4 Architecture & performance model | `/soc:arch` | Workload analysis (MatMul, attention, softmax, KV cache); roofline; design-space exploration; dataflow; SRAM and DRAM sizing; numerics; ISA; HW/SW partition; golden model; power model | Architecture spec, ADRs, perf/power model, golden model v1 | Model meets KPIs on the reference networks with margin → **G3 Architecture review** |
| 2. Architecture and plan | S5 Micro-architecture | `/soc:uarch` | Block specs; register map in SystemRDL; clock, reset and power domains; UPF; block budgets; verification, DFT and physical-design plans | Micro-architecture spec, register map, UPF draft, plans | Features final, registers defined, ports frozen → **G4 Micro-architecture review** |
| 3. Design | S6 RTL & IP integration | `/soc:rtl` | SystemVerilog RTL; IP integration; lint; CDC review; SDC; UPF; unit tests beside the RTL (S7 starts here) | RTL, SDC, UPF, lint and CDC reports with waivers | Lint clean, CDC reviewed, waivers approved, all features implemented → **G5 RTL freeze** |
| 3. Design | S8 DFT | `/soc:dft` | Scan insertion; JTAG (IEEE 1149.1) access; ATPG pattern generation; MBIST where the PDK offers memories that need it | DFT netlist, test patterns, coverage reports | Coverage meets the DPPM target (typ. ≥99% stuck-at, ≥90–97% transition) → feeds G7 |
| 4. Layout, PnR etc. | S9 Synthesis & LEC | `/soc:synth` | Synthesis with Yosys and SDC; EQY after synthesis, DFT insertion and every ECO; timing-exception review | Netlist, LEC reports, constraint signoff | LEC clean; exceptions documented; DFT coverage met → **G7 Netlist freeze** |
| 4. Layout, PnR etc. | S10 Physical design | `/soc:pnr` | Floorplan, IO and pad ring, power grid, macro placement, placement, CTS, routing, antenna repair, fill, seal ring (LibreLane full-chip flow) | Routed database, PnR reports | Routed with DRC and timing converging (checkpoint review, no gate) |
| 4. Layout, PnR etc. | S11 Signoff | `/soc:signoff` | OpenSTA across corners, timing ECOs; IR drop with OpenROAD PSM; DRC, LVS, antenna and density with KLayout, Magic and Netgen | Timing, IR and DRC/LVS reports; waiver log | WNS ≥ 0 and TNS = 0 in every corner; IR drop in budget (typ. ≤5–10% of VDD); DRC = 0; LVS clean; every waiver approved → evidence for G8 |
| 5. Test & verification | S7 Functional verification (closure) | `/soc:verify` | Coverage closure on frozen RTL; bit-exact golden-model compare; gate-level simulation of the routed netlist; SymbiYosys proofs; final EQY; ATPG pattern simulation; FPGA prototype with Yosys and nextpnr | Verification plan, coverage reports, bug log, formal proofs, GLS log | 100% code and functional coverage with justified waivers; all seeds pass; no open high-priority bugs; formal 100% proven → **G6 Verification complete** |
| 6. Release (with GDS) | S12 Tapeout & GDS handoff | `/soc:tapeout` | Entry: **G8 Tapeout readiness review** passed in approve mode. Final GDSII/OASIS; layer map, seal ring and IP versions checked; SHA-256 checksum; shuttle precheck; submission; release tag | GDS/OASIS, checksum record, tapeout checklist, release notes | Shuttle accepts the database |
| 7. Post-silicon validation | S13 Board, firmware & test prep | `/soc:package`, `/soc:firmware`, `/soc:test-program` | Bring-up board in KiCad; bring-up firmware and runtime; lab automation with PyVISA and pytest; bench test program; bring-up plan; software ready on the FPGA prototype | Board files, firmware, bench test program, bring-up plan | Board, firmware, lab and software ready before silicon returns → **G9 Post-silicon readiness** |
| 7. Post-silicon validation | S14 Bring-up & validation | `/soc:bringup`, `/soc:validate` | Power-on; JTAG access through OpenOCD; pre-silicon tests rerun as smoke tests; reference models end to end; performance and power against the model; silicon debug | Bring-up log, validation report, errata | No open showstoppers; errata published; reference models run on silicon → **G10 Validated samples** |
| 7. Post-silicon validation | S15 Characterization | `/soc:characterize` | Voltage and frequency shmoo across temperature on the samples available; guardbands | Characterization report, draft datasheet limits | Datasheet limits drafted from measured data |
| Deferred commercial track | S15 Reliability qualification | `/soc:qualify` | JESD47 stresses (HTOL, temperature cycling, HAST, HTSL); ESD HBM/CDM; latch-up (JESD78); AEC-Q100 if automotive | Qualification plan and report | Zero failures at the standard's sample sizes → **G11 Qualification complete** |
| Deferred commercial track | S16 Production ramp & release | `/soc:release` | Commercial PDK and tools; volume ATE; yield learning; test-time reduction; final datasheet; PCN process | Final datasheet, yield and DPPM report, release package | Yield, DPPM and Cpk targets met → **G12 Production release** |

Sources for the exit checks:

- Coverage bars: [OpenTitan development stages](https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/303543449838578c1e95b3ef6ef7afdef411142d/doc/project_governance/development_stages.md).
- Signoff and tapeout items: [tape-out readiness checklist](https://embeddedcomputing.com/technology/processing/chips-and-socs/tape-out-readiness-checklist-engineering-decisions-that-prevent-costly-respins) and [signoff checklist](https://anysilicon.com/the-ultimate-signoff-tapeout-checklist/).
- Qualification stresses: [TI reliability testing](https://www.ti.com/quality-reliability/reliability/testing.html).
- Automotive grades: [Infineon on AEC-Q100](https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018).

## Harness architecture

![Harness architecture: commands, subagents, hooks, MCP servers, gate review](images/harness-architecture.png)

Editable Mermaid version:

```mermaid
flowchart TB
  U["Engineer (you)"] --> C["Slash commands (35)<br/>/soc:init to /soc:release, user-invoked only"]
  C --> O["Orchestrator (main session)<br/>checks the entry gate, delegates"]
  O --- ST["State<br/>.npu/ files"]
  O --> A
  subgraph A["Team subagents (29), each with preloaded skills"]
    T1["Strategy<br/>3 agents, S1-S3"]
    T2["Architecture<br/>7 agents, S3-S5, SW"]
    T3["Front end<br/>4 agents, S5-S7"]
    T4["Back end<br/>5 agents, S8-S12"]
    T5["Silicon and ops<br/>8 agents, S0, S13-S16"]
    T6["Reviewers<br/>2 agents, every gate"]
  end
  A -- "tool calls" --> H["Hooks (18) guard every tool call<br/>freeze and NDA guards, lint and tests, evidence check, stage exit gate"]
  H --> M1["Existing MCP servers (14)<br/>github, linear, context7, pdf, openroad, wave, klayout, spice"]
  H --> M2["Custom MCP servers (4)<br/>npu-flow, npu-reports, npu-trace, npu-perfmodel"]
  M1 --> X["EDA container and adapters<br/>Open: Verilator, cocotb, SymbiYosys, Yosys, LibreLane, OpenSTA, KLayout, Magic, Netgen, nextpnr<br/>Commercial adapters: deferred"]
  M2 --> X
  M2 --> AR["Artifacts<br/>specs, reports, run IDs, metrics, waivers, ECOs, trace links"]
  AR -- "evidence" --> GR["Gate review<br/>G0 to G12"]
  T6 --> GR
  GR --> ST
  classDef hooks fill:#ddeeff,stroke:#1f6feb,stroke-width:2px
  class H hooks
```

A command checks the entry gate and hands work to a team of subagents. Every tool call they make passes through the hooks before it reaches an MCP server or EDA tool. Run results land as artifacts, and the gate reviewer scores that evidence and writes the decision back to project state.

## Subagents

The harness has 29 subagents in `agents/`: one per role, plus `gate-reviewer` and `research-librarian`.

- **Model.** Reasoning-heavy roles run on `opus`. Engineering roles run on `sonnet`. Mechanical roles run on `haiku`.
- **Skills.** The `skills` field preloads each agent's core skills.
- **What frontmatter can't set.** [Plugin agents ignore](https://code.claude.com/docs/en/sub-agents) their own `hooks`, `mcpServers` and `permissionMode` fields. Hooks therefore live in `hooks/hooks.json`, and MCP servers in `.mcp.json`.

| Subagent | Team | Model | Owns | Preloaded skills | Notes |
| --- | --- | --- | --- | --- | --- |
| `product-manager` | Product & strategy | opus | S1, MRD | market-sizing, nlp-workload-catalogue, nre-cost-model, mrd-writer | Persona for business trade-offs |
| `competitive-analyst` | Product & strategy | sonnet | S2 | datasheet-mining, benchmark-normalization, competitor-scorecard | Web and PDF MCP access |
| `program-manager` | Program office | sonnet | gates, schedule | gate-review, risk-register, status-report | Linear MCP owner |
| `chief-architect` | Systems & architecture | opus | S4, accountable S3–S6 | architecture-spec-writer, decision-record, ppa-budget | `memory: project` keeps decisions across sessions |
| `requirements-engineer` | Systems & architecture | sonnet | S3 | prd-writer, system-requirements-spec, traceability-matrix | Enforces 29148 rules |
| `performance-modeler` | Systems & architecture | opus | S4 models | transformer-workload-analysis, roofline-analysis, design-space-exploration | Runs Timeloop, ZigZag, LLMCompass, ONNXim |
| `security-architect` | Security & safety | opus | threat model | security-architecture | Signs G3, G5, G8 |
| `safety-engineer` | Security & safety | sonnet | FMEDA | safety-analysis | Enabled only for automotive |
| `ml-numerics-engineer` | ML software | opus | golden model | numerics-quantization, nonlinear-ops-engine, python-golden-model, test-vector-generation | Python rules: TDD, Google docstrings, property tests |
| `compiler-engineer` | ML software | sonnet | SW track | npu-isa-design, compiler-lowering, runtime-driver-spec, mlperf-harness | Co-owns the ISA contract |
| `rtl-designer` | Front-end design | sonnet | S5, S6 | microarch-spec-writer, register-map, sv-rtl-coding-standards, clock-reset-cdc, low-power-upf, sdc-constraints | `isolation: worktree` for experiments |
| `dv-engineer` | Verification | sonnet | S7 | verification-plan, cocotb-testbench, bit-exact-compare, coverage-closure, regression-triage, gate-level-simulation | Waveform MCP access |
| `formal-engineer` | Verification | sonnet | S7 formal | formal-sva, logic-equivalence | SymbiYosys and EQY |
| `prototyping-engineer` | Verification | sonnet | FPGA build | fpga-prototyping | Open FPGA flow: Yosys and nextpnr |
| `dft-engineer` | DFT & test | sonnet | S8 | dft-architecture, atpg-coverage |  |
| `test-engineer` | DFT & test | sonnet | S13 bench tests, S15 | ate-test-program, characterization-shmoo, yield-dppm-analysis |  |
| `physical-design-engineer` | Physical design | sonnet | S9, S10 | synthesis-flow, floorplan-powerplan, pnr-flow, timing-closure-eco | `isolation: worktree` per PnR trial |
| `sta-engineer` | Physical design | sonnet | S11 timing | sta-signoff, sdc-constraints | OpenROAD MCP |
| `power-integrity-engineer` | Physical design | sonnet | S11 power | power-ir-em-signoff, low-power-upf |  |
| `pv-engineer` | Physical design | sonnet | S11 PV, S12 | physical-verification, waiver-management, gds-handoff | KLayout MCP |
| `ams-engineer` | AMS & package | sonnet | analog blocks | ams-integration | SPICE MCP |
| `package-engineer` | AMS & package | sonnet | S13 package | package-si-pi-thermal |  |
| `cad-engineer` | CAD & infrastructure | sonnet | S0, flow | harness-setup, eda-env-doctor | Owns the container and CI |
| `silicon-ops` | Silicon operations | haiku | S12 shuttle logistics; S16 deferred | shuttle-selection, tapeout-checklist, production-release | Checklist-driven |
| `validation-engineer` | Post-silicon | sonnet | S14 | silicon-bringup, post-silicon-validation, silicon-debug-errata, firmware-development, lab-automation |  |
| `quality-engineer` | Post-silicon | sonnet | S15 characterization support; qualification and S16 deferred | reliability-qualification, yield-dppm-analysis |  |
| `tech-writer` | Post-silicon | haiku | docs track | datasheet-generator, trm-writer, app-note-writer | Mermaid and draw.io output |
| `gate-reviewer` | Independent | opus | every gate | gate-review, traceability-matrix | Fresh context; reads evidence only, never the author's reasoning |
| `research-librarian` | Independent | sonnet | on demand | datasheet-mining | Literature and web research with citations |

## Skills

The plugin ships 86 capability skills in `skills/<name>/SKILL.md`. Claude invokes these on its own; they are separate from the user-invoked stage commands in the next section.

- **Size.** Each skill stays under 500 lines and keeps scripts, templates and references in its own folder, per the [skills docs](https://code.claude.com/docs/en/skills).
- **Auto-activation.** Skills with a file pattern load automatically through the `paths` frontmatter when a matching file is opened.
- **Fork.** Heavy skills set `context: fork`, so they run in a separate context and keep the main session clean.

| Skill | Stage | What it does |
| --- | --- | --- |
| `harness-setup` | S0 | Scaffold the repo, project `CLAUDE.md`, `.npu/` state, Linear project and CI |
| `eda-env-doctor` | S0, any | Check tool versions, PDK paths and container health against the lockfile |
| `gate-review` | all | Run a gate checklist, collect evidence links, score each item, record the decision |
| `risk-register` | all | Keep risks with likelihood, impact, owner, mitigation and trigger |
| `traceability-matrix` | all | Link requirement → architecture → RTL → test → coverage → silicon result; report orphans |
| `decision-record` | all | Write architecture decision records with options, trade-offs and consequences |
| `status-report` | all | Weekly digest from Linear, gate state and PPA trend |
| `ppa-dashboard` | S3–S16 | Track performance, power and area against budget at every stage |
| `market-sizing` | S1 | Segments, TAM/SAM/SOM, unit and price assumptions |
| `nlp-workload-catalogue` | S1, S4 | Reference models, sequence lengths, batch sizes, accuracy targets |
| `nre-cost-model` | S1 | MPW vs full mask, IP licences, tool and test cost |
| `datasheet-mining` | S2 | Extract specs from vendor PDFs and pages into a normalised competitor schema, with source and confidence |
| `benchmark-normalization` | S2 | Put MLPerf and vendor claims on fixed model, lengths, precision, accuracy and SLO |
| `competitor-scorecard` | S2 | Weighted scorecard per segment with an evidence-confidence multiplier; positioning matrix |
| `mrd-writer` | S1–S3 | Market requirements document |
| `product-ideation` | S1 | Problem framing and idea candidates scored on value, feasibility and differentiation; one is chosen to pursue |
| `business-case` | S1, S2 | Go/no-go case from ideation, market, NRE and the S2 competitive summary; value scenarios for commercial, open-source or academic models |
| `target-spec-sheet` | S3 | Datasheet-style target spec sheet; every row traces to a requirement and states its basis and confidence |
| `prd-writer` | S3 | Product requirements in ISO/IEC/IEEE 29148 style |
| `system-requirements-spec` | S3 | `REQ-*` IDs, acceptance criteria, verification method (auto on `docs/requirements/**`) |
| `ppa-budget` | S3, S4 | Split performance, power and area into block budgets |
| `power-state-spec` | S3 | Device states, host S0ix mapping, LTR, DVFS table, entry and exit latency |
| `interface-spec` | S3 | Host bus, memory, debug and IO requirements |
| `transformer-workload-analysis` | S4 | FLOPs and bytes per op for prefill and decode; KV-cache size per context length |
| `roofline-analysis` | S4 | Compute vs bandwidth bounds per workload and design point |
| `design-space-exploration` | S4 | Drive Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass and ONNXim sweeps |
| `dataflow-and-array-sizing` | S4 | Systolic vs vector, stationarity choice, array shape and utilisation |
| `memory-hierarchy-sizing` | S4 | SRAM levels, KV-cache placement, DRAM bandwidth, compression |
| `numerics-quantization` | S4 | INT4/INT8/FP8/MX formats, accumulator widths, accuracy delta vs FP |
| `nonlinear-ops-engine` | S4, S5 | Softmax, norms, GELU/SiLU and RoPE approximations with error bounds |
| `npu-isa-design` | S4 | Instruction and descriptor format; the ISA contract with the compiler |
| `noc-and-interconnect` | S4 | On-chip network, DMA, host and memory ports |
| `architecture-spec-writer` | S4 | Architecture spec with block diagram (Mermaid default, draw.io for detail) |
| `security-architecture` | S3–S6 | Threat model, secure boot, debug lock, key storage |
| `safety-analysis` | S3–S15 | Safety plan, FMEDA, SPFM/LFM (automotive profile only) |
| `python-golden-model` | S4–S14 | Bit-exact functional model; TDD, Google docstrings, PEP 8, property-based tests (auto on `model/**/*.py`) |
| `test-vector-generation` | S4–S7 | Golden data at every stage boundary for RTL, GLS and silicon |
| `compiler-lowering` | S4–S14 | ONNX → MLIR/TVM/IREE → NPU ISA, with CPU fallback partitioning |
| `runtime-driver-spec` | S5–S14 | Command queues, firmware, device states, version lock between compiler and driver |
| `mlperf-harness` | S4, S7, S14 | Run MLPerf-style LLM tasks on the model, FPGA or silicon |
| `microarch-spec-writer` | S5 | Block specs, interfaces, timing and area budgets |
| `register-map` | S5, S6 | SystemRDL source compiled by PeakRDL → RTL, C headers and docs (auto on `**/*.rdl`) |
| `sv-rtl-coding-standards` | S6 | SystemVerilog style and synthesis rules (auto on `rtl/**/*.sv`) |
| `clock-reset-cdc` | S5, S6 | Clock and reset architecture; CDC and RDC structures and checks |
| `low-power-upf` | S5–S11 | IEEE 1801 power intent: domains, isolation, retention, level shifters (auto on `**/*.upf`) |
| `ip-integration` | S6 | AXI, APB, PCIe and LPDDR PHY integration checklists |
| `sdc-constraints` | S6–S11 | Clocks, IO delays, exceptions with justification (auto on `**/*.sdc`) |
| `verification-plan` | S5, S7 | Features → tests → coverage points, tied to `REQ-*` IDs |
| `cocotb-testbench` | S7 | Python testbenches against the golden model (auto on `tb/**/*.py`) |
| `pyuvm-testbench` | S7 | pyuvm (UVM in Python) environment on Verilator or Icarus; SystemVerilog UVM deferred |
| `bit-exact-compare` | S7, S9, S14 | Compare golden model with RTL, gate-level simulation and silicon; report the first divergence |
| `coverage-closure` | S7 | Code and functional coverage gaps, waivers with reasons |
| `formal-sva` | S7 | SVA properties and SymbiYosys runs |
| `fpga-prototyping` | S7, S13 | FPGA build with Yosys and nextpnr (Lattice ECP5 or iCE40) for software bring-up |
| `regression-triage` | S7 | Cluster failures, open the waveform at the first mismatch, file a bug |
| `dft-architecture` | S5, S8 | Scan, compression, MBIST, IEEE 1149.1/1500/1687 access |
| `atpg-coverage` | S8 | ATPG runs and coverage against the DPPM target |
| `synthesis-flow` | S9 | Yosys and ABC synthesis with SDC; commercial synthesis deferred |
| `logic-equivalence` | S9–S11 | EQY after synthesis, DFT and every ECO; Formality or Conformal deferred |
| `floorplan-powerplan` | S10 | Die size, macro placement, IO ring, power grid |
| `pnr-flow` | S10 | LibreLane 3 full-chip flow or OpenROAD-flow-scripts; commercial PnR deferred |
| `timing-closure-eco` | S10, S11 | Diagnose paths and produce ECOs |
| `sta-signoff` | S11 | Multi-corner timing with OpenSTA; POCV and SI signoff deferred to commercial STA |
| `power-ir-em-signoff` | S11 | Power and static IR drop with OpenROAD PSM; dynamic IR and EM signoff deferred |
| `physical-verification` | S11 | DRC, LVS, antenna and density with KLayout, Magic and Netgen; DFM deferred |
| `waiver-management` | S6–S12 | Every waiver gets an owner, reason, expiry and approver |
| `tapeout-checklist` | S12 | Layer map, seal ring, test structures, IP versions, fill, checksum |
| `gds-handoff` | S12 | GDSII/OASIS export, SHA-256 record, foundry forms |
| `shuttle-selection` | S1, S12 | Compare Tiny Tapeout, Europractice IHP, wafer.space and full-mask options |
| `package-si-pi-thermal` | S13 | Package choice, SI/PI, thermal |
| `ams-integration` | S5–S13 | PLL, LDO, PVT sensors, IO and ESD |
| `ate-test-program` | S13 | Bench test program from the ATPG patterns; wafer-sort and final-test ATE deferred |
| `bringup-board-plan` | S13 | Bring-up board in KiCad, lab setup, power-on sequence |
| `silicon-bringup` | S14 | Power-on, JTAG access, smoke tests |
| `post-silicon-validation` | S14 | Functional, performance and power validation against the model |
| `silicon-debug-errata` | S14 | Root-cause failures; publish errata and workarounds |
| `characterization-shmoo` | S15 | PVT shmoo across corner lots; guardbands |
| `reliability-qualification` | S15 | JESD47 stresses, ESD, latch-up; AEC-Q100 profile (deferred track) |
| `yield-dppm-analysis` | S15, S16 | Yield, bin and DPPM tracking (deferred until volume) |
| `production-release` | S16 | Production release package, PCN process (deferred track) |
| `datasheet-generator` | S3–S16 | Datasheet from the reference checklist: features, limits, electrical, power states, benchmarks, ordering |
| `trm-writer` | S5–S16 | Technical reference manual: registers, programming model |
| `app-note-writer` | S14–S16 | Application notes: deployment, quantization, power tuning |
| `gate-level-simulation` | S7 | Simulate the synthesized and routed netlist against the golden vectors; timing is checked separately with OpenSTA |
| `firmware-development` | S13, S14 | Bring-up firmware and runtime for the control core with RISC-V GCC or LLVM; JTAG scripts for OpenOCD |
| `lab-automation` | S13–S15 | Instrument control with PyVISA, logic capture with sigrok, pytest-driven bench tests and shmoo sweeps |

## Slash commands

There are 35 commands: 21 stage commands and 14 utilities. Claude Code has [merged commands into skills](https://code.claude.com/docs/en/skills), so each command is a skill.

- **User-invoked only.** Each command sets `disable-model-invocation: true`, so Claude never advances a stage on its own.
- **Namespace.** Setting `name: npu` in the manifest gives the `/soc:` prefix. The repo can keep the longer `holes-plugin-` name.
- **Gate checks.** Every stage command:
  1. reads `.npu/state.json`;
  2. refuses to start if the entry gate is open;
  3. delegates to its lead subagent;
  4. writes artifacts to fixed paths;
  5. ends by calling `gate-review` in the configured mode.

| Command | Arguments | What it does | Lead subagent |
| --- | --- | --- | --- |
| `/soc:init` | `[--segment edge\|client\|datacenter\|embedded] [--pdk sky130\|ihp-sg13g2\|gf180mcu\|none] [--shuttle NAME] [--tile estimate\|<WxH>\|<n>mm2] [--slots N] [--tracker markdown\|linear\|github] [--automotive on\|off] [--eda-vendor synopsys\|cadence\|siemens]` (asks for any not given) | S0: scaffold, install check, GitHub Actions CI, tracker | `cad-engineer` |
| `/soc:concept` | `[segment]` | S1: business case, workload catalogue, NRE | `product-manager` |
| `/soc:compete` | `[segment] [--refresh]` | S2: datasheet mining, scorecard, gap table | `competitive-analyst` |
| `/soc:requirements` | `[--from mrd]` | S3: PRD, SRS, PPA budget, traceability seed | `requirements-engineer` |
| `/soc:arch` | `[--sweep]` | S4: workload analysis, roofline, design-space exploration, golden model v1 | `chief-architect` |
| `/soc:uarch` | `[block]` | S5: micro-architecture spec, register map, UPF draft | `rtl-designer` |
| `/soc:rtl` | `[block]` | S6: RTL, lint, CDC, SDC | `rtl-designer` |
| `/soc:verify` | `[block\|top] [--formal] [--fpga]` | S7: benches, bit-exact compare, coverage closure | `dv-engineer` |
| `/soc:dft` |  | S8: scan, ATPG, MBIST, JTAG | `dft-engineer` |
| `/soc:synth` | `[--corner]` | S9: synthesis and LEC | `physical-design-engineer` |
| `/soc:pnr` | `[--trial name]` | S10: floorplan to route, one worktree per trial | `physical-design-engineer` |
| `/soc:signoff` | `[timing\|power\|pv\|all]` | S11: STA, IR/EM, DRC/LVS, waiver log | `sta-engineer`, `power-integrity-engineer`, `pv-engineer` |
| `/soc:tapeout` | `[--dry-run]` | S12: GDS/OASIS, checksum, checklist, shuttle submission (approve mode only) | `pv-engineer`, `silicon-ops` |
| `/soc:package` |  | S13: bring-up board in KiCad; package choice for the shuttle | `package-engineer` |
| `/soc:test-program` |  | S13: bench test program from the ATPG patterns (ATE deferred) | `test-engineer` |
| `/soc:bringup` |  | S14: power-on, JTAG, smoke tests | `validation-engineer` |
| `/soc:validate` | `[functional\|perf\|power]` | S14: validation against the golden and performance models | `validation-engineer` |
| `/soc:characterize` |  | S15: shmoo, guardbands, datasheet limits | `test-engineer` |
| `/soc:qualify` | `[--automotive]` | Deferred track: JESD47 plan and results, AEC-Q100 profile | `quality-engineer` |
| `/soc:release` |  | Deferred track: production release package, final datasheet | `program-manager` |
| `/soc:status` |  | Current stage, open gate items, PPA trend, top risks | `program-manager` |
| `/soc:next` |  | Recommend the next action and the command for it | orchestrator |
| `/soc:gate` | `<G0…G12> [--mode auto\|review\|approve]` | Run a gate review with `gate-reviewer` | `gate-reviewer` |
| `/soc:trace` | `[REQ-id]` | Show or check traceability for one or all requirements | `requirements-engineer` |
| `/soc:ppa` |  | PPA dashboard against budget | `chief-architect` |
| `/soc:risk` | `[add\|review]` | Update the risk register | `program-manager` |
| `/soc:eco` | `<reason>` | Open an ECO ticket that unlocks a frozen artifact | `program-manager` |
| `/soc:waiver` | `<check> <reason>` | Record a waiver with owner and expiry | `pv-engineer` or check owner |
| `/soc:doctor` |  | Tool, PDK and MCP health check | `cad-engineer` |
| `/soc:research` | `<topic>` | Cited research note into `docs/research/` | `research-librarian` |
| `/soc:datasheet` | `[--draft\|--final]` | Build the datasheet from current specs and results | `tech-writer` |
| `/soc:report` | `[weekly\|gate]` | Status or gate report to Linear | `program-manager` |
| `/soc:review` | `<path>` | Adversarial fresh-eyes review of any artifact | `gate-reviewer` |
| `/soc:firmware` | `[build\|flash\|test]` | S13–S14: bring-up firmware and runtime; OpenOCD JTAG scripts | `validation-engineer`, `compiler-engineer` |
| `/soc:stage` | `<1…7>` | Run one main stage's sub-stages in order, stopping at each gate | orchestrator |

## Hooks

Eighteen hooks in `hooks/hooks.json` enforce the gates, keep code clean as it is written, and guard NDA data. They use 13 of the [35 hook events](https://code.claude.com/docs/en/hooks) the docs list.

- **Handlers.** Most handlers are small Python CLIs in `scripts/cli/`, which a SessionStart hook adds to PATH (a top-level `bin/` would make claude.ai refuse the plugin). One is a prompt hook.
- **Blocking.** Exit code 2 blocks, or a JSON decision does.
- **MCP matchers.** These must use the full tool name, `mcp__plugin_npu_<server>__<tool>`.

| # | Event | Matcher | What it does | Blocks? |
| --- | --- | --- | --- | --- |
| 1 | SessionStart | startup, resume, compact | Inject the current stage, open gate items, frozen paths and failing checks as context | No |
| 2 | UserPromptSubmit | — | Flag a request for work beyond the open gate; in approve mode, block it with the reason | Approve mode only |
| 3 | PreToolUse | `Write\|Edit` | Deny edits to frozen paths (`rtl/` after G5, `synth/` after G7, `gds/` after G8) unless an open ECO ID covers them | Yes (deny) |
| 4 | PreToolUse | `Bash` | Deny deleting the PDK, run results or GDS; deny copying GDS/OASIS or PDK files to network destinations; deny force-push to main | Yes (deny) |
| 5 | PreToolUse | `mcp__plugin_npu_npu-flow__run_*` | Ask before jobs above the configured runtime or core budget | Ask |
| 6 | PermissionRequest | read-only report and query tools | Auto-allow report parsing and read-only OpenROAD queries | Decides |
| 7 | PostToolUse | `Write\|Edit` on `*.sv`, `*.svh`, `*.v` | Run Verible lint and `verilator --lint-only`; return errors to Claude | Feedback |
| 8 | PostToolUse | `Write\|Edit` on `*.py` | Run ruff, then pytest on the touched module (TDD for the golden model) | Feedback |
| 9 | PostToolUse | `Write\|Edit` on `docs/requirements/**` | Validate each requirement: unique ID, owner, acceptance criterion, verification method, no TBD | Feedback |
| 10 | PostToolUse | `Write\|Edit` on `*.sdc`, `*.upf`, `*.rdl` | Parse check with OpenSTA, a UPF parser and the SystemRDL compiler | Feedback |
| 11 | PostToolBatch | — | Run the fast smoke regression once per batch of edits | Yes |
| 12 | SubagentStop | npu agents | Prompt hook: reject a report that states numbers without evidence (run ID, report path or source URL) | Yes |
| 13 | TaskCompleted | — | Refuse to close a task whose linked check is failing | Yes |
| 14 | Stop | — | Stage exit check: missing artifacts, broken traceability or red checks keep Claude working; honours `stop_hook_active` and the block cap | Yes |
| 15 | PreCompact | manual, auto | Save state, open decisions and run IDs to `.npu/compact/` | No |
| 16 | ConfigChange | project and user settings | Block changes that disable npu hooks or edit gate thresholds without an approver | Yes |
| 17 | FileChanged | `.npu/state.json`, `config/gates.yaml` | Re-inject gate state when CI or a teammate changes it | No |
| 18 | SessionEnd | all | Write the session log and push status to Linear (async) | No |

The Stop hook (14) is the main signoff gate. It stops Claude from ending a stage until the evidence exists. The freeze guard (3) and the ECO command together make every late change visible and tied to a ticket.

## MCP servers and external tools

The open profile uses 14 existing MCP servers and four custom ones built in the plugin repo; two servers for proprietary or commercial tools are deferred. Existing EDA servers are young: only OpenROAD-MCP and wave-mcp are both active and well maintained. The custom `npu-flow` server is therefore the backbone. It wraps every open tool in one container and returns a run ID plus metrics JSON.

| Server | Source | Purpose | Stages | Status |
| --- | --- | --- | --- | --- |
| `github` | [github-mcp-server](https://github.com/github/github-mcp-server) | Repo, PRs, issues, CI results | all | Official |
| `linear` | [Linear remote MCP](https://linear.app/docs/mcp) | Gates as milestones, stage tasks, ECOs, risks | all | Official |
| `context7` | [context7](https://github.com/upstash/context7) | Current docs for cocotb, OpenROAD, TVM, IREE | S4–S14 | Maintained |
| `paper-search` | [paper-search-mcp](https://github.com/openags/paper-search-mcp), [arxiv-mcp-server](https://github.com/blazickjp/arxiv-mcp-server) | Literature for architecture and numerics | S1–S5 | Maintained |
| `semantic-scholar` | [semantic-scholar MCP](https://github.com/zongmin-yu/semantic-scholar-fastmcp-mcp-server) | Citation graph | S1–S4 | Community |
| `pdf` | [pdf-mcp](https://github.com/I-CAN-hack/pdf-mcp) | Read datasheets and app notes, including figures | S2, S13 | Community |
| `mermaid`, `drawio` | [mcp-mermaid](https://github.com/hustcc/mcp-mermaid), [drawio-mcp](https://github.com/jgraph/drawio-mcp) | Mermaid by default; draw.io for detailed block diagrams | docs | Maintained, official |
| `filesystem` | [reference servers](https://github.com/modelcontextprotocol/servers) | Read-only roots for PDK and run directories | all | Official |
| `openroad` | [OpenROAD-MCP](https://github.com/The-OpenROAD-Project/OpenROAD-MCP) | Interactive PnR and STA sessions, metrics, report images | S9–S11 | Official, active |
| `wave` | [wave-mcp](https://github.com/Tencent/wave-mcp) | FST/VCD/FSDB tracing, X-source tracing, waveform diff | S7, S9, S14 | Active |
| `pyslang` | [pyslang-mcp](https://github.com/ariklapid/pyslang-mcp) | SystemVerilog parsing and diagnostics | S6, S7 | Early |
| `klayout` | [klayout-klink](https://github.com/klinkdev2026/klayout-klink) or [klayout-mcp](https://github.com/aycandv/klayout-mcp) | Layout inspection and batch DRC | S10–S12 | Early |
| `spice` | [ltspice-mcp](https://github.com/Cognitohazard/ltspice-mcp) (ngspice) | Analog block simulation | S5–S13 | Active |
| `vivado` | [vivado-mcp](https://github.com/mapleleavessssssss-wq/vivado-mcp) | FPGA prototype builds | S7, S13 | Deferred (proprietary tool) |
| `questa-one` | [Siemens Questa One Agentic Toolkit](https://news.siemens.com/en-us/questa-one-agentic-ai-toolkit/) | Lint, CDC, verification planning and debug agents over MCP; supports Claude Code | S6, S7 | Deferred (commercial, early access) |
| `npu-flow` (build) | plugin repo | Run Verilator, Icarus, cocotb, SymbiYosys, EQY, Yosys, nextpnr, Fault, LibreLane/ORFS, OpenSTA, KLayout, Magic, Netgen in the [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container; job queue; run ID and metrics JSON | S4–S12 | To build |
| `npu-reports` (build) | plugin repo | Parse coverage, timing, power, IR/EM, DRC/LVS and ATPG reports into one JSON schema | S7–S15 | To build |
| `npu-trace` (build) | plugin repo | Requirements graph: coverage of each `REQ-*`, orphans, change impact | all | To build |
| `npu-perfmodel` (build) | plugin repo | Wrap Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass and ONNXim behind one workload YAML | S4 | To build |

In the deferred commercial track, commercial tools plug in through adapters:

- **Synopsys and Cadence:** wrapped as Tcl and CLI runners inside `npu-flow`. Their agent products ([Synopsys AgentEngineer](https://news.synopsys.com/2026-03-11-Synopsys-Outlines-Vision-for-Engineering-the-Future), [Cadence ChipStack](https://www.cadence.com/en_US/home/company/newsroom/press-releases/pr/2026/cadence-unleashes-chipstack-ai-super-agent-pioneering-a-new.html)) document no MCP interface.
- **Siemens:** connects over MCP directly, through Questa One and [Fuse EDA AI Agent](https://news.siemens.com/en-us/siemens-fuse-eda-ai-agent/).

Two open projects are worth reviewing before building `npu-flow`:

- [vibe-ic](https://github.com/vibeic/vibe-ic) is a Claude Code plugin with an EDA MCP server for sky130, gf180 and IHP.
- [chipleap](https://github.com/danieltyukov/chipleap) goes from an LLM workload to accelerator search, SystemVerilog, and GDS on IHP SG13G2.

## Templates, schemas, evals and layout

Apart from agents, skills, hooks and servers, the plugin needs eight other kinds of component. Together they make the output repeatable and checkable.

| Component | Location | Contents |
| --- | --- | --- |
| Templates | `templates/` | Business case, MRD, PRD, SRS, competitive brief, scorecard, architecture spec, ADR, micro-architecture spec, verification plan, DFT plan, waiver, ECO, tapeout checklist, bring-up plan, validation report, qualification plan, datasheet, TRM, app note, gate record, risk register, weekly status |
| Schemas | `schemas/` | JSON Schema for requirement, PPA budget, gate checklist, run metrics, waiver, ECO, competitor row and project state; hooks validate against these |
| Config defaults | `config/` | `gates.yaml` (thresholds and mode per gate), `flow.yaml` (open by default, commercial deferred; edge, client or datacenter profile), `pdk.yaml`, `budgets.yaml` |
| User config | `plugin.json` → `userConfig` | PDK, flow, Linear team, default gate mode, container image, automotive profile; tokens marked `sensitive` |
| Output styles | `output-styles/` | `silicon-review` (evidence first: numbers with units and run IDs, no adjectives) and `exec-brief` (one page for G1 and G12) |
| CLI helpers | `scripts/cli/` | `npu-state`, `npu-guard`, `npu-gate`, `npu-trace`, `npu-metrics`; Python, functional style, Google docstrings, tests first |
| Evals | `evals/` | Per skill: input fixtures with checks on schema, required sections and numbers. Per hook: pytest cases with sample tool-input JSON. Per subagent: golden tasks scored by `gate-reviewer`. End to end: a small reference design (an INT8 MAC array plus a softmax unit) through S0 to S12 on sky130 in CI |
| Project state | `.npu/` in the project | `state.json`, `gates/`, `eco/`, `waivers/`, `logs/`, `compact/`. Caches go in `${CLAUDE_PLUGIN_DATA}`, never in `${CLAUDE_PLUGIN_ROOT}`, which [changes on update](https://code.claude.com/docs/en/plugins-reference) |

A `CLAUDE.md` at the plugin root is not loaded. Shared guidance therefore lives in skills, and `/soc:init` writes the project's own `CLAUDE.md`. CI runs `claude plugin validate --strict` on every change.

Plugin repository:

```text
holes-plugin-nlp-npu-silicon/
├── .claude-plugin/
│   ├── plugin.json          # name: npu, userConfig, engines
│   └── marketplace.json     # optional, for distribution
├── agents/                  # 29 subagents
├── skills/                  # 83 capability skills + 35 command skills
│   ├── arch/SKILL.md        # /soc:arch, disable-model-invocation: true
│   └── roofline-analysis/
│       ├── SKILL.md
│       ├── scripts/
│       └── references/
├── hooks/hooks.json         # 18 hooks
├── .mcp.json                # existing and custom servers
├── scripts/cli/             # npu-state, npu-guard, npu-gate, npu-trace, npu-metrics
├── output-styles/
├── templates/
├── schemas/
├── config/
├── mcp/                     # source of npu-flow, npu-reports, npu-trace, npu-perfmodel
├── evals/
└── tests/
```

Project created by `/soc:init`:

```text
my-npu/
├── CLAUDE.md
├── .npu/                    # state.json, gates/, eco/, waivers/, logs/
├── config/
├── docs/                    # business, competition, requirements, architecture, uarch, verification, signoff, silicon, datasheet
├── model/                   # golden model and tests
├── perf/                    # workloads and sweeps
├── rtl/  tb/  formal/  fpga/
├── constraints/             # sdc, upf
├── dft/  synth/  pnr/  signoff/
├── gds/
├── package/  test/  lab/
└── sw/                      # compiler, runtime, driver
```

## Build roadmap

Build the plugin in six phases. Each phase ends with a gate passed on a small reference design, so every component is proven before the next one depends on it. The default pilot deadline is the Tiny Tapeout TTSKY27a shuttle, estimated for [May 2027](https://www.tinytapeout.com/runs). It gives phase 4 a submission to aim at. A project that picks IHP can aim at TTIHP27a, which closes on 8 March 2027. Phases map to the main stages: phase 1 to stage 1, phase 2 to stage 2, phase 3 to stages 3 and 5, phase 4 to stages 4 and 6, phase 5 to stage 7, and phase 6 to the deferred commercial track.

1. **Skeleton and front office (S0–S3).**
   - Build: manifest, `/soc:init`, `/soc:status`, `/soc:gate`, the `npu-state` and `npu-gate` CLIs, hooks 1, 3, 9, 14 and 17, the strategy and requirements skills, and the GitHub, Linear, pdf and paper-search servers.
   - Exit: the strawman spec passes G2 in review mode. Status (December 2026): built and evaluated on six open-source designs; see the [Phase 1 contract](dev/phase1-contract.md) and evaluation report in the repository.
2. **Architecture and golden model (S4).**
   - Build: workload analysis, roofline, design-space exploration, `npu-perfmodel`, the golden model skill, and hooks 7 and 8.
   - Exit: G3 on a 1B-class language model at decode and prefill.
   - Status (December 2026): built together with S5 and G4 (the micro-architecture half of main stage 2), with state-of-the-art architecture research and selection added to S4. All five example projects pass every G3 and G4 check; see the [Phase 2 contract](dev/phase2-contract.md) and evaluation report in the repository.
3. **Front-end loop (S5–S7).**
   - Build: RTL and verification skills; `npu-flow` v1 (Verilator, cocotb, SymbiYosys); the wave and pyslang servers; hooks 10 to 13.
   - Exit: the reference design meets G6 coverage in CI.
   - Status (December 2026): main stage 3 (design) is built as S6 RTL and IP integration, the start of S7 verification, S8 DFT and gate G5 (RTL freeze); S5 was built with phase 2. `npu-flow` v1 became the `npu-eda` CLI and its `eda` MCP server (Icarus Verilog, Verilator, Yosys, SymbiYosys and cocotb, with every run recorded in `eda/runs/`), and an open-shuttle pilot is built as a Tiny Tapeout tile from the vendored sky130, IHP or GF180 template. The built hooks 13 to 15 lint RTL by its target, the SDC and the Tiny Tapeout `info.yaml` through `npu-lint --hook`; the wave and pyslang servers are not built. S7 closes at G6 with main stage 5, which is not built yet. See the [Phase 3 contract](dev/phase3-contract.md).
4. **Back end on an open PDK (S8–S12).**
   - Build: `npu-flow` v2 (Yosys, EQY, LibreLane or ORFS, OpenSTA, KLayout, Magic, Netgen), `npu-reports`, the OpenROAD server, and the tapeout skills.
   - Exit: a reference tile passes G8 and is submitted to a shuttle.
5. **Post-silicon and documentation (S13–S15).**
   - Build: firmware, lab-automation, bring-up, validation, characterization and datasheet skills; the full eval suite; the marketplace listing.
   - Exit: G10 on returned shuttle silicon.
6. **Commercial production (deferred).**
   - Build: commercial PDK support; Synopsys, Cadence and Siemens adapters; the Questa One server; qualification and volume-test skills.
   - Exit: one stage runs end to end on a commercial tool, and G11 and G12 become reachable.

## Risks and open decisions

The biggest risk is the gap between open PDKs and a production node. The open flow can prove the harness end to end, but it cannot hit production NLP PPA at a 130–180 nm class node. A real product needs a commercial PDK under NDA, so data protection is designed in from S0.

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Open PDK cannot reach production PPA | Harness proven, chip not competitive | The pilot tile proves the flow; production PPA moves to the deferred commercial track, with PDK paths kept in config |
| NDA leakage of PDK, rules or GDS | Legal and foundry exposure | Bash guard (hook 4), read-only filesystem roots, no web or external MCP calls on NDA paths, `sensitive` user config |
| Invented numbers in specs or competitor data | Wrong requirements, bad decisions | Evidence-required SubagentStop hook, confidence multiplier in the scorecard, `gate-reviewer` at every gate |
| Young EDA MCP servers | Broken or stale integrations | Thin custom `npu-flow` over pinned containers; third-party servers optional |
| Claude Code plugin API changes | Hooks or fields stop working | Pin `engines`, run `claude plugin validate --strict` in CI, recheck the hook event list (the docs page lists 35, its summary 36) |
| EDA runs outlive a session | Lost context and results | Jobs run in a queue with run IDs; SessionStart and FileChanged hooks re-inject state |
| Vendor data gaps and contradictions | Unfair comparisons | `benchmark-normalization`; unstated values recorded as gaps, never zeros |
| 118 skill folders is a large surface | Slow build, uneven quality | Phased roadmap; each phase ships only what its gate needs |

Decisions for phase 1 (resolved 14 December 2026; binding detail in [phase1-update-1.md](dev/phase1-update-1.md)). Where a decision is "ask", `/soc:init` asks it with options, and a flag answers it up front.

| Decision | Resolution | Default | Recorded as |
| --- | --- | --- | --- |
| Segment | Ask at init. Every chip project gets a GitHub Actions workflow modelled on the [Tiny Tapeout Verilog template](https://github.com/TinyTapeout/ttsky-verilog-template) | edge | `profile`, `ci` |
| Plugin name | `npu`, commands under `/soc:` | — | plugin manifest |
| Pilot PDK and shuttle | Ask with options; any open PDK (sky130, gf180mcu, ihp-sg13g2) | sky130 through Tiny Tapeout | `pdk`, `pilot`, `shuttle` |
| Pilot tile size and slots | Ask. By default the harness estimates the tiles from the SoC and suggests them; if the user fixes a size, it proposes ways to fit or optimise the design into it | estimate | `tile`, `slots` |
| Tracking | Ask with options: markdown, Linear or GitHub Issues | markdown | `tracker` |
| Default gate mode | auto (gates whose config says review or approve keep that) | auto | `config/gates.toml` |
| Automotive profile | Ask with options; on adds ISO 26262 and AEC-Q100 rows and a G2 check | off | `automotive` |
| Deferred commercial vendor | All three vendors (Synopsys, Cadence, Siemens EDA) are supported; the user picks one at init, and the harness asks and confirms when none is given | undecided until confirmed | `eda_vendor` |
| Document versioning | Git: a control table and revision history in every document, gate records hold document versions and the commit, and each passed gate gets the tag `npu/<project>/<gate>` | on | gate records, tags |

## Sources

All pages were opened on 13 December 2026.

**Provided references**

1. [TI SDAA185, NPU Guide (Feb 2026)](https://www.ti.com/lit/an/sdaa185/sdaa185.pdf)
2. [Columbia EE6350 NPU-MNIST datasheet V7.1](https://www.ee.columbia.edu/~kinget/EE6350_S23/team08_npu_website/embedded_files/NPU_V7.1_Datasheet.pdf)
3. [Gateworks Venice NPU wiki](https://trac.gateworks.com/wiki/venice/npu)
4. [Google Coral NPU datasheet](https://developers.google.com/coral/guides/hardware/datasheet)
5. [CSEM NPU white paper (Jan 2026)](https://yoda.csem.ch/server/api/core/bitstreams/956a75f5-83d2-4405-8ef4-f82bca633c27/content)
6. [NXP AN14700, i.MX RT700 eIQ Neutron NPU](https://www.nxp.com/docs/en/application-note/AN14700.pdf)
7. [Intel Core Ultra 200S datasheet, ACPI power states](https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/), plus the attached Volume 1 PDF (doc 832586, rev 007)
8. [Gateworks: choosing an NPU or TPU](https://www.gateworks.com/choosing-the-right-ai-accelerator-npu-or-tpu-for-edge-and-cloud-applications/)
9. Attached Arm Ethos-N product brief (May 2020); [Arm Ethos](https://developer.arm.com/ethos)

**Competitors and benchmarks**

- [Hailo-10H](https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/), [Arm Ethos-U85](https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85), [Cadence Neo NPU](https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html), [ARC NPX6](https://mips.com/processor-solutions/arc-npx6/), [Ceva NeuPro-M](https://www.ceva-ip.com/product/ceva-neupro-m/), [NXP Ara240](https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf), [SiMa.ai Modalix](https://sima.ai/wp-content/uploads/2026/06/Modalix-MLSoC-Product-Brief_v1.3.pdf)
- [Intel NPU 4 at Hot Chips 2024](https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf), [Intel NPU 5](https://www.jonpeddie.com/techwatch/intel-npu5-in-panther-lake/), [AMD Ryzen AI 400](https://www.tomshardware.com/pc-components/cpus/amds-ryzen-ai-400-series-includes-the-first-copilot-desktop-cpu-team-red-refreshes-zen-5-apus-and-strix-halo), [Snapdragon X2 Elite](https://www.qualcomm.com/laptops/products/snapdragon-x2-elite), [Apple M5](https://www.apple.com/newsroom/2025/10/apple-unleashes-m5-the-next-big-leap-in-ai-performance-for-apple-silicon/)
- [d-Matrix Corsair](https://www.servethehome.com/d-matrix-corsair-in-memory-computing-for-ai-inference-at-hot-chips-2025/), [FuriosaAI RNGD](https://developer.furiosa.ai/latest/en/overview/rngd.html), [Tenstorrent Blackhole](https://tenstorrent.com/hardware/blackhole), [Google Ironwood](https://blog.google/innovation-and-ai/infrastructure-and-cloud/google-cloud/ironwood-tpu-age-of-inference/), [NVIDIA Rubin](https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/)
- [MLPerf Inference Edge](https://mlcommons.org/benchmarks/inference-edge/), [MLPerf Client](https://mlcommons.org/benchmarks/client/), [MLPerf Inference Datacenter](https://mlcommons.org/benchmarks/inference-datacenter/), [MLPerf Power](https://arxiv.org/abs/2410.12032)

**Lifecycle, gates and standards**

- [OpenTitan development stages](https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/303543449838578c1e95b3ef6ef7afdef411142d/doc/project_governance/development_stages.md), [Siemens SLcM white paper](https://blogs.sw.siemens.com/wp-content/uploads/sites/25/2025/10/Siemens-SW-Accelerated-semiconductor-lifecycle-management-WP-86492-D3.pdf)
- [Tape-out readiness checklist](https://embeddedcomputing.com/technology/processing/chips-and-socs/tape-out-readiness-checklist-engineering-decisions-that-prevent-costly-respins), [signoff checklist](https://anysilicon.com/the-ultimate-signoff-tapeout-checklist/), [Siemens Tessent](https://blogs.sw.siemens.com/tessent/2023/10/31/ensure-ic-quality-with-tessent/)
- [TI reliability testing (JESD47)](https://www.ti.com/quality-reliability/reliability/testing.html), [AEC-Q100 grades](https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018), [ISO 26262 overview](https://semiengineering.com/knowledge_centers/automotive/iso-26262/)
- [IEEE 1801 UPF](https://standards.ieee.org/standard/1801-2024.html), [IEEE 1800.2 UVM](https://standards.ieee.org/ieee/1800.2/7567/), [ISO/IEC/IEEE 29148](https://www.iso.org/standard/72089.html)

**Harness and tools**

- Claude Code docs: [plugins reference](https://code.claude.com/docs/en/plugins-reference), [hooks](https://code.claude.com/docs/en/hooks), [skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [MCP](https://code.claude.com/docs/en/mcp), [marketplaces](https://code.claude.com/docs/en/plugin-marketplaces)
- [OpenROAD](https://openroad.readthedocs.io/en/latest/main/README.html), [LibreLane 3.0](https://fossi-foundation.org/librelane/blog/2026-03-25-website_release_3-0), [IHP Open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK), [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS), [Tiny Tapeout runs](https://www.tinytapeout.com/runs), [Europractice 2026 schedule](https://europractice-ic.com/schedules-prices-2026/)
- [Siemens Questa One Agentic Toolkit](https://news.siemens.com/en-us/questa-one-agentic-ai-toolkit/), [Synopsys AgentEngineer](https://news.synopsys.com/2026-03-11-Synopsys-Outlines-Vision-for-Engineering-the-Future), [Cadence ChipStack](https://www.cadence.com/en_US/home/company/newsroom/press-releases/pr/2026/cadence-unleashes-chipstack-ai-super-agent-pioneering-a-new.html)

**Open-source tools added for the seven-stage plan**

- [nextpnr](https://github.com/YosysHQ/nextpnr), [pyuvm](https://pypi.org/project/pyuvm), [cocotb-coverage](https://github.com/mciepluc/cocotb-coverage), [PeakRDL](https://github.com/SystemRDL/PeakRDL)
- [OpenOCD](https://openocd.org/doc/html/index.html), [sigrok and PulseView](https://sigrok.org/wiki/Pulseview), [PyVISA](https://pyvisa.readthedocs.io/en/latest/), [KiCad 9](https://docs.kicad.org/9.0/en/introduction/introduction.html)
