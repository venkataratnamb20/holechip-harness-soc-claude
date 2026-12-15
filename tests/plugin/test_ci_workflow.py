"""Pin the plugin repository's GitHub Actions workflow (update 1, section 6).

The workflow is YAML and the runtime is the standard library only, so these
checks read it as text.
"""

from __future__ import annotations

import subprocess

from tests.conftest import PLUGIN_ROOT

WORKFLOW = PLUGIN_ROOT / ".github" / "workflows" / "ci.yaml"


def test_workflow_runs_every_required_step():
    text = WORKFLOW.read_text(encoding="utf-8")
    for needle in (
        'python: ["3.11", "3.13"]',
        "ruff check .",
        "ruff format --check .",
        "--cov=lib/npu_harness --cov=skills --cov=evals --cov=scripts",
        "--cov-branch",
        "--cov-fail-under=100",
        "python scripts/plugin_health.py --no-claude",
        'node-version: "22"',
        "npm i -g @anthropic-ai/claude-code",
        "claude plugin validate --strict .",
        'scripts/cli/npu-gate ci --project-dir "${project}" --summary "$GITHUB_STEP_SUMMARY"',
    ):
        assert needle in text, needle
    assert "\t" not in text


def test_example_loop_skips_gracefully(tmp_path):
    text = WORKFLOW.read_text(encoding="utf-8")
    start = text.index("shopt -s nullglob")
    end = text.index('exit "${status}"') + len('exit "${status}"')
    script = "\n".join(line.strip() for line in text[start:end].splitlines())
    script = script.replace("scripts/cli/npu-gate", f"{PLUGIN_ROOT}/scripts/cli/npu-gate")
    env = {"PATH": "/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md")}
    absent = subprocess.run(
        ["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True, check=False
    )
    assert absent.returncode == 0 and "skipping" in absent.stdout
    (tmp_path / "examples" / "draft").mkdir(parents=True)
    draft = subprocess.run(
        ["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True, check=False
    )
    assert draft.returncode == 0 and "has no .npu/state.json yet" in draft.stdout


def test_example_loop_runs_npu_gate_ci(tmp_path, good_project_v2, bad_project_v2):
    import shutil

    text = WORKFLOW.read_text(encoding="utf-8")
    start = text.index("shopt -s nullglob")
    end = text.index('exit "${status}"') + len('exit "${status}"')
    script = "\n".join(line.strip() for line in text[start:end].splitlines())
    script = script.replace("scripts/cli/npu-gate", f"{PLUGIN_ROOT}/scripts/cli/npu-gate")
    summary = tmp_path / "summary.md"
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(summary)}
    work = tmp_path / "repo"
    shutil.copytree(good_project_v2, work / "examples" / "good")
    passed = subprocess.run(
        ["bash", "-c", script], cwd=work, env=env, capture_output=True, text=True, check=False
    )
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "**Result: passed**" in summary.read_text()
    shutil.copytree(bad_project_v2, work / "examples" / "bad")
    failed = subprocess.run(
        ["bash", "-c", script], cwd=work, env=env, capture_output=True, text=True, check=False
    )
    assert failed.returncode == 1


def test_workflow_installs_every_dev_dependency():
    """CI installs the dev extra from pyproject.toml, so no test import is missing.

    Two skill tests parse frontmatter with PyYAML; CI failed while it was absent.
    """
    import tomllib

    project = tomllib.loads((PLUGIN_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    dev = project["project"]["optional-dependencies"]["dev"]
    assert any(dep.lower().startswith("pyyaml") for dep in dev)
    install = next(
        line for line in WORKFLOW.read_text(encoding="utf-8").splitlines() if "pip install" in line
    )
    for dep in dev:
        assert f'"{dep}"' in install, dep


def test_dev_extra_includes_the_build_backend_for_the_wheel_test():
    """The packaging test builds with --no-build-isolation, so setuptools must be installed.

    Python 3.12 and later ship without setuptools; CI on 3.13 failed to build the wheel.
    """
    import tomllib

    project = tomllib.loads((PLUGIN_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    dev = project["project"]["optional-dependencies"]["dev"]
    for requirement in project["build-system"]["requires"]:
        assert requirement in dev, requirement
