# constraints/sdc/pilot.sdc: timing constraints of the `pilot` target, the SIM-1 Tiny Tapeout
# tile tt_um_secure_iot_mcu (written from the sdc-constraints skill's template).
#
# The tile has one clock, clk_pilot (25 MHz, clock-reset.md), on the Tiny Tapeout clk pin, and
# no clock-domain crossing. The Tiny Tapeout flow (LibreLane) times the tile with its own
# default SDC and the CLOCK_PERIOD of pilot/tt/src/config.json, which is 40 ns as here; this
# file is the constraint set the G5 check sdc_valid reads and that S9 to S11 refine.

# ---------------------------------------------------------------- clocks
create_clock -name clk_pilot -period 40.000 [get_ports clk]

set_clock_uncertainty 0.25 [all_clocks]
set_clock_transition 0.15 [all_clocks]

# ---------------------------------------------------------------- reset
set_false_path -from [get_ports rst_n] ;# reason: asserted asynchronously, released by the reset synchronizer sim1_reset_sync on clk_pilot

# ---------------------------------------------------------------- inputs
# The demo board's timing is not characterised yet: 20 % of the clock period (8 ns) before
# the edge, an assumption recorded in docs/design/rtl-design.md.
set_input_delay -clock clk_pilot 8.000 [get_ports {ui_in[*]}]
set_input_delay -clock clk_pilot 8.000 [get_ports {uio_in[*]}]
# ena is high whenever the tile is powered and drives no logic; it gets the same delay so
# that no port is left unconstrained.
set_input_delay -clock clk_pilot 8.000 [get_ports ena]

# ---------------------------------------------------------------- outputs
set_output_delay -clock clk_pilot 8.000 [get_ports {uo_out[*]}]
set_output_delay -clock clk_pilot 8.000 [get_ports {uio_out[*] uio_oe[*]}]

# ---------------------------------------------------------------- exceptions
set_false_path -from [get_ports {uio_in[7]}] ;# reason: test_mode is a static pin, changed only while rst_n is low
