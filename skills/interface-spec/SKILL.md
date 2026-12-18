---
name: interface-spec
description: Use when specifying the chip's external interfaces at S3 (host bus such as PCIe, AXI, USB or SPI with data and address widths; memory such as LPDDR, SRAM or flash; debug such as IEEE 1149.1 JTAG, two-pin IEEE 1149.7 or Arm SWD; peripherals such as UART, I2C, SPI and GPIO with instance counts; clocks, resets and IO pins), when fitting the pilot into a Tiny Tapeout or other shuttle pin budget, or when docs/product-research/requirements/interfaces.md is created, edited or reviewed.
when_to_use: Trigger phrases include "interfaces", "host interface", "PCIe lanes", "LPDDR", "JTAG", "SWD", "peripherals", "how many UARTs", "pin map", "pinout", "how many IO pins", "Tiny Tapeout pins".
paths: docs/product-research/requirements/interfaces.md
---

# Interface specification (S3)

## Purpose

List every interface that crosses the chip (or IP) boundary, with its standard, width, rate, purpose and the requirements it serves, for the **production** device and for the **pilot** when the project has one. The interface spec fixes what S4 (NoC and memory sizing), S5 (IP integration, register map, DFT) and S13 (board) build against, and it is where the pilot's tight shuttle pin budget is proven to close. It is written after the PPA budget and reads memory widths and bandwidths from it.

The `requirements-engineer` writes the file; the `chief-architect` owns the rate and width numbers (contract §8). The SRS keeps one `REQ-IF-*` row per interface or peripheral type, and the rows here link back.

**Other SoCs:** for a microcontroller or root of trust, the peripherals are most of the spec: run the peripheral-selection step (step 4) with the role checklist in the reference, and give instance counts, not one of each.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model`, `pdk` (default `sky130`); the shuttle chosen in S1 (`shuttle-selection`).
- `docs/product-research/requirements/ppa-budget.md`: written before this skill. The `DRAM bandwidth` tree sets the memory interface width and rate; the `SRAM capacity` tree sets on-chip memory sizes. If a tree is missing, take the cap from the SRS `REQ-MEM-*` row, tag it, and ask the chief-architect to add the tree.
- `docs/product-research/requirements/srs.md`: `REQ-IF-*`, `REQ-MEM-*`, `REQ-DBG-*`, `REQ-CLK-*`, `REQ-SEC-*` (boot, debug lock), `REQ-PKG-*` rows.
- `docs/product-research/requirements/prd.md`: form factor, host type and use cases (they drive the peripheral roles).
- `docs/product-research/competition/competitors.md`: interfaces of competing products.
- `${CLAUDE_SKILL_DIR}/templates/interfaces.md`: template with production and pilot tables and a pin map.
- `${CLAUDE_SKILL_DIR}/references/interface-catalogue.md`: host bus, memory and debug facts, Tiny Tapeout IO facts, and the microcontroller and root-of-trust peripheral role checklist, each with a source.

## Outputs

`docs/product-research/requirements/interfaces.md` (contract §2) with: the H1, the document control table (phase1-update-1 §4; Document `{{DOC_PREFIX}}-PR-INTERFACES`, Owner `requirements-engineer`), a short block naming the budget and SRS it reads, `## 1. Production interfaces`, `## 2. Pilot tile interfaces` (with a `### Pin map`, when the project has a shuttle pilot), `## 3. Electrical and timing notes`, `## 4. Open items`, `## Sources`, `## Assumptions` and, last, `## Revision history` (`| Version | Date | Author | Change |` with a row for the current Version).

Interface tables use this exact header (contract §4):

```text
| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
```

| Column | Rule |
| --- | --- |
| `Interface` | Unique name; one row per peripheral instance group, with the count in `Width/lanes` or the name ("UART ×2") |
| `Type` | `Host`, `Memory`, `Debug`, `Clock` or `IO` |
| `Standard` | Standard and version (`PCI Express 4.0`, `JEDEC JESD209-5B`, `IEEE 1149.1`, `AMBA AXI4`), or `—` for custom pins |
| `Width/lanes` | Lanes, bits, pins or instances, with a tag; for a bus port give data width and address width ("64-bit data, 32-bit address"), plus ID width and burst support for AXI |
| `Rate` | Per-lane or per-pin rate with unit and tag, or `—` for static pins |
| `Purpose` | What crosses it, and the role for a peripheral |
| `Req` | One or more `REQ-` IDs |

## Procedure

