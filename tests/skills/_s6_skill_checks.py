"""Shared conformance checks for the Phase 3 (main stage 3: S6–S8) skills and agents.

Loaded by the ``tests/skills/test_<skill>_skill.py`` files of the Phase 3
skills with ``importlib.util.spec_from_file_location`` (it is not a conftest
and not a test module). It reuses the stage-independent checks of
``_s3_skill_checks`` (frontmatter parsing, sections, tags, ``fill``) and adds
the Phase 3 rules of ``docs/dev/phase3-contract.md``: documents under
``docs/design/`` and ``docs/verification/`` with document IDs
``{{DOC_PREFIX}}-DE-<FILE>`` and ``{{DOC_PREFIX}}-VE-<FILE>`` (§2), the exact
machine-table headers of §4, the G5 check names of §6 and the CLI commands of
§7.

The checks that run the plugin's own validator need the stage-3 table kinds in
``npu_harness.layout.HEADERS`` (written by the core worktree); until they
exist those checks skip with the reason "waits for the stage-3 table kinds".
"""

from __future__ import annotations

import importlib.util
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import pytest

_HELPER = Path(__file__).with_name("_s3_skill_checks.py")


def _load_s3():
    """Load the S3 helper once under a stable module name."""
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, _HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


s3 = _load_s3()

REPO = s3.REPO
SKILLS = s3.SKILLS
AGENTS = REPO / "agents"
CONTRACT = "${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md"
CONTRACT_PATH = REPO / "docs" / "dev" / "phase3-contract.md"
DESIGN_DIR = "docs/design/"
VERIFICATION_DIR = "docs/verification/"

#: Exact machine-table headers of phase3-contract §4 (and the shared ones they reuse).
HEADERS: dict[str, str] = {
    "module": "| Module | File | Block | Target | Status | Note |",
    "ip": "| ID | IP | Source | Version | License | Blocks | Interface | Note |",
    "pin": "| Pin | Port | Block | Direction | Description |",
    "cdc_review": "| From clock | To clock | Signal | Synchronizer | Instance | Status |",
    "waiver": "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |",
    "dft_impl": "| Item | Approach | Implementation | Blocks | Status | Note |",
    "test": "| ID | Test | VP | Block | Kind | Status |",
    "op_impl": "| Op | Block | Target | Status | Note |",
    "signoff": "| Role | Scope | Date | Note |",
    "doc_control": s3.HEADERS["doc_control"],
    "revision": s3.HEADERS["revision"],
}
#: Stage-3 table kinds the core worktree registers in ``npu_harness.layout.HEADERS`` (§4).
KINDS: tuple[str, ...] = (
    "module",
    "ip",
    "pin",
    "cdc_review",
    "waiver",
    "dft_impl",
    "test",
    "op_impl",
)

#: G5 checks (§6), in the contract's order.
G5_CHECKS: tuple[str, ...] = (
    "artifacts_exist",
    "state_valid",
    "docs_versioned",
    "rtl_plan_valid",
    "ip_valid",
    "lint_clean",
    "waivers_valid",
    "cdc_reviewed",
    "sdc_valid",
    "registers_implemented",
    "tile_valid",
    "synth_fits",
    "tests_pass",
    "golden_compared",
    "dft_rules_clean",
    "dft_implemented",
    "eda_runs_intact",
    "frozen_intact",
    "no_placeholders",
)
#: Paths G5 freezes (§6), as the contract writes them.
G5_FROZEN: tuple[str, ...] = (
    "rtl/**",
    "pilot/tt/src/**",
    "pilot/tt/info.yaml",
    "pilot/tt/docs/**",
    "constraints/sdc/**",
    "eda/config.toml",
    "docs/design/**",
)
#: Permissive and open-hardware licences that need no waiver (§4 IP table).
PERMISSIVE: tuple[str, ...] = (
    "Apache-2.0",
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "CERN-OHL-P-2.0",
    "CERN-OHL-W-2.0",
    "CERN-OHL-S-2.0",
    "SHL-0.51",
    "SHL-2.1",
)
#: Waiver Tool values (§4).
WAIVER_TOOLS: tuple[str, ...] = (
    "verilator",
    "verible",
    "yosys",
    "sdc",
    "cdc",
    "dft",
    "tt",
    "ip",
    "gate",
)
#: Sign-off scopes Phase 3 adds (§4).
SIGNOFF_SCOPES: tuple[str, ...] = (
    "rtl",
    "ip",
    "tile",
    "cdc",
    "sdc",
    "waivers",
    "dft-implementation",
    "tests",
)
#: Synchronizer values of the S5 CDC table (phase2-contract §4.2).
SYNCHRONIZERS: tuple[str, ...] = ("2-flop", "pulse", "handshake", "async-fifo", "gray", "other")
#: Roles of phase3-contract §8 (and the earlier phases) that may own or approve work.
ROLES: tuple[str, ...] = (
    "rtl-designer",
    "dv-engineer",
    "formal-engineer",
    "dft-engineer",
    "security-architect",
    "physical-design-engineer",
    "compiler-engineer",
    "chief-architect",
    "gate-reviewer",
    "cad-engineer",
    "program-manager",
)

