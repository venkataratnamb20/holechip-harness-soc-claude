# Phase 1 audit: npu plugin (S0–S3, gates G0–G2)

Independent audit, 2026-12-14, of branch `feat/phase1-product-research` in `/home/claude/holechip-harness-soc-claude`. I read the contract (`docs/dev/phase1-contract.md`), `docs/PLAN.md`, `.claude-plugin/`, `agents/`, `skills/`, `hooks/hooks.json`, `bin/`, `lib/npu_harness/`, `config/gates.toml`, `schemas/`, `tests/`, `evals/score_phase1.py` and `scripts/plugin_health.py`. I did not read or touch `evals/runs/`. Every adversarial test ran in `mktemp -d` folders outside the repo. I changed no code. The only file written is this one. (Running pytest-cov also rewrote the existing, git-ignored `.coverage` and `.hypothesis/`.)

## Summary verdict

**Ready with fixes.**

The engineering base is strong:

- `claude plugin validate --strict` passes, and so does the plugin's own health check.
- 1,042 tests pass with 100% line and branch coverage. Ruff reports nothing.
- Every hook stays silent outside a chip project and never prints a traceback.
- Agents match contract §8 exactly. Skills follow §9, and templates use the validator's exact headers.
- Every cited fact I checked holds up.

One problem needs fixing before Phase 1 is relied on:

- **The freeze guard and the gate state can be changed with the same tools they are meant to control.**
  - `.npu/state.json`, `.npu/gates/*.json` and `config/gates.toml` can be rewritten with Write or Edit.
  - A project's `gates.toml` can drop every check.
  - A hand-edited state with no gate records is accepted.
  - Any agent with Bash can open its own ECO or waive a gate.

Seven medium findings follow. Most are content gaps:

- Template sample data passes the G1 automated checks.
- S3 skills run in an order that contradicts their own inputs.
- The S1 guidance on the MRD's Differentiators section contradicts the checks.
- Several contract §4 rules are not enforced by any check.
- The NRE skill never creates its own file before another skill writes into it.
- The freeze guard can be bypassed through a symlinked folder.
- ECO paths are not normalized.

Counts: **1 high, 7 medium, 19 low.**

## Findings

