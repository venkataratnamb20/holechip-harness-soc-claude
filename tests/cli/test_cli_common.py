"""Tests for the shared CLI plumbing (npu_harness.cli_common)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from npu_harness import cli_common


def test_utc_now_format():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", cli_common.utc_now())


def test_default_io_uses_the_real_process():
    io = cli_common.default_io()
    assert io.stdin is sys.stdin and io.stdout is sys.stdout and io.stderr is sys.stderr
    assert (io.plugin_root / "config" / "gates.toml").is_file()


def test_relative_paths_lexical_and_resolved(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    project = tmp_path / "project"
    (project / "docs").mkdir(parents=True)
    (project / "docs" / "business").symlink_to(outside)
    rels = cli_common.relative_paths(str(project / "docs" / "business" / "mrd.md"), project)
    assert rels == ("docs/business/mrd.md",)
    assert cli_common.relative_paths("docs/a.md", project) == ("docs/a.md",)
    assert cli_common.relative_paths("/elsewhere/a.md", project) == ()
    assert cli_common.relative_paths("", project) == ()
    link_root = tmp_path / "link"
    link_root.symlink_to(project)
    assert cli_common.relative_paths(str(link_root / "docs" / "a.md"), project) == ("docs/a.md",)


def test_relative_paths_relative_to_a_base(tmp_path):
    (tmp_path / "docs").mkdir()
    assert cli_common.relative_paths("a.md", tmp_path, base=tmp_path / "docs") == ("docs/a.md",)


def test_guarded_handles_broken_pipe():
    redirected = []

    def broken(argv, io):
        raise BrokenPipeError

    code = cli_common.guarded(broken, [], None, silence=lambda: redirected.append(True))
    assert code == cli_common.BROKEN_PIPE_EXIT == 141 and redirected == [True]
    assert cli_common.guarded(lambda argv, io: 7, ["x"], None, silence=lambda: None) == 7


def test_guarded_catches_a_broken_pipe_in_the_final_flush():
    """Buffered output reaches a closed pipe only at the flush; that is a broken pipe too."""
    calls = []

    def flush():
        calls.append("flush")
        raise BrokenPipeError

    code = cli_common.guarded(
        lambda argv, io: 0, [], None, silence=lambda: calls.append("silence"), flush=flush
    )
    assert code == 141 and calls == ["flush", "silence"]


def test_guarded_flushes_stdout_before_returning(monkeypatch):
    """The default flush pushes sys.stdout out while the broken pipe can still be caught."""
    import io

    class Recording(io.StringIO):
        flushed = 0

        def flush(self):
            Recording.flushed += 1

    monkeypatch.setattr(cli_common.sys, "stdout", Recording())
    assert cli_common.guarded(lambda argv, io: 3, [], None, silence=lambda: None) == 3
    assert Recording.flushed == 1


def test_silence_stdout_points_stdout_at_devnull(monkeypatch):
    import io
    import os

    calls = []
    monkeypatch.setattr(os, "dup2", lambda src, dst: calls.append(dst))
    fake = io.StringIO()
    fake.fileno = lambda: 99
    monkeypatch.setattr(sys, "stdout", fake)
    cli_common.silence_stdout()
    assert calls == [99]


def test_project_dir_walks_up_to_the_npu_project(tmp_path):
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("{}")
    sub = tmp_path / "docs" / "requirements"
    sub.mkdir(parents=True)
    io = cli_common.Io(sys.stdin, sys.stdout, sys.stderr, {}, str(sub), lambda: "", tmp_path)
    assert cli_common.project_dir(None, io) == tmp_path
    assert cli_common.project_dir(str(sub), io) == sub
    pinned = cli_common.Io(
        sys.stdin,
        sys.stdout,
        sys.stderr,
        {"CLAUDE_PROJECT_DIR": str(sub)},
        "/",
        lambda: "",
        tmp_path,
    )
    assert cli_common.project_dir(None, pinned) == sub
    elsewhere = cli_common.Io(sys.stdin, sys.stdout, sys.stderr, {}, "/", lambda: "", tmp_path)
    assert cli_common.project_dir(None, elsewhere) == Path("/")


def test_shell_paths_place_the_root_and_its_ancestors(tmp_path):
    project = tmp_path / "project"
    (project / "docs").mkdir(parents=True)
    assert cli_common.shell_paths(str(project / "docs" / "a.md"), project) == ("docs/a.md",)
    assert cli_common.shell_paths(str(project), project) == (".",)
    assert cli_common.shell_paths(str(project) + "/", project) == (".",)
    assert cli_common.shell_paths(str(tmp_path), project) == ("..",)
    assert cli_common.shell_paths("/", project) == ("..",)
    assert cli_common.shell_paths(str(tmp_path / "other"), project) == ()
    link = tmp_path / "link"
    link.symlink_to(project / "docs")
    assert cli_common.shell_paths(str(link / "a.md"), project) == ("docs/a.md",)


class _ClosedPipe:
    """A stdout whose reader has gone away."""

    def write(self, text):
        raise BrokenPipeError(32, "Broken pipe")

    def flush(self):
        raise BrokenPipeError(32, "Broken pipe")


def test_every_cli_ends_silently_on_a_closed_pipe(good_project):
    import io

    from npu_harness import cli_gate, cli_guard, cli_state, cli_trace

    runs = [
        (cli_state.main, ["show"]),
        (cli_gate.main, ["check", "G1"]),
        (cli_trace.main, ["matrix"]),
        (cli_guard.main, ["docs/business/mrd.md"]),
    ]
    for main, argv in runs:
        err = io.StringIO()
        bundle = cli_common.Io(
            io.StringIO(), _ClosedPipe(), err, {}, "/", lambda: "2026-12-14T10:00:00Z", Path(".")
        )
        argv = [*argv, "--project-dir", str(good_project)]
        assert cli_common.guarded(main, argv, bundle, silence=lambda: None) == 141
        assert err.getvalue() == ""


def test_plugin_root_is_the_checkout_when_it_holds_the_gate_config(tmp_path):
    """In the plugin or a source checkout, the root is three levels above the module."""
    module = tmp_path / "lib" / "npu_harness" / "cli_common.py"
    module.parent.mkdir(parents=True)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "gates.toml").write_text("", encoding="utf-8")
    assert cli_common.find_plugin_root(module) == tmp_path


def test_plugin_root_falls_back_to_the_packaged_data(tmp_path):
    """After `pip install`, config/ and schemas/ ship inside the package as _data/."""
    module = tmp_path / "site-packages" / "npu_harness" / "cli_common.py"
    module.parent.mkdir(parents=True)
    assert cli_common.find_plugin_root(module) == module.parent / "_data"


def test_the_real_plugin_root_has_the_gate_config():
    """The running library finds config/gates.toml and the schemas."""
    assert (cli_common.PLUGIN_ROOT / "config" / "gates.toml").is_file()
    assert (cli_common.PLUGIN_ROOT / "schemas" / "state.schema.json").is_file()