# ------------------------------------------------------------------ CLI (§7)

#: ``npu-eda`` subcommands and the options §7 gives each (``tt`` has its own table).
EDA_OPTIONS: dict[str, frozenset[str]] = {
    "doctor": frozenset({"--json"}),
    "lint": frozenset({"--target", "--no-record", "--json"}),
    "sim": frozenset({"--target", "--dir", "--test", "--seed", "--set", "--no-record", "--json"}),
    "synth": frozenset({"--target", "--liberty", "--no-record", "--json"}),
    "dftcheck": frozenset({"--target", "--no-record", "--json"}),
    "tt": frozenset(),
    "runs": frozenset({"--kind", "--json"}),
    "show": frozenset({"--json"}),
    "check": frozenset({"--json"}),
    "mcp": frozenset(),
}
#: ``npu-eda tt`` subcommands and their options (§5.5, §7).
TT_OPTIONS: dict[str, frozenset[str]] = {
    "init": frozenset({"--pdk", "--name"}),
    "check": frozenset({"--json", "--no-record"}),
    "workflows": frozenset({"--write"}),
    "pinout": frozenset({"--json"}),
}
#: Options every CLI accepts (Phase 1 §7 common rules).
COMMON_OPTIONS = frozenset({"--project-dir", "--hook"})
#: ``regmap.py`` options of §7 (plus the Phase 2 ``--check``).
REGMAP_OPTIONS = frozenset({"--emit-sv", "--out", "--check"})
#: Run kinds of §5.1.
RUN_KINDS: tuple[str, ...] = ("lint", "sim", "synth", "dftcheck", "ttcheck", "import")

_EDA_CALL = re.compile(r"npu-eda\s+([a-z][a-z-]*)(?:\s+([a-z][a-z-]*))?")
_REGMAP_CALL = re.compile(r"regmap\.py((?:\s+--?[a-z-]+(?:\s+[\w./-]+)?)*)")
_OPTION = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
_SEGMENT_END = re.compile(r"[`|()\n;,]|\s#")


def _segment(text: str, start: int) -> str:
    """Return the command text from ``start`` to the end of its code span, line or comment."""
    end = _SEGMENT_END.search(text, start)
    return text[start : end.start() if end else len(text)]


def eda_calls(text: str) -> list[tuple[str, str, frozenset[str]]]:
    """Find every ``npu-eda`` invocation in a text.

    Args:
        text: Markdown or YAML text.

    Returns:
        ``(subcommand, tt subcommand or "", options)`` per invocation; a bare
        ``npu-eda`` (prose, or ``Bash(npu-eda *)``) is skipped.
    """
    calls = []
    for match in _EDA_CALL.finditer(text):
        sub, second = match.group(1), match.group(2) or ""
        segment = _segment(text, match.start())
        options = frozenset(_OPTION.findall(segment))
        calls.append((sub, second if sub == "tt" else "", options))
    return calls