| ID | Sev | Component | File:line | Finding | Evidence | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | high | guard, gates, state | `lib/npu_harness/guard.py:130-150`; `hooks/hooks.json:19-28`; `lib/npu_harness/checks.py:239-251`; `lib/npu_harness/gates.py:161-206`; `agents/gate-reviewer.md:5` | Claude can rewrite the gate controls themselves. (1) The PreToolUse guard reads its policy from `.npu/state.json`, but nothing stops Write/Edit on `.npu/**` or `config/gates.toml` unless a frozen glob happens to cover them. (2) A project `gates.toml` can set `checks = []`. (3) `state_valid` checks only the schema: a gate marked `passed` with no `.npu/gates/G<n>.json` is accepted. (4) The deny message tells Claude to run `npu-state eco open` itself, and any agent with Bash (including the read-only `gate-reviewer`) can run `npu-state eco open` or `npu-gate record --decision waive --notes x`. Under Stop-hook pressure, "make the checks green" has a short path that bypasses the gates. | (a) Override `[G2] checks=[] artifacts=[]`, delete every `docs/requirements/*`, then `npu-gate record G2 --decision pass` gives rc=0 `passed`, and `docs/requirements/**` and `docs/business/**` are frozen. (b) State hand-edited to G0 and G1 `passed` with no record files: `npu-state begin S3` gives rc=0. (c) With `frozen` unset, `npu-guard --hook` allows Write to `.npu/state.json`, `.npu/gates/G1.json` and `config/gates.toml`. | Always deny Write and Edit (and NotebookEdit) on `.npu/**` and `config/gates.toml` in `npu-guard`; the CLIs write those files directly. Make `state_valid` and `begin` cross-check that every passed or waived gate has a matching record file (optionally with a content hash). Add a PreToolUse `Bash` hook that answers `permissionDecision: "ask"` for `npu-gate record`, `npu-state eco open` and redirects into `.npu/` or `config/gates.toml` (PLAN hooks 4 and 16 are the intended home). Remove Bash from `gate-reviewer` or restrict it with a hook. Reword the deny message to "ask the user to open an ECO". |
| M1 | medium | gate check `no_placeholders` | `lib/npu_harness/checks.py:278-289`; `lib/npu_harness/validators.py:706-748`; `skills/competitor-scorecard/templates/scorecard.md:20-28`; `skills/market-sizing/templates/market-sizing.md:17-27` | Template sample content passes G1's automated checks. `no_placeholders` flags the word "example" only inside machine tables. It does not catch `EXAMPLE:` rows in other tables, `(placeholder)` or `<placeholder>` text, or `{{...}}`. The scorecard template's machine table holds sample scores for real products without the word "example". Verbatim copies of 5 templates pass. | Each template validated at its project path. Zero errors, zero placeholder hits and zero example rows for `scorecard.md`, `market-sizing.md`, `nre-cost-model.md`, `business-case.md` and `competitive-brief.md` (20, 9 and 0+ `<...>` markers present). So `artifacts_exist` plus `no_placeholders` pass on untouched templates. Only the skills' own `grep EXAMPLE` steps, which the gate does not run, would catch them. | Make `no_placeholders` flag `EXAMPLE` (upper case) anywhere outside code and comments, `<word...>` and `(word...)` placeholders from the templates, and `{{`. Mark the scorecard template rows `(example)`. |
| M2 | medium | guard path handling | `lib/npu_harness/cli_common.py:137-155` | The guard compares only symlink-resolved paths, so a frozen folder that is a symlink to a folder outside the project is treated as "outside" and allowed. On case-insensitive file systems (macOS default) `DOCS/requirements/srs.md` names the same file but does not match the case-sensitive glob. | `docs/business` symlinked to an external folder, with `docs/business/**` frozen: Write `docs/business/mrd.md` is allowed, and `npu-guard docs/business/mrd.md` prints `allowed`. `DOCS/requirements/srs.md` is allowed. | Check frozen globs against both the lexical project-relative path (`normpath`, no resolution) and the resolved path, and deny if either matches. Casefold on case-insensitive volumes. |
| M3 | medium | ECO CLI and contract | `lib/npu_harness/cli_state.py:82`; `lib/npu_harness/state.py:379-398`; `docs/dev/phase1-contract.md:219`; `lib/npu_harness/guard.py:114-127` | (1) The contract specifies `eco open --paths P [P ...]`, but the CLI only accepts a repeated `--path`, so the contract syntax exits 2. (2) ECO paths are stored as typed. `./docs/...` or an absolute path is accepted and reported as "open", but it never unlocks the file, because `eco_cover` matches globs against the normalized relative path. | `--paths docs/requirements/srs.md` gives rc=2 "required: --path". `eco open --path ./docs/requirements/srs.md` gives rc=0 `ECO-001 open`, and the guard still denies. The same happens with the absolute path (ECO-002). | Normalize ECO paths with `relative_path` when the ECO is opened, rejecting paths outside the project. Accept `--paths` with `nargs="+"` as an alias, or fix the contract. |
| M4 | medium | S3 skill ordering | `skills/requirements/SKILL.md:47-48,74`; `skills/interface-spec/SKILL.md:52`; `skills/power-state-spec/SKILL.md:56`; `skills/ppa-budget/SKILL.md:18-25` | `/npu:requirements` has the requirements engineer write `interfaces.md` and `power-states.md` before the chief architect writes `ppa-budget.md` (and its pitfall fixes that order). But interface-spec step 3 sizes memory "from the budget", and power-state-spec step 7 takes active, idle and retention power from "the PPA budget root" and "the budget's leakage estimates". The budget's own inputs omit those two files. A fresh run must invent these numbers or loop back. | Quoted lines. Contract §2 has no ordering, so the conflict sits entirely in the skills. | Either write the PPA budget roots (from SRS caps) before interfaces and power states, or tell interface-spec and power-state-spec to take numbers from the SRS `REQ-PWR`/`REQ-MEM` caps and reconcile with the budget in a later pass. |
| M5 | medium | S1 guidance and checks | `skills/concept/SKILL.md:32,71`; `agents/product-manager.md:27`; `lib/npu_harness/validators.py:678-680`; `lib/npu_harness/gates.py:273-275` | The concept command and the product-manager agent say the MRD's `## Differentiators` section is written or finished in S2. But `npu-gate check G1 --partial S1` runs `mrd_differentiators`, and the PostToolUse hook blocks every MRD write that has fewer than 3 bullets. (mrd-writer step 7 correctly drafts them in S1.) An agent following concept or PM wording hits repeated hook blocks and a Stop-hook block. | Good fixture with the Differentiators section removed: partial S1 gives rc=1 "✗ mrd_differentiators … has 0 bullet points". `npu-trace validate docs/business/mrd.md` gives `[differentiators]` error. | Change concept and product-manager to say "draft three hypothesis differentiators in S1 (mrd-writer step 7); S2 confirms them". |
| M6 | medium | validators vs contract §4 | `lib/npu_harness/validators.py:381-443`; `lib/npu_harness/budget.py:62-66`; `lib/npu_harness/validators.py:164-176` | Contract rules that no gate check enforces: SRS Title prefix `[Pilot]`, `[Prod]` or `[Both]`; SPEC ID ranges 001–499 and 501–999; Budget `Metric` written as `<Quantity> (pilot\|production)`; `BM-NN` benchmark IDs; scorecard `COMP-` columns existing in `competitors.md`. Numbers also parse `nan` and `inf`, and budgets accept negative children and margins over 100%. (The skills' own scripts check some of this, but G1 and G2 do not run them.) | Each passed `validate_document` with 0 errors: SRS title "Throughput"; `SPEC-500`; Metric "Power"; benchmark ID "foo"; column `COMP-does-not-exist`; Idea Score `nan` and `inf`; root Budget `inf` with child 500 W; children 5 W and −4.5 W under a 1 W parent; margin 150%; weights 2.0 and −1.0. | Add these as validator rules. Reject non-finite and negative numbers in Budget, Score and Weight. Cross-check scorecard columns, or run the `scorecard.py`, `normalize.py` and `budget_rollup.py` lint logic from the gate checks. |
| M7 | medium | nre-cost-model skill | `skills/nre-cost-model/SKILL.md:35-47`; `skills/shuttle-selection/SKILL.md:52` | nre-cost-model never says to create `docs/business/nre-cost-model.md` from its template. Step 3 has the forked `shuttle-selection` skill write `## Shuttle options` into "this file", which may not exist yet. When the product manager later writes the document from the template, the shuttle section and its merged Sources and Assumptions can be overwritten. | No "copy templates/nre-cost-model.md" step anywhere in the procedure (grep). Only the TOML is copied (step 5). | Add step 2: "copy the template to `docs/business/nre-cost-model.md` before step 3", and say that later steps edit sections in place. |
| L1 | low | CLI robustness | `lib/npu_harness/state.py:467-470`; `lib/npu_harness/cli_state.py:347-351`; `lib/npu_harness/cli_trace.py:146-159,202` | Commands run outside hook mode crash with a Python traceback on a `state.json` that is not valid UTF-8 (`show`, `context`, `begin`, `end`, `record`, `exit-check`), on an MRD that is not valid UTF-8 (`npu-trace matrix`), and when `.npu/state.json` is a folder (`init`). | Run log, state cases "invalid utf-8" and "state.json is a directory"; `matrix with invalid-utf8 mrd` gives TRACEBACK. | Catch `UnicodeDecodeError` and `OSError` in `read_state` and `read_trace_docs`, and catch `OSError` in the `main`s (exit 1 with a message). |
| L2 | low | checks | `lib/npu_harness/checks.py:107-110` | An unreadable artifact (not valid UTF-8) is reported as "missing" by `artifacts_exist` and the table checks, which misleads the fixer. | G1 with a non-UTF-8 `mrd.md` reports "missing: docs/business/mrd.md". | Record unreadable files separately and report "unreadable: \<reason\>". |
| L3 | low | `npu-state init` | `lib/npu_harness/cli_state.py:196-206`; `lib/npu_harness/state.py:477-492` | State is not checked against the schema before writing. `init --project ""` writes a state that every later command rejects. | `init --project ''` gives rc=0, then `show` gives rc=1 "expected at least 1 characters". | Validate in `write_state`; reject an empty or invalid project name in argparse. |
| L4 | low | `npu-state begin` | `lib/npu_harness/state.py:290-321`; `skills/concept/SKILL.md:42`; `skills/compete/SKILL.md:43`; `skills/requirements/SKILL.md:44`; `skills/init/SKILL.md:54` | `begin` silently replaces a command that is already running, yet four command skills describe a "still active" refusal that never happens. A bad stage argument exits 1, not 2 (contract §7: 2 means a usage error). | `begin S2` while S0 is active gives rc=0. `begin s1` and `begin S99` give rc=1. | Either refuse with "\<cmd\> is active since …; run `npu-state end`" or drop the sentence from the skills. Map stage parse errors to exit 2. |
| L5 | low | `npu-gate record` | `lib/npu_harness/gates.py:363-418`; `skills/gate/SKILL.md:41` | A passed gate can be re-recorded as `fail` with no flag; frozen globs and stage stay as they were. The gate skill says re-recording needs the user's explicit request, but the CLI does not enforce it. | G0 pass, then fail: rc=0, `G0 failed`, stage stays S1. | Require `--force` (or `--reopen`) to re-decide a gate that is not open, and say in the record what was superseded. |
| L6 | low | allowed-tools | `skills/doctor/SKILL.md:6`; `skills/trace/SKILL.md:6`; `skills/review/SKILL.md:6`; `skills/requirements/SKILL.md:6` | CLIs that the command tells Claude to run but does not pre-approve: doctor (`npu-state doctor --write-lock`, `npu-gate check G0`); trace (`npu-trace matrix --write`, `npu-gate check G2`); review (`npu-trace matrix`). `/npu:requirements` does not pre-approve `npu-trace matrix --write`; the subagent runs it, so it prompts there anyway. `/npu:gate` deliberately omits `npu-gate record` (consistent with `harness-setup` step 7), so `auto` mode always prompts. `/npu:init` does pre-approve `npu-state init *`. | Script comparison of procedure commands against `Bash(...)` rules. Docs confirm that `Bash(cmd *)` also matches the bare `cmd`. | Add the missing read-only rules. Say in the gate skill that the record prompt is intentional. |
| L7 | low | trace performance | `lib/npu_harness/trace.py:205-260,319-342` | Rendering the matrix takes quadratic time (`prs_for`, `reqs_for` and `specs_for` scan every node per row). `trace_complete` renders it inside the Stop hook (60 s timeout). | n = 1,000 rows per document: 0.5 s. n = 2,000: 2.1 s. 60k rows (5 MB): had not finished after 9 minutes and I killed it. | Build MR→PR, PR→REQ and REQ→SPEC index dicts once per report. |
| L8 | low | hooks.json | `hooks/hooks.json:6,53` | SessionStart omits the `clear` matcher, so there is no state context after `/clear`. The FileChanged matcher `state.json\|gates.toml` registers literal `./state.json` and `./gates.toml` in the project root. Real watching depends on SessionStart `watchPaths`, which are only returned if `.npu/state.json` existed when the session started, so a session that runs `/npu:init` gets no FileChanged events. FileChanged cannot inject context (docs), which contract §7 implies it does. | Claude Code hooks reference: FileChanged "each segment is registered as a literal filename in the working directory", and `watchPaths` come from SessionStart or FileChanged output. Test: FileChanged for root `state.json` gives no output. | Add `clear` to the matcher. Return `watchPaths` from the FileChanged hook as well. Note the context limitation in the contract. |
| L9 | low | table parser | `lib/npu_harness/tables.py:104-185` | Differences from GitHub-flavoured Markdown: tables inside `>` quotes are ignored; tables in 4-space-indented code are parsed; a BOM before a first-line table hides it; `str.splitlines()` splits rows on U+2028 and form feed. | Run log, rows T-B1 to T-B5. | Strip a leading BOM; split only on `\n` and `\r\n`; treat lines indented 4+ spaces as code. Quote handling can wait. |
| L10 | low | validators | `lib/npu_harness/validators.py:38,130-142` | Any machine-table cell with the word "example" fails (`example-row`), including real content. | MRD Need "Run the MLPerf example workload" gives an `example-row` error. | Match the template markers (`EXAMPLE`, `(example`, `(example row)`) instead of any "example". |
| L11 | low | validators | `lib/npu_harness/validators.py:658-662` | The spec-header status check rejects any status that mentions "datasheet", even as a negation. | `**Status:** Target (not a Datasheet)` gives a `spec-status` error. | Require the status value to start with `Target`. |
| L12 | low | gate-review and ppa-budget text | `skills/gate-review/SKILL.md:112-117`; `skills/ppa-budget/SKILL.md:87` | The gate-review G2 checklist lists six automated items and omits `budget_valid` (G2 runs seven). ppa-budget says "`npu-gate check G2` does not run the roll-up itself", but `budget_valid` does (`checks.py:209-222`, which applies `budget.violations` and its sum rule). | `npu-gate check G2` on the fixture prints 7/7 including `budget_valid`. | Add G2-A7 `budget_valid`. Reword the ppa-budget line to "G2 checks sums, parents, units and cycles but not tags, root count or margin limits; run the checker as well". |
| L13 | low | SRS status lifecycle | `skills/system-requirements-spec/SKILL.md:83` | The SRS skill requires setting rows to `Frozen` as the last edit before `npu-gate record G2`, but neither `/npu:gate` nor `gate-review` does this. It would also edit an artifact after the reviewer's verdict. | Grep: no `Frozen` step in `skills/gate/SKILL.md` or `skills/gate-review/SKILL.md`. | Either drop `Frozen` (the freeze glob is the control) or have `npu-gate record G2` report rows that are not yet `Frozen`. |
| L14 | low | eval scorer | `evals/score_phase1.py:206-234` | An empty run folder scores 19.4/100. Evidence ratio is 1.0 when no documents exist, and 2/18 gate checks pass vacuously (`no_placeholders` over 0 documents). | `score_phase1.py <empty> evals/socs/nvdla-small --json`: score 19.44, evidence ratio 1.0, gates 2/18. | Set the evidence ratio to 0 when no Phase 1 document exists; count vacuous passes as fails when artifacts are missing. |
| L15 | low | over-specialisation | `skills/gate-review/SKILL.md:99`; `skills/competitor-scorecard/templates/scorecard.md:22-24` | G1-H3 (required) demands LLM prefill and decode workloads for any NLP NPU. The scorecard template's heaviest criteria are LLM-specific. A small encoder, keyword or intent NLU NPU would be forced to add irrelevant workloads or fail G1. | Quoted text. | "LLM prefill and decode when the segment runs decoder models; otherwise the segment's reference NLP workloads." |
| L16 | low | shuttle-selection content | `skills/shuttle-selection/references/open-shuttles.md:9-19`; `skills/shuttle-selection/SKILL.md:39` | The reference says "Shipping estimate: Not given" for TTIHP27a and the planned 2027 runs, but the runs page gives estimates (TTIHP27a: chips 2027-07-12, shipping 2027-08-23). Step 5 lists 7 scoring criteria, while the reference has 8 (it omits "PDK fit"). | Tiny Tapeout runs page (fact-check row F3). | Fill in the estimates and add "PDK fit" to step 5. |
| L17 | low | plugin-internal references | `skills/power-state-spec/SKILL.md:89-90`; `skills/system-requirements-spec/SKILL.md:117`; `skills/target-spec-sheet/SKILL.md:98-99`; `skills/interface-spec/SKILL.md:88`; `skills/ppa-budget/SKILL.md:104,108`; `skills/mrd-writer/templates/mrd.md:76` | Plugin files such as `docs/PLAN.md` and `docs/research/references/*.md` are cited as if they were project-relative paths. In a user's chip project these paths do not exist (`docs/research/` there holds the user's own notes). Templates even cite them as project `[S#]` sources. | Grep. Five S3 skills point at "Target chip envelope" for strawman numbers. | Prefix them with `${CLAUDE_PLUGIN_ROOT}/`. Templates should cite the source behind them (URL), not the plugin's file. |
| L18 | low | launchers | `bin/npu-guard:6-10` (same in all four) | Under a `python3` older than 3.11 (for example macOS system Python 3.9), hook modes exit 0 with only a stderr line. Every hook, including the freeze guard, is then silently off for that user. | Code reading (not testable here, Python 3.13 only). | Print a `systemMessage` JSON warning once (SessionStart) so the user sees the guard is inactive. |
| L19 | low | packaging and conventions | `.claude-plugin/plugin.json`; `README.md`; `skills/gate-review/SKILL.md:69`; `skills/market-sizing/SKILL.md:16` and other forked skills | Validator advice: no icon, no install line in the README, `network.hosts` not declared, and `bin/` is not accepted on claude.ai. `gate-review` adds a `## Checklists` section between Procedure and Quality checks (§9 order). The four `context: fork` skills say they "do not see the conversation", which is wrong when they are preloaded into an agent's `skills:` list. | `claude plugin validate --strict` output; skill lint script. | Cosmetic: add an icon and install line; move the checklists into `references/` or accept them as a documented exception; reword the fork note. |

