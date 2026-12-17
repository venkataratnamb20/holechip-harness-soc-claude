"""Helpers for the npu-eda tests: stub tools and small chip projects.

The plugin's CI has no EDA tools, so every subprocess edge is covered with
stub executables written into ``tmp_path``: small Python scripts that print
captured tool output, write the files a real tool would write, and exit with
a chosen code. Integration tests with the real tools are marked with
:data:`needs` and skip when the tool is missing.
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
import textwrap
from pathlib import Path

import pytest

#: Where the OSS CAD Suite lives, when the developer set it.
EDA_HOME = os.environ.get("NPU_EDA_HOME", "")


def real_tool(name: str) -> str | None:
    """Return the path of a real EDA tool (PATH first, then ``$NPU_EDA_HOME/bin``).

    Args:
        name: Program name.

    Returns:
        The path, or None when it is not installed.
    """
    found = shutil.which(name)
    if found:
        return found
    candidate = Path(EDA_HOME) / "bin" / name if EDA_HOME else None
    return str(candidate) if candidate and os.access(candidate, os.X_OK) else None


def needs(*names: str) -> pytest.MarkDecorator:
    """Skip a test unless every named tool is installed.

    Args:
        names: Program names.

    Returns:
        A ``skipif`` marker.
    """
    missing = [name for name in names if real_tool(name) is None]
    return pytest.mark.skipif(bool(missing), reason=f"needs {', '.join(missing)}")


def real_env() -> dict[str, str]:
    """Return an environment that finds the real tools (``NPU_EDA_HOME`` kept)."""
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def stub(folder: Path, name: str, body: str) -> Path:
    """Write an executable Python stub.

    Args:
        folder: Folder to write it in (created).
        name: Program name.
        body: Python source run with ``sys``, ``os``, ``json`` and ``pathlib.Path``
            imported; ``argv`` holds the arguments.

    Returns:
        The stub's path.
    """
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    header = (
        f"#!{sys.executable}\nimport json, os, sys\nfrom pathlib import Path\nargv = sys.argv[1:]\n"
    )
    path.write_text(header + textwrap.dedent(body), encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def printing_stub(folder: Path, name: str, out: str = "", err: str = "", code: int = 0) -> Path:
    """Write a stub that prints fixed text and exits with a code.

    Args:
        folder: Folder to write it in.
        name: Program name.
        out: Text for stdout.
        err: Text for stderr.
        code: Exit code.

    Returns:
        The stub's path.
    """
    return stub(
        folder,
        name,
        f"sys.stdout.write({out!r})\nsys.stderr.write({err!r})\nsys.exit({code})\n",
    )


def write(root: Path, rel: str, text: str) -> Path:
    """Write a project file, creating its folders.

    Args:
        root: Project root.
        rel: Project-relative path.
        text: Content.

    Returns:
        The path.
    """
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


TOP_V = """\
`default_nettype none
module tt_um_demo (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
  reg [7:0] count;
  always @(posedge clk or negedge rst_n)
    if (!rst_n) count <= 8'd0;
    else count <= count + ui_in;
  assign uo_out  = count;
  assign uio_out = 8'd0;
  assign uio_oe  = 8'd0;
  wire _unused = &{ena, uio_in, 1'b0};
endmodule
"""

CONFIG = """\
[[target]]
name = "pilot"
top = "tt_um_demo"
sources = ["pilot/tt/src/*.v"]
include_dirs = ["pilot/tt/src"]
defines = []
language = "verilog"
sdc = "constraints/sdc/pilot.sdc"
sim_dirs = ["pilot/tt/test"]
liberty = ""
pdk = "sky130A"
"""

SDC = """\
create_clock -name clk -period 20 [get_ports clk]
set_input_delay 2 -clock clk [get_ports {ui_in uio_in ena}]
set_output_delay 2 -clock clk [get_ports {uo_out uio_out uio_oe}]
"""


def make_project(root: Path, config: str = CONFIG, top: str = TOP_V) -> Path:
    """Write a tiny project with one pilot target.

    Args:
        root: Project root (created).
        config: Text of ``eda/config.toml``.
        top: Text of ``pilot/tt/src/project.v``.

    Returns:
        The root.
    """
    write(root, "eda/config.toml", config)
    write(root, "pilot/tt/src/project.v", top)
    write(root, "constraints/sdc/pilot.sdc", SDC)
    return root