def eda_problems(text: str) -> list[str]:
    """Return one message per ``npu-eda`` call that §7 does not define.

    Args:
        text: Text to scan.

    Returns:
        Problems; empty when every call names a §7 subcommand and option.
    """
    problems = []
    for sub, tt_sub, options in eda_calls(text):
        if sub not in EDA_OPTIONS:
            problems.append(f"npu-eda {sub}: not a §7 subcommand")
            continue
        allowed = EDA_OPTIONS[sub] | COMMON_OPTIONS
        if sub == "tt":
            if tt_sub not in TT_OPTIONS:
                problems.append(f"npu-eda tt {tt_sub}: not a §7 tt subcommand")
                continue
            allowed = TT_OPTIONS[tt_sub] | COMMON_OPTIONS
        problems += [f"npu-eda {sub} {tt_sub} {o}: not a §7 option" for o in options - allowed]
    for match in _REGMAP_CALL.finditer(text):
        options = set(_OPTION.findall(match.group(1)))
        problems += [f"regmap.py {o}: not a §7 option" for o in options - REGMAP_OPTIONS]
    return problems


def run_kind_problems(text: str) -> list[str]:
    """Return problems with ``npu-eda runs --kind K`` values (§5.1 kinds only)."""
    found = re.findall(r"runs\s+--kind\s+([a-z]+)", text)
    return [f"--kind {kind}: not a §5.1 run kind" for kind in found if kind not in RUN_KINDS]


# ------------------------------------------------------------------ specs


@dataclass(frozen=True)
class SkillSpec:
    """What one Phase 3 capability skill must provide.

    Attributes:
        name: Skill folder name.
        commands: Exact CLI lines its Quality checks must name.
        checks: G5 check names the skill must name (§6).
        paths: Globs its ``paths`` frontmatter must list (empty: no ``paths`` needed).
        links: URL prefixes its References must cite (official docs).
        output: Project document the skill writes (§2), or ``""``.
        tables: Keys into ``HEADERS`` of the document's machine tables.
        template: Template file name under ``templates/``, or ``""``.
        owner: Control-table Owner of the document.
        files: Other bundled files that must exist, relative to the skill folder.
    """

    name: str
    commands: tuple[str, ...]
    checks: tuple[str, ...]
    paths: tuple[str, ...] = ()
    links: tuple[str, ...] = ()
    output: str = ""
    tables: tuple[str, ...] = ()
    template: str = ""
    owner: str = ""
    files: tuple[str, ...] = field(default_factory=tuple)

    @property
    def folder(self) -> Path:
        """Skill folder."""
        return SKILLS / self.name

    @property
    def skill_text(self) -> str:
        """Text of SKILL.md."""
        return (self.folder / "SKILL.md").read_text(encoding="utf-8")

    @property
    def template_text(self) -> str:
        """Text of the document template."""
        return (self.folder / "templates" / self.template).read_text(encoding="utf-8")

    @property
    def area(self) -> str:
        """Document-ID area of the output (§2): ``DE`` or ``VE``."""
        return "VE" if self.output.startswith(VERIFICATION_DIR) else "DE"


# ------------------------------------------------------------------ parsing


def rows(text: str, table: str) -> list[tuple[str, ...]]:
    """Return the body rows of every table with the given Phase 3 header.

    Args:
        text: Markdown text.
        table: Key into :data:`HEADERS`.

    Returns:
        The rows, in document order.
    """
    lines = s3.body_lines(text)
    header = s3.split_cells(HEADERS[table])
    found: list[tuple[str, ...]] = []
    index = 0
    while index < len(lines) - 1:
        if (
            lines[index].startswith("|")
            and s3.split_cells(lines[index]) == header
            and all(re.match(r"^:?-+:?$", c) for c in s3.split_cells(lines[index + 1]))
        ):
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                found.append(s3.split_cells(lines[index]))
                index += 1
        else:
            index += 1
    return found


def filled_rows(text: str, table: str) -> list[dict[str, str]]:
    """Rows of a template table after filling, keyed by header cell."""
    header = s3.split_cells(HEADERS[table])
    return [dict(zip(header, row, strict=True)) for row in rows(s3.fill(text), table)]


def document_id(spec: SkillSpec) -> str:
    """Template document ID: ``{{DOC_PREFIX}}-<DE|VE>-<FILE>``."""
    return f"{s3.DOC_PREFIX}-{spec.area}-{Path(spec.output).stem.upper()}"


