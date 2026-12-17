# Changelog

All notable changes to the `npu` plugin. Versions follow [Semantic Versioning](https://semver.org/); the version is the same in `pyproject.toml`, `lib/npu_harness/__init__.py` and every tool's manifest.

## 0.6.0 — 2026-12-17

Stricter architecture gates. Five independent architecture reviews of the examples ([summary](evals/reports/phase2/architecture-review/README.md)) failed every project on judgement items that all 31 automated checks had passed, and listed 16 harness defects. This release fixes them. Projects made with 0.5.0 must migrate (see "Migrating a 0.5.0 project" below).

### Changed (breaking for stage-2 projects)

- **Performance engine version 3.**
  - Each phase is the sum of its operators' times, each at its own roof, so a memory-bound operator no longer hides inside a compute-bound phase.
  - A design point may have several engines (`[[point.engine]]`: vector unit, crypto engine) and per-precision `rates`. Operators are mapped to engines with `runs` selectors.
  - Real-time workloads (`rate`) get `avg_power_w` and `duty_cycle` over the whole period.
  - A test pins every run kind's result shape to the engine version. A cited run from an older engine is not evidence at G3 or G4.
- **KPI plane.** Power, energy and TOPS-per-W KPIs state `plane = "core"` or `"supply"` in `perf/kpis.toml`, and a `supply` KPI needs an explicit `regulator_efficiency`. Without them the `kpi` run fails the row, with a reason.
- **Golden model, template version 4.**
  - Long GEMM (`LONG_K`) and RoPE (`ROPE_DIMS`) vectors, and a `reduction` for convolutions.
  - Golden runs record `max_dim`, `reduction`, `template_version` and warnings.
  - `ops` workload operators may state production dimensions (`dims = { conv = 4608, gemm = 2048 }`).
  - The python-golden-model skill gives migration notes per template version.
- **G3 has 19 checks.**
  - `golden_coverage`: vectors reach the production sizes `perf/model.toml` implies; probability outputs check their row sums; convolutions state their reduction.
  - `isa_numerics_mapped`: every data-transforming ISA command names a Numerics op whose golden function is in the golden run.
  - `kpis_met`:
    - the KPI table keeps every row of each cited `kpi` run;
    - the `Yes` and `Pilot` points may not exceed the frozen spec clock or MAC count they serve;
    - a KPI allocates only the requirement area its unit measures;
    - an area KPI on the die-area requirement says `die`.
- **G4 rules.**
  - Ports name their peers (`Peer` column) with matching direction and width.
  - CDC rows are required between connected blocks on different clocks.
  - Sign-off tables are required in microarch-spec.md and register-map.md.
  - A block may sit in only one power domain per table, and each function's block must be powered in the power states that use it (Partition `States` column).
  - Must requirements verified by Analysis need an `analysis` VP row.
  - The production die must fit and must not exceed the frozen production area.
- **New and changed tables.** ISA gains `Numerics`, Partition gains `States`, Port gains `Peer`. There is a new Sign-off table `| Role | Scope | Date | Note |`, and an optional pilot power-domain table under `## 4. Pilot die`.

### Added

- `upf_draft.py`:
  - per-port isolation exceptions in the Isolation cell (`clamp1:`, `latch:`, `io-retention@SUPPLY:`, `no-isolation:`);
  - a separate pilot UPF (`--pilot`, `constraints/upf/pilot.upf`);
  - an optional always-on Path table that warns when a listed path crosses a domain that is off;
  - findings now have error and warning severities.
- Stage as-of dates:
  - `npu-state as-of [STAGE [DATE|today]] [--clear]` and `begin --as-of`;
  - `sota_survey_valid` judges reference years against S4's date;
  - source-pack entries may record `published` and `stage`, and `npu-source check` notes sources newer than their stage's date.
- The generated `allocation.md` passes `npu-trace evidence --strict`.

### Fixed

- The Bash guard asks before `npu-state as-of STAGE DATE`, `as-of --clear` and `begin --as-of`. It also reads option prefixes as argparse does, which closes `npu-state init --forc`.
- `npu-lint` no longer counts a `-no_isolation` strategy as isolating a switchable domain.
- The Phase 2 scorer counts Analysis Musts as verified only by their `analysis` VP rows.

### Fixed during the example rework (round 2)

Reworking the five examples on 0.6.0 surfaced more defects, all fixed before release. None of these changes alters a run-result shape or the engine version:
- **Run citations and IDs:**
  - Revision-history and control-table rows are history, not citations. This applies to `perf_runs_intact`, `npu-trace validate`, `npu-perf check` and the scorer.
  - IDs retired in prose (`retired` or `withdrawn` on the same line) are not reported as dangling.
- **Evidence scope:** `npu-trace evidence --strict` skips frozen files by default and covers `docs/decisions/`.
- **Gate checks:**
  - PD-plan items are matched exactly.
  - A Numerics cell may name ops that contain commas.
  - Sign-off scopes cover every stage-2 document.
  - The operating-point rule binds the engine clock, not interface clocks.
- **Tables:**
  - Budget leaves may be `off-chip`.
  - A `configurable` dataflow is accepted.
  - CDC rows may come from `async` inputs.
- **Freeze:** `rtl/regs/**` is frozen at G4.
- **Performance engine:**
  - Engines may have zero area, and selectors may name a phase (`WL-01:prefill`).
  - The golden template's test accepts `reduction`, and the tests leave no bytecode in the template.
  - `pointwise` counts as a convolution.
  - The engine's known limits are documented (contract §5.3).
- **`upf_draft.py`:**
  - PMIC-switched rails (`VDD_CORE (PMIC-switched)`, `VDD_NPU (from VDD_CORE)`) and `--ground`.
  - `analog:` exceptions and `sram:` retention, which `power_intent_valid` accepts without `set_retention`.
- **Source pack:**
  - `npu-source` names stored files by their content.
  - `--published undated` records a page without a date.

### Migrating a 0.5.0 project

1. Copy the golden-model template version 4 changes (see the python-golden-model skill).
2. Regenerate the vectors at production sizes, and state `dims` on `ops` operators.
3. Add `plane` to power and energy KPIs.
4. Re-run every `npu-perf` run.
5. Add the new ISA, Partition and Port columns and the Sign-off tables.
6. Move pilot domains into the pilot table.
7. Add `analysis` VP rows.
8. Regenerate `allocation.md`, `top.upf` and `pilot.upf`.

The gate-check output names each item still missing.

## 0.5.0 — 2026-12-16

Main stage 2, architecture and plan (S4–S5, gates G3–G4): the architecture is chosen from the state of the art and proven against the frozen specification before RTL starts. Binding spec: [docs/dev/phase2-contract.md](docs/dev/phase2-contract.md).

### Added

- `/npu:arch` (S4), `/npu:uarch` (S5) and `/npu:arch-research`. S4 runs in a fixed order: state-of-the-art survey, workload analysis, candidates and selection, then proof by the performance model and the golden model.
- Research and selection: the `architecture-research` skill (a sourced Reference-architecture table and a Technique table in `sota-survey.md`, every source pinned with `npu-source` and dated no later than `as_of`) and the `architecture-selection` skill (at least three candidates built from the survey, mapped to design points, modelled and scored in a weighted matrix whose criteria cite `REQ-` IDs; `scripts/selection_matrix.py` checks and totals the matrix; the choice goes into an ADR).
- `npu-perf` and the `perfmodel` MCP server: an analytical model of decoder, encoder and explicit-operator workloads (operations, bytes and intensity per operator for prefill and decode), design-point sweeps with roofline, area and power, KPI evaluation with margins, the golden-model runner, and `import` for results from Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass or ONNXim. Every run is a content-addressed record in `perf/runs/` (`RUN-<10 hex>`) that lists the SHA-256 of its inputs, so a document citing a run whose inputs changed fails G3.
- The golden-model template `npu_golden` (standard library only, bit-exact integer GEMM with INT8 and packed INT4 weights, requantization, softmax, RMSNorm, LayerNorm, GELU, SiLU and RoPE), seeded vector generation with measured worst-case error against a float reference, and a manifest the gate checks.
- 22 capability skills (research, selection, workload analysis, roofline, design space, dataflow and array sizing, memory hierarchy, interconnect, numerics, non-linear ops, golden model, test vectors, ISA, architecture spec; micro-architecture spec, register map with a SystemRDL writer, clocks, resets and CDC, power intent with a UPF draft writer, block budgets, verification plan, DFT plan, physical-design plan) and 8 subagents (`architecture-researcher`, `performance-modeler`, `ml-numerics-engineer`, `compiler-engineer`, `rtl-designer`, `dv-engineer`, `dft-engineer`, `physical-design-engineer`).
- Gates G3 (17 checks) and G4 (14 checks), gate parameters in `config/gates.toml` (`kpi_margin_pct`, `min_references`, `min_candidates`; a project may only raise them), approval of the stage-2 documents, and `npu-trace allocation` (requirements to blocks, KPIs and verification items; `allocation.md`).
- `npu-lint` for hooks 7, 8 and 10 (HDL lint, golden-model ruff and pytest without caches, UPF, SystemRDL and perf inputs) and hook 12 (`--evidence-hook` on SubagentStop: an `npu:` subagent's report that states numbers without a source, run ID or trace ID is sent back once).
- New ID kinds `REF-`, `TECH-`, `CAND-`, `DP-`, `KPI-`, `BLK-`, `VP-` and `RUN-`, citable and checked like the Phase 1 IDs.

### Changed

- `chief-architect` leads S4 and owns the selection; the gate, stage, next, status, review, doctor and harness-setup skills, the gate-reviewer and program-manager agents and the Cursor/Antigravity rule cover G3–G4. The gate-review checklists gain G3 and G4 sections with automated and human-judgement items.
- `npu-gate ci` validates the stage-2 documents; freeze-file scans skip Python and lint caches.

### Hardened after independent review

Two independent G3 and G4 reviews of the examples ([edge-llm-m2](evals/reports/phase2/review-edge-llm-m2.md), [secure-iot-mcu](evals/reports/phase2/review-secure-iot-mcu.md)) failed items that every automated check had passed. The harness now catches or guides them:

- `sota_survey_valid` requires every S2 competitor (`COMP-`) to be cited in a REF row or noted under `## Competitor coverage`, and warns about REF rows resting only on URLs the source pack does not pin.
- The golden-model template gains `softmax_i8_u16` (UINT16 probabilities for rows up to 32767); `softmax_i8` refuses rows over 127, where its 1/256 steps would round a uniform row to zero. Vectors start at production row lengths (`LONG_ROWS`), and probability outputs record a row-sum check (`sum_error`, `sum_tolerance`) that the golden run and G3 enforce.
- `kpis_met` asks for a KPI, Numerics or ISA row only for `Must` `REQ-PERF-` rows verified by Analysis or Simulation; `verification_planned` now also covers Inspection requirements, so nothing falls through and no contrived KPI is needed.
- `perf/arch.toml` takes an optional `regulator_efficiency` (`[tech]` and per point): power and energy are referred to the supply the requirements name.
- `npu-gate check` warns when an earlier gate is not passed (JSON `warnings`); `regmap.py --check` reports drift between `rtl/regs/*.rdl` and the register table.
- Skills, agents and the G3/G4 checklists cover golden functions for every data-transforming operation at production sizes, the partition against the S3 power states (G3-H19), supply-referred power, and firmware sign-off of ports and registers.

## 0.4.0 — 2026-12-15

Datasheets that agents can download, read and cite, with no software to install.

### Added

- `npu-source`, the fifth CLI: `fetch` downloads a datasheet, paper or page into the project's source pack (`docs/research/sources/`), `add` records a file the user saved from a browser, `text` and `find` read it page by page, `list` and `check` keep it honest. `sources.toml` records URL, date and SHA-256 and is committed; the files are not (the harness `.gitignore` keeps them out).
- A PDF reader in the standard library (`lib/npu_harness/pdfobjects.py`, `pdfcrypt.py`, `pdffonts.py`, `pdftext.py`). It handles object streams, xref streams, all common filters, RC4 and AES encryption that opens without a password, standard encodings, glyph names, ToUnicode CMaps and Type0 fonts, and a layout pass that keeps table columns. It warns about scanned pages and fonts without a character map. Unmapped glyphs print as U+FFFD instead of vanishing, so a number is never silently changed.
- The `sources` MCP server (`npu-source mcp`, `lib/npu_harness/mcp_source.py`, standard library only): tools `fetch`, `add`, `read`, `find`, `list` and `check` over stdio, so agents download and read PDFs without shell access. `read` stops at a page boundary and names the next pages; tool errors come back as results the model can act on. Declared for Claude Code (`.mcp.json`), Codex (`.codex-plugin/mcp.json`) and Cursor (`.cursor-plugin/mcp.json`); `plugin_health.py` checks every MCP config.
- `/npu:sources`: plans the key documents for the current stage, downloads them, lists the ones a site refused with the command to add them by hand, and checks the pack. Also runs single operations (`fetch`, `add`, `find`, `read`, `list`, `check`).
- The `pdf-reading` skill: pick a reader (MCP tools, then the CLI), find before reading, read values with their conditions, handle scanned pages and unmapped glyphs, cite `[S#] p. N`. The competitive analyst and the research librarian preload it.
- The source-pack guide (`skills/datasheet-mining/references/source-pack.md`): plan the pack, download, what to do when a site refuses, read, cite by page, keep.
- An agent eval suite for `claude plugin eval` in `evals/plugin/` (four cases with free graders, compared with a no-plugin baseline) and its consistency tests.
- `evals/pdf_extraction.py` and [the PDF evaluation](evals/reports/pdf-extraction/report.md): on 18 real datasheets (714 pages), mean token recall 0.989, precision 0.993 and number recall 0.978 against poppler's pdftotext.

### Changed

- datasheet-mining, `/npu:compete`, `/npu:research`, the competitive analyst and the research librarian download primary sources with `npu-source`, cite the page and never install software to read a PDF; they report every refused download so the user can save it and run `npu-source add`. High confidence needs a value read from a cited page of the source pack.
- The project templates (`CLAUDE.md`, `AGENTS.md`, `.gitignore`) and the Cursor/Antigravity rule describe the source pack.

## 0.3.0 — 2026-12-14

Multi-tool support, laid out like ECC: one source of skills, agents, rules and hooks, with one manifest per tool.

### Added

- Codex: `.codex-plugin/plugin.json`, the `holechip` marketplace in `.agents/plugins/marketplace.json`, and `hooks/codex-hooks.json` (session context, the freeze guard on `Bash` and `apply_patch`, the exit check).
- Cursor: `.cursor-plugin/plugin.json`, the always-on rule `rules/npu-harness.mdc` and `hooks/cursor-hooks.json` (`beforeShellExecution`, and `preToolUse` for `Write` and `Delete`).
- Antigravity (experimental): `.antigravity-plugin/plugin.json` and `.antigravity-plugin/hooks.json`.
- `scripts/install.py` with `install.sh` and `install.ps1`: installs the CLIs (pipx or pip), then Claude Code, Codex, Cursor and Antigravity. For Cursor and Antigravity without a plugin install, it copies the skills as `npu-<skill>` with real paths. `--dry-run` prints the plan.
- `npu-guard --hook` reads each tool's pre-tool hook payload and answers in that tool's format (`lib/npu_harness/hosts.py`). Codex cannot ask the user, so a command that needs approval is denied there with instructions to ask.
- `/npu:init` (harness-setup) also writes a short `AGENTS.md` that points Codex, Cursor and Antigravity at the project's `CLAUDE.md`. The five examples have one too.
- `AGENTS.md` for agents working on this repository, and this changelog.
- `scripts/plugin_health.py` checks every tool's manifest, the marketplaces and that all versions agree.

## 0.2.0 — 2026-12-14

### Fixed

- claude.ai and Cowork refused the plugin ("1 plugin failed validation") because it had a top-level `bin/` folder. The CLI launchers moved to `scripts/cli/`; a SessionStart hook puts them on PATH in Claude Code, and `plugin_health.py` now rejects a top-level `bin/`.

### Added

- The library installs with pip (`pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`) and provides `npu-state`, `npu-gate`, `npu-trace` and `npu-guard` as console scripts, with the gate configuration and schemas packaged.
- `npu-state env [--hook]` prints or persists the PATH line for the CLIs.

## 0.1.0 — 2026-12-14

First release: main stage 1, product research (S0–S3, gates G0–G2).

- 13 command skills, 23 capability skills, 8 subagents and the Claude Code hooks.
- The four CLIs, the gate configuration and JSON Schemas.
- Sky130 by default; `/npu:init` asks for the segment, PDK and shuttle, tile, tracker, automotive profile and EDA vendor.
- Git versioning of documents with gate tags.
- Six evaluation runs and five example projects, each scored against a market quality bar.
