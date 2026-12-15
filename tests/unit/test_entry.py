"""Tests for the console-script entry points (npu_harness.entry)."""

from __future__ import annotations

import io
import sys

import pytest

from npu_harness import entry


def test_launch_runs_the_loaded_main_with_the_given_arguments():
    """The loader is called and its main receives the arguments."""
    seen = []

    def main(argv, io_bundle):
        seen.append((argv, io_bundle))
        return 7

    assert entry.launch(lambda: main, ["show"], (3, 12)) == 7
    assert seen == [(["show"], None)]


def test_launch_stops_on_old_python_before_loading():
    """Under Python older than 3.11 the CLI module is never imported."""
    streams = (io.StringIO(""), io.StringIO(), io.StringIO())

    def loader():
        raise AssertionError("must not load")

    assert entry.launch(loader, ["show"], (3, 9), streams) == 1
    assert "3.11" in streams[2].getvalue()


@pytest.mark.parametrize(
    ("name", "module"),
    [
        ("state", "cli_state"),
        ("gate", "cli_gate"),
        ("trace", "cli_trace"),
        ("guard", "cli_guard"),
        ("source", "cli_source"),
    ],
)
def test_each_entry_point_runs_its_cli(monkeypatch, name, module):
    """npu-state, npu-gate, npu-trace, npu-guard and npu-source each load their own CLI."""
    calls = []
    monkeypatch.setattr(entry, "launch", lambda loader, *a: calls.append(loader().__module__) or 0)
    monkeypatch.setattr(sys, "argv", [f"npu-{name}", "--help"])
    assert getattr(entry, name)() == 0
    assert calls == [f"npu_harness.{module}"]


def test_launch_defaults_to_the_process_arguments(monkeypatch):
    """Without explicit arguments the CLI parses sys.argv[1:] itself."""
    monkeypatch.setattr(sys, "argv", ["npu-state", "x"])
    seen = []
    assert entry.launch(lambda: lambda argv, io_bundle: seen.append(argv) or 0) == 0
    assert seen == [None]
