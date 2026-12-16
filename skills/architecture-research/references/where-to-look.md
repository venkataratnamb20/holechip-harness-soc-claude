# Where to look for reference architectures

Guidance for the `architecture-research` skill. It lists where NPU and accelerator architectures are published, which open-source designs are worth a row, and what to extract from each kind of source. It is plugin guidance, not a project source: cite the original paper, repository file or datasheet, pinned with `npu-source`, never this page.

## 1. Venues and archives

| Kind | Where | What it gives | Search tip |
| --- | --- | --- | --- |
| Architecture conferences | ISCA, MICRO, HPCA, ASPLOS (ACM Digital Library, IEEE Xplore); many papers also on arXiv | Dataflow, array organisation, memory hierarchy, simulated or measured performance and energy | Search the title on arXiv first: https://arxiv.org/list/cs.AR/recent |
| Design automation | DAC, ICCAD, DATE | Generators, design-space exploration, open-source flows | Gemmini, ZigZag and Timeloop papers sit here |
| Chip papers | ISSCC, VLSI Symposium, JSSC | Measured silicon: process, area, clock, TOPS/W at a stated voltage and precision | The measured numbers are the strongest evidence; note voltage, precision and sparsity of each figure |
| Industry disclosures | Hot Chips (https://hotchips.org), vendor architecture whitepapers | Block diagrams and peak numbers of shipping parts | Peak numbers are often at sparse or lowest precision; record the conditions |
| Preprints | arXiv cs.AR and cs.LG | Recent designs, LLM-specific accelerators | Check the venue and date; a preprint is `Medium` confidence until published |

## 2. Open-source designs

Open designs give the most complete evidence: the configuration file states the exact parameters.

| Design | Repository and primary documents | Extract |
| --- | --- | --- |
| Gemmini | https://github.com/ucb-bar/gemmini (`Configs.scala`), https://arxiv.org/abs/1911.09925 | Mesh and tile size, dataflow option, input and accumulator types, scratchpad and accumulator sizes |
| NVDLA | https://github.com/nvdla/hw (`spec/defs/nv_small.spec`, `nv_full.spec`), https://nvdla.org/primer.html | MAC atomics, convolution buffer, post-processing engines (SDP, PDP, CDP), memory interfaces |
| VTA | https://github.com/apache/tvm-vta (`config/vta_config.json`), https://arxiv.org/abs/1807.04188 | GEMM intrinsic shape, buffer sizes, decoupled access-execute pipeline |
| Coral NPU | https://github.com/google-coral/coralnpu, https://developers.google.com/coral/guides/hardware/arch_ml | Matrix engine MACs per cycle, vector length, TCM sizes, data types |
| Eyeriss | http://eyeriss.mit.edu, JSSC 2017 https://doi.org/10.1109/JSSC.2016.2616357 | PE count, row-stationary dataflow, global buffer, measured energy |
| Other open accelerators | Search GitHub topics such as `systolic-array`, `npu`, `dnn-accelerator`; check licence and activity | Only designs with a stated configuration; skip abandoned forks |

## 3. Datasheets and vendor documents

Shipping NPUs (edge modules, client NPUs, licensable IP) publish product briefs and datasheets. They state peak TOPS, precisions, power and interfaces, but rarely the dataflow or the memory hierarchy. Use them for the gap-to-specification comparison and for `Peak TOPS` and `TOPS/W` when the conditions are given; set `Dataflow` to `other` when it is not documented. The S2 competitor table already holds many of them: cite its `COMP-` row in prose rather than re-mining it.

## 4. What to extract, and how to record it

- One row per architecture, at one named configuration (the default configuration of a generator, the measured chip of a paper).
- Copy each value as the source states it, with the page; convert units only when the column demands it (KB, TOPS) and say so in an assumption.
- `n/a` when the source is silent. A value you derived (operations per MAC times MACs times clock) is not a published value: put it in prose with an `[A#]` tag.
- Confidence: `High` for a primary source that states the value explicitly; `Medium` for a secondary source, a preprint or a value read from a figure; `Low` for an estimate.
- Respect the project's `as_of`: a design or value first published after it is out of scope.

## 5. Techniques worth a row

| Category | Examples to look for |
| --- | --- |
| dataflow | weight-, output-, row-stationary; run-time-selectable dataflow; outer-product engines |
| numerics | INT4 weights with INT8 activations; FP8; block floating point and OCP microscaling (MX) formats |
| sparsity | structured 2:4 sparsity; zero-skipping; weight pruning support |
| memory | weight compression decompressed in the DMA; KV-cache quantisation; on-chip weight residency |
| non-gemm | fixed-function softmax and norm units; programmable vector units; lookup-table activations |
| interconnect | NoC versus crossbar; multicast of weights to PEs |
| scheduling | decoupled access-execute queues; layer fusion; on-chip schedulers that let the host sleep |
| power | clock gating per PE row; power-gated SRAM banks; DVFS |

## 6. Repository sources and refused downloads

- **Configuration files from a dated commit.** For an open design, pin the configuration file itself, at a commit dated on or before `as_of`, rather than a branch: `git clone --filter=blob:none --sparse <repository> /tmp/<design>`, then `git -C /tmp/<design> rev-list -1 --before=<as_of> HEAD` to find the commit, `git -C /tmp/<design> checkout <commit>` and `git -C /tmp/<design> sparse-checkout set <folder>`, and finally `npu-source add /tmp/<design>/<path> --url <repository>/blob/<commit>/<path>`. The commit in the URL is the evidence of the date; cite the file and line in `## Sources`.
- **A refused host.** When a sandbox's network policy refuses a host (some sessions refuse arxiv.org or conference sites), ask the user to save the file from a browser and run `npu-source add <file> --url <url>`. Until then, list the source by URL marked "not pinned: download refused <date>", give rows that rest on it at most `Medium` confidence, and name it among the survey's gaps; do not let an unpinned source carry a row alone.
- **Plain-text sources.** Configuration files (`.scala`, `.json`, `.spec`) are read with the file reader, not `npu-source text`; quote the line you cite.

## 7. Other SoCs

For a microcontroller, a root of trust or a security subsystem, the reference designs are open SoC platforms and security cores rather than NPUs:

| Design | Repository and primary documents | Extract |
| --- | --- | --- |
| OpenTitan | https://github.com/lowRISC/opentitan, https://opentitan.org/book/ | Secure boot flow, crypto engines (AES, HMAC, KMAC, OTBN big-number engine), memory map, countermeasures |
| Caliptra | https://github.com/chipsalliance/caliptra-rtl | Root-of-trust subsystem: crypto blocks, mailbox, key vault |
| Ibex | https://github.com/lowRISC/ibex | Small RISC-V core: pipeline options, area and CoreMark figures per configuration |
| X-HEEP | https://github.com/esl-epfl/x-heep | Configurable RISC-V microcontroller with accelerator ports, memory banks, power domains |
| Croc | https://github.com/pulp-platform/croc | Minimal open-PDK RISC-V SoC taped out on an open shuttle: area, clock and memory of a pilot-sized SoC |

Pin their repository files from a dated commit (§6); many of their documents live in the repository itself.

