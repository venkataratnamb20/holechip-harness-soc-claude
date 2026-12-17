---
name: sdc-constraints
description: Use when S6 writes or reviews the timing constraints of a target - constraints/sdc/pilot.sdc or production.sdc with a create_clock per clock of the frozen Clock table, IO delays and exceptions that carry their reason - when the Tiny Tapeout tile needs a second clock on a ui_in pin, or when G5 sdc_valid or the SDC lint hook is red.
when_to_use: Trigger phrases include "SDC", "timing constraints", "create_clock", "set_input_delay", "false path", "multicycle", "clock groups", "CLOCK_PERIOD", "PNR_SDC_FILE", "second clock on a pin".
paths:
  - constraints/sdc/*.sdc
---

# Timing constraints (S6–S11)

## Purpose

Tell synthesis and static timing analysis what the clocks are, when the pins change, and which paths are deliberately not timed, so that the timing the flow closes is the timing the chip needs. In S6 the SDC must be complete and justified: G5 `sdc_valid` checks that every clock of the frozen Clock table that the target builds has `create_clock -name <Clock>` with `-period` equal to `1000 / Frequency (MHz)` within 0.5 %, that every exception carries a reason or a waiver, and that every port except the clocks and the reset has an IO delay or an Approved `sdc` waiver; the hook re-checks the file on every edit (contract §6, §11 hook 14). The `rtl-designer` writes one file per target, `constraints/sdc/<target>.sdc`; S9 to S11 refine it for sign-off timing with OpenSTA.

**Other SoCs:** identical; a microcontroller adds its RTC and JTAG TCK clocks, each with its own group.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk`, frozen paths.
- Frozen at G4: `docs/architecture-and-plan/micro-architecture/clock-reset.md` (Clock table: name, source, Frequency (MHz), blocks; CDC table: which clocks are related), `microarch-spec.md` (Port table: each external port's clock).
- `eda/config.toml`: each target's `sdc` path and `top`; for an open-shuttle pilot, the tile's `src/config.json` (`CLOCK_PERIOD`, `CLOCK_PORT`) and `tile-integration.md` (which pin carries which port).
- `${CLAUDE_SKILL_DIR}/templates/pilot.sdc`: template.

## Outputs

`constraints/sdc/<target>.sdc` (the `sdc` of each target in `eda/config.toml`), plain SDC (Tcl) with these parts in order: clocks, clock groups, reset, input delays, output delays, exceptions. Its review is recorded by the `sdc` scope of the `rtl-designer`'s Sign-off row in `docs/design/rtl-design.md`.

| Part | Rule |
| --- | --- |
| Clocks | `create_clock -name <Clock> -period <1000 / MHz> [get_ports <pin>]`, the Clock-table name exactly; on a Tiny Tapeout tile the main clock is the `clk` port |
| Clock groups | `set_clock_groups -asynchronous` for clocks that only meet through synchronizers |
| Reset | `set_false_path -from [get_ports rst_n]` when the reset is released by reset synchronizers |
| IO delays | `set_input_delay` / `set_output_delay` against the clock that launches or captures the pin |
| Exceptions | `set_false_path`, `set_multicycle_path`, `set_max_delay`: each ends with `;#` and carries `# reason:` or `# WAIV-NNN` on the same line (a `# reason:` or `# WAIV-NNN` comment line directly above is accepted too) |

## Procedure

1. **Read the state and the Clock table.** Run `npu-state show --json`. Copy `${CLAUDE_SKILL_DIR}/templates/pilot.sdc` to the target's `sdc` path.
2. **Define every clock** of the Clock table whose blocks the target builds: `-period` is `1000 / Frequency (MHz)` in ns, written with three decimals (50 MHz is `20.000`), on the port that carries it. A divided or generated clock that the S5 table names gets `create_generated_clock`; a clock the table does not name is a finding, not a new constraint.
3. **Relate the clocks.** Clocks that exchange data only through the synchronizers of `cdc-review.md` go in one `set_clock_groups -asynchronous` line with its reason; clocks derived from one source stay related and are timed.
4. **Exclude the reset** released by reset synchronizers (`set_false_path -from [get_ports rst_n]` with its reason); the synchronizer output is timed like any other flop.
5. **Constrain every other port.** Give each input an `set_input_delay` and each output an `set_output_delay` against the clock of its Port-table row; when the board timing is unknown, use a stated fraction of the period and record it as an assumption in `rtl-design.md`. A port that truly needs none (a static strap such as the tile's `ena`) gets an `sdc` waiver instead: Rule `io-delay`, Location the port name (`waiver-management`).
6. **Write exceptions last and justify each one.** Tcl treats `#` as a comment only where a command may start, so end the command with `;` before the comment: `set_false_path -from [get_ports ena] ;# reason: static while the tile is selected`. A bare `# reason:` after a command becomes arguments and breaks the file in OpenSTA; the G5 check reads the comment on the same line, or a full comment line directly above the command. Prefer an Approved waiver (`;# WAIV-NNN`) when the reason needs more than a line.
7. **Tiny Tapeout tile.** The GDS action times the tile with LibreLane's default SDC and the `CLOCK_PERIOD` (ns) of `src/config.json`, not with your file: keep `CLOCK_PERIOD` equal to `1000 / Frequency (MHz)` of the `clk` row. A second clock on a `ui_in` pin needs your SDC in the flow: set `PNR_SDC_FILE` and `SIGNOFF_SDC_FILE` in `src/config.json` to it, and set `CLOCK_PERIOD` to the fastest clock's period, because the custom SDC replaces the default completely (Tiny Tapeout FAQ). After G5 `pilot/tt/src/**` is frozen, so decide this in S6.
8. **Check.** Run `npu-lint constraints/sdc/pilot.sdc` (the hook runs it on every save) and the Quality checks; then add `sdc` to your Sign-off row in `rtl-design.md`.

## Quality checks

```bash
npu-lint constraints/sdc/pilot.sdc    # clock names and periods against the Clock table; exception reasons
npu-gate check G5
```

- `sdc_valid`: each judged target's SDC exists; every Clock of its blocks has `create_clock -name <Clock>` with `-period` within 0.5 % of `1000 / Frequency (MHz)`; every exception line carries `# WAIV-NNN` or `# reason:`; every port except clocks and the reset has an IO delay or an Approved `sdc` waiver.
- The tile's `CLOCK_PERIOD` agrees with the `clk` row; with a second clock, `PNR_SDC_FILE` and `SIGNOFF_SDC_FILE` name this file.

## Pitfalls

- **A rounded period**: 33.3 MHz is `30.030` ns, not `30`; the check allows 0.5 %.
- **A false path to silence a violation**: exceptions are design statements, not timing fixes; a real path that fails needs RTL or a slower clock.
- **`set_clock_groups` between related clocks** hides real paths; use it only for clocks whose crossings all have synchronizers.
- **Comments without `;`**: Tcl passes `#` and the words after it to the command.
- **An SDC the flow never reads**: on Tiny Tapeout, only `src/config.json` decides; an extra clock without `PNR_SDC_FILE` is untimed in the GDS.
- **Wildcards over a clock pin**: `[get_ports {ui_in[*]}]` gives the clock pin an input delay too; list the pins.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§2 `constraints/sdc/<target>.sdc`, §6 `sdc_valid`, §11 hook 14).
- Tiny Tapeout FAQ, "How can I map an additional external clock to one of the GPIOs?": https://tinytapeout.com/faq/
- LibreLane configuration variables (`CLOCK_PERIOD`, `PNR_SDC_FILE`, `SIGNOFF_SDC_FILE`): https://librelane.readthedocs.io/en/latest/reference/configuration.html
- OpenSTA (the open static timing analyser, its SDC support): https://github.com/The-OpenROAD-Project/OpenSTA
- Tcl comment rule (`#` only where a command starts): https://www.tcl-lang.org/man/tcl8.6/TclCmd/Tcl.htm
