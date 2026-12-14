# SRS area patterns

Requirement patterns per `<AREA>` of `REQ-<AREA>-NNN` (contract §3), with a pilot column and a production column. They are written for an NLP inference NPU first; section "Other products" at the end says how to adapt them. Fill `<…>` slots with the project's values; every number you write gets an `[S#]` or `[A#]` tag. Source tags [S#] here refer to the list at the end of this file, not to the project's documents.

Scope marking: the `Title` starts with `[Pilot]`, `[Prod]` or `[Both]`, and the subject of the sentence matches ("The pilot tile shall…", "The production device shall…", "The device shall…"). Leave out the pilot column when the project state has `pilot` `none`; for an `fpga` pilot, replace tile, pad and shuttle limits with the FPGA board's resources.

## PERF: performance

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Throughput | The pilot tile shall complete one forward pass of `<WL-xx>` in at most `<C>` core clock cycles. | The production device shall generate at least `<N>` output tokens/s on `<WL-xx>`. | Simulation (pilot); Test (production) |
| Headline figure | (as above) | The production device shall reach `<N>` `<unit>` on `<WL-xx>` at `<f>` MHz (for example frames/s or tokens/s). | Analysis, then Test |
| First token | (not applicable) | The production device shall return the first output token of `<WL-xx>` within `<T>` s of receiving the prompt. | Test |
| Energy | (not applicable; see PWR) | The production device shall reach at least `<E>` tokens/J on `<WL-xx>`. | Test |
| Peak compute | The pilot tile shall perform `<M>` INT8 MACs per cycle. | The production device shall deliver `<X>` peak INT8 TOPS at `<f>` MHz. | Analysis |
| Configuration option | (as for production, at the pilot's value) | The IP shall offer `<option>` (for example array geometry, vector length, buffer size, an optional engine) as a build-time parameter with values `<set>` and default `<value>`. | Inspection |

- TTFT and TPS follow the MLPerf Client definitions: TTFT is the wait before the first output token; TPS is the average rate of the tokens after the first [S1]. Name the task (input and output token lengths) through the `WL-` ID.
- Peak TOPS = MACs × 2 × clock [S2]; keep it as an Analysis row and never as the only performance requirement.
- A headline figure that the spec sheet should show (absolute throughput at a clock, not only a speed-up ratio) needs its own row, even when it is derived; the spec sheet may only repeat numbers that a requirement carries.
- For configurable IP, write one configuration-option row per parameter a customer chooses, and say which values are verified.

## PWR: power and energy

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Active power | The pilot tile shall draw no more than `<P>` mW from the `<V>` V core supply while running `<WL-xx>` at `<f>` MHz. | The production device shall draw no more than `<P>` W averaged over a `<WL-xx>` run at the `REQ-PERF-…` operating point. | Analysis (pilot); Test (production) |
| Average power | (not applicable) | The production device shall average no more than `<P>` mW over the duty cycle in `power-states.md`. | Analysis |
| Idle power | The pilot tile shall draw no more than `<P>` mW with the clock stopped. | The production device shall draw no more than `<P>` mW in D0-idle. | Test |
| Power states | The pilot tile shall support the states in `power-states.md` (active, clock-stopped, reset). | The production device shall implement D0, D0-idle, D3hot and D3cold with the limits in `power-states.md`. | Test |
| Platform hooks | (not applicable) | The production device shall report its latency tolerance (LTR) so the host can reach deep idle states. | Test |

- For always-on and battery products the average over the duty cycle is the figure of merit, not the peak.
- The pilot's core supply comes from the PDK: the sky130 high-density cells run at 1.8 V [S13] (the default PDK); IHP SG13G2 thin-oxide logic runs at 1.2 V [S14].

## AREA: die and tile area

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Footprint | The pilot design shall fit in a `<R>x<C>` Tiny Tapeout tile project. | The production die shall not exceed `<A>` mm². | Inspection (pilot GDS); Analysis (production floorplan) |
| Logic size | The pilot design shall stay below `<G>` kGE of logic. | The IP shall stay below `<G>` kGE in its default configuration. | Analysis (synthesis report) |

- Valid Tiny Tapeout tile shapes for the Sky130 template are 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 and 8x2; a single tile is about 167 × 108 µm [S4]. The IHP template adds 3x4, 4x4, 5x4, 6x4 and 8x4, with a single tile of about 202 × 155 µm [S15]. The GF180MCU template offers 1x1 to 4x2, 3x4 and 4x4 with a tile of about 340 × 160 µm. A multi-tile block is larger than W × H single tiles (a Sky130 2x2 block is 334.88 × 225.76 µm); the block outline of every shape is in section 5 of the `ppa-budget` skill's `references/pdk-anchors.md`, the plugin's one source of tile geometry.
- When the state's `tile` is fixed (for example 2x2), the footprint row names that shape and the `ppa-budget` pilot area root equals its outline. In estimate mode, write the footprint row after the budget has derived the tile configuration.

## MEM: memory capacity and bandwidth

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| On-chip SRAM | The pilot tile shall provide at least `<B>` bits of on-tile memory (latches, flip-flops or an SRAM macro). | The production device shall provide at least `<S>` MB of on-chip SRAM. | Inspection |
| Retained memory | The pilot tile shall keep its SRAM contents with the clock stopped. | The production device shall retain at least `<R>` KiB of SRAM in `<state>`. | Test |
| DRAM bandwidth | (not applicable, or external QSPI memory) | The production device shall sustain at least `<BW>` GB/s of DRAM read bandwidth. | Test |
| Model capacity | The pilot tile shall hold all `<WL-xx>` weights on chip. | The production device shall hold the weights of `<WL-xx>` at `<precision>` in attached DRAM. | Analysis |
| KV cache | (not applicable) | The production device shall hold the KV cache of `<WL-xx>` for a context of `<L>` tokens at `<precision>` without host memory. | Analysis |

- KV-cache bytes = 2 (K and V) × layers × KV heads × head dimension × context tokens × bytes per element × batch. Take layers, KV heads and head dimension from the model card and cite it.
- Decode is bandwidth-bound: tokens/s is roughly bandwidth ÷ bytes read per token (`${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`). Size `<BW>` from the throughput row and the weight bytes per token.
- An IP block may keep weights in local memory or stream them from system memory through its bus master; write down which, and size local memory from the working set of the always-on use case, not only from the largest model.
- Pilot memory on Sky130: about 320 flip-flops (40 bytes) or up to 512 latch bits fit in one tile, and the RAM32 macro (32 × 32 bits) needs a 3x2 project [S5]. On IHP SG13G2, pregenerated SRAM macros exist, for example a 256x8 single-port macro of 17546.88 µm² that needs at least a 1x2 footprint [S5]. External options on the demo board include a QSPI Pmod with 16 MB flash and two 8 MB PSRAM chips [S5].
- **MVP scale.** When the MRD declares a scale for the MVP (for example half the market references' context length), size MEM rows at that scale, start their Rationale with `MVP-scaled:` and the market reference value, and list them in the SRS section "MVP scale".

## NUM: numerics and accuracy

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Formats | The pilot tile shall compute with INT8 weights and activations and `<W>`-bit accumulators. | The production device shall support `<weight formats>` weights with `<activation formats>` activations. | Test |
| Accuracy | The pilot tile shall produce outputs bit-exact with the golden model for every `<WL-xx>` vector. | The production device shall keep `<WL-xx>` accuracy within `<d>` percentage points of the FP16 reference on `<benchmark>`. | Simulation (pilot); Test (production) |
| Nonlinear ops | The pilot tile shall compute softmax, normalisation and GELU in hardware. | The device shall execute softmax, LayerNorm/RMSNorm, GELU/SiLU and RoPE without host fallback. | Simulation |

- Accuracy thresholds can follow a benchmark's own rule; MLPerf Client v2.5, for example, requires quantized models to still meet accuracy thresholds such as 69% MMLU and 54% IFEval for Qwen3 8B [S1].
- Choose formats from the workloads (audio front ends often need 16-bit paths; transformer nonlinear operators often need FP16 or BF16), not from an LLM strawman.

## IF: interfaces

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Host link | The pilot tile shall expose an SPI target on the bidirectional pins and use no more than the shuttle's user IO pins. | The production device shall connect to the host over PCIe Gen`<g>` with `<n>` lanes. | Inspection (pilot pin map); Test (production) |
| Bus port | (not applicable) | The IP shall provide an `<AXI4>` manager port with `<D>`-bit data and `<A>`-bit address. | Inspection |
| Memory | (on-tile SRAM only) | The production device shall use an LPDDR`<x>` interface per JEDEC `<standard>`. | Test |
| Peripherals | (not applicable) | The device shall provide `<n>` `<peripheral>` instances for `<roles>`. | Inspection |

- A Tiny Tapeout project has 8 dedicated inputs, 8 dedicated outputs and 8 bidirectional pins plus clock and reset [S6][S4]; that is the pilot's whole digital IO budget.
- Per-lane rates: PCIe 4.0 16 GT/s, PCIe 5.0 32 GT/s, PCIe 6.0 64 GT/s [S7]. LPDDR5X is part of JESD209-5B, which extends LPDDR5 to 8533 Mbps [S8].
- Peripheral types and instance counts come from the role checklist in `interface-spec`; the SRS keeps one row per peripheral type.

## SW: software, licences and documentation

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Model import | The pilot host software shall load `<WL-xx>` weights generated by the golden model. | The production software stack shall import ONNX models and run unsupported operators on the host CPU. | Demonstration |
| Runtime | The pilot tile shall be driven by a host driver on the shuttle's demo board. | The production software stack shall run `<runtime>` (for example llama.cpp or ONNX Runtime GenAI) on `<OS>`. | Demonstration |
| Versioning | (not applicable) | The production software stack shall refuse to run firmware built by a different compiler version. | Test |
| Licence | The pilot design shall be released under `<licence>`. | The device shall ship its RTL and software under `<licence>`. | Inspection |
| Documentation readability | The pilot design shall come with a block-level guide that a new student can follow in `<h>` hours. | The software stack shall document every public API call with an example. | Inspection or Demonstration |

- Licence and readability requirements have no area of their own; keep them under SW (software, documents) and PROC (RTL and flow), with an Inspection or Demonstration criterion.
- On the Tiny Tapeout demo board an RP2040 generates the project clock [S9]; the pilot driver usually runs there or on a PC attached to it.

## SEC: security

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Secure boot | (normally none; state it in the PRD non-goals) | The production device shall execute only firmware whose signature verifies against its root key. | Test |
| Debug lock | (debug left open by design; say so) | The production device shall disable debug access after lifecycle lock unless an authenticated unlock is presented. | Test |
| Crypto engines | (not applicable) | The device shall accelerate `<algorithm>` at `<rate>` for `<use case>`. | Test |
| Crypto-agility | (not applicable) | The production device shall accept a field update that switches `<function>` to `<successor algorithm>`. | Demonstration |

- **Crypto-agility prompt.** For each security function (boot signature, key exchange, hashing, MAC, random numbers) ask: which algorithm does the certification target require today, which successor standards are approved or announced as of the concept date (`as_of` in the state), and which of them may replace today's choice during the product's life? Then decide per function: fixed engine, a programmable engine (for example a big-number accelerator), or a firmware path.
- Standards to check at the concept date: the SHA-3 family and SHAKE extendable-output functions were standardized in FIPS 202 in August 2015 [S11]; NIST approved FIPS 203 (key encapsulation), FIPS 204 and FIPS 205 (digital signatures) for post-quantum cryptography on 13 August 2024 [S12]. A project whose concept date is earlier records successor standards as risks, not requirements.
- For a non-ML SoC, certification targets go here; see the `target-spec-sheet` reference for PSA Certified and FIPS 140-3.

## PKG: package and form factor

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Package | The pilot tile shall use the shuttle's standard package and demo board. | The production device shall be packaged for `<form factor>` within `<size>`. | Inspection |
| Thermal | (not applicable) | The production package shall keep junction temperature below `<T>` °C at `<P>` W in `<enclosure>`. | Analysis |

For soft IP, package, thermal and reliability usually do not apply; record that in the spec sheet's "Categories not covered" section instead of writing rows.

## REL: reliability and environment

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Temperature | The pilot tile shall be characterized at laboratory ambient only. | The production device shall meet all specifications for junction temperatures from `<Tmin>` °C to `<Tmax>` °C. | Inspection (pilot); Test (production) |
| Qualification | (not applicable) | The production device shall pass the JESD47 stress set (deferred track). | Test |

## DBG: debug and test access

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Test access | The pilot tile shall let the host read internal state through the SPI link with the clock stopped. | The production device shall provide an IEEE 1149.1 test access port. | Test |
| Debug clock | (not applicable) | The production device shall accept TCK up to `<f>` MHz. | Analysis |
| Observability | The pilot tile shall expose a done flag and an error flag on dedicated outputs. | The production device shall provide performance counters for MAC utilisation and DRAM traffic. | Demonstration |

- IEEE 1149.1 uses TDI, TDO, TCK and TMS with an optional TRST; IEEE 1149.7 can run on two pins (TCKC, TMSC); Arm SWD uses SWDIO and SWCLK [S10].

## CLK: clocks and resets

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Core clock | The pilot tile shall meet timing at a core clock of at least `<f>` MHz in the typical corner. | The production device shall run its NPU clock at up to `<f>` MHz at `<V>` V. | Analysis (STA) |
| Clock domains | The pilot tile shall use a single clock domain. | The device shall use `<n>` clock domains: `<list>`. | Inspection |
| Clock source | The pilot tile shall take its clock from the shuttle's clock pin. | The production device shall generate its clocks from `<reference>`. | Inspection |

- Tiny Tapeout estimates a project clock limit of around 66 MHz from the sky130 IO pad's input rating [S9]. On a shuttle with other pads, the pilot's clock target is an `[A#]` assumption until that pad data is checked.

## PROC: process, flow and RTL

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Node | The pilot tile shall be built on `<process>` (the state's `pdk`; default SkyWater SKY130) with its open PDK. | The production device shall use a node chosen in an approved ADR before G3. | Inspection |
| Flow | The pilot tile shall pass the open flow (LibreLane) and the shuttle precheck. | (commercial flow deferred) | Inspection |
| Flow runtime | The pilot design shall run through the open flow from RTL to GDS in at most `<h>` hours on `<machine>`. | (as pilot, for the reference configuration) | Test |
| RTL licence and readability | The pilot RTL shall be released under `<licence>` and stay below `<n>` lines per module. | The IP RTL shall build with open tools only. | Inspection |

- SKY130 is a mature 180–130 nm hybrid technology, and its README says the open PDK is not intended for production settings at present [S3]. SG13G2 is a 0.13 µm SiGe BiCMOS process with 1.2 V and 3.3 V gate oxides, five thin and two thick metal layers; its open PDK is classed "early access", not yet intended for production use [S14]. Record the PDK's status as a risk for the pilot.

## SAF: functional safety (automotive profile)

Only when the project state has `automotive: true`. Targets, grades and EXAMPLE rows are in `automotive-safety.md` next to this file.

| Topic | Pilot tile | Production | Verification |
| --- | --- | --- | --- |
| Safety goal | (not applicable: the pilot is not a safety element; say so in the spec sheet) | The production device shall support safety goal `<SG-xx>` at `<ASIL>`. | Inspection |
| Hardware metrics | (not applicable) | The production device shall reach an SPFM of at least `<x>` % and an LFM of at least `<y>` % for `<SG-xx>`. | Analysis |
| PMHF | (not applicable) | The production device shall keep the PMHF for `<SG-xx>` at or below `<z>` FIT. | Analysis |
| Fault reaction | The pilot tile shall flag a parity error on its error output within `<n>` cycles (only if the pilot demonstrates a safety mechanism). | The production device shall detect a fault that could violate `<SG-xx>` and reach its safe state within `<t>` ms, inside the FTTI. | Test (fault injection) |
| Safe state | (not applicable) | The production device shall, on a detected fault, `<safe-state action>`. | Test |
| Temperature grade | (not applicable) | The production device shall be qualified to AEC-Q100 Grade `<n>`, `<range>` ambient. | Test |

- G2's `automotive_requirements` check needs at least one `REQ-SAF-NNN` row; it also looks in the spec sheet for a Safety row naming an ASIL and a row naming an AEC-Q100 grade.
- Cybersecurity requirements from an ISO/SAE 21434 risk assessment stay in SEC; SAF holds the link to the safety goal.

## Other products

- **Secure microcontroller or root of trust:** PERF holds boot time, hash or signature throughput and CoreMark only when the brief names it; SEC holds the crypto engines, crypto-agility and certification target; IF holds the peripheral instance counts.
- **Configurable soft IP:** every production row describes the default configuration, plus configuration-option rows for the ranges; PKG, REL and thermal rows usually do not apply.
- **Teaching or research SoC:** the brief's own success criteria (readability, logic size, flow runtime, licence) come first; benchmark scores only if the brief names them.

## Sources

- [S1] MLCommons, MLPerf Client benchmark page (v2.5: TTFT and TPS definitions, task token lengths, accuracy thresholds), https://mlcommons.org/benchmarks/client/
- [S2] Plugin research note on NPU datasheets, "Metrics an edge NPU requirements spec should pin down" (peak TOPS = MACs × 2 × clock), `${CLAUDE_PLUGIN_ROOT}/docs/research/references/npu-datasheets.md`
- [S3] SkyWater SKY130 open-source PDK README (180nm-130nm hybrid; not intended for production settings at present), https://github.com/google/skywater-pdk
- [S4] Tiny Tapeout Sky130 template, `info.yaml` (tile about 167 × 108 µm; valid shapes), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S5] Tiny Tapeout memory specification (flip-flop and latch capacity per tile, RAM32 macro, IHP SRAM macros), https://tinytapeout.com/specs/memory/
- [S6] Tiny Tapeout GPIO specification (26 IO pins: clk, rst_n, 8 in, 8 out, 8 bidirectional; sky130 pad limits), https://tinytapeout.com/specs/gpio
- [S7] D. Das Sharma, "What's the Difference Going from PCIe 3.0 to PCIe 6.0?", Electronic Design, 2020, https://www.electronicdesign.com/industrial-automation/article/21136215/whats-the-difference-going-from-pcie-30-to-pcie-60
- [S8] JEDEC press release on JESD209-5B (LPDDR5X), Business Wire, https://www.businesswire.com/news/home/20210728005691/en/JEDEC-Publishes-New-and-Updated-Standards-for-Low-Power-Memory-Devices-Used-in-5G-and-AI-Applications
- [S9] Tiny Tapeout clock specification, https://tinytapeout.com/specs/clock/
- [S10] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009, https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf
- [S11] NIST, FIPS 202 "SHA-3 Standard: Permutation-Based Hash and Extendable-Output Functions", August 2015, https://csrc.nist.gov/pubs/fips/202/final
- [S12] NIST, "Announcing Approval of Three Federal Information Processing Standards (FIPS) for Post-Quantum Cryptography", 13 August 2024, https://www.nist.gov/news-events/news/2024/08/announcing-approval-three-federal-information-processing-standards-fips
- [S13] SkyWater PDK documentation, foundry-provided standard cell libraries (sky130_fd_sc_hd at 1.8 V), https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html
- [S14] IHP Open Source PDK README (SG13G2 process, voltages, metal stack, early-access status), https://github.com/IHP-GmbH/IHP-Open-PDK
- [S15] Tiny Tapeout IHP template, `info.yaml` (tile about 202 × 155 µm; valid shapes), https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
