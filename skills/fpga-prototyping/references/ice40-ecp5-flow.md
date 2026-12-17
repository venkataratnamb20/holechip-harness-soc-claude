# iCE40 and ECP5 flows

Tested on 2026-12-17 with the OSS CAD Suite of that date (Yosys 0.72, nextpnr, icepack, ecppack) on the `mac_lane` template of the sv-rtl-coding-standards skill.

## iCE40 (UP5K, HX8K)

```bash
mkdir -p build/fpga
yosys -p "read_verilog -sv <sources in order>; synth_ice40 -top <top> -json build/fpga/top.json"
nextpnr-ice40 --up5k --package sg48 --json build/fpga/top.json \
  --pcf fpga/<board>.pcf --asc build/fpga/top.asc --freq 12
icepack build/fpga/top.asc build/fpga/top.bin
# program: iceprog build/fpga/top.bin   (or openFPGALoader -b <board> build/fpga/top.bin)
```

- `--up5k --package sg48` is the iCE40 UP5K in its QFN-48 package (check the package of your board); an HX8K board typically uses `--hx8k --package ct256`.
- The `.pcf` file maps each top-level port to a package pin: `set_io clk 35`. Without it, `--pcf-allow-unconstrained` lets nextpnr choose pins: a fit check only. A design with more IOs than the package has fails placement (`Unable to find a placement location for cell ... sb_io`).
- Timing: nextpnr prints `Max frequency for clock '...': <f> MHz (PASS at <target> MHz)`.

## ECP5 (ULX3S, OrangeCrab and others)

```bash
yosys -p "read_verilog -sv <sources in order>; synth_ecp5 -top <top> -json build/fpga/top.json"
nextpnr-ecp5 --25k --package CABGA256 --json build/fpga/top.json \
  --lpf fpga/<board>.lpf --textcfg build/fpga/top.config --freq 25
ecppack build/fpga/top.config build/fpga/top.bit
```

- Choose `--12k`, `--25k`, `--45k` or `--85k` and the package from the board; the `.lpf` maps ports to pins (`LOCATE COMP "clk" SITE "G2";`) and sets IO standards.

## Tiny Tapeout `fpga.yaml`

The template's workflow runs `TinyTapeout/tt-gds-action/fpga/ice40up5k@<shuttle tag>` and uploads the bitstream for the board; it is disabled on push (`branches: none`) and runs on `workflow_dispatch`. Template: https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/.github/workflows/fpga.yaml

## References

- nextpnr: https://github.com/YosysHQ/nextpnr
- Yosys `synth_ice40`, `synth_ecp5`: https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd/index_passes.html
- Project IceStorm: https://github.com/YosysHQ/icestorm
- Project Trellis: https://github.com/YosysHQ/prjtrellis
