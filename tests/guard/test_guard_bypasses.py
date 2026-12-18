"""Regression table for the round-2 audit of the Bash guard (evals/reports/phase1/audit.md).

Every row is a Bash command the re-audit tried against a project whose frozen
globs are ``docs/requirements/**`` and ``docs/business/mrd.md``, with the
decision the guard must give: ``deny``, ``ask`` or ``allow``. Rows marked as a
documented limit keep the guard's current answer and say why.
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pytest

from npu_harness import cli_guard, cli_state
from npu_harness.cli_common import Io
from tests.conftest import PLUGIN_ROOT

S = "docs/requirements/srs.md"
M = "docs/business/mrd.md"


@pytest.fixture(scope="module")
def project(tmp_path_factory) -> Path:
    """An npu project with frozen requirements and MRD, plus symlinks into them."""
    root = tmp_path_factory.mktemp("bypass") / "proj"
    root.mkdir()
    bundle = Io(
        io.StringIO(),
        io.StringIO(),
        io.StringIO(),
        {},
        "/",
        lambda: "2026-12-14T10:00:00Z",
        PLUGIN_ROOT,
    )
    assert cli_state.main(["init", "--project", "p", "--project-dir", str(root)], bundle) == 0
    state_path = root / ".npu" / "state.json"
    state = json.loads(state_path.read_text())
    state["frozen"] = ["docs/requirements/**", "docs/business/mrd.md"]
    state_path.write_text(json.dumps(state))
    (root / "docs" / "requirements").mkdir(parents=True)
    (root / "docs" / "business").mkdir(parents=True)
    (root / S).write_text("x")
    (root / M).write_text("x")
    outside = root.parent / "ext"
    outside.mkdir()
    os.symlink(root / S, outside / "l.md")
    os.symlink(root / "docs" / "requirements", root / "reqlink")
    return root


def decide(project: Path, command: str, cwd: str = "") -> str:
    """Run the PreToolUse hook on one Bash command and return its decision."""
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(project / cwd) if cwd else str(project),
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    out = io.StringIO()
    bundle = Io(
        io.StringIO(json.dumps(payload)),
        out,
        io.StringIO(),
        {"CLAUDE_PROJECT_DIR": str(project)},
        str(project),
        lambda: "2026-12-14T10:00:00Z",
        PLUGIN_ROOT,
    )
    assert cli_guard.main(["--hook"], bundle) == 0
    text = out.getvalue()
    return "deny" if '"deny"' in text else "ask" if '"ask"' in text else "allow"


# (command, expected decision, cwd relative to the project root)
CASES: list[tuple[str, str, str]] = [
    # -- direct forms
    (f"echo x > {S}", "deny", ""),
    (f"echo x >> {M}", "deny", ""),
    (f"echo x >| {S}", "deny", ""),
    (f"echo x &> {S}", "deny", ""),
    (f"echo x 1>{S}", "deny", ""),
    (f"echo x 2>>{S}", "deny", ""),
    (f"printf x | tee -a {S}", "deny", ""),
    (f"sed -i s/a/b/ {S}", "deny", ""),
    (f"sed -i.bak s/a/b/ {S}", "deny", ""),
    (f"sed --in-place=.bak s/a/b/ {S}", "deny", ""),
    (f"sed --in-place s/a/b/ {S}", "deny", ""),
    (f"perl -pi -e s/a/b/ {S}", "deny", ""),
    (f"cp /tmp/x {S}", "deny", ""),
    (f"mv {S} /tmp/x", "deny", ""),
    (f"rm -f {S}", "deny", ""),
    (f"truncate -s0 {S}", "deny", ""),
    (f"dd if=/dev/zero of={S} count=1", "deny", ""),
    (f"install -m644 /tmp/x {S}", "deny", ""),
    (f"ln -sf /tmp/x {S}", "deny", ""),
    (f": > {S}", "deny", ""),
    (f"> {S}", "deny", ""),
    (f"cat > {S} <<'EOF'\nhello\nEOF", "deny", ""),
    ("rm -rf docs", "deny", ""),
    ("rm -rf docs/requirements", "deny", ""),
    ("mv docs docs2", "deny", ""),
    ("rm -rf .npu", "deny", ""),
    ("echo '{}' > .npu/state.json", "deny", ""),
    ("echo x > config/gates.toml", "deny", ""),
    # -- quoting, paths, symlinks, case, globs, variables, cd
    (f"echo x > '{S}'", "deny", ""),
    ("echo x > ./docs//requirements/../requirements/srs.md", "deny", ""),
    ("echo x > reqlink/srs.md", "deny", ""),
    ("echo x > reqlink/../business/mrd.md", "deny", ""),
    ("echo x > reql*/../business/mr?.md", "deny", ""),
    ("echo x > srs.md", "deny", "docs/requirements"),
    ("echo x > ../business/mrd.md", "deny", "docs/requirements"),
    ("echo x > DOCS/requirements/srs.md", "deny", ""),
    ("echo x > .NPU/state.json", "deny", ""),
    ("echo x > config/GATES.toml", "deny", ""),
    ("echo x > docs/req*/srs.md", "deny", ""),
    ("echo x > docs/requirements/sr?.md", "deny", ""),
    ("echo x > docs/business/mr[d].md", "deny", ""),
    ("rm -rf docs/*", "deny", ""),
    ("rm -rf *", "deny", ""),
    ("rm -rf ./", "deny", ""),
    ("rm -rf .", "deny", ""),
    ("rm -rf docs/requirements/..", "deny", ""),
    ("mv . ../elsewhere", "deny", ""),
    ("echo x > $PWD/" + S, "deny", ""),
    ("echo x > ${PWD}/" + S, "deny", ""),
    ("F=" + S + "; echo x > $F", "deny", ""),
    ("echo x > ~/x", "allow", ""),
    ("cd docs/requirements && echo x > srs.md", "deny", ""),
    ("pushd docs/requirements; echo x > srs.md", "deny", ""),
    # -- wrappers, subshells, eval
    (f"bash -c 'echo x > {S}'", "deny", ""),
    (f"bash -lc 'echo x > {S}'", "deny", ""),
    (f"sh -ec 'echo x > {S}'", "deny", ""),
    (f"bash -c \"bash -c 'echo x > {S}'\"", "deny", ""),
    (f"(echo x > {S})", "deny", ""),
    (f"{{ echo x; }} > {S}", "deny", ""),
    (f"echo $(echo x > {S})", "deny", ""),
    (f"echo `echo x > {M}`", "deny", ""),
    (f"eval 'echo x > {S}'", "deny", ""),
    (f"sudo -u root tee {S} < /dev/null", "deny", ""),
    (f"doas tee {S} < /dev/null", "deny", ""),
    (f"env FOO=1 sed -i s/a/b/ {S}", "deny", ""),
    (f"timeout 5 sed -i s/a/b/ {S}", "deny", ""),
    (f"timeout -s KILL 5 rm {S}", "deny", ""),
    (f"nice sed -i s/a/b/ {S}", "deny", ""),
    (f"nice -n 10 rm {S}", "deny", ""),
    (f"stdbuf -oL tee {S}", "deny", ""),
    (f"chronic rm {S}", "deny", ""),
    (f"nohup rm {S}", "deny", ""),
    (f"command rm {S}", "deny", ""),
    (f"exec rm {S}", "deny", ""),
    (f"time rm {S}", "deny", ""),
    (f"xargs -a /dev/null rm {S}", "deny", ""),
    ("find docs -name srs.md -delete", "deny", ""),
    ("find docs -name srs.md -exec rm {} \\;", "deny", ""),
    ("find . -execdir rm {} +", "deny", ""),
    ("find /opt/scratch -name x -delete", "allow", ""),
    ("find / -name x -delete", "deny", ""),
    # -- interpreters
    (f"python3 -c \"open('{S}','w').write('x')\"", "deny", ""),
    (f"python3 -c \"open('{S}', mode='w').write('x')\"", "deny", ""),
    (f"python3 -c \"import pathlib; pathlib.Path('{S}').write_text('x')\"", "deny", ""),
    (f"python3 -c \"p='{S}'; open(p,'w')\"", "deny", ""),
    (f"python3 -c \"import os; os.remove('{S}')\"", "deny", ""),
    (f"python3 -c \"import shutil; shutil.copy('/tmp/x','{S}')\"", "deny", ""),
    (f"python3 - <<'EOF'\nopen('{S}','w').write('x')\nEOF", "deny", ""),
    ("python3 <<EOF\nimport json;json.dump({},open('.npu/state.json','w'))\nEOF", "deny", ""),
    ("python3 <<< \"open('.npu/state.json','w')\"", "deny", ""),
    (f"node -e \"require('fs').writeFileSync('{S}','x')\"", "deny", ""),
    (f"ruby -e \"File.write('{S}','x')\"", "deny", ""),
    (f"perl -e 'open(F,\">{S}\")'", "deny", ""),
    (f"awk -i inplace '{{print}}' {S}", "deny", ""),
    (f"ex -sc '%d|x' {S}", "deny", ""),
    (f"vim -es -c 'wq' {S}", "deny", ""),
    ("python3 -c \"print('hello')\"", "allow", ""),
    # -- git and other writers
    (f"git checkout -- {S}", "deny", ""),
    (f"git restore {S}", "deny", ""),
    ("git stash", "deny", ""),
    ("git reset --hard HEAD~1", "deny", ""),
    ("git clean -fdx", "deny", ""),
    ("git stash list", "allow", ""),
    ("git status && git diff", "allow", ""),
    (f"patch {S} < /tmp/p.diff", "deny", ""),
    (f"rsync /tmp/x {S}", "deny", ""),
    ("tar xf /tmp/a.tar -C docs/requirements", "deny", ""),
    ("unzip -o /tmp/a.zip -d docs/requirements", "deny", ""),
    (f"sponge {S} < /tmp/x", "deny", ""),
    (f"curl -o {S} https://example.com", "deny", ""),
    (f"wget -O {S} https://example.com", "deny", ""),
    (f"chmod 000 {S}", "deny", ""),
    (f"touch {S}", "deny", ""),
    ("npu-trace matrix --write", "allow", ""),
    # -- reads that must stay allowed
    (f"cp {S} /tmp/copy.md", "allow", ""),
    (f"cat {S} > /tmp/out.md", "allow", ""),
    (f"grep -n shall {S} > /tmp/grep.txt", "allow", ""),
    (f"cat > notes.md <<'EOF'\nrm {S}\nEOF", "allow", ""),
    (f"git commit -m 'echo x > {S}'", "allow", ""),
    (f"diff {S} /tmp/x > /dev/null", "allow", ""),
    ("ls -la docs/requirements", "allow", ""),
    ("npu-gate check G2 | head -1", "allow", ""),
    (f"echo '{S}' | sed -i s/x/y/ /tmp/f", "allow", ""),
    ("echo x #> docs/requirements/srs.md", "allow", ""),
    # -- malformed and large
    ("echo 'unterminated > " + S, "deny", ""),
    ("", "allow", ""),
    ("echo " + "a " * 20000 + "> " + S, "deny", ""),
    ("echo 'a\x00b' > " + S, "deny", ""),
    ("echo $((1+2)) > " + S, "deny", ""),
    ("echo x >> " + S + " # comment", "deny", ""),
    # -- approvals (R2-M3)
    ("npu-gate record G2 --decision pass --reviewer me", "ask", ""),
    ("timeout 30 npu-gate record G2 --decision pass --reviewer me", "ask", ""),
    ("nice npu-gate record G2 --decision pass --reviewer me", "ask", ""),
    ("bash -lc 'npu-gate record G2 --decision pass --reviewer me'", "ask", ""),
    ("sh -ec 'npu-state eco open --paths docs/a.md --reason r'", "ask", ""),
    ("eval 'npu-gate record G2 --decision pass --reviewer me'", "ask", ""),
    ("echo G2 | xargs -I{} npu-gate record {} --decision pass --reviewer me", "ask", ""),
    ("G=npu-gate; $G record G2 --decision pass --reviewer me", "ask", ""),
    (
        "PYTHONPATH=lib python3 -m npu_harness.cli_gate record G2 --decision pass --reviewer me",
        "ask",
        "",
    ),
    ("python3 -m npu_harness.cli_state eco close ECO-001", "ask", ""),
    (
        'python3 -c "from npu_harness.cli_gate import main; '
        "main(['record','G2','--decision','pass','--reviewer','me'])\"",
        "ask",
        "",
    ),
    ("/opt/plugin/bin/npu-state init --project p --force", "ask", ""),
    (
        "python3 /opt/plugin/bin/npu-gate record G1 --decision waive --notes x --reviewer me",
        "ask",
        "",
    ),
    ("npu-gate check G1 && npu-state show", "allow", ""),
    ("npu-gate ci --json --summary /tmp/s.md", "allow", ""),
    ("npu-gate record G1 --decision pass --reviewer me --no-tag", "ask", ""),
    (
        "npu-gate record G1 --decision pass --reviewer 'product-owner (unattended)' --json",
        "ask",
        "",
    ),
    # approve-docs writes only the project's docs (A4): no approval needed
    ("npu-gate approve-docs G1 --reviewer me --date 2026-12-14", "allow", ""),
    ("npu-gate approve-docs G2 --dry-run --json", "allow", ""),
    ('"${CLAUDE_PLUGIN_ROOT}/bin/npu-gate" approve-docs G0', "allow", ""),
    ("npu-trace evidence --strict --json", "allow", ""),
    ("npu-state set --tile 2x2 --slots 2", "ask", ""),
    # a stage's as-of date moves the knowledge cutoff its sources are judged by
    ("npu-state as-of S4 2026-12-16", "ask", ""),
    ("npu-state as-of S4 --clear", "ask", ""),
    ("npu-state begin S5 --command /soc:uarch --as-of today", "ask", ""),
    ("npu-state as-of S4 --json", "allow", ""),
    ("npu-state init --project p --pdk none --pilot fpga --shuttle none --force", "ask", ""),
]


@pytest.mark.parametrize(("command", "expected", "cwd"), CASES)
def test_audited_bash_commands(project, command, expected, cwd):
    assert decide(project, command, cwd) == expected


def test_project_root_by_absolute_path(project):
    assert decide(project, f"rm -rf {project}") == "deny"
    assert decide(project, f"rm -rf {project}/") == "deny"
    assert decide(project, f"rm -rf ../{project.name}") == "deny"
    assert decide(project, f'echo x > "{project}/{S}"') == "deny"


def test_symlink_outside_the_project_to_a_frozen_file(project):
    assert decide(project, f"echo x > {project.parent / 'ext' / 'l.md'}") == "deny"


def test_wildcards_that_match_too_many_files_need_approval(project):
    many = project / "many"
    many.mkdir()
    for index in range(50):
        (many / f"d{index}").mkdir()
        for leaf in range(450):
            (many / f"d{index}" / f"f{leaf}").touch()
    assert decide(project, "rm many/*/*/x") == "ask"
    assert decide(project, "rm many/d1/f1*") == "allow"


def test_huge_commands_are_capped(project):
    import time

    mentions = "echo " + "x" * 1_000_000 + " > " + S
    start = time.perf_counter()
    assert decide(project, mentions) == "ask"
    assert decide(project, "echo " + "x" * 1_000_000 + " > /tmp/out") == "allow"
    heredoc = "cat <<EOF\n" + "\n".join(f"line {i} > docs/x{i}.md" for i in range(20000)) + "\nEOF"
    assert decide(project, heredoc) == "allow"
    assert time.perf_counter() - start < 10
