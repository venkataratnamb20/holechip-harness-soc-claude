# Clocks of the DFT rules fixture
create_clock -name sys -period 10.0 \
    [get_ports {clk}]
create_generated_clock -name div_clk -source [get_ports clk2] -divide_by 2 [get_pins div_reg/Q]
set_input_delay 1 -clock sys [get_ports {a en}]
