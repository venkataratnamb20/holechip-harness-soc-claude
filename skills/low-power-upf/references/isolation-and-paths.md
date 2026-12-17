# Isolation exceptions, paths, the pilot table and supplies

How `upf_draft.py` reads the parts of `power-intent.md` beyond the plain Power-domain row: per-port isolation exceptions in the Isolation cell, the Path table, the Pilot power-domain table, the notes of the Supply cell (with the ground net) and retention by an SRAM macro. The binding rules are in `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2.

## 1. Isolation cell

The cell is prose for the domain-wide strategy, then optional exceptions, all separated by `;`:

```text
<prose>; <kind>[@<SUPPLY>]: BLK-<id>/<port>[, BLK-<id>/<port> ...]; ...
```

- **Prose** sets the default clamp of every output of the domain: 0, or 1 when it says `clamp 1` or `clamp high`. It is copied to no UPF line.
- **Exceptions** name ports by block ID and port name from the Port table of `microarch-spec.md`; the block must be in the same row's Blocks. Each port may appear in one exception only.
- **`@SUPPLY`** (optional) powers those isolation cells from another always-on supply, such as the IO ring's `VDDIO`; it must be the Supply of a `Switchable No` row. The default is the top domain's supply.
- Keywords are case-insensitive; `clamp 1`, `clamp_1` and `clamp-1` all mean `clamp1`, and `io retention` means `io-retention`.

| Kind | Use it for | UPF written (after the domain's default `iso_<D>` strategy) |
| --- | --- | --- |
| `clamp0` | an output that must read 0 while off, when the default is 1 | `set_isolation iso_<D>_clamp0 -domain <D> -elements {...} -clamp_value 0` and its `set_isolation_control` (signal `<d>_iso`) |
| `clamp1` | active-low resets, chip selects, error and interrupt lines (`RESET_n`, `cs_n`, `err_n`) | `iso_<D>_clamp1 ... -clamp_value 1` |
| `latch` | a level the receiver must keep seeing (a mode or request held over the off period) | `iso_<D>_latch ... -clamp_value latch` |
| `io-retention` | pads that keep driving their last value while the domain is off, such as DRAM `RESET_n` high and `CKE` low in self-refresh | `iso_<D>_ioret ... -clamp_value latch` with its own control signal `<d>_ioret`, so the PMU can release the pads after the controller is restored |
| `no-isolation` | a port whose every receiver is off whenever this domain is off | `set_isolation iso_<D>_none -domain <D> -elements {...} -no_isolation` |
| `analog` | a net with no logic level that an isolation cell must not clamp or latch: an antenna (`rf_io`), an analog reference or bias | `set_isolation iso_<D>_analog -domain <D> -elements {...} -no_isolation` |

Port items become `u_<block slug>/<port>`: `BLK-ddr/ddr_reset_n` is `u_ddr/ddr_reset_n`. A more specific `-elements` strategy takes precedence over the domain-wide one in IEEE 1801, so the default clamp still covers every other output. `no-isolation` and `analog` write the same UPF under different strategy names, so a reviewer can tell a digital port whose receivers are off (`_none`) from an analog net (`_analog`); neither isolates the domain, so npu-lint and G4 still need the domain's default `iso_<D>` strategy.

`upf_draft.py --check` reports these as errors: an item that is not `BLK-<id>/<port>` (`isolation-syntax`), a block outside the row (`isolation-port`), a port named twice (`isolation-twice`), a supply that is not always-on or a supply on `no-isolation` or `analog` (`isolation-supply`), and exceptions on an always-on row (`isolation-always-on`). Prose that mentions retention, holding, latching, an exception or a port that is not isolated, without any exception stated, is an `isolation-prose` warning: the draft would clamp that port like every other.

**Example (smart-camera SoC, DDR3L in self-refresh during Standby):**

```text
clamp 0 on every output into PD_AON; io-retention@VDDIO: BLK-ddr/ddr_reset_n, BLK-ddr/ddr_cke
```

A blanket clamp 0 would pull `RESET_n` low and reset the self-refreshing DRAM; the IO-retention strategy keeps `RESET_n` high and `CKE` low until the controller has been restored. `@VDDIO` needs an always-on row on `VDDIO` (an IO domain); without one, write `io-retention:` and the cells run from the top supply.

## 2. Path table

Paths that must work in a low-power state, anywhere in `power-intent.md` (the template puts it under `## 2. Sequences`):

```text
| Path | Blocks | States |
```

- Path: a short name. Blocks: the `BLK-` IDs the path passes through, source to destination. States: the device states in which the path must work.
- `upf_draft.py --check` warns (`path-off`) when a block of the path is in a domain that is off in one of the states: give the path an always-on route (an always-on bus segment, a wake line, a mailbox) or keep that domain on. It also warns about blocks in no domain (`path-block`), states no domain is on in (`path-state`) and malformed rows (`path-syntax`).
- Typical rows: the host doorbell or wake interrupt into the power controller; the safety island's route to the PMIC watchdog, CAN and the power controller; the RTC or radio wake timer.

**Example (ADAS SoC):** `| Safety watchdog | BLK-safety-island, BLK-noc, BLK-sys-ctrl | D-Active, D-Standby |` warns that `BLK-noc` (`PD_MAIN`) is off in D-Standby, so the safety island cannot reach the PMIC watchdog there.

The table only checks the paths you list: it cannot find a path nobody wrote down.

## 3. Pilot power-domain table

