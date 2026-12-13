# Harness tooling: EDA tools and shuttles

Researched 13 December 2026 for the harness plan ([PLAN.md](../../PLAN.md)). Items marked **[unverified]** were not checked against a primary page.

## Open-source command-line tools by stage

| Stage | Tools |
| --- | --- |
| Architecture and performance modeling | [Timeloop](https://github.com/NVlabs/timeloop), [Accelergy](https://github.com/Accelergy-Project/accelergy), [SCALE-Sim v3](https://github.com/scalesim-project/scale-sim-v3), [ZigZag](https://github.com/KULeuven-MICAS/zigzag), [LLMCompass](https://github.com/PrincetonUniversity/LLMCompass), [ONNXim](https://github.com/PSAL-POSTECH/ONNXim), [ASTRA-sim](https://github.com/astra-sim/astra-sim), [gem5](https://github.com/gem5/gem5), [MLPerf Inference](https://github.com/mlcommons/inference), [Gemmini](https://github.com/ucb-bar/gemmini) |
| ML compiler | [TVM](https://github.com/apache/tvm), [MLIR](https://mlir.llvm.org), [IREE](https://github.com/iree-org/iree), [ONNX Runtime](https://onnxruntime.ai), [CIRCT](https://github.com/llvm/circt), [hls4ml](https://github.com/fastmachinelearning/hls4ml) |
| RTL lint | [Verilator](https://github.com/verilator/verilator) `--lint-only`, [Verible](https://github.com/chipsalliance/verible), [svlint](https://github.com/dalance/svlint) |
| Simulation | Verilator, [Icarus](https://github.com/steveicarus/iverilog), [cocotb](https://github.com/cocotb/cocotb), [GTKWave](https://github.com/gtkwave/gtkwave) |
| Formal | [SymbiYosys](https://github.com/YosysHQ/sby), [EQY](https://github.com/YosysHQ/eqy) |
| Synthesis | [Yosys](https://github.com/YosysHQ/yosys), [ABC](https://github.com/berkeley-abc/abc) |
| DFT | [Fault](https://github.com/AUCOHL/Fault), OpenROAD `dft`, [Difetto](https://github.com/donn/difetto) |
| PnR | [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD), [ORFS](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts), [LibreLane](https://github.com/librelane/librelane) (v3.0 in March 2026 added a full-chip flow with pad ring and seal ring; [post](https://fossi-foundation.org/librelane/blog/2026-03-25-website_release_3-0)) |
| STA | [OpenSTA](https://github.com/The-OpenROAD-Project/OpenSTA) |
| Power / IR | OpenROAD PSM (PDNSim), `report_power` |
| DRC / LVS | [KLayout](https://github.com/KLayout/klayout), [Magic](https://github.com/RTimothyEdwards/magic), [Netgen](https://github.com/RTimothyEdwards/netgen) |
| Analog | [Xschem](https://github.com/StefanSchippers/xschem), [ngspice](https://ngspice.sourceforge.io), [Xyce](https://github.com/Xyce/Xyce) |
| Environment | [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS), [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build) |
| Open PDKs | [sky130](https://github.com/google/skywater-pdk), [GF180MCU](https://github.com/google/gf180mcu-pdk) (active template: [wafer-space](https://github.com/wafer-space/gf180mcu-project-template)), [IHP SG13G2](https://github.com/IHP-GmbH/IHP-Open-PDK) |

## Open shuttles in 2026

- **Tiny Tapeout:** ran SKY, GF and IHP shuttles through 2026. TTIHP27a is open and closes 2027-03-08 ([runs](https://www.tinytapeout.com/runs)).
- **wafer.space GF180MCU:**
  - Run 2 closed 30 June 2026, at $7,000 per full slot ([Crowd Supply](https://www.crowdsupply.com/wafer-space/gf180mcu-run-2)).
  - No Run 3 has been announced.
- **ChipFoundry (SKY130):**
  - A shuttle ran in September 2025 ([Tiny Tapeout news](https://tinytapeout.com/news/sky130-confirmed/)).
  - The 2026 schedule is [unverified].
- **IHP via Europractice:**
  - Open-source SG13CMOS runs with 2026 deadlines on 6 March, 19 June and 23 October ([schedule](https://europractice-ic.com/schedules-prices-2026/)).
  - Whether the free IHP MPW programme continues is [unverified].

## Commercial equivalents by stage

Compiled from domain knowledge, not checked against vendor pages. **[unverified]** marks the least certain entries.

| Stage | Synopsys | Cadence | Siemens |
| --- | --- | --- | --- |
| Architecture / HLS | Platform Architect | Stratus HLS | Catapult HLS / Catapult AI NN |
| NPU IP and SDK | ARC NPX + MetaWare MX | Neo NPU + NeuroWeave | — |
| Lint / CDC | VC SpyGlass | Jasper Superlint / CDC | Questa One Lint / CDC |
| Simulation | VCS | Xcelium | Questa One Sim |
| Debug | Verdi | Verisium Debug | Visualizer |
| Formal | VC Formal | Jasper | Questa One SFV |
| Equivalence | Formality | Conformal LEC | Questa SLEC [unverified] |
| Emulation / prototyping | ZeBu / HAPS | Palladium / Protium | Veloce |
| Synthesis | Fusion Compiler / DC NXT | Genus | — |
| DFT / ATPG | TestMAX | Modus | Tessent |
| PnR | Fusion Compiler / ICC2 | Innovus | Aprisa |
| STA | PrimeTime | Tempus | — [unverified] |
| Power / IR | PrimePower, RedHawk-SC | Joules, Voltus | PowerPro, mPower |
| Extraction | StarRC | Quantus | Calibre xACT |
| DRC / LVS | IC Validator | Pegasus | Calibre |
| Analog | Custom Compiler + PrimeSim/HSPICE | Virtuoso + Spectre | Solido + AFS |
| Post-silicon | SLM | — [unverified] | Tessent SiliconInsight |
| Agentic | AgentEngineer / Autopilot | ChipStack, JedAI, Cerebrus | Fuse EDA AI Agent, Questa One Agentic Toolkit |