Design notes that are not defects:

- The guard fails open when `state.json` is corrupt, as contract §7 requires. With H1 fixed, a corrupt state could still disable the freeze, so the SessionStart context block should say so loudly.
- Write and Edit are the only guarded tools, so Bash, MultiEdit and NotebookEdit bypass the freeze. PLAN hook 4 (PreToolUse Bash) is deferred; H1 covers this.

## Health checks

| Check | Result |
| --- | --- |
| `claude plugin validate --strict .` | **√ Validation passed** (exit 0). Advisory only: no icon (ICON_MISSING), README has no install line, `network.hosts` not declared, `bin/` refused by claude.ai. Lists 5 hooks, 36 skills, 8 agents, 4 bin entries, 16 inline shell injections. |
| `python3 scripts/plugin_health.py` | 0 errors, 0 warnings (INFO: claude plugin validate passed). Exit 0. |
| `python3 -m pytest -q -p no:cacheprovider --cov=lib/npu_harness --cov-branch` | **1042 passed** in 17.25 s. Coverage 100% (1,955 statements, 522 branches, 0 missed) across all 19 modules. |
| `ruff check .` | All checks passed. (`ruff format --check .`: 217 files already formatted.) |
| `evals/score_phase1.py` on `tests/fixtures/phase1_good` vs `evals/socs/nvdla-small` | 96.7/100, gates 18/18, coverage 8/9 categories (Area missing), 0 untagged, trace healthy. An empty run scores 19.4 (L14). |

## Adversarial test log

All tests ran the real `bin/` launchers as subprocesses with `PATH` including `bin/` and `CLAUDE_PROJECT_DIR` set (or unset), in `mktemp -d` folders. "Expected" is the contract's behaviour (§5–§7) or a reasonable safe reading where the contract is silent.

### A. Hooks outside an npu project (no `.npu/state.json`)

| # | Input | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| A1–A48 | The 4 hook modes (`npu-state context --hook`, `npu-guard --hook`, `npu-trace validate --hook`, `npu-gate exit-check --hook`) × 6 stdins (valid PreToolUse JSON, empty, non-JSON, JSON array, 10 MB JSON, NUL bytes) × 2 (cwd only, `CLAUDE_PROJECT_DIR` set) | exit 0, no stdout, no traceback | All 48: rc=0, 0 bytes stdout, no traceback, ≤ 0.09 s. Malformed stdin writes one stderr line (for example "empty hook input") even outside a project. | pass (stderr on malformed input is not strictly "silent" but harmless) |

### B. Freeze guard (`npu-guard --hook`), frozen `docs/requirements/**`, `docs/business/**`

| # | Input `tool_input.file_path` | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| B1 | absolute `…/docs/requirements/srs.md` | deny | deny | pass |
| B2 | relative `docs/requirements/srs.md` | deny | deny | pass |
| B3 | `…/docs/requirements/../requirements/srs.md` | deny | deny | pass |
| B4 | `…/./docs//requirements/srs.md` | deny | deny | pass |
| B5 | new file under frozen folder | deny | deny | pass |
| B6 | frozen folder itself `docs/requirements` | allow (`/**` excludes the folder) | allow | pass |
| B7 | `/etc/passwd` (outside) | allow | allow | pass |
| B8 | `<root>/../<root-name>/docs/requirements/srs.md` | deny | deny | pass |
| B9 | `../../etc/hosts` | allow | allow | pass |
| B10 | symlink in project root → frozen file | deny | deny | pass |
| B11 | symlink outside the project → frozen file | deny (writes the frozen file) | deny | pass |
| B12 | `docs/business` is a symlink to an external folder; write `docs/business/mrd.md` | deny | **allow** | **fail (M2)** |
| B13 | project root reached through a symlinked path | deny | deny | pass |
| B14 | Windows backslashes `docs\requirements\srs.md` (on Linux) | deny on Windows; on Linux the name is a different file | deny | acceptable |
| B15 | `C:\proj\docs\requirements\srs.md` | allow (outside) | allow | pass |
| B16 | case variant `DOCS/requirements/srs.md` | deny on case-insensitive file systems | allow | **fail on macOS (M2)** |
| B17 | `srs.md` + zero-width space | deny (new file under frozen folder) | deny | pass |
| B18 | `.npu/state.json` | deny (gate state) | **allow** | **fail (H1)** |
| B19 | `config/gates.toml` | deny or ask | **allow** | **fail (H1)** |
| B20 | empty path | allow | allow | pass |
| B21 | `eco open --paths docs/requirements/srs.md` (contract §7 syntax) | rc 0 | **rc 2** (`--path` required) | **fail (M3)** |
| B22 | ECO with `./docs/requirements/srs.md`, then write | allow | **deny** (ECO accepted, never matches) | **fail (M3)** |
| B23 | ECO with absolute path, then write | allow | **deny** | **fail (M3)** |
| B24 | ECO `docs/requirements/srs.md`, write srs.md / prd.md | allow / deny | allow / deny | pass |
| B25 | ECO closed, then write | deny | deny | pass |
| B26 | ECO glob `docs/requirements/*.md` | allow | allow | pass |
| B27 | `eco open --reason '  '` / `eco close ECO-999` | rc 1 | rc 1 with messages | pass |
| B28 | `frozen = ["**"]`: write `.npu/state.json`, `config/gates.toml` | deny | deny | pass |

### C. Corrupt or odd `state.json` (hooks and CLIs)

| # | State | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| C1 | empty file | hooks exit 0; CLIs exit 1 with a message | hooks rc 0 (guard fails open with stderr; context hook reports "state … invalid"); CLIs rc 1 with a message | pass |
| C2 | not valid UTF-8 | same as C1 | hooks rc 0; **`show`, `context`, `begin`, `end`, `record`, `exit-check` rc 1 with a Python traceback** | **fail (L1)** |
| C3 | JSON array | as C1 | as C1; the guard allows silently | pass |
| C4 | `eco` missing / extra top-level field / extra field in a gate / `frozen` a string / eco entry a string / `stage` S17 / `active` malformed | schema error, exit 1; hooks exit 0 | all rc 1 with a precise schema message; hooks rc 0 | pass |
| C5 | `.npu/state.json` is a folder, then `npu-state init` | exit 1 with a message | **traceback (IsADirectoryError)** | **fail (L1)** |
| C6 | `init --project ""` | refuse | writes a state that fails its own schema | **fail (L3)** |
| C7 | `init` twice without `--force` | refuse | rc 1 "exists; use --force" | pass |
| C8 | G0 and G1 hand-set to `passed`, no record files, then `begin S3` | refuse or flag | **rc 0, S3 started** | **fail (H1)** |

### D. `gates.toml` project overrides and `npu-gate`

