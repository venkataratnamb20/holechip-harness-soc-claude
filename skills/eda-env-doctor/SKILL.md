---
name: eda-env-doctor
description: Use when npu-state doctor or npu-eda doctor reports a missing or old tool, when an npu-eda run stops with "not found; see npu-eda doctor", when config/toolchain.lock must be written or compared with the installed tools, when the user asks how to install the open EDA tools (the OSS CAD Suite with Icarus, Verilator, Yosys, SymbiYosys, EQY and cocotb; the IIC-OSIC-TOOLS container for a PDK) or the FPGA flow for an FPGA pilot, or when /soc:init or /soc:doctor needs its output explained.
---

# EDA environment doctor

## Purpose

Explain what `npu-state doctor` and `npu-eda doctor` found, decide what must be fixed now and what can wait, and plan installs for the project's pilot kind: the OSS CAD Suite for the RTL flow of S6 to S8 (lint, cocotb simulation, quick synthesis, DFT rules, formal), the IIC-OSIC-TOOLS container for the PDK and the physical flow, or the open FPGA flow for an FPGA pilot, rather than one tool at a time on the host. Keep `config/toolchain.lock` as the record of the versions the project uses. Phase 1 (S0 to S3) writes documents only, so it needs Python and git; the RTL tools matter from S6 (`${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` §5.3).

**Other SoCs:** the same checks apply; the pilot kind, not the product kind, decides which optional tools matter.

## Inputs

- `npu-state doctor` (human output) or `npu-state doctor --json` (machine output).
- `npu-eda doctor` or `npu-eda doctor --json` (S6 onward): path and version of `iverilog`/`vvp`, `verilator`, `yosys`, `sby`, `eqy`, `verible-verilog-lint`, `nextpnr-ice40` and `cocotb-config`, found on `PATH`, then in `$NPU_EDA_HOME/bin`, then in `[tools] home` + `/bin` of `eda/config.toml`.
- `config/toolchain.lock` (TOML), if it exists.
- `npu-state show --json` for the PDK (`sky130` by default, `ihp-sg13g2`, `gf180mcu`, `other` or `none`), shuttle, flow (`open`), `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle` or `none`) and `eda_vendor`.
- Whether Docker or Podman is available on the host.

## Outputs

| Path | Written by | When |
| --- | --- | --- |
| `config/toolchain.lock` | `npu-state doctor --write-lock` only | S0, and later when the user approves a toolchain change |
| `docs/decisions/ADR-NNNN-toolchain-and-pdk.md` | `decision-record` skill | When a container tag or PDK version is chosen or changed |

Never write or edit `config/toolchain.lock` by hand.

## Procedure

1. **Run the doctor.** `npu-state doctor`. It checks Python 3.11 or newer and git (required), then docker, verilator, yosys, klayout and openroad (optional, reported as warnings).
2. **Classify each line.**

   | Result | Meaning | Action in Phase 1 |
   | --- | --- | --- |
   | Required tool missing or too old | The harness CLIs or version control cannot run | Fix before G0; the CLIs need Python 3.11 or newer for `tomllib` |
   | Optional tool missing | Needed from S4 or later, not for product research | Note it; plan the container; G0 can still pass |
   | Optional tool present on the host and also in the container | Two versions can drift | Prefer the container; say which one the lock records |
   | Tool present but not on `PATH` of the shell Claude uses | Doctor cannot see it | Fix `PATH` or use the container |

3. **Write or refresh the lock.** In S0, run `npu-state doctor --write-lock`. Later, compare `npu-state doctor --json` with `config/toolchain.lock`; if versions differ, show the diff and ask the user before rewriting the lock, and record the reason in an ADR.
4. **Pick the tool profile from the pilot.**

   | Pilot | Profile | Needed before S4 |
   | --- | --- | --- |
   | `open-shuttle` | ASIC open flow in the IIC-OSIC-TOOLS container (step 5) | the container and the state's PDK |
   | `fpga` | FPGA profile (step 6) | Yosys and nextpnr for the target family; vendor tools only if the board needs them |
   | `commercial-shuttle` | ASIC open flow for early stages; commercial tools and PDK are the deferred track | the container; commercial tools are not checked |

   The state's `eda_vendor` (`synopsys`, `cadence`, `siemens` or `undecided`) is only the project's preference for the deferred commercial track, where adapters for all three vendors are planned. Report it as such; never check for, install or license commercial tools in Phase 1, and never fail a check because they are absent.
   | `none` | Documents and models only | nothing beyond Python and git until a build is planned |

   With `--pdk other` or `none`, skip PDK selection and say so; a node chosen elsewhere is recorded in an ADR, not installed.
5. **Plan the container (ASIC profile, when the user wants the EDA tools).** The IIC-OSIC-TOOLS project packages the open analog and digital flow, including yosys, openroad, librelane, klayout, magic, netgen, verilator, cocotb and iverilog, as the Docker image `hpretl/iic-osic-tools` [S1].
   1. Clone the repository and use its start scripts: `start_shell.sh` for a terminal, `start_vnc.sh` or `start_x.sh` for a desktop, `start_jupyter.sh` for notebooks [S1].
   2. Set `DESIGNS` to the project folder so it is mounted at `/foss/designs` inside the container [S1].
   3. Pin the image with `DOCKER_TAG` set to a dated release tag instead of the default `latest` [S1], and record that tag in the toolchain ADR.
   4. Select the PDK inside the container with `sak-pdk <name>` or `export PDK=<name>`; `sak-pdk` with no argument lists the installed PDKs [S1]. Map the harness names: `ihp-sg13g2` → `ihp-sg13g2`, `gf180mcu` → `gf180mcuD`, `sky130` → `sky130A` [S1].
   5. Do not pull the image or start containers yourself; give the user the commands and the image size warning, and wait for the go-ahead.
