# Isolation exceptions, paths and the pilot table

How `upf_draft.py` reads the parts of `power-intent.md` beyond the plain Power-domain row: per-port isolation exceptions in the Isolation cell, the Path table and the Pilot power-domain table. The binding rules are in `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2.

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

Port items become `u_<block slug>/<port>`: `BLK-ddr/ddr_reset_n` is `u_ddr/ddr_reset_n`. A more specific `-elements` strategy takes precedence over the domain-wide one in IEEE 1801, so the default clamp still covers every other output.

`upf_draft.py --check` reports these as errors: an item that is not `BLK-<id>/<port>` (`isolation-syntax`), a block outside the row (`isolation-port`), a port named twice (`isolation-twice`), a supply that is not always-on or a supply on `no-isolation` (`isolation-supply`), and exceptions on an always-on row (`isolation-always-on`). Prose that mentions retention, holding, latching, an exception or a port that is not isolated, without any exception stated, is an `isolation-prose` warning: the draft would clamp that port like every other.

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