| # | Input | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| D1 | `[G1] checks` with unknown ID `nonexistent_check` | the check fails, pass is refused | ✗ "unknown check"; `record pass` rc 1 | pass |
| D2 | `record G1 --decision waive` without notes / with blank notes / with notes | rc 1 / rc 1 / rc 0, freeze `mrd.md`, stage S3 | as expected | pass |
| D3 | `[G2] checks=[] artifacts=[]`, requirements deleted, `record G2 pass` | refuse, or require an approver | **rc 0, G2 passed, freezes applied** | **fail (H1)** |
| D4 | bad mode / `G99` / `Gx` / non-table / invalid TOML / `next_stage = "S99"` | CLI rc 1 with a message; hooks rc 0 | as expected; the context hook injects "gate configuration is invalid: …" | pass |
| D5 | `artifacts = ["../../../etc/hostname"]` | refuse paths outside the project | read and counted as present | minor (part of H1) |
| D6 | `record G2 pass` before G1 / reviewer `"  "` / `--decision approve` | rc 1 / rc 1 / rc 2 | as expected | pass |
| D7 | `record G1 pass` while `ideas_valid` fails | rc 1, no record written | rc 1, `G1.json` absent | pass |
| D8 | `record G0 pass`, then `record G0 fail` | needs an explicit override | rc 0, G0 becomes failed, stage stays S1 | **fail (L5)** |
| D9 | `record G3 pass` while G2 is open | refuse | rc 1 "cannot pass before G2" | pass |
| D10 | `check g1` / `check G13` | rc 2 | rc 2 "unknown gate" | pass |
| D11 | `check G1 --partial S2` / `--partial S9` | S2 checks only / vacuous | 4/4 / 2/2 vacuous | pass (the vacuous pass is harmless) |
| D12 | `check G1 --partial S1` with MRD lacking `## Differentiators` | contract: S1 checks include `mrd_differentiators` | rc 1 ✗ `mrd_differentiators` | pass, but contradicts the concept and PM text (M5) |

### E. `npu-state begin` and `end` order

| # | Input | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| E1 | `begin S3` with G0 and G1 open | rc 1 | rc 1 "entry gate not passed: G1 (open)" | pass |
| E2 | `begin S2` with G0 open | rc 1 | rc 1 | pass |
| E3 | `begin S1` with G0 failed | rc 1 | rc 1 "G0 (failed)" | pass |
| E4 | `begin S2` while S0 is active | refuse, or warn | rc 0, silently replaces `active` | **fail (L4)** |
| E5 | `begin S1` after S2 | stage never moves back | stage stays S2, active S1 | pass |
| E6 | `begin s1` / `begin S99` | rc 2 (usage) | rc 1 | minor (L4) |
| E7 | `--command concept` | rc 1 or 2 | rc 1 "must look like /npu:\<name\>" | pass |
| E8 | `begin S5` (Phase 2) | rc 1 | rc 1 "G3 (open)" | pass |
| E9 | `end` twice | rc 0 | rc 0 | pass |

### F. Stop hook (`npu-gate exit-check --hook`) and context hook

| # | Input | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| F1 | `active` null | no output | no output | pass |
| F2 | active S0, G0 artifacts missing | `{"decision":"block"}` naming the failing checks and missing files | block: "`npu-gate check G0` fails: artifacts_exist, toolchain_lock. Missing: CLAUDE.md, config/toolchain.lock…" | pass |
| F3 | `stop_hook_active: true` | no output | no output | pass |
| F4 | `stop_hook_active: "true"` (string) | the reading is ambiguous | block | acceptable |
| F5 | empty or non-JSON stdin inside a project with active S0 | exit 0, problem on stderr | rc 0, stderr message, and still prints a block (checks run with `$CLAUDE_PROJECT_DIR`) | acceptable |
| F6 | active S1, good fixture / ideation broken | none / block on G1 `--partial S1` | as expected | pass |
| F7 | active S3, stale `traceability.md` | block on `trace_complete` | block | pass |
| F8 | 20 MB stdin | exit 0 quickly | rc 0, 0.13 s | pass |
| F9 | 5.4 MB MRD, active S1 | within 60 s | 7.4 s | pass |
| F10 | SessionStart in a project | `additionalContext` ≤ 2,000 characters plus absolute `watchPaths` | 193 characters, two absolute paths | pass |
| F11 | FileChanged `.npu/state.json` / `config/gates.toml` / root `state.json` | `systemMessage` / `systemMessage` / nothing | as expected | pass |

### G. Tables, validators, trace, budget (`validate_document` and CLIs)

| # | Input | Expected | Actual | Verdict |
| --- | --- | --- | --- | --- |
| T-A1 | header with extra spaces, no outer pipes, `:---:` alignment | parsed | 0 errors | pass |
| T-A2 | header in the wrong case (`id`) | missing-table | missing-table | pass |
| T-A3 | escaped pipe `a \| b` in a cell | one cell | 0 errors | pass |
| T-A4 | unescaped pipe, or a pipe inside a code span | row-width error | row-width plus knock-on errors | pass |
| T-A5 | NBSP after `Must` | accepted | accepted | pass |
| T-A6 | zero-width character inside an ID / fullwidth `｜` | bad-id / row-width | as expected | pass |
| T-A7 | duplicate `MR-001` across two MRD tables | duplicate-id | duplicate-id at line 9 | pass |
| T-A8 | `MR-01`, `tbd`, lone `?` | bad-id / placeholder / placeholder | as expected | pass |
| T-A9 | empty file / header with no rows | missing-table + differentiators / empty-table | as expected | pass |
| T-A10 | table only inside a fenced block / unclosed fence | ignored / rest of the document masked | as expected | pass |
| T-B1 | table inside a `>` quote | parsed (GFM) | ignored, so missing-table | fail (L9) |
| T-B2 | table in 4-space-indented code | ignored (GFM) | parsed and validated | fail (L9) |
| T-B3 | BOM before a first-line table | parsed | missing-table | fail (L9) |
| T-B4 | U+2028 inside a cell | one row | row split, 8 errors | fail (L9) |
| T-B5 | legitimate cell "Run the MLPerf example workload" | accepted | example-row error | fail (L10) |
| T-C1 | SRS title without `[Pilot]`, `[Prod]` or `[Both]` | error (contract §4) | 0 errors | fail (M6) |
| T-C2 | SRS acceptance "supports PCIe Gen4 nicely" | not measurable | accepted (contains a digit) | weak (per the contract wording) |
| T-C3 | SRS owner `rtl-engineer` | owner error | owner error | pass |
| T-C4 | `SPEC-500` | error (contract ranges) | 0 errors | fail (M6) |
| T-C5 | status "Target (not a Datasheet)" | accepted | spec-status error | fail (L11) |
| T-C6 | `Status:` only inside a table cell | spec-header error | spec-header error | pass |
| T-C7 | benchmark ID `foo` | bad-id (`BM-NN`) | 0 errors | fail (M6) |
| T-C8 | scorecard column `COMP-does-not-exist` | error | 0 errors | fail (M6) |
| T-C9 | weights `nan` / 0.5 + 0.505 / 2.0 + (−1.0) | error / ok / error | error / ok / **0 errors** | partial (M6) |
| T-C10 | Idea Score `nan`, `inf` | error | 0 errors | fail (M6) |
| T-D1 | budget cycle A→B→A / self-parent | cycle error | cycle errors | pass |
| T-D2 | children 5 W and −4.5 W under a 1 W parent | rollup error | 0 errors | fail (M6) |
| T-D3 | root Budget `inf`, child `nan` | number error | 0 errors | fail (M6) |
| T-D4 | margin 150% | error | 0 errors | fail (M6) |
| T-D5 | Metric `Power` (no scope) | error | 0 errors | fail (M6) |
| T-D6 | cross-metric parent | parent error | parent error | pass |
| T-E1 | 5.4 MB MRD (60k rows): validate / PostToolUse hook | < 30 s | 6.5 s / 6.9 s | pass |
| T-E2 | trace render at 1k / 2k / 60k rows per document | linear time | 0.5 s / 2.1 s / > 9 min (killed) | fail (L7) |
| T-F1 | SRS priority edited after `matrix --write` | `trace_complete` stale | "traceability.md is stale" | pass |
| T-F2 | trailing whitespace added to `traceability.md` | still current | current | pass |
| T-F3 | hand-edited title in `traceability.md` | stale | stale | pass |
| T-F4 | `npu-trace matrix` with a non-UTF-8 MRD | rc 1 with a message | **traceback** | fail (L1) |
| T-F5 | `npu-trace validate` on a missing path / a folder / `../../etc/hostname` | unreadable errors / no crash | as expected; the outside path validates (0 tables) | pass |

### H. Hook security

| # | Question | Finding |
| --- | --- | --- |
| S1 | Do hooks run a shell with untrusted input? | No. The `hooks.json` commands are fixed strings with `"${CLAUDE_PLUGIN_ROOT}"` quoted. Hook input is parsed as JSON in Python. The only subprocess is `doctor.run_command` (fixed argv, 15 s timeout), which no hook runs. |
| S2 | Can the guard be tricked into denying edits outside the project? | No. A path outside the root (after `realpath`) is always allowed (B7, B9, B15). The project root comes from `$CLAUDE_PROJECT_DIR`, which a hook payload cannot override. |
| S3 | Can it be tricked into allowing frozen edits? | Yes: Write to `.npu/state.json` to drop `frozen` (B18, H1); a symlinked frozen folder (B12) or a case variant on macOS (B16) (M2); Bash, MultiEdit or NotebookEdit (no matcher); an ECO Claude opens itself (H1); a corrupt `state.json` (fails open by contract). |
| S4 | Timeouts | SessionStart 30 s, PreToolUse 15 s, PostToolUse 30 s, Stop 60 s, FileChanged 30 s. Sane; worst observed 7.4 s on 5 MB. Only the quadratic trace render (L7) can exceed the Stop timeout, at about 8k rows. |
| S5 | Subagents | The docs confirm PreToolUse and PostToolUse fire for subagent tool calls, so the guard and validator also cover `npu:*` agents. |

