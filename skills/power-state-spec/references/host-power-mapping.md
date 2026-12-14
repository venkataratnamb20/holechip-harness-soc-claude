# Host power-state mapping

Background for `power-state-spec`: how device power states map to the host for the integration styles of this harness. Source tags [S#] refer to the list at the end of this file. The plugin's own research note on these sources is `${CLAUDE_PLUGIN_ROOT}/docs/research/references/power-and-system.md`; cite the original documents below in project files.

## 1. PCIe module (production default)

**Device power states (D-states)** [S1]:

- **D0** is the full-power state.
- **D1** and **D2** are optional.
- **D3hot** is the software-accessible D3: the device can be programmed into it and stays powered.
- **D3cold** is the state with the supply voltage removed.
- The PCI power-management specification is optional for conventional PCI devices but mandatory for PCI Express devices; a device that implements it must support D0 and D3hot.
- Devices signal wake-up with Power Management Events (PME). PME from D3cold is optional and needs auxiliary power (3.3Vaux).

**Link states and L1 substates** [S2]:

- L1 substates add L1.1 and L1.2, which turn off more PHY analog circuits; L1.2 turns off all high-speed circuits.
- L1.2 requires the Latency Tolerance Reporting (LTR) ECN.
- Lower link power costs a longer L1 exit latency.
- Some form factors need CLKREQ# as an extra, bidirectional handshake pin when the reference clock comes from off chip.

**Host side** (Intel Core Ultra 200S datasheet, volume 1, power-management and thermal chapters) [S3]:

- Modern Standby (S0ix) means package C-state PC10 with devices in runtime D3.
- Package C-state entry depends on the devices' LTR values; a device that reports a short latency tolerance, or never reaches D3, keeps the host out of its deep states.
- The host also runs power limits (PL1, PL2, PL3, PL4 with a time constant Tau) and throttles through a thermal control circuit; a device that shares the platform budget should accept a throttle input.

**Typical mapping** for an NPU module (fill the numbers in the project's tables):

| Device state (project name) | PCIe D-state | Link state | Host state it allows | What the device keeps |
| --- | --- | --- | --- | --- |
| D0-active | D0 | L0 | S0 | everything |
| D0-idle | D0 | L1 or L1.x when allowed by LTR | S0, S0ix entry possible | firmware, weights, KV cache |
| D3hot-retention | D3hot | L1.2 | S0ix (PC10) | weights in retention SRAM (state the size) or DRAM self-refresh |
| D3cold-off | D3cold | L2 or L3 (no power) | S0ix, S3, S4, S5 | nothing; firmware and weights reload |

## 2. IP block in an SoC (AXI, OBI, APB)

There are no D-states; the host SoC's power controller drives the states through power and clock enables and a handshake. Define per state: which clocks are gated, which domains are off, which SRAMs keep data and how many bytes, the request/acknowledge sequence, and the entry and exit latency in host clock cycles. The UPF power intent at S5 (`low-power-upf`) implements this table. A soft IP that only offers clock gating has two states (active, clock-gated); say so rather than inventing deeper ones.

## 3. Embedded host (microcontroller or root of trust)

On Arm Cortex-M hosts the System Control Register's SLEEPDEEP bit selects between sleep and deep sleep as the low-power mode entered by WFI or WFE; SLEEPONEXIT re-enters sleep on return from an interrupt; SEVONPEND lets pending interrupts wake the core from WFE [S4]. Map the chip's states to these modes:

| Chip or accelerator state | Host mode | Notes |
| --- | --- | --- |
| Active | Run, or Sleep while the accelerator works on its own | An on-chip scheduler lets the host sleep during inference (`${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope", host independence) |
| Idle (clock-gated) | Sleep | Wake on the accelerator's done interrupt |
| Retention | Deep sleep | State the retention current, the always-on SRAM size and what survives (wake context, boot state, counters) |
| Off | Deep sleep or standby with the main domain off | Full re-initialization on wake |

NXP's i.MX RT700 note shows the cost of a host that must stay awake: CPU0 runs during every NPU inference, and firmware clock-gates the NPU domain around each invoke [S7].

## 4. Pilot

- **Tiny Tapeout (`pilot` open-shuttle):** a project has `clk`, `rst_n` and `ena` inputs; `ena` is always 1 when the design is powered [S5]. The demo board's RP2040 generates the project clock, settable from 1 Hz up to 66.5 MHz [S6], so the host can slow or stop the clock; the page's frequency limits come from the sky130 IO pad (the default PDK), so check another shuttle's pad data separately. Practical states: active, clock-stopped (state held), reset (`rst_n` low) and off. There is no on-tile DVFS or power gating unless the design adds it.
- **FPGA prototype (`pilot` fpga):** FPGA power says nothing about the chip; specify only the functional states (active, clock-stopped, reset) and their transitions.
- **No pilot (`pilot` none):** leave the pilot section out.

## 5. Average power over a duty cycle

Average power = Σ over states of (fraction of time in the state × state power). For always-on and battery-powered products this average, not the active peak, is the figure of merit. Take the residencies from the PRD's usage profile and write them as `[A#]` assumptions.

## 6. DVFS operating points

From the Intel datasheet [S3]: a voltage-first V/F table with per-part calibration, publishing energy per inference against frequency, and naming the supply rails. NXP's note shows why energy per inference is the number to publish: at 45 MHz an inference took 0.955 ms and 3.7 µJ, at 325 MHz 0.134 ms and 7.9 µJ [S7]. Lower clocks can save energy per inference when leakage and fixed costs are small.

## Sources

- [S1] Linux kernel documentation, "PCI Power Management", https://www.kernel.org/doc/html/v5.7/power/pci.html
- [S2] Synopsys, "Using L1 Sub-States to Reduce Power Consumption in PCI Express-Based Devices", https://www.synopsys.com/articles/reduce-power-consumption.html
- [S3] Intel Core Ultra 200S Series Processors Datasheet, Volume 1 (doc 832586, rev 007), system power states, package C-states (pp. 82–87) and thermal management; online edition, https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/
- [S4] Microchip, SmartFusion 2 Microcontroller Subsystem User Guide, 2.7.2.6 System Control Register, https://onlinedocs.microchip.com/oxy/GUID-199548F4-607C-436B-80C7-E4F280C1CAD2-en-US-1/GUID-5F7243D9-E9FA-47BC-808F-91204CAE6552.html
- [S5] Tiny Tapeout Sky130 template, `src/project.v` (ena "always 1 when the design is powered"), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/src/project.v
- [S6] Tiny Tapeout clock specification, https://tinytapeout.com/specs/clock/
- [S7] NXP AN14700, "i.MX RT700 eIQ Neutron NPU Enablement and Performance", rev. 2.0, 10 November 2025, https://www.nxp.com/docs/en/application-note/AN14700.pdf
