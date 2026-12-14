"""Tests for the SessionStart PATH hook (npu_harness.envhook)."""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import envhook


def test_path_line_puts_the_directory_first():
    """The export line prepends the directory to PATH, double-quoted."""
    line = envhook.path_line(Path("/opt/npu plugin/scripts/cli"))
    assert line == 'export PATH="/opt/npu plugin/scripts/cli:$PATH"'


@settings(max_examples=30, deadline=None)
@given(st.text(alphabet=list('ab $"`\\!-_/'), min_size=1, max_size=12))
def test_path_line_survives_bash_for_any_folder_name(name):
    """Bash reads the line back to exactly the directory, whatever it contains."""
    folder = Path("/tmp/npu" + name)
    script = envhook.path_line(folder) + '\nprintf %s "${PATH%%:*}"'
    done = subprocess.run(
        ["bash", "-c", script], capture_output=True, text=True, env={"PATH": "/usr/bin"}
    )
    assert done.stdout == str(folder)


def test_cli_dir_prefers_the_plugin_root_variable(tmp_path):
    """CLAUDE_PLUGIN_ROOT wins over the root the library was loaded from."""
    env = {"CLAUDE_PLUGIN_ROOT": str(tmp_path / "installed")}
    assert envhook.cli_dir(env, tmp_path / "source") == tmp_path / "installed" / "scripts" / "cli"
    assert envhook.cli_dir({}, tmp_path / "source") == tmp_path / "source" / "scripts" / "cli"


def test_append_path_writes_the_line_once(tmp_path):
    """A second call finds the line and leaves the file alone."""
    env_file = tmp_path / "env.sh"
    env_file.write_text("export A=1\n", encoding="utf-8")
    assert envhook.append_path(env_file, Path("/p/scripts/cli")) is True
    assert envhook.append_path(env_file, Path("/p/scripts/cli")) is False
    lines = env_file.read_text(encoding="utf-8").splitlines()
    assert lines == ["export A=1", 'export PATH="/p/scripts/cli:$PATH"']


def test_append_path_creates_a_missing_file(tmp_path):
    """Claude Code may hand over a path that does not exist yet."""
    env_file = tmp_path / "new.sh"
    assert envhook.append_path(env_file, Path("/p/scripts/cli")) is True
    assert env_file.read_text(encoding="utf-8") == 'export PATH="/p/scripts/cli:$PATH"\n'


def test_append_path_adds_a_newline_before_its_line(tmp_path):
    """A file without a trailing newline does not get its last line joined."""
    env_file = tmp_path / "env.sh"
    env_file.write_text("export A=1", encoding="utf-8")
    envhook.append_path(env_file, Path("/p"))
    assert env_file.read_text(encoding="utf-8") == 'export A=1\nexport PATH="/p:$PATH"\n'


def test_run_hook_without_an_env_file_does_nothing(tmp_path):
    """Outside Claude Code (no CLAUDE_ENV_FILE) the hook is a silent no-op."""
    err = io.StringIO()
    assert envhook.run_hook({}, tmp_path, err) == 0
    assert err.getvalue() == ""


def test_run_hook_writes_the_plugin_cli_dir(tmp_path):
    """With CLAUDE_ENV_FILE set, the plugin's scripts/cli lands on PATH."""
    env_file = tmp_path / "env.sh"
    env = {"CLAUDE_ENV_FILE": str(env_file), "CLAUDE_PLUGIN_ROOT": str(tmp_path / "plug")}
    assert envhook.run_hook(env, tmp_path, io.StringIO()) == 0
    assert f'export PATH="{tmp_path}/plug/scripts/cli:$PATH"' in env_file.read_text("utf-8")


def test_run_hook_reports_a_write_error_but_never_fails(tmp_path):
    """A hook must never break a session: an unwritable file only warns."""
    err = io.StringIO()
    env = {"CLAUDE_ENV_FILE": str(tmp_path)}  # a directory cannot be appended to
    assert envhook.run_hook(env, tmp_path, err) == 0
    assert "npu-state env: cannot write" in err.getvalue()
