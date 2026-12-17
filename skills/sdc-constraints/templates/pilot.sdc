# constraints/sdc/pilot.sdc: timing constraints of the `pilot` target (Tiny Tapeout tile).
# Template of the npu plugin's sdc-constraints skill (example values of the NX-1 example).
#
# Rules the G5 check sdc_valid reads:
# - one create_clock -name <Clock> per Clock-table row (clock-reset.md) whose blocks the target
#   builds, with -period = 1000 / Frequency (MHz) in ns;
# - every set_false_path, set_multicycle_path and set_max_delay (and here set_clock_groups)
#   ends its Tcl command with ';' and carries '# reason: ...' or '# WAIV-NNN' on the same line
#   (a comment line directly above the command is accepted too);
# - every top-level input and output except the clocks and the reset has an input or output
#   delay, or an Approved sdc waiver (Rule io-delay, Location the port).
# The Tiny Tapeout flow (LibreLane) times the tile with its own default SDC and the
# CLOCK_PERIOD of src/config.json; to make it use this file, set PNR_SDC_FILE and
# SIGNOFF_SDC_FILE in src/config.json (Tiny Tapeout FAQ). This file then replaces the default
# completely, and CLOCK_PERIOD must equal the fastest clock's period.

# ---------------------------------------------------------------- clocks
create_clock -name clk_core -period 20.000 [get_ports clk]
create_clock -name clk_spi -period 100.000 [get_ports {ui_in[0]}]

set_clock_uncertainty 0.25 [all_clocks]
set_clock_transition 0.15 [all_clocks]

set_clock_groups -asynchronous -group {clk_core} -group {clk_spi} ;# reason: every crossing goes through a synchronizer reviewed in cdc-review.md

# ---------------------------------------------------------------- reset
set_false_path -from [get_ports rst_n] ;# reason: asserted asynchronously, released by a reset synchronizer in each domain

# ---------------------------------------------------------------- inputs
# Board timing is not characterised yet: 20 % of the clock period before the edge (an
# assumption recorded in rtl-design.md; replace with the demo board's numbers).
set_input_delay -clock clk_spi 20.000 [get_ports {ui_in[1] ui_in[2]}]
set_input_delay -clock clk_core 4.000 [get_ports {ui_in[3] ui_in[4] ui_in[5] ui_in[6] ui_in[7]}]
set_input_delay -clock clk_core 4.000 [get_ports {uio_in[*]}]
# ena is held high whenever the tile is powered: no input delay, waived as io-delay (WAIV-002).

# ---------------------------------------------------------------- outputs
set_output_delay -clock clk_spi 20.000 [get_ports {uo_out[0]}]
set_output_delay -clock clk_core 4.000 [get_ports {uo_out[1] uo_out[2] uo_out[3] uo_out[4] uo_out[5] uo_out[6] uo_out[7]}]
set_output_delay -clock clk_core 4.000 [get_ports {uio_out[*] uio_oe[*]}]