The production die's table has the header `| Domain | … |`; the pilot die has its own table under `## 4. Pilot die` whose first header cell is `Pilot domain`:

```text
| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
```

- Same column rules as the production table; the States are the pilot's own states. A pilot block may reuse a production `BLK-` ID: the two tables are checked separately, so a block may appear once in each.
- `upf_draft.py --pilot --check` checks it; `upf_draft.py --pilot` writes `constraints/upf/pilot.upf` (refusing to write `top.upf`). `npu-lint` checks `pilot.upf` on its own and no gate reads it.
- In the production table, a domain whose name has a `PILOT` part (`PD_PILOT`) or whose every state names the pilot is an error (`pilot-domain`); a production domain that also lists pilot states is a warning (`pilot-state`).

## 4. Supply notes and the ground net

The Supply cell is a net name, optionally followed by one note in parentheses on a switchable row:

| Supply cell | Meaning | UPF written |
| --- | --- | --- |
| `VDD_NPU` | the domain's rail is switched on the die, from the top domain's supply | `create_supply_net VDD_NPU` and `create_power_switch sw_<D> ... -input_supply_port {vin <top supply>} -output_supply_port {vout VDD_NPU}` |
| `VDD_CORE (PMIC-switched)` (also `(PMIC)`, `(off-chip)`, `(external)`, with or without `switched`) | a regulator outside the die switches the rail (a PMIC enable) | `create_supply_port`, `create_supply_net` and `connect_supply_net` for `VDD_CORE`, a `# No create_power_switch` comment instead of a switch; isolation and retention as for any switchable domain |
| `VDD_NPU (from <NET>)`, for example `VDD_NPU (from VDD_CORE)` | the on-die switch takes `<NET>` as its input | `create_power_switch sw_<D> ... -input_supply_port {vin VDD_CORE} ...` |

- `(from <NET>)` names a supply port of the die: the Supply of an always-on row or of a row switched off-chip (`supply-source` otherwise). `(from <top supply>)` drafts exactly like no note.
- A net switched off-chip is only the Supply of rows marked off-chip (`supply-shared` otherwise): an always-on domain or an on-die switch output on the same net would be powered down with it.
- A note on a `Switchable No` row is an error (`supply-note`); a note other than these is a `supply` error.
- Isolation and retention cells stay on the always-on supplies (the top supply, or `@SUPPLY` for an exception): a rail switched off-chip is off in the states where the cells must hold.

**Example (smart-camera SoC: the PMIC core rail feeds the SoC logic directly and the media and NPU switches):**

```text
| PD_SOC   | VDD_CORE (PMIC-switched)  | 0.8 | Active, Idle | Yes | clamp 0 on every output; io-retention@VDD_DDR: BLK-ddr/pad_cke, BLK-ddr/pad_reset_n | none: ... | BLK-cpu, ... | ... |
| PD_MEDIA | VDD_MEDIA (from VDD_CORE) | 0.8 | Active, Idle | Yes | clamp 0 on every output into PD_SOC and PD_AON | none: ... | BLK-isp, ... | ... |
| PD_NPU   | VDD_NPU (from VDD_CORE)   | 0.8 | Active, Idle | Yes | clamp 0 on every output into PD_SOC and PD_AON | none: ... | BLK-npu-array, ... | ... |
```

`VDD_CORE` becomes a supply port of the die, PD_SOC gets no switch, and `sw_PD_MEDIA` and `sw_PD_NPU` take `{vin VDD_CORE}`: the draft needs no hand edits.

**Ground net.** Every supply set uses the ground net `VSS` unless `upf_draft.py --ground <NET>` names another; the Tiny Tapeout harness calls its ground `VGND` (and its core supply `VPWR`), so a Tiny Tapeout pilot is drafted with `upf_draft.py --pilot --ground VGND`. A draft with another ground says so in its header (`# Ground net VGND (drafted with --ground VGND).`); write the command in `## 3. UPF draft` too, so the next regeneration uses the same ground.

## 5. Retention by an SRAM macro

`set_retention` describes retention flops (balloon latches with save and restore signals on an always-on supply). An SRAM macro that keeps its array through its own retention mode (array held on its retention supply, periphery off, a `ret` or sleep pin) is not that, so the Retention cell says so with the keyword `sram:`:

| Retention cell | UPF written for the switchable domain |
| --- | --- |
| `none (state reloaded by firmware)` | `# Retention: none (...)`, no strategy |
| `state flops in retention cells` (any other text) | `set_retention ret_<D> -domain <D> -retention_power_net <top supply> ...` and `set_retention_control ... -save_signal {<d>_save high} -restore_signal {<d>_restore low}` |
| `sram: 64 KiB bank in its retention mode (ret_ctrl), periphery off` | `# Retention by SRAM macro (no set_retention: the macro's own retention mode keeps its array; S6 connects its array supply and retention pins from the library): 64 KiB bank ...`, no strategy |

- The keyword is `sram` followed by a colon (any case, spaces allowed before the colon); prose that only mentions an SRAM (`SRAM array on the always-on retention supply`) is flop retention as before.
- The domain keeps its switch and isolation. Whether the macro's array supply comes from the domain's own rail (the domain stays on in the retention state) or from an always-on rail (dual-rail macro, the domain off) is a library choice made in S6; say which in the cell.
- npu-lint needs no `set_retention` for an `sram:` domain, and contract §4.2 gives G4 `power_intent_valid` the same rule.
- A domain that keeps both flops and a macro writes its flop strategy; S6 narrows its elements to the flops.