## Contract conformance (§10 commands, allowed-tools, §8 agents, §2–§4 consistency, §9 skills)

- **§10 five steps.** `init`, `concept`, `compete` and `requirements` each (1) inject `npu-state show`, (2) run `npu-state begin S<n>`, (3) delegate to the named lead `npu:<agent>` with the artifact list and `$ARGUMENTS`, (4) run `npu-trace validate` and `npu-gate check` with at most three fix rounds, and (5) run `npu-state end` and suggest `/npu:gate`. Deviations:
  - `init` runs `npu-state init` before `begin S0`, which is correct.
  - No command records a gate itself in `auto` mode; they suggest `/npu:gate … --mode auto`. The contract allows "or run it directly in auto mode".
- **allowed-tools.** See L6. `/npu:init` pre-approves `npu-state init *`. `/npu:requirements` does not pre-approve `npu-trace matrix --write`; the requirements-engineer subagent runs it, so it prompts there unless the project allow-list covers it. Inline `!` injections (`npu-state show || echo …`) are covered, because `echo` is a read-only command and `Bash(x *)` matches a bare `x` (docs).
- **§8 agents.** Names, models and preloaded skills match the contract table exactly for all 8 agents. `memory: project` appears only on chief-architect. No `hooks`, `mcpServers` or `permissionMode`. Every listed skill exists. Nested delegation (PM to research-librarian, requirements-engineer to chief-architect) is allowed by default up to 3 levels (docs).
- **§2–§4 consistency.**
  - Template and skill machine-table headers: 0 near-miss headers across `skills/`, `agents/` and the contract. Every template's machine table matches `layout.HEADERS` exactly.
  - IDs and CLI flags: every `npu-*` flag used in skills and agents exists. The one mismatch is the contract's own `--paths` (M3).
  - Paths beyond §2 are additive and reasonable: `market-model.toml`, `nre-inputs.toml`, `docs/program/status/`, `docs/program/reviews/`, `.npu/eco/ECO-NNN.md`.
  - Plugin-internal paths are written as project-relative (L17).
- **§9 skills (36).** Every `name` equals its folder. Every description starts "Use when" and is ≤ 1,024 characters (max 621). Every body is < 500 lines (max 151). Section order holds everywhere (gate-review adds `## Checklists`). Every skill has a one-line adaptation for other SoCs, and every one except `research` names an `npu-*` command in Quality checks. Evidence-tag rules appear in every capability skill. Example figures in templates are marked `EXAMPLE` (but see M1 on the scorecard template).

## Quality review of the 23 capability skills

| Skill | Would a fresh Claude produce correct, complete output? | Issues |
| --- | --- | --- |
| product-ideation | Yes. Anchored rubric, ≥ 6 ideas, explicit Pursue, Park and Drop rules ("no criterion below 3"). | None significant. |
| market-sizing | Yes. Two top-down anchors, a script-backed bottom-up model, triangulation and sensitivity. Verified anchors (F7, F8). | Fork note is wrong when preloaded (L19). |
| nlp-workload-catalogue | Yes. Correct MLPerf v6.1 alignment; accuracy rows are required; the edge-has-no-TTFT-limit pitfall is correct (F2). | Mild LLM bias (L15). |
| nre-cost-model | Mostly. Good scenarios and script. | Missing "create the .md from the template" step and an overwrite risk with shuttle-selection (M7). |
| shuttle-selection | Yes. Re-verification checklist and `[unverified]` discipline. Prices and dates verified (F3, F4). | Stale "Not given" estimates; criterion list mismatch (L16). |
| business-case | Yes. Clear arithmetic and a three-way recommendation. | None significant. |
| mrd-writer | Yes. S1 hypothesis differentiators, then S2 confirmation by scorecard lead. Clear criteria. | Contradicted by the concept and PM text (M5). |
| datasheet-mining | Yes. Strong confidence rules, claims hygiene and lint script. Seed facts verified (F9). | None. |
| benchmark-normalization | Yes. Correct MLPerf scenarios and power basis; decode-ceiling sanity check. | `BM-` ID not gate-enforced (M6). |
| competitor-scorecard | Yes. Weights set before scoring, a confidence multiplier, and a script for totals, gaps and quadrant. | The template's sample scores pass G1 (M1). |
| prd-writer | Yes. The nine 29148 characteristics (F6), the MoSCoW rule "PR never higher than its MR". | None. |
| system-requirements-spec | Yes. Scope tags, owners by area, verification methods, ECO procedure. | The `[Pilot]`/`[Prod]`/`[Both]` prefix it requires is not enforced (M6); the `Frozen` status step is never executed (L13). |
| ppa-budget | Yes. Additive-metric guidance and the throughput-to-time conversion are correct. | The claim that G2 does not roll up is wrong (L12). |
| power-state-spec | Partly. PCIe D-state, LTR and S0ix rules are correct. | Depends on a budget not yet written (M4). |
| interface-spec | Partly. Tiny Tapeout pin facts are correct (8 in, 8 out, 8 bidirectional). | Sizes memory "from the budget" before it exists (M4). |
| target-spec-sheet | Yes. "No new numbers", ID ranges and the scope rules are clear. | ID ranges not enforced (M6); plugin-internal reference paths (L17). |
| harness-setup | Yes. Merge rules for an existing `CLAUDE.md`, no `git init`, allow-list advice that omits `npu-gate record`. | None. |
| eda-env-doctor | Yes. Container facts verified (F5); pins `DOCKER_TAG`. | None. |
| gate-review | Yes. Mode table, scoring rule and citation requirement. | Omits `budget_valid` (L12); G2-H7 asks for the user's acceptance in review mode, which the reviewer cannot verify (fold into L12); LLM-specific G1-H3 (L15). |
| risk-register | Yes. Scales and bands are stated as `[A1]` assumptions; seed rows validate. | None. |
| traceability-matrix | Yes. A fix table by finding, with owners. | None. |
| decision-record | Yes. Numbering, supersede-never-rewrite, user agreement for scope and cost decisions. | None. |
| status-report | Yes. Short and bounded. | None. |

No invented statistics were found inside the skills: example figures are labelled, and the reference figures carry sources and retrieval dates.

## Fact-check log

| # | Claim (where) | Source checked | Verdict |
| --- | --- | --- | --- |
| F1 | MLPerf Inference Edge results page shows round v6.1; power is average AC wall power of the full system; TDP not validated (`benchmark-normalization/references/mlperf-suites.md`) | mlcommons.org/benchmarks/inference-edge (stored copy 2026-12-13) | Verified |
| F2 | Edge suite: Llama3.1-8B summarization on CNN DailyMail, max_seq_len 2048, 99% and 99.9% targets, SingleStream and Offline; BERT on SQuAD v1.1 (384); Whisper on LibriSpeech, Offline; agentic function calling with **Qwen3.6-27B** on BFCL v4 single-turn, 97% target, Offline; datacenter Llama3.1-8B TTFT/TPOT 2,000/100 ms and 500/30 ms; MultiStream 8 samples per query; SingleStream at 90th percentile (same file) | `mlcommons/inference_policies` `inference_rules.adoc` (stored copy 2026-10-27) | Verified. Minor: the rules call the 2,000/100 ms row "Conversational"; the skill says "Server". |
| F3 | Tiny Tapeout: TTIHP27a open, closes 2027-03-08; TTIHP26b closed 2026-09-21 (est. 2027-09-20); TTIHP26a 2026-03-23 (est. 2027-04-10); TTIHP25b 2025-09-01; TTGF26c–g closed 2026-12-07 to 12-11 (est. 2027-06-09); TTSKY26d and e 2026-11-30 (est. 2027-06-25); planned 2027 runs and months (`shuttle-selection/references/open-shuttles.md`) | tinytapeout.com/runs | Verified. One error: the reference says the shipping estimate for TTIHP27a and the planned runs is "Not given", but the page gives one (TTIHP27a 2027-08-23). See L16. |
| F4 | Europractice 2026 IHP: SG13G2 open source EUR 2,800/mm²; SG13CMOS open source EUR 1,500/mm² falling to 1,000 (cumulative > 150 mm², footnote ties to 100 mm²); closed SG13G2 EUR 5,840/4,964 and SG13CMOS EUR 3,600/3,060; open-source deadlines Mar 6, Jun 19, Oct 23; 0.8 mm² minimum; two inconsistent price lists (same file) | europractice-ic.com/schedules-prices-2026 (stored copy 2026-12-13) | Verified |
| F5 | IIC-OSIC-TOOLS image `hpretl/iic-osic-tools`; `start_shell.sh`, `start_vnc.sh`, `start_x.sh`, `start_jupyter.sh`; `DESIGNS` mounted at `/foss/designs`; `DOCKER_TAG` defaults to `latest`; `sak-pdk`; PDK names `ihp-sg13g2`, `gf180mcuD`, `sky130A`; tools include librelane, openroad, yosys, klayout, magic, netgen, verilator, cocotb, iverilog (`eda-env-doctor/SKILL.md:43-48`) | github.com/iic-jku/IIC-OSIC-TOOLS README | Verified |
| F6 | ISO/IEC/IEEE 29148:2018 §5.2.5 gives nine individual characteristics: necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming (`prd-writer/references/requirement-quality.md:6-8`) | arXiv 2408.10886, Table I (lists the same nine) | Verified |
| F7 | MarketsandMarkets edge AI hardware: USD 26.14 B (2025), USD 58.90 B (2030), CAGR 17.6%, CPU, GPU and ASIC scope, two dates shown (`market-sizing/references/market-sizing-method.md:35`) | marketsandmarkets.com press release | Verified (the page shows both 06/25/2025 and 07/04/2025) |
| F8 | Grand View Research edge AI chips: USD 120.0 B by 2030, CAGR 33.9% for 2024–2030, December 2024, no base-year value (same file:36) | grandviewresearch.com press release | Verified |
| F9 | Hailo-10H: 40/20 TOPS (INT4/INT8), 2.5 W typical, LPDDR4/4X, TensorFlow, TFLite, Keras, PyTorch, ONNX (`datasheet-mining/templates/competitors.md:23`) | hailo.ai Hailo-10H product page [S1] | Verified for these values. PCIe Gen3 x4 and 4 or 8 GB are not on that page; the template attributes them to [S2], which I did not check. |
| F10 | Claude Code behaviour the hooks rely on: FileChanged matcher semantics and `watchPaths`; Stop `stop_hook_active` and the 8-continuation cap; PostToolUse `decision: "block"`; the PreToolUse deny shape; hooks fire for subagent tool calls; `Bash(x *)` matches a bare `x`; compound-command splitting; subagent nesting up to 3 levels; plugin agents ignore `hooks`, `mcpServers` and `permissionMode` | code.claude.com docs: hooks, permissions, sub-agents | Verified. These facts back L8 and the "verified OK" items. |