def bundle_files(spec: SkillSpec) -> list[Path]:
    """SKILL.md plus every template and reference file of the skill (files only)."""
    extra = [
        path
        for sub in ("templates", "references")
        for path in sorted((spec.folder / sub).glob("*"))
        if path.is_file()
    ]
    return [spec.folder / "SKILL.md", *extra]


def refs(cell: str) -> list[str]:
    """Split a comma-separated reference cell."""
    return [item.strip() for item in cell.split(",") if item.strip()]


def is_blk(text: str) -> bool:
    """Return True for a ``BLK-<slug>`` ID."""
    return bool(re.fullmatch(r"BLK-[a-z0-9]+(?:-[a-z0-9]+)*", text))


def links(text: str) -> list[str]:
    """Return every https URL in a text."""
    return re.findall(r"https://[^\s)>`]+", text)


# ------------------------------------------------------------------- checks (all)


def check_frontmatter(spec: SkillSpec) -> None:
    """Name equals folder; description is trigger-first and within limits."""
    s3.check_frontmatter(spec)  # same rules as every capability skill
    data = s3.frontmatter(spec.skill_text)
    assert "disable-model-invocation" not in data, "capability skills stay model-invocable"
    assert data.get("when_to_use"), "when_to_use lists the trigger phrases"


def check_paths(spec: SkillSpec) -> None:
    """The skill auto-activates on the files it governs."""
    data = s3.frontmatter(spec.skill_text)
    listed = data.get("paths", [])
    listed = listed if isinstance(listed, list) else [listed]
    listed = [str(item).strip('"') for item in listed]
    for glob in spec.paths:
        assert glob in listed, glob
    if spec.output:
        assert spec.output in listed


def check_sections(spec: SkillSpec) -> None:
    """Contract section order, under 500 lines, the adaptation line for other SoCs."""
    s3.check_sections_in_order(spec)
    s3.check_line_limit(spec)
    s3.check_other_soc_line(spec)


def check_contract_and_links(spec: SkillSpec) -> None:
    """References name the Phase 3 contract and the official docs of the tools."""
    references = "\n".join(s3.section(spec.skill_text, "References"))
    assert CONTRACT in references
    found = links(references)
    assert found, "References cite official documentation"
    for prefix in spec.links:
        assert any(url.startswith(prefix) for url in found), prefix


def check_quality_commands(spec: SkillSpec) -> None:
    """Quality checks name the exact CLI commands."""
    s3.check_quality_commands(spec)


def check_g5_checks_named(spec: SkillSpec) -> None:
    """The skill names the G5 checks that judge its work, and only real ones."""
    text = spec.skill_text
    for check in spec.checks:
        assert check in G5_CHECKS, check
        assert f"`{check}`" in text, check
    named = set(re.findall(r"`([a-z]+(?:_[a-z]+)+)`", text)) & set(G5_CHECKS)
    assert named >= set(spec.checks)


def check_cli_names(spec: SkillSpec) -> None:
    """Every ``npu-eda`` and ``regmap.py`` call is a §7 command with §7 options."""
    for path in bundle_files(spec):
        text = path.read_text(encoding="utf-8")
        assert eda_problems(text) == [], (path.name, eda_problems(text))
        assert run_kind_problems(text) == [], (path.name, run_kind_problems(text))


def check_bundled_files_exist(spec: SkillSpec) -> None:
    """Every ``${CLAUDE_SKILL_DIR}/...`` and plugin-root path named exists."""
    text = spec.skill_text
    for rel in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
        assert (spec.folder / rel.rstrip(".")).exists(), rel
    for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
        assert (REPO / rel.rstrip(".")).exists() or _other_worktree(rel), rel
    for rel in spec.files:
        assert (spec.folder / rel).is_file(), rel


def _other_worktree(rel: str) -> bool:
    """True for plugin files the parallel Phase 3 worktrees create (§1, §9)."""
    return rel.startswith("skills/tiny-tapeout-tile/")


