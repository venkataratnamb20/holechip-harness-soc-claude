# Harness tooling: MCP servers for the chip flow

Researched 13 December 2026 for the harness plan ([PLAN.md](../../PLAN.md)). Star counts and push dates come from the GitHub search API that day. Items marked **[unverified]** were not checked against a primary page.

## Chip design

| Domain | Repo | Exposes | Stars / last push | Maturity |
| --- | --- | --- | --- | --- |
| OpenROAD | https://github.com/The-OpenROAD-Project/OpenROAD-MCP | 10 tools: interactive sessions, read-only query, metrics, report images | 40 / 2026-12-09 | Official, active |
| Yosys, Icarus, OpenLane, KLayout | https://github.com/NellyW8/MCP4EDA | Synthesis, simulation, OpenLane in Docker, PPA reports | 115 / 2025-07-29 | Research prototype, stale |
| Simulation debug | https://github.com/gokeshenzhen/TraceWeave | Correlates VCS/Xcelium/Verilator logs with waveforms | 144 / 2026-12-09 | Active |
| Waveforms | https://github.com/Tencent/wave-mcp | About 34–37 tools: drivers, X tracing, waveform diff; FST/VCD/FSDB | 314 / 2026-11-20 | Best in class |
| SystemVerilog | https://github.com/ariklapid/pyslang-mcp | Read-only slang parsing and diagnostics | 24 / 2026-06 | Early |
| SystemVerilog | https://github.com/keplertech/naja-scope | Hierarchy and connectivity tracing | 23 / 2026-12 | Beta |
| cocotb | https://github.com/zesun33/mcp-cocotb | Runs testbenches | 1 | Experimental |
| KLayout | https://github.com/caidish/KlayoutClaw | pya scripts, screenshots; macOS only | 42 / 2026-11 | Early |
| KLayout | https://github.com/klinkdev2026/klayout-klink | RPC plugin plus MCP bridge | 51 / 2026-12 | Early |
| KLayout | https://github.com/aycandv/klayout-mcp | Read-only inspection, batch DRC | 3 | Experimental |
| SPICE | https://github.com/Cognitohazard/ltspice-mcp | LTspice and ngspice circuits | 106 / 2026-12 | Active |
| SPICE | https://github.com/clanker-lover/spicebridge | ngspice simulation | 53 / 2026-04 | Early |
| Vivado | https://github.com/mapleleavessssssss-wq/vivado-mcp | 30 tools | 181 / 2026-11 | Active |
| Vivado | https://github.com/coreyhahn/vivado_mcp | Persistent Tcl session | 75 / 2026-02 | Early |
| FPGA multi-vendor | https://github.com/LNC0831/SynthPilot | Vivado, Quartus, Anlogic | 58 / 2026-08 | Early |
| Open flows | https://github.com/AuroralDiffraction/IIC-OSIC-MCP | ngspice, Magic, KLayout, LibreLane in IIC-OSIC-TOOLS | 1 / 2026-12 | Experimental (README not read) |

- **No dedicated server was found** for Magic/Netgen, Xyce or PDK browsing.
- **Prior art (bundles):**
  - [vibe-ic](https://github.com/vibeic/vibe-ic) (34 stars, Apache-2.0): a Claude Code plugin with an EDA MCP server, spec to DRC/LVS on sky130A, gf180mcuD and ihp-sg13g2. Its benchmarks are self-reported.
  - [chipleap](https://github.com/danieltyukov/chipleap) (8 stars, MIT): AI workload such as Llama 3.2 1B → accelerator search → SystemVerilog → LibreLane GDS on IHP SG13G2.

## Literature, documents and general-purpose servers

| Need | Repo | Stars |
| --- | --- | --- |
| arXiv | https://github.com/blazickjp/arxiv-mcp-server | 3.3k |
| Multi-source papers | https://github.com/openags/paper-search-mcp | 3.3k |
| Semantic Scholar | https://github.com/zongmin-yu/semantic-scholar-fastmcp-mcp-server | 166 |
| IEEE Xplore | https://github.com/danieltyukov/ieee-mcp | 9 (check IEEE terms) |
| PDF / datasheets | https://github.com/I-CAN-hack/pdf-mcp | 83 |
| GitHub | https://github.com/github/github-mcp-server | 35k |
| Linear | `https://mcp.linear.app/mcp` ([docs](https://linear.app/docs/mcp)) | official |
| Notion | https://github.com/makenotion/notion-mcp-server | 4.7k |
| Library docs | https://github.com/upstash/context7 | 66k |
| Filesystem | https://github.com/modelcontextprotocol/servers | 93k |
| draw.io | https://github.com/jgraph/drawio-mcp | 6k |
| Mermaid | https://github.com/hustcc/mcp-mermaid | 656 |

## Commercial agentic EDA (2026)

- **Synopsys AgentEngineer / Autopilot.**
  - Announced 11 March 2026 ([press release](https://news.synopsys.com/2026-03-11-Synopsys-Outlines-Vision-for-Engineering-the-Future)).
  - AMD and Microsoft workflows followed in July 2026 ([press release](https://news.synopsys.com/2026-07-27-Synopsys-Advances-Agentic-AI-Chip-Design-with-AMD-and-Microsoft)).
  - GA is planned for the end of 2026 ([Tom's Hardware](https://www.tomshardware.com/uk/tech-industry/semiconductors/synopsys-debuts-autopilot-platform-for-developing-chips-autonomously-using-ai-new-agentengineer-platform-is-poised-for-general-availability-by-the-end-of-2026)).
  - No MCP interface is mentioned.
- **Cadence ChipStack AI Super Agent.**
  - Announced 10 February 2026, in early access ([press release](https://www.cadence.com/en_US/home/company/newsroom/press-releases/pr/2026/cadence-unleashes-chipstack-ai-super-agent-pioneering-a-new.html)).
  - No MCP interface is mentioned.
- **Siemens Questa One Agentic Toolkit.**
  - Announced 27 February 2026: five agents exposed through MCP. It explicitly supports Claude Code ([press release](https://news.siemens.com/en-us/questa-one-agentic-ai-toolkit/)).
- **Siemens Fuse EDA AI Agent.**
  - Announced 16 March 2026: MCP orchestration across Questa, Calibre, Aprisa, Tessent and Solido ([press release](https://news.siemens.com/en-us/siemens-fuse-eda-ai-agent/)).
- **Takeaway:** only Siemens documents an MCP path with Claude Code. Synopsys and Cadence will most likely connect through Tcl/CLI wrappers.