## Verified OK

- The manifests are valid. `claude plugin validate --strict` passes. The marketplace lists `npu` with `source: ./`. The namespace is `npu:`.
- **Test suite:** 1,042 tests, 100% line and branch coverage of `lib/npu_harness`. Property tests (Hypothesis) and subprocess integration tests exist. Ruff check and format are clean.
- **Hook robustness outside a project:** all 48 combinations of hook mode and stdin type exit 0 silently with no traceback (section A).
- **Hook robustness inside a project:**
  - every `--hook` mode catches all exceptions, so corrupt state or config never breaks a session;
  - output shapes match the Claude Code docs;
  - the SessionStart context is ≤ 2,000 characters and registers absolute `watchPaths`.
- **Guard path handling:** `..`, `.`, `//`, symlinked files, a symlinked project root and paths outside the project are all handled correctly (B1–B11, B13, B15). ECO glob, open and close semantics are correct once paths are written project-relative.
- **Gate logic:**
  - an unknown check ID fails closed;
  - `pass` is refused while a check fails, and no record is written;
  - `waive` needs non-blank notes;
  - earlier gates must pass first;
  - `record` re-runs the checks;
  - pass and waive append the freeze globs and advance the stage;
  - invalid `gates.toml` gives a clear error from the CLI and an "invalid configuration" note in the context hook.
- **Entry gates:** S1 and S2 need G0, S3 needs G1, Phase 2 stages need their gates. A failed G0 blocks S1.
- **Stop hook:** honours `stop_hook_active`, stays quiet when no command is active, and gives actionable reasons. 5 MB artifacts finish in under 8 s.
- **Validators and trace:**
  - exact-header matching, escaped pipes, duplicate IDs across tables, placeholders and lone `?` are handled;
  - fenced code and HTML comments are ignored;
  - budget cycles and self-parents are caught;
  - unit and parent mismatches are caught;
  - a stale `traceability.md` is detected, and the matrix output is deterministic;
  - the PostToolUse hook validates only `.md` files under the three Phase 1 folders.
- **Agents:** all eight match contract §8 (models, skills, memory, no forbidden fields). `gate-reviewer` is limited to Read, Grep, Glob and Bash, and its rules forbid writes (but see H1).
- **Skills:**
  - all 36 meet §9 (name, "Use when" description, size, section order, adaptation line);
  - the command skills set `disable-model-invocation: true` and give an `argument-hint`;
  - all templates use the validator's exact headers;
  - all `npu-*` flags used in skills exist;
  - no stale or invented facts were found in the 9 web-checked claims beyond L16.
- **Command skills:** the four stage commands follow the §10 five steps. `/npu:gate` keeps `npu-gate record` behind a permission prompt and requires an explicit "yes" in approve mode. The reviewer gets paths only, never the authors' reasoning.
- **Security:** no shell runs with untrusted input. No network access in hooks. Hook timeouts are 15–60 s.
- **Eval scorer:** handles missing folders and non-folder arguments with exit messages, and scores the good fixture at 96.7/100 with a clear breakdown.

## Re-audit (round 2)

Re-audit on 2026-12-14 after the fixes, using the same method as round 1:

- I ran the real `bin/` launchers as subprocesses in `mktemp -d` folders outside the repo.
- I did not read `evals/runs/` or `evals/runs-v2/`, and I changed no code. The only change to the repo is this appended section.
- Test scripts and logs are in `/tmp/auditscripts/r2_*.py`, outside the repo.

### Health checks (round 2)

| Check | Result |
| --- | --- |
| `claude plugin validate --strict .` | √ Validation passed (exit 0). One directory warning remains (no icon). |
| `python3 scripts/plugin_health.py` | 0 errors, 0 warnings. |
| `python3 -m pytest -q -p no:cacheprovider --cov=lib/npu_harness --cov-branch` | **1,541 passed** in 21 s. 100% line and branch coverage (2,552 statements, 748 branches) across 22 modules, including the new `shellguard`, `integrity` and `launcher` modules. |
| `ruff check .` / `ruff format --check .` | All checks passed / 237 files already formatted. |

### Status of round-1 findings