1. **Read the requirements and the budget.** List the SRS rows that name an interface, a bandwidth, a debug or boot need, the PRD's form factor and use cases, and the budget's DRAM-bandwidth and SRAM-capacity trees. Start from `${CLAUDE_SKILL_DIR}/templates/interfaces.md`: fill the control table (Document `{{DOC_PREFIX}}-PR-INTERFACES` with the prefix recorded in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `requirements-engineer`) and the first `## Revision history` row; raise the minor version with a revision row for each review round.
2. **Choose the host bus by integration style:** PCIe for a module or card, AXI (or OBI, APB, TileLink) for an IP block, USB for a plug-in stick, SPI for the pilot or a microcontroller companion. Record the choice and alternatives in an ADR if the PRD does not force it.
3. **Write data and address width for every bus port.** For each port the chip exposes or masters, give role (manager or subordinate), data width, address width, and for AXI the ID width and burst support; for the configuration port give its address space. Address width fixes the reachable memory map and register space, so do not leave it to S5.
4. **Select peripherals (microcontroller, root of trust, SoC with IO).** Walk the role checklist in the reference (console, manufacturing and test, management, host or TPM link, external flash, firmware update, debug, expansion, platform signals, timekeeping, security functions). For each role pick the peripheral type: UART, SPI host, SPI device, I2C (host and device), GPIO width, USB device, timers and watchdog, crypto engines. Then count instances: roles that run at the same time get separate instances, each target board or product variant can add one, and pin multiplexing can give more instances than pads. Write one row per peripheral type with its instance count, and one `REQ-IF-*` row per type in the SRS.
5. **Size the memory interface from the budget.** Peak bandwidth = rate per pin × bus width ÷ 8. Pick width and rate so that peak × an assumed efficiency covers the `DRAM bandwidth` root; write the efficiency as an `[A#]`.
6. **Choose debug access.** IEEE 1149.1 JTAG by default for production; two-pin IEEE 1149.7 or Arm SWD when pins are scarce. Take the TCK rate from the debug module's constraint, not a bench guess, and carry it to a SPEC row if it matters to users. Tie it to the debug-lock requirement.
7. **List clocks, resets and sideband pins** (throttle, wake, fault, interrupt with polarity).
8. **Build the pilot pin budget** when `pilot` is a shuttle. A Tiny Tapeout digital project has 8 dedicated inputs, 8 dedicated outputs, 8 bidirectional pins (with per-pin output enable), clock and reset; analog pins exist only for analog projects that book and pay for them (see the catalogue). Put the host link on the bidirectional pins (SPI target), status on the outputs, mode and handshake on the inputs, and write a pin map with one row per pin: signal, direction, and `unused` where nothing is assigned. Give the test access its pins now (test mode, scan enable, scan in, scan out, or the debug port that carries them): this document is frozen at G2, S5's DFT plan may only use the pins this map gives it, and a pin that changes signal or direction later needs an ECO. Use the Pmod pin order where a standard peripheral is used. If it does not fit, change the design (serialize more) or raise a `RISK-`. For an `fpga` pilot, map to the board's connectors instead; for `none`, leave section 2 out.
9. **Check pad limits.** The Tiny Tapeout GPIO page's frequency and drive limits are for the sky130 pad, which is the default PDK's; for a shuttle on another PDK (for example IHP), write an `[A#]` and an open item until that pad data is read. Keep pilot IO rates well below the limit.
10. **Fill the tables.** Every number tagged; `Req` filled; every row marked as production or pilot by its section.
11. **Write the open items** for anything unconfirmed (owner, due gate, linked risk). Never leave an unconfirmed value as a placeholder word in a table.
12. **Validate** with the Quality checks.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements/interfaces.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/requirements/interfaces.md
npu-trace matrix --write
npu-gate check G2
```

- `npu-trace validate docs/product-research/requirements/interfaces.md` passes: header exact, Interface, Type, Purpose and Req filled, Req holds only `REQ-` IDs, no placeholder words or lone `?`.
- Every `REQ-IF-*` row in the SRS appears in at least one interface row, and every interface row names at least one REQ.
- Every bus port states data and address width; every peripheral type states its instance count and the roles behind it.
- The pilot pin map uses no more pins of each kind than the shuttle provides, the count line says how many are used, and every pin has a row with its direction, the test-access pins included (G3-H20 and G4-H8 read the map against the S5 ports).
- Memory width × rate covers the budget's DRAM-bandwidth root with the stated efficiency.
- Every number carries a tag listed in `## Sources` or `## Assumptions`.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker or `{{DOC_PREFIX}}`, and `npu-gate check G2` fails on it.
- G2's `docs_versioned` check passes: control table after the H1 and a revision row for the current Version.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **One of each.** "The usual microcontroller IO" turned into one UART, one I2C and one SPI misses the console, manufacturing, management and expansion roles; count instances per role.
- **Data width only.** A bus port without address width leaves the memory map and register space undefined.
- **Peak equals sustained.** DRAM and PCIe peak rates are never reached in practice; state the efficiency assumption.
- **Forgetting sideband pins.** Wake, throttle, reference clock request and reset pins cost package balls and board routing.
- **Pilot pin overrun.** The debug port, the host link and status lines all share 24 user pins; budget them together.
- **Using the wrong pad data.** The Tiny Tapeout GPIO limits quoted on its page are for sky130 pads.
- **Unlocked debug.** A JTAG port with no lock requirement contradicts secure boot; link it to `REQ-SEC-*`.
- **Standard without version.** "PCIe" or "LPDDR" alone is ambiguous; name the version and the standard number.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §2, §4 (Interface table), §6 (G2); amendment `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md` §3 (layout v2), §4 (versioning).
- Plan: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope" (PCIe Gen4/5 x4 for a module, AXI for IP, JTAG and IJTAG) and the pilot target.
- PCIe per-lane rates: https://www.electronicdesign.com/industrial-automation/article/21136215/whats-the-difference-going-from-pcie-30-to-pcie-60
- JEDEC JESD209-5B (LPDDR5X): https://www.businesswire.com/news/home/20210728005691/en/JEDEC-Publishes-New-and-Updated-Standards-for-Low-Power-Memory-Devices-Used-in-5G-and-AI-Applications
- JTAG, IEEE 1149.7 and SWD pins: https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf
- Tiny Tapeout: GPIO https://tinytapeout.com/specs/gpio, clock https://tinytapeout.com/specs/clock/, pinouts https://tinytapeout.com/specs/pinouts/, analog https://tinytapeout.com/specs/analog/, template https://github.com/TinyTapeout/ttsky-verilog-template