6. **FPGA profile (pilot `fpga`).** Detect, do not require. Run `command -v` for each tool and report found or missing:
   - Open flow (recommended): `yosys` (synthesis) and `nextpnr` for the device family (for example `nextpnr-ecp5`, `nextpnr-ice40`), with the family's bitstream tools (Project Trellis for ECP5, Project IceStorm for iCE40) and a programmer such as `openFPGALoader`. The OSS CAD Suite packages these as one download: extract the archive and `source` its `environment` script [S2].
   - Vendor tools (optional, only if the chosen board's device is not supported by the open flow): `vivado`, `quartus_sh`, and HLS tools such as `vitis_hls`. Report them as detected or not; never mark their absence as a failure, and never install or licence them.
   - Record the board, device and the flow chosen in a toolchain ADR; `config/toolchain.lock` holds what `npu-state doctor` found.
7. **RTL tools for S6 to S8 (`npu-eda doctor`).** The flow needs a simulator (Icarus Verilog or Verilator), Yosys and cocotb; `npu-eda doctor` exits 1 without them, and every `npu-eda` run that needs a missing tool stops with exit 2 ("<tool> not found; see npu-eda doctor"). SymbiYosys and EQY are recommended (formal and equivalence), Verible and nextpnr optional.
   1. **OSS CAD Suite (recommended).** YosysHQ's nightly archive holds Icarus, Verilator, Yosys, SymbiYosys, EQY, nextpnr and cocotb with their own Python [S2]. Download the release for the host from https://github.com/YosysHQ/oss-cad-suite-build/releases, extract it (for example to `/opt/oss-cad-suite`), and point the harness at it without changing the shell: `export NPU_EDA_HOME=/opt/oss-cad-suite`, or `[tools] home = "/opt/oss-cad-suite"` in `eda/config.toml`. Record the release date in the toolchain ADR.
   2. **Mixing with system Python.** The suite's simulators run its own Python (its `vvp` sets `PYTHONHOME`), so cocotb must come from the same suite: `npu-eda sim` puts the simulator's folder first on `PATH` when the simulator came from the suite. With a simulator from the OS instead (as in CI), install cocotb with pip; Tiny Tapeout's `test/requirements.txt` pins `cocotb==2.1.0` and `pytest==8.4.2`.
   3. **CI.** The plugin's and the project's workflows install Icarus from the OS (`apt-get install iverilog`) and cocotb from pip, as the Tiny Tapeout `test.yaml` does; the GDS action brings LibreLane and the PDK itself.
   4. Verible is not in the suite; install it from https://github.com/chipsalliance/verible/releases only if the project wants style lint (`npu-eda lint` uses it when found).
8. **Explain the result** in three parts: what blocks G0, what is fine for Phase 1, and what to install before S4 (models) and S6 (RTL) for this pilot kind.

## Quality checks

```bash
npu-state doctor
npu-state doctor --json
test -f config/toolchain.lock && echo "lock present"
npu-gate check G0          # toolchain_lock must pass
for t in yosys nextpnr-ecp5 nextpnr-ice40 openFPGALoader vivado quartus_sh vitis_hls; do command -v "$t" >/dev/null && echo "found $t" || echo "missing $t"; done   # FPGA profile only
npu-eda doctor                 # S6 onward: a simulator, Yosys and cocotb (exit 1 when missing)
npu-eda doctor --json
```

## Pitfalls

- `npu-state doctor` runs on the host. Tools that exist only inside the container show as missing; that is expected. Say so instead of installing duplicates on the host.
- The default container tag is `latest` [S1]; an unpinned tag makes runs irreproducible.
- PDK and foundry files can fall under NDA in the commercial track. Never copy them into `docs/`, prompts or web requests.
- A Python older than 3.11 lacks `tomllib`, so the harness CLIs fail before they can report anything useful; check `python3 --version` first if the doctor crashes.
- Installing tools, pulling images and changing `PATH` in shell profiles are user decisions; propose them, do not do them.
- Vendor FPGA and HLS tools need licences and large installs; an FPGA pilot does not require them when the open flow supports the device.
- Prepending the whole OSS CAD Suite `bin/` to `PATH` in a shell profile also replaces the host's `python3`; prefer `NPU_EDA_HOME` or `[tools] home`, which the harness appends after `PATH`.
- A cocotb test that fails with "Failed to import encodings module" ran system cocotb inside the suite's simulator: use the suite's `cocotb-config` (first on `PATH`), or a simulator from the OS.
- Treating the EDA vendor preference as a Phase 1 requirement sends users chasing licences they do not need yet; it is recorded for the deferred track only.

## References

- [S1] IIC-OSIC-TOOLS repository and README (image `hpretl/iic-osic-tools`, start scripts, `DESIGNS`, `DOCKER_TAG`, `sak-pdk`, PDK names), Johannes Kepler University, https://github.com/iic-jku/IIC-OSIC-TOOLS, accessed 2026-12-13.
- [S2] OSS CAD Suite (Yosys, nextpnr, Project IceStorm, Project Trellis, openFPGALoader, Icarus Verilog, Verilator, SymbiYosys, EQY, cocotb; archive plus `environment` script), YosysHQ, https://github.com/YosysHQ/oss-cad-suite-build, accessed 2026-12-17.
- cocotb: https://docs.cocotb.org/en/stable/install.html; Tiny Tapeout test requirements: https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/test/requirements.txt
- nextpnr: https://github.com/YosysHQ/nextpnr
- Open PDKs: IHP SG13G2 https://github.com/IHP-GmbH/IHP-Open-PDK, GF180MCU https://github.com/google/gf180mcu-pdk, sky130 https://github.com/google/skywater-pdk.
