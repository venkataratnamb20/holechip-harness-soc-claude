---
name: ip-integration
description: Use when S6 brings third-party or reused IP into the design - choosing an open core, pinning its version, checking its licence, wiring an AXI4-Lite, APB, SPI or Wishbone interface, recording it in the IP table of docs/design/rtl-design.md - or when G5 ip_valid is red or someone asks whether an open-source block may be used on the chip.
when_to_use: Trigger phrases include "IP", "third-party core", "open-source IP", "licence", "license", "SPDX", "AXI", "AXI4-Lite", "APB", "Wishbone", "SPI peripheral", "integrate a core", "IP table".
---

# IP integration (S6)

## Purpose

Reuse proven blocks without importing legal or functional surprises: every integrated or reused IP has a row in the IP table with a pinned version and an SPDX licence, every licence outside the permissive and open-hardware list carries an Approved waiver, and every bus interface is wired to its protocol's rules. G5 `ip_valid` checks the table and the waivers; the IP's modules also go in the Module table, so `rtl_plan_valid` and lint see them (contract §3, §4, §6). The `rtl-designer` integrates; the `chief-architect` approves licence waivers and signs the `ip` scope.

**Other SoCs:** the same table holds a RISC-V core, a UART or a crypto engine; a root of trust also records where each IP's security review is.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `business_model` (an `open-source` project may also need its own licence to be compatible with every IP), frozen paths.
- Frozen at G4: `microarch-spec.md` (Port table: Protocol, Width, Clock of each bus port), `clock-reset.md`; the project's source pack (`npu-source list`).
- `docs/design/rtl-design.md`, written from `${CLAUDE_PLUGIN_ROOT}/skills/sv-rtl-coding-standards/templates/rtl-design.md` (its `## 3. IP` section).
- `${CLAUDE_SKILL_DIR}/references/integration-checklists.md` (AXI4-Lite, APB, SPI, Wishbone, and every IP), `${CLAUDE_SKILL_DIR}/references/open-ip-sources.md`.

## Outputs

The IP table in `docs/design/rtl-design.md` (`## 3. IP`), exact header (contract §4):

```text
| ID | IP | Source | Version | License | Blocks | Interface | Note |
```

| Column | Rule |
| --- | --- |
| `ID` | `IP-NNN`, unique, never reused |
| `Source` | The repository or release URL, or an `[S#]` tag of the source pack |
| `Version` | A tag, a release or a commit hash (prefer the commit: tags can move) |
| `License` | An SPDX identifier read from the IP's LICENSE file at that version |
| `Blocks` | The `BLK-` IDs that use it |
| `Interface` | The protocol and width it connects with (`APB 32-bit`, `SPI mode 0`) |
| `Note` | Where its files are, what was changed, and the `WAIV-NNN` for a licence that needs one |

Licences that need no waiver (contract §4): `Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `CERN-OHL-P-2.0`, `CERN-OHL-W-2.0`, `CERN-OHL-S-2.0`, `SHL-0.51`, `SHL-2.1`. Any other identifier (`LGPL-2.1-only`, `GPL-3.0-or-later`, a vendor licence, none at all) needs an `Approved` waiver with Tool `ip` and Rule the IP's ID.

## Procedure

1. **Read the state and the ports.** Run `npu-state show --json`; list each port of the Port table that a reused block would serve and its Protocol, Width and Clock.
2. **Choose the IP.** Prefer a design with a test suite, a pinned release and a permissive licence (`${CLAUDE_SKILL_DIR}/references/open-ip-sources.md`); write your own when the block is small (a register slice, an SPI target) and an IP would cost more to integrate than to write. Size it against `block-budget.md`: a full AXI crossbar does not fit a Tiny Tapeout tile.
3. **Pin and read the licence.** Record the commit hash and copy the IP's files at that commit into the project (`rtl/ip/<name>/`, or `pilot/tt/src/` for the tile, which builds only `src/`); keep its LICENSE and NOTICE beside them. Read the licence from the file, not from a web page, and write its SPDX identifier. Pin the repository in the source pack (`npu-source add`) when you cite it as `[S#]`.
4. **Integrate.** Rename or prefix its modules if they could clash (a module called `fifo` will); add its files to `eda/config.toml`'s `sources` in compile order; map its clock and reset to the S5 clocks and the reset synchronizers; tie unused inputs to constants and collect unused outputs in an `_unused` wire; walk the protocol's checklist in `${CLAUDE_SKILL_DIR}/references/integration-checklists.md` for every bus it uses.
5. **Record it**: an IP table row, a Module table row per module of the IP that the design uses (Block, Target, Status), and the waiver for a licence outside the list (Status `Proposed`, Approver `chief-architect`; `waiver-management`).
6. **Lint and test it like your own RTL.** `npu-eda lint` covers the IP's files; waive vendor warnings with the IP's ID in the reason instead of editing the vendor's code. Its bus behaviour is checked by the benches (`cocotb-testbench`) like any other block.
7. **Sign off**: ask the `chief-architect` to approve the licence waivers and to add `ip` to their Sign-off row in `rtl-design.md`.

## Quality checks

```bash
npu-trace validate docs/design/rtl-design.md
npu-eda lint --target pilot
npu-gate check G5
```

- `ip_valid`: IP table rules (ID, Source, Version, SPDX License, Blocks); every licence outside the list has an `Approved` `ip` waiver.
- `rtl_plan_valid`: the IP's modules are in the Module table and their files declare them.
- `waivers_valid`: the `ip` waivers are not expired and their Approver differs from their Owner.

## Pitfalls

- **Licence from a README badge**: read the LICENSE file at the pinned commit; repositories change licence between versions.
- **"Open source" is not "permissive"**: GPL and LGPL hardware licences carry obligations on the chip and its documentation; they need the waiver and a decision record.
- **A branch, not a commit**: `main` today is not the code that was reviewed.
- **Combinational paths through a bus**: AXI forbids a combinational path from an input to an output of an interface; a valid that waits for ready deadlocks.
- **Module-name collisions**: two IPs that each define `sync_2ff` break elaboration or, worse, pick the wrong one silently in simulation.
- **IP outside the tile's `src/`**: the Tiny Tapeout flow builds nothing else; `npu-eda tt check` reports a listed source that is missing.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§3 `IP-NNN`, §4 IP table and the licence list, §6 `ip_valid`).
- SPDX licence list: https://spdx.org/licenses/
- AMBA AXI and ACE protocol specification (AXI4-Lite): https://developer.arm.com/documentation/ihi0022/latest/
- AMBA APB protocol specification: https://developer.arm.com/documentation/ihi0024/latest/
- Wishbone B4 specification: https://cdn.opencores.org/downloads/wbspec_b4.pdf
- Checklists and sources: `${CLAUDE_SKILL_DIR}/references/integration-checklists.md`, `${CLAUDE_SKILL_DIR}/references/open-ip-sources.md`
