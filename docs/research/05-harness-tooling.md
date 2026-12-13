# Research note 5: harness tooling (plugin format, MCP servers, EDA tools)

Researched 13 December 2026 for the subagent, skill, hook and MCP sections of [PLAN.md](../PLAN.md). Star counts and push dates come from the GitHub search API that day. Items marked **[unverified]** were not checked against a primary page.

## A. Claude Code plugin format

Official docs:
- [Plugins reference](https://code.claude.com/docs/en/plugins-reference)
- [Components](https://code.claude.com/docs/en/plugins/components)
- [Hooks](https://code.claude.com/docs/en/hooks)
- [Skills](https://code.claude.com/docs/en/skills)
- [Subagents](https://code.claude.com/docs/en/sub-agents)
- [MCP](https://code.claude.com/docs/en/mcp)
- [Output styles](https://code.claude.com/docs/en/output-styles)
- [Marketplaces](https://code.claude.com/docs/en/plugin-marketplaces)

### Layout

All folders sit at the plugin root, not inside `.claude-plugin/`.

```text
.claude-plugin/plugin.json   # optional manifest
skills/<name>/SKILL.md       # preferred over commands/
commands/*.md                # legacy flat commands
agents/*.md                  # subfolders become part of the agent name
hooks/hooks.json             # wraps the event map in {"hooks": {...}}
.mcp.json  .lsp.json  output-styles/  workflows/  themes/  monitors/monitors.json
bin/                         # added to the Bash tool's PATH while the plugin is enabled
```

- A `CLAUDE.md` at the plugin root is **not** loaded; put that guidance in skills.
- Validate with `claude plugin validate [--strict]`.

### `plugin.json`

- **Required:** `name` (kebab-case) is the only required field. Every component is namespaced under it, for example `/plugin:skill`.
- **Metadata:** `displayName`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`.
- **Compatibility:** `engines{"claude-code": semver}`, `dependencies`, `network{hosts}`.
- **User config:** `userConfig` (`type`, `title`, `description`, `required`, `default`, `options`, `multiple`, `sensitive`, `min`/`max`).
- **Component paths:** `skills` adds to the default folder; `commands`, `agents`, `outputStyles` and `workflows` replace theirs; `hooks`, `mcpServers` and `lspServers` merge with their default files. Paths must start with `./`.
- **Variables:**
  - `${CLAUDE_PLUGIN_ROOT}` is the install directory and changes on update, so never keep state there.
  - `${CLAUDE_PLUGIN_DATA}` persists across updates.
  - `${CLAUDE_PROJECT_DIR}` is the project root.
  - Config values are available as `${user_config.KEY}` or the env var `CLAUDE_PLUGIN_OPTION_<KEY>`.
  - None of these are set inside Bash-tool commands.

### Skills

- **Frontmatter:** `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context: fork`, `agent`, `background`, `hooks`, `paths` (globs that auto-activate the skill), `shell`, `metadata`.
- Commands and skills are merged. A plugin skill is invoked as `/plugin:skill`.
- The body can use `$ARGUMENTS`, `$0`/`$1`, `${CLAUDE_SKILL_DIR}`, and `` !`cmd` `` to inject command output.
- Keep `SKILL.md` under 500 lines and put the rest in supporting files.

### Subagents

- **Required:** `name` and `description`.
- **Optional:** `tools`, `disallowedTools`, `model` (`sonnet`, `opus`, `haiku`, `fable`, a full ID, or `inherit`), `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory` (`user`, `project` or `local`), `background`, `effort`, `isolation: worktree`, `color`.
- **Plugin agents ignore `hooks`, `mcpServers`, `permissionMode` and `initialPrompt`.** Ship those through `hooks/hooks.json` and `.mcp.json` instead.

### Hook events

The hooks page lists 35 events, but its summary says 36. Check the list again before freezing it.

| Event | Matcher | Exit 2 blocks? |
| --- | --- | --- |
| SessionStart | startup / resume / clear / compact / fork | No |
| Setup | init / maintenance | No |
| UserPromptSubmit | none | Yes |
| UserPromptExpansion | command name | Yes |
| PreSkillShellCommand | Bash / PowerShell | Yes |
| PreToolUse | tool name | Yes |
| PermissionRequest | tool name | No (JSON decision) |
| PermissionDenied | tool name | No |
| PostToolUse | tool name | No |
| PostToolUseFailure | tool name | No |
| PostToolBatch | none | Yes |
| Notification | notification type | No |
| MessageDisplay | none | No |
| SubagentStart | agent type | No |
| SubagentStop | agent type | Yes |
| TaskCreated | none | Yes |
| TaskCompleted | none | Yes |
| Stop | none | Yes |
| StopFailure | error type | No |
| Interrupt | user / session / system | No |
| TeammateIdle | none | Yes |
| InstructionsLoaded | load reason | No |
| ConfigChange | settings source | Yes (except policy settings) |
| CwdChanged | none | No |
| DirectoryAdded | slash_command / register_repo_root | No |
| FileChanged | literal filenames | No |
| WorktreeCreate | none | Yes (any non-zero) |
| WorktreeRemove | none | Yes (any non-zero) |
| PreCompact | manual / auto | Yes |
| PostCompact | manual / auto | No |
| PreModelSwitch | model name | Yes |
| PostModelSwitch | model name | No |
| Elicitation | MCP server name | Yes |
| ElicitationResult | MCP server name | Yes |
| SessionEnd | clear / resume / logout / prompt_input_exit / other | No |

### Hook mechanics

- **Handler types:** `command`, `http`, `prompt`, `agent`, `mcp_tool`. Shared fields are `if`, `timeout`, `statusMessage` and `once`. Command hooks also take `args`, `async`, `asyncRewake`, `shell` and `onFailure`.
- **Exit codes:**
  - 0 means success, and stdout is parsed as JSON. On UserPromptSubmit, UserPromptExpansion, SessionStart and PostModelSwitch, plain-text stdout is added as context.
  - 2 blocks, with stderr as the reason.
  - Any other code is a non-blocking error unless `"onFailure":"block"` is set.
- **Common JSON fields:** `continue`, `stopReason`, `suppressOutput`, `systemMessage`, `decision`/`reason`, and `hookSpecificOutput.additionalContext` (capped at 10k characters).
- **PreToolUse:** `permissionDecision` is `allow`, `deny`, `ask` or `defer`. Precedence across hooks is deny > defer > ask > allow. `updatedInput` replaces the whole tool input.
- **Stop and SubagentStop:** `decision:"block"` plus a reason keeps Claude working. Check `stop_hook_active` to avoid a block that never clears. There is a cap of 8 consecutive blocks, adjustable with `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`.

### MCP, output styles and marketplaces

- **MCP:**
  - `.mcp.json` holds `{"mcpServers": {...}}`, with `${VAR}` and `${VAR:-default}` expansion.
  - Plugin servers start automatically. Their tools are named `mcp__plugin_<plugin>_<server>__<tool>`, so hook matchers must use that full name.
- **Output styles:** frontmatter `name`, `description`, `keep-coding-instructions`, and the plugin-only `force-for-plugin`.
- **Marketplaces:**
  - `.claude-plugin/marketplace.json` needs `name`, `owner` and `plugins[]`.
  - Install with `claude plugin marketplace add owner/repo`, then `claude plugin install p@mkt`.

## B. Existing MCP servers relevant to the flow

### Chip design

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

### Literature, documents and general-purpose servers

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

### Commercial agentic EDA (2026)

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

## C. Open-source command-line tools by stage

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

### Open shuttles in 2026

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

## D. Commercial equivalents by stage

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