def check_plugin_paths_prefixed(spec: SkillSpec) -> None:
    """Plugin files are named through ``${CLAUDE_PLUGIN_ROOT}``; templates cite none."""
    for path in bundle_files(spec):
        text = path.read_text(encoding="utf-8")
        match = s3._BARE_PLUGIN_PATH.search(text)
        assert match is None, f"{path.name}: {match.group(0) if match else ''}"
    if spec.template:
        assert "CLAUDE_PLUGIN_ROOT" not in spec.template_text


def check_reads_state(spec: SkillSpec) -> None:
    """The skill reads the project state, including the pilot kind."""
    s3.check_reads_state(spec)


def check_not_built_yet_is_gone(spec: SkillSpec) -> None:
    """Phase 3 skills describe built work only."""
    assert "not built yet" not in spec.skill_text.lower()


COMMON_CHECKS: tuple[Callable[[SkillSpec], None], ...] = (
    check_frontmatter,
    check_paths,
    check_sections,
    check_contract_and_links,
    check_quality_commands,
    check_g5_checks_named,
    check_cli_names,
    check_bundled_files_exist,
    check_plugin_paths_prefixed,
    check_reads_state,
    check_not_built_yet_is_gone,
)

# ------------------------------------------------------------------- checks (documents)


def check_outputs_name_path_and_headers(spec: SkillSpec) -> None:
    """Outputs names the artifact path; every exact header appears in the skill."""
    outputs = "\n".join(s3.section(spec.skill_text, "Outputs"))
    assert spec.output in outputs
    assert spec.output.startswith((DESIGN_DIR, VERIFICATION_DIR))
    for table in spec.tables:
        assert HEADERS[table] in spec.skill_text, table


def check_template_headers_and_rows(spec: SkillSpec) -> None:
    """Each table of the document has its exact header and at least one row."""
    for table in spec.tables:
        assert HEADERS[table] in spec.template_text, table
        assert rows(spec.template_text, table), table


def check_template_rows_marked_example(spec: SkillSpec) -> None:
    """Every machine-table row in the template carries the ``EXAMPLE`` marker."""
    for table in spec.tables:
        for row in rows(spec.template_text, table):
            assert any("EXAMPLE" in cell for cell in row), row


def check_template_marker_style(spec: SkillSpec) -> None:
    """Only ``EXAMPLE`` marks samples; filling removes every trace of them."""
    text = spec.template_text
    assert not s3._BAD_MARKERS.search(text), s3._BAD_MARKERS.search(text)
    filled = s3.fill(text)
    assert "EXAMPLE" not in filled
    for table in spec.tables:
        for row in rows(filled, table):
            assert not any(re.search(r"\bexample\b", c, re.IGNORECASE) for c in row), row


def check_template_versioning(spec: SkillSpec) -> None:
    """H1, the control table with the DE or VE document ID and owner, a revision history."""
    text = spec.template_text
    lines = [line for line in s3.body_lines(text) if line.strip()]
    assert lines[0].startswith("# "), lines[0]
    assert lines[1] == HEADERS["doc_control"], lines[1]
    (control,) = rows(text, "doc_control")
    assert control[0] == document_id(spec), control[0]
    assert document_id(spec) in spec.skill_text
    document, version, status, date, owner = rows(s3.fill(text), "doc_control")[0]
    assert s3._DOC_ID.match(document), document
    assert re.fullmatch(r"\d+\.\d+", version), version
    assert status == "Draft" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)
    assert owner == spec.owner
    assert s3.level2(text)[-1] == "Revision history"
    history = rows("\n".join(s3.section(text, "Revision history")), "revision")
    assert history and version in [row[0] for row in history]
    assert all(any("EXAMPLE" in cell for cell in row) for row in history)


def check_template_passes_versioning_lib(spec: SkillSpec) -> None:
    """The plugin's ``docs_versioned`` rules accept the filled file."""
    versioning = pytest.importorskip("npu_harness.versioning")
    assert versioning.problems(spec.output, s3.fill(spec.template_text)) == ()


def check_template_tags(spec: SkillSpec) -> None:
    """Sources and Assumptions exist; every tag used is defined and vice versa."""
    s3.check_template_tags(spec)


