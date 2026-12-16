"""Shared library for the npu Claude Code plugin harness.

The package is standard-library only (Python >= 3.11). Modules are written in a
functional style: pure functions over frozen dataclasses and tuples, with file
and process I/O confined to small ``read_*``/``write_*`` helpers and the
``cli_*.main`` entry points that the ``scripts/cli/`` launchers call.
"""

from __future__ import annotations

__version__ = "0.5.0"
