# tb/<block>/Makefile: cocotb 2.x block bench (template of the npu plugin's cocotb-testbench skill).
# `npu-eda sim` runs `make` in every folder of the target's sim_dirs (eda/config.toml) and reads
# results.xml. By hand: make              (Icarus, the default)
#                       make SIM=verilator
#                       make COCOTB_RANDOM_SEED=1377424946 COCOTB_TEST_FILTER=test_reset
# `make` exits 0 even when a test fails: read results.xml, or run
#   python -m cocotb_tools.check_results results.xml

SIM ?= icarus
TOPLEVEL_LANG ?= verilog
WAVES ?= 1

PROJECT := $(abspath ../..)

# The RTL under test, in compile order (the same files as the target's sources).
VERILOG_SOURCES += $(PROJECT)/rtl/mac/mac_lane.v

# Parameters of the DUT for Icarus (-P) and Verilator (-G).
ifeq ($(SIM),icarus)
COMPILE_ARGS += -Pmac_lane.ACC_W=32
endif
ifeq ($(SIM),verilator)
EXTRA_ARGS += -GACC_W=32
endif

COCOTB_TOPLEVEL = mac_lane
COCOTB_TEST_MODULES = test_mac_lane

include $(shell cocotb-config --makefiles)/Makefile.sim