def check_template_no_placeholders(spec: SkillSpec) -> None:
    """No placeholder words anywhere outside code, and no lone ``?`` cells."""
    s3.check_template_no_placeholders(spec)


def check_template_id_cells(spec: SkillSpec) -> None:
    """Filled Block, Blocks, VP, ID, Role, Scope and Status cells hold contract values."""
    for table in spec.tables:
        if table in ("doc_control", "revision"):
            continue
        for row in filled_rows(spec.template_text, table):
            if "Block" in row:
                assert is_blk(row["Block"]), (table, row["Block"])
            if "Blocks" in row:
                cells = refs(row["Blocks"])
                assert cells == ["all"] or all(is_blk(c) for c in cells), (table, row)
            if "VP" in row:
                assert all(re.fullmatch(r"VP-\d{3,}", c) for c in refs(row["VP"])), row
            if table == "signoff":
                assert row["Role"] in ROLES, row
                scopes = refs(row["Scope"])
                assert scopes and set(scopes) <= set(SIGNOFF_SCOPES), row
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["Date"]), row


def _kinds_or_skip(spec: SkillSpec):
    """Return the validators module, or skip until the core worktree registers the kinds."""
    layout = pytest.importorskip("npu_harness.layout")
    validators = pytest.importorskip("npu_harness.validators")
    missing = [t for t in spec.tables if t in KINDS and t not in layout.HEADERS]
    if missing or layout.artifact_for(spec.output) is None:
        pytest.skip(f"waits for the stage-3 table kinds in npu_harness.layout ({missing})")
    return validators


def check_template_passes_shared_validator(spec: SkillSpec) -> None:
    """The plugin's own validator accepts the filled-in template."""
    validators = _kinds_or_skip(spec)
    text = s3.fill(spec.template_text)
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    assert [i.render() for i in issues if i.severity == "error"] == []


def check_unfilled_template_is_flagged(spec: SkillSpec) -> None:
    """Copying the template without replacing its example rows fails validation."""
    validators = _kinds_or_skip(spec)
    text = spec.template_text
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    issues += validators.example_row_issues(spec.output, text)
    flagged = {i.line for i in issues if i.severity == "error"}
    samples = {row for table in spec.tables for row in rows(text, table)}
    row_lines = {
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if line.startswith("|") and s3.split_cells(line) in samples
    }
    assert row_lines and row_lines <= flagged, sorted(row_lines - flagged)


DOCUMENT_CHECKS: tuple[Callable[[SkillSpec], None], ...] = (
    check_outputs_name_path_and_headers,
    check_template_headers_and_rows,
    check_template_rows_marked_example,
    check_template_marker_style,
    check_template_versioning,
    check_template_passes_versioning_lib,
    check_template_tags,
    check_template_no_placeholders,
    check_template_id_cells,
    check_template_passes_shared_validator,
    check_unfilled_template_is_flagged,
)


def check_id(check: Callable[[SkillSpec], None]) -> str:
    """Readable pytest ID for a check function."""
    return check.__name__.removeprefix("check_")


# ------------------------------------------------------------------- shared fixtures


def s5_template(skill: str, name: str) -> str:
    """Text of a Phase 2 (S5) template, for cross-checks with the stage-3 examples."""
    return (SKILLS / skill / "templates" / name).read_text(encoding="utf-8")


def s5_rows(text: str, header: str) -> list[dict[str, str]]:
    """Rows of an S5 table with the given exact header, after filling."""
    cells = s3.split_cells(header)
    lines = s3.body_lines(s3.fill(text))
    found: list[dict[str, str]] = []
    for index, line in enumerate(lines[:-1]):
        if line.startswith("|") and s3.split_cells(line) == cells:
            for body in lines[index + 2 :]:
                if not body.startswith("|"):
                    break
                found.append(dict(zip(cells, s3.split_cells(body), strict=True)))
    return found


def contract_text() -> str:
    """Text of the Phase 3 contract."""
    return CONTRACT_PATH.read_text(encoding="utf-8")


def every_text(paths: Iterable[Path]) -> str:
    """Concatenated text of the given files."""
    return "\n".join(path.read_text(encoding="utf-8") for path in paths)