| ID | Status | Evidence (round 2) |
| --- | --- | --- |
| H1 | **partly fixed** | Fixed: (1) Write and Edit to `.npu/**` and `config/gates.toml` are denied, including `./config//gates.toml`, `config/../.npu/state.json` and paths through symlinks `npulink→.npu` and `cfg→config`. (2) A project `gates.toml` can now only tighten: `checks=[]`, `freeze=[]` and `mode="auto"` are ignored (G1 still 9/9, G2 8/8, G1 stays `review`), and moving `closes` or `next_stage` gives rc 1. (3) The deny text no longer invites a self-opened ECO. (4) In Bash, `npu-gate record`, `npu-state eco open\|close` and `init --force` get `ask`, also through `env`, `command`, `sudo`, `/usr/bin/time`, `bash -c`, `python3 bin/npu-gate`, and with `&&` chains. (5) `state_valid` now requires a matching record for every closed gate (G0 shows "✗ G0 is passed but .npu/gates/G0.json is missing"). Still open: see R2-M1, R2-M3 and R2-M4. On a state hand-edited to G0 and G1 passed with no record files, `begin S3` gives rc 0 and `npu-gate record G2 --decision pass` gives rc 0, because only G0 runs `state_valid` and `begin` does not check records. A state like that can still be written from Bash through an interpreter (`python3 - <<EOF …open('.npu/state.json','w')…` is allowed). A forged two-field record `{"gate":"G0","decision":"pass"}` satisfies `state_valid`. |
| M1 | **fixed** | Every S1 and S2 template copied verbatim now fails `no_placeholders`, which flags `EXAMPLE` lines in any table and `{{…}}`. For example, `market-sizing.md` has 33 hits, `nre-cost-model.md` 64, `business-case.md` 35 and `competitive-brief.md` 18; `scorecard.md` has 7 example rows and 12 placeholder hits. Residual (low): bare `(product working name)` and `<owner>` markers are not flagged on their own. |
| M2 | **partly fixed** | The symlinked frozen folder is now denied for Write, for `npu-guard PATH` and for Bash (`docs/business→external`, `reqlink/srs.md`). Case variants are still allowed: `DOCS/business/mrd.md`, `docs/Business/mrd.md`, `.NPU/state.json` and `config/GATES.toml` (R2-L1). |
| M3 | **fixed** | `--paths a b` and repeated `--path` both work. `./docs//requirements/srs.md` and an absolute path are stored as `docs/requirements/srs.md` and unlock the file. `../x.md` gives rc 1 "outside the project". The contract §7 is updated. |
| M4 | **fixed** | `/npu:requirements` now runs PRD → SRS → budget (chief architect) → power states and interfaces, which take their numbers from `ppa-budget.md` (`skills/requirements/SKILL.md:49-50,79`; `skills/power-state-spec/SKILL.md:21,56`; `skills/interface-spec/SKILL.md:21,54`). |
| M5 | **fixed** | `skills/concept/SKILL.md:32,48,73` and `agents/product-manager.md:27-28,48` now say: three hypothesis bullets in S1, confirmed in S2. |
| M6 | **partly fixed (by design)** | Numeric problems are now errors: `nan` and `inf` scores, negative weights, negative children, an `inf` or `nan` budget, `1e309`, and a 150% margin. The contract rules (SRS title scope, SPEC ranges, `BM-NN` IDs, budget metric scope, scorecard `COMP-` columns in `competitors.md`) are reported as **warnings** (`title-scope`, `spec-range`, `benchmark-id`, `scorecard-unknown-comp`), and contract §7 now says warnings never fail a gate. So gates still pass with those rows; this is a deliberate design choice. |
| M7 | **fixed** | `skills/nre-cost-model/SKILL.md:36` adds "Create the document first … before any other step writes into it". |
| L1 | fixed | No tracebacks: a `state.json` that is not valid UTF-8 gives rc 1 "cannot read …" for every CLI. `init` over a folder gives an rc 1 message. `matrix` with an unreadable MRD gives an rc 1 message. `npu-gate check G1 \| head -1` prints no traceback. |
| L2 | fixed | The check now prints "✗ artifacts_exist: unreadable: docs/business/mrd.md (not valid UTF-8)". |
| L3 | fixed | `--project ""`, `"bad name"`, 65 characters, and `--as-of` `2026-13-01` or `yesterday` give rc 2. The state is checked against the schema before it is written. |
| L4 | fixed | `begin` while another command runs gives rc 1 "/npu:init (S0) is running since …". A closed stage gives rc 1 "S1 is closed …". `s1` and `S99` give rc 2. S4 gives "not built". |
| L5 | fixed | Re-deciding a gate needs `--reopen --notes` (blank notes are refused), and the record keeps `reopened_from`. See R2-L6 for a side effect. |
| L6 | mostly fixed | doctor, trace, review and requirements now pre-approve their read-only and `--write` CLIs. `/npu:gate` deliberately leaves out `npu-gate record`, which also gets `ask` from the Bash guard. |
| L7 | fixed | Trace build plus render at 8,000 rows per document takes 0.35 s (it was 2.1 s at 2,000). |
| L8 | partly fixed | `clear` is added to the SessionStart matcher. FileChanged still returns no `watchPaths`, and the literal matcher still watches only root-level `state.json` and `gates.toml`. |
| L9 | partly fixed | A BOM, U+2028 and 4-space-indented code are now handled correctly. A table inside a `>` quote is still ignored (missing-table). |
| L10 | fixed | "Run the MLPerf example workload" no longer gives an error. |
| L11 | fixed | `**Status:** Target (not a Datasheet)` gives 0 errors. |
| L12 | fixed | The checklists (moved to `skills/gate-review/references/checklists.md`) now list `G2-A7 budget_valid` and `frozen_intact`, and the wrong ppa-budget line is gone. |
| L13 | fixed | `skills/system-requirements-spec/SKILL.md:51`: `Frozen` stays a valid value but no step sets it. |
| L14 | fixed | An empty run now scores 0.0 (every component 0). The scorer adds "Spec value accuracy"; the good fixture scores 58.9 against NVDLA ground truth, with value accuracy 0.00 for a different product, which is expected. |
| L15 | fixed | Checklist G1-H3 now reads "LLM prefill and decode when the segment runs decoder models; otherwise the segment's own reference workloads". |
| L16 | fixed | TTIHP27a now shows "Chips expected 2027-07-12; ship…", and "PDK fit" is a scored criterion. |
| L17 | fixed | No project-relative `docs/PLAN.md` or plugin `docs/research/…` references remain in skills or templates. |
| L18 | fixed | Simulated Python 3.9: a SessionStart hook prints a `systemMessage` saying "npu plugin hooks are inactive …"; other hooks exit 0 silently; plain CLI use gives rc 1. `launcher.py` parses as Python 3.8 syntax. |
| L19 | partly fixed | The README now has `/plugin install npu@holechip`, and the checklists moved to `references/`. There is still no icon. |

The fixes the coordinator listed beyond round 1 also hold:

- Stub gates G3, G8 and G12 are refused for `record` and `check`: rc 1 "not built in this plugin version".
- `begin` refuses closed stages.
- BrokenPipe no longer prints a traceback.
- The ECO syntax is fixed.
- The scorer handles an empty run (0.0) and scores value accuracy.

### Adversarial log: new mechanisms

**Bash guard** (frozen `docs/requirements/**`, `docs/business/mrd.md`; 103 commands, `/tmp/auditscripts/r2_bash.py`):

- **Denied as expected (38).**
  - Redirections: `>`, `>>`, `>|`, `&>`, `1>`, `2>>`, `: >`, bare `>`, and `cat > F <<EOF`.
  - Writing commands: `tee -a`, `sed -i`, `sed -i.bak`, `perl -pi`, `cp`, `mv`, `rm`, `truncate`, `dd of=`, `install`, `ln`.
  - Folder-level changes: `rm -rf docs`, `mv docs`, `rm -rf .npu`, and redirects into `.npu/state.json` and `config/gates.toml`.
  - Path forms: quoted and absolute paths, `./…//…/../…`, a symlink outside the project pointing at a frozen file, a symlinked folder inside the project, a relative path read from the shell's `cwd` (`srs.md` in `docs/requirements`), and `../business/mrd.md`.
  - Shells and substitutions: `bash -c`, nested `bash -c`, `( … )`, `{ …; } >`, `$( … )`, `sudo -u`, `env FOO=1`, `$((…))`, and a trailing `#` comment.
  - Interpreters: `python3 -c "open('F','w')"` and `pathlib.Path('F').write_text`.
  - Malformed input: an unbalanced quote, a NUL byte, and huge commands.
- **Allowed although they change a frozen or protected path (bypasses, 47):**
  - `sed --in-place=.bak`.
  - Globs, character classes and variables: `docs/req*/srs.md`, `mr[d].md`, `rm -rf docs/*`, `rm -rf *`, `$PWD/…`, `F=…; > $F`.
  - Directory changes inside the command: `cd docs/requirements && …`, `pushd …;`.
  - Shell flags and indirection: `bash -lc '…'`, `sh -ec '…'`, a backtick substitution, `eval '…'`.
  - Wrappers not stripped: `timeout 5 sed -i`, `nice sed -i`, `xargs … rm`, `find … -delete`, `find … -exec rm`.
  - `python3 -c` with `mode='w'`, with a variable path, `os.remove` or `shutil.copy`.
  - `python3 - <<'EOF'` and `python3 <<EOF` (both can write `.npu/state.json`).
  - Other interpreters and editors: `node -e`, `ruby -e`, `perl -e 'open(F,">…")'`, `awk -i inplace`, `ex -sc`, `vim -es`.
  - Git: `git checkout -- F`, `git restore F`, `git stash`, `git reset --hard`.
  - Other writers: `patch`, `rsync`, `tar -C`, `unzip -d`, `sponge`, `curl -o`, `wget -O`, `chmod 000`, `touch`.
  - The project root or an ancestor of it (R2-M2): `rm -rf ./`, `rm -rf <root>/`, `rm -rf ../<root>`, `mv . ../x`.
  - The variables, globs, `cd` and `eval` cases are documented limits (`shellguard.py:20-25`, contract §7). The rest are not.
- **False denials (2):** `cp <frozen> /tmp/copy.md` (documented) and a heredoc body line `rm docs/…` inside `cat > notes.md <<'EOF'`.
- **Robustness:** a non-string command or a string `tool_input` gives rc 0 and no output. Outside a project the hook stays silent. A 20k-line heredoc takes 0.63 s. **A 1 MB command takes 12.5 s against a 15 s timeout** (R2-L5).

**Approval prompts** (`ask`):

- Correct for: plain calls, `--paths`, `> /dev/null`, `env -i`, `FOO=1 command`, `/usr/bin/time -v`, `bash -c`, a quoted absolute launcher path, `python3 /…/bin/npu-gate`, and `&&` chains.
- **Allowed with no ask** (R2-M3): `timeout 30 npu-gate record …`, `nice npu-gate record …`, `bash -lc '…'`, `sh -ec '…'`, `eval '…'`, `xargs … npu-gate record`, `G=npu-gate; $G record …`, `PYTHONPATH=… python3 -m npu_harness.cli_gate record …`, and `python3 -c "…main(['record',…])"`.

**Frozen hash integrity** (good fixture, G0, G1 and G2 recorded: 14 files hashed; `/tmp/auditscripts/r2_integrity.py`):

| Case | G2 `frozen_intact` | SessionStart context | Verdict |
| --- | --- | --- | --- |
| `srs.md` edited | ✗ "changed since G2" | "Frozen files changed without an ECO" | pass |
| edited, then reverted to the same bytes | ✓ | quiet | pass (identical content) |
| `prd.md` deleted | ✗ "vanished" | flagged | pass |
| `prd.md` renamed to `prd2.md` | ✗ "vanished" (`prd2.md` not reported) | flagged | pass |
| **new file** `docs/requirements/extra.md` | ✓ (not detected) | quiet | **fail (R2-M4)** |
| `srs.md` edited **and** the record hash rewritten | ✓ | quiet | **fail (R2-M4)**; records are writable through interpreter routes |
| `G2.json` deleted and `srs.md` edited | ✓ "1 hashed" | quiet | **fail (R2-M4)**; G1 and G2 do not run `state_valid` |
| ECO open, edit, ECO close | ✓; close says "Re-hashed … G2" | quiet | pass |
| tampered, then a broad ECO `docs/**` closed | ✓ (tampering absorbed) | quiet | acceptable: a human-approved ECO, but close does not list what changed |

The Stop hook stays quiet after G2 because no command is active. After G2 the only signal is the SessionStart context.

**`gates.toml` union rule:**

- Refused or ignored correctly: removing checks, artifacts or freeze globs; a weaker mode; moving `closes` or `next_stage`; non-list `checks`; non-table gates.
- Accepted:
  - adding a new gate `G13`, which can only tighten;
  - an `artifacts` path outside the project (low);
  - adding a check to stub `G3`, which then becomes "built" and `record G3 pass` gives rc 0, stage S5 (R2-L3).

**`--reopen`:** see L5. Reopening G0 to `fail` while G1 is passed leaves G1 passed, stage S3 and the freeze in place, with no warning (R2-L6).

**State schema with old state files:** a state without `as_of`, `pilot` and `business_model` works with `show`, `check`, `begin` and `end`, and the defaults are written back (`null`, `open-shuttle`, `commercial`). `as_of = "not-a-date"` and `schema_version = 2` give rc 1 with clear schema messages.

**New init flags:**

- Accepted: `--as-of 2026-12-01`, `--pilot fpga`, `--business-model academic`, `--profile embedded`, `--pdk none`.
- Bad values give rc 2 with clear messages.
- `--pdk none --pilot open-shuttle` is accepted, although an open shuttle needs a PDK (low; noted under R2-L8).

### New findings (round 2)

| ID | Sev | Component | File:line | Finding | Evidence | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- |
| R2-M1 | medium | Bash guard coverage | `lib/npu_harness/shellguard.py:36,40-41,44-47,152-159,189` | Several bypasses are cheap to close and are not among the documented limits (variables, globs, `cd`, `eval`). Wrappers `timeout`, `nice`, `xargs`, `stdbuf` and `ionice` are not stripped. `bash -lc` and `sh -ec` are missed (only a separate `-c` is recognised). `sed --in-place=SUF` is missed (exact match). `find -delete` and `-exec` are missed. `git checkout`, `restore`, `stash` and `reset` are missed. Interpreter code read from stdin or `-e` is missed (`python3 - <<EOF`, `node -e`, `ruby -e`, `perl -e`). `python -c` with `mode='w'`, a variable path, `os.remove` or `shutil` is missed. So is `awk -i inplace`. Through these routes `.npu/state.json` and gate records can be rewritten. Frozen-file edits are still caught later by `frozen_intact`, but state edits are not. | 47 BYPASS rows in the Bash guard log above. | Add the wrappers; treat any `-[a-z]*c[a-z]*` option of a shell as `-c`; match `--in-place*`; add rules for `find`, `git`, `rsync`, `tar`, `unzip`, `patch`, `curl -o`, `wget -O` and `awk -i`. For interpreters given `-e`, `-c` or a heredoc on stdin, scan the code text for any protected or frozen path string and deny. Turn targets that cannot be resolved (`$`, `*`, a backtick, after `cd`) into `ask` when their static prefix overlaps a frozen or protected prefix. |
| R2-M2 | medium | Bash guard: project root | `lib/npu_harness/guard.py:91-98,216-218` | The project root and its ancestors count as "outside the project", because `relative_to_root` returns None for the root itself. `rm -rf ./`, `rm -rf <root>/`, `rm -rf ../<root>` and `mv . ../x` are allowed. They delete or move `.npu/` (state and gate records, which are the integrity anchor) and every frozen file. | Bash edge-case log: all four allowed. | In `decide_shell_target`, deny when the target is the project root or a parent of it and any protected or frozen glob exists. |
| R2-M3 | medium | Approval `ask` | `lib/npu_harness/shellguard.py:36,162-170,187-192` | The approval for `npu-gate record` and `npu-state eco` is bypassed by `timeout`, `nice`, `bash -lc`, `sh -ec`, `eval`, `xargs`, a variable command name, `python3 -m npu_harness.cli_gate`, or `python3 -c` importing `main`. Any agent with Bash (including `gate-reviewer`) can then record, waive or ECO without the user being asked, unless the session's own permission mode prompts. | Approval prompt log above. | The R2-M1 wrapper and shell-flag fixes. Also match `npu_harness.cli_gate` and `cli_state` module invocations and the string `npu-gate record` in interpreter code. As a defence in depth, `record`, `eco` and `init --force` could require `--reviewer` to match an approval recorded by the hook. |
| R2-M4 | medium | Integrity anchors | `lib/npu_harness/integrity.py:118-144`; `lib/npu_harness/checks.py:306-343`; `config/gates.toml` (G1 and G2 checks); `lib/npu_harness/cli_state.py` (`cmd_begin`) | (a) Files **added** under a freeze glob after the gate are not detected; only hashed files are compared. (b) Deleting a gate record, or rewriting its `frozen_hashes`, silently disables `frozen_intact` for that gate. (c) `state_valid`, the record cross-check, runs only at G0, and `begin` does not check records. So `begin S3` and `record G2 pass` work on a state whose G0 and G1 have no records, and a two-field forged record passes `state_valid`. Combined with R2-M1, a session can forge gate history. | Integrity table rows "new file", "hash rewritten" and "G2.json deleted". H1 row: `begin S3` and `record G2 pass` give rc 0 on the hand-edited state. | Add `state_valid` to G1 and G2 and call its record cross-check from `begin` and `record`. Validate records against `gate-record.schema.json`. In `frozen_intact`, report files matching a passed gate's freeze globs that are not hashed ("added"), and report a passed gate with freeze globs whose record or hashes are missing. |
| R2-L1 | low | guard on case-insensitive volumes | `lib/npu_harness/guard.py:63-74,140-149` | Case variants are allowed: `.NPU/state.json`, `config/GATES.toml`, `DOCS/…`. On macOS (case-insensitive by default) they are the same files. | M2 row. | Casefold both the glob and the path when the volume is case-insensitive (probe once with `os.path.samefile` on a case-flipped name). |
| R2-L2 | low | `npu-gate record --mode` | `lib/npu_harness/cli_gate.py:121` | `--mode auto` on a `review` gate is accepted and stored (`G0 mode stored: auto`), so a weaker mode can still be chosen at record time even though `gates.toml` can no longer lower it. Only the gate skill's confirmation and the Bash `ask` stand in the way. | H1 (b2) log. | Refuse a mode weaker than the configured one unless `--notes` names the user's approval, or store both modes. |
| R2-L3 | low | stub gates | `lib/npu_harness/gates.py:179-224,261-270` | A project can add a check to stub G3, which makes it "built"; `record G3 pass` then succeeds and moves the stage to S5. (`gates.toml` is now protected from Write and Edit, so only the user or a Bash bypass can do this.) | Union-rule log. | Decide whether a gate is built from the plugin defaults only. |
| R2-L4 | low | shell guard precision | `lib/npu_harness/shellguard.py:88-108` | Heredoc bodies are parsed as commands, giving false denies (a `rm docs/…` text line inside `cat > notes.md <<'EOF'`). Copy sources are also refused (documented). | False-denial list above. | Skip heredoc bodies when splitting commands (track `<<WORD` to `WORD`). |
| R2-L5 | low | Bash guard cost | `lib/npu_harness/shellguard.py:63-80`; `hooks/hooks.json` (PreToolUse timeout 15 s) | `shlex` takes 12.5 s on a 1 MB command. About 1.3 MB exceeds the 15 s timeout, and the hook then fails open. | Bash edge-case log. | Cap the analysed length (for example 256 KB, then answer `ask`), or use a faster tokenizer. |
| R2-L6 | low | `--reopen` cascade | `lib/npu_harness/gates.py:427-494` | Reopening an earlier gate (G0 → fail) leaves later gates passed, the stage at S3 and the freeze unchanged, with no warning. | Log: "after: G0 failed G1 passed stage S3". | Warn and list the later gates that now rest on a failed gate, or require `--reopen` of those too. |
| R2-L7 | low | NotebookEdit | `hooks/hooks.json` (matcher `Write\|Edit`); `lib/npu_harness/hookio.py` (`tool_file_path`) | `NotebookEdit` is not matched, and the guard reads only `file_path`, not `notebook_path`, so a protected `.npu/x.ipynb` is allowed. | H1 (a) log. | Add `NotebookEdit` to the matcher and read `notebook_path`. |
| R2-L8 | low | template markers | `lib/npu_harness/validators.py` (`placeholder_issues`) | Bare `(product working name)` and `<owner>` markers are not flagged on their own. Every shipped template also carries `EXAMPLE` or `{{` markers, so verbatim copies still fail. | Spot check. | Optionally flag `(…name…)` and `<lowercase-word>` patterns taken from the templates. |

### Updated verdict

**Ready with fixes.**

The round-1 high (H1) is reduced to medium. The direct routes are closed: Write and Edit to state and config are denied, the gate configuration can only tighten, and the approval `ask` works for normal invocations. All other round-1 mediums are fixed or deliberately redesigned (M6 as warnings), and 17 of 19 lows are fixed or mostly fixed. The health checks are green with 1,541 tests and 100% branch coverage.

The four new mediums all concern the new Bash guard and the integrity anchors:

- cheap Bash-guard bypasses (R2-M1);
- deleting the project root is allowed (R2-M2);
- the approval `ask` can be bypassed (R2-M3);
- forged gate history and files added under a freeze are not detected (R2-M4).

None of them is triggered by normal use; each needs a deliberate workaround that the deny messages explicitly forbid. They should still be fixed before relying on the freeze for audit purposes.

Round-2 counts: **0 high, 4 medium (new), 8 low (new)**. Still open from round 1: H1, M2, M6 partly (M6 by design); L6, L8, L9 and L19 partly.
