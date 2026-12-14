---
name: gate-review
description: Use when a gate (G0 Kickoff, G1 Concept approval, G2 Spec freeze) must be checked, reviewed, approved or recorded; when /npu:gate runs in auto, review or approve mode; when the program manager assembles a gate package; or when the gate reviewer scores a checklist item by item with file:line evidence.
---

# Gate review

## Purpose

Decide whether a sub-stage's evidence is good enough to move on, in a way that a stranger can audit. A gate has two halves: automated checks from `config/gates.toml`, run by `npu-gate check`, and human-judgement items that no script can score (for example "differentiators agreed" at G1 or "change control configured" at G2). The checklists for G0, G1 and G2 are in `${CLAUDE_SKILL_DIR}/references/checklists.md`; this skill holds the modes, the scoring rules and the exact record commands.

**Other SoCs:** the gates, modes and record format are the same; the checklist items say how to read them for a non-NPU product, an IP block, an FPGA or no-build pilot, a non-commercial business model and an automotive project.

## Inputs

- Gate ID: `G0`, `G1` or `G2` (G3 and later are not built yet; the CLI refuses gates with no checks).
- Mode: `auto`, `review` or `approve`. Default: the gate's mode in `.npu/state.json` (from `config/gates.toml`), `auto` for every gate unless the project changed it.
- Project facts from `npu-state show --json`: product kind (in `CLAUDE.md`), `pilot`, `pdk`, `shuttle`, `tile`, `automotive`, `business_model`, `as_of`.
- Gate definitions: the project's `config/gates.toml` if present, else `${CLAUDE_PLUGIN_ROOT}/config/gates.toml`. Each gate lists `artifacts`, `checks`, `freeze`, `closes` and `next_stage`.
- Evidence: the artifact files the gate lists, plus `npu-gate check G<n> --json`, `npu-trace validate --json` and `npu-trace matrix --json`.
- Checklists: `${CLAUDE_SKILL_DIR}/references/checklists.md`.

## Outputs

| Output | Written by |
| --- | --- |
| Stage documents at `Approved` and the next major version, with a revision row, committed | the main session, after a pass decision and before the record |
| `.npu/gates/G<n>.json` (gate, decision, mode, reviewer, decided_at, checks, notes, `doc_versions`, `git` commit, tag) | `npu-gate record`, run by the main session only |
| Git tag `npu/<project>/G<n>` | `npu-gate record` (in a git work tree; `--no-tag` opts out) |
| `.npu/state.json` gate status, stage move, freeze globs and frozen-file hashes | `npu-gate record` only |
| Verdict block | `npu:gate-reviewer`, returned to the main session |
| Gate package (evidence list, failing checks, owners) | `npu:program-manager`, returned to the main session |

## Procedure

1. **Pick the mode.** Modes rank `auto` < `review` < `approve`. Use the requested mode, else the gate's configured mode. A mode weaker than the configured one needs the user's explicit confirmation in chat; without it, use the configured mode.

   | Mode | Who judges the human items | Record command (main session) |
   | --- | --- | --- |
   | `auto` | G0: nobody (checks only). G1, G2: the user answers the required items | `npu-gate record G<n> --decision pass --reviewer <auto for G0, else the user's name> --mode auto [--notes ...]`, only when every check passes; otherwise record nothing |
   | `review` | `npu:gate-reviewer` | `npu-gate record G<n> --decision pass\|fail --reviewer gate-reviewer --mode review --notes "<verdict notes>"` |
   | `approve` | `npu:gate-reviewer`, then the user approves | Show the verdict, get an explicit yes, then `npu-gate record G<n> --decision pass --reviewer "<approver>" --mode approve --notes "<verdict notes>; approved by <approver>"` |

   `npu-gate record` reruns the checks and refuses `pass` while any check fails; the harness asks the user's permission before every record. A pass is versioned and committed first (step 5). `--decision waive` needs `--notes` with the reason, and only the user may ask for a waiver. Re-deciding a gate that is not open needs `--reopen --notes "<why>"`, on the user's request only.

2. **Run the automated checks.**

   ```bash
   npu-gate check G<n>
   npu-gate check G<n> --json
   ```

   Each line maps to a check ID in `lib/npu_harness/checks.py` and prints pass or fail with a detail. `frozen_intact` (G1, G2) fails when a file frozen by an earlier pass changed without an open ECO, whichever tool changed it. `docs_versioned` (G1, G2) checks every document's control table and revision history. `automotive_requirements` (G2) passes with "automotive profile off" when off; when on it needs `REQ-SAF-NNN` rows, a `Safety` spec row naming an ASIL and a spec row naming an AEC-Q100 grade.

3. **Score the checklist.** Open the gate's table in `${CLAUDE_SKILL_DIR}/references/checklists.md`. Score every item `pass` or `fail`, each with at least one `path:line` citation (use `grep -n` to find the line). Read each item against the product kind, pilot, business model and as-of date; the table says how. In as-of mode, evidence dated on or before `as_of` satisfies a source item, and a cited source dated after it is a finding.

4. **Decide.** Verdict `pass` only when every automated check and every required item pass. Items marked "automotive" apply only when `automotive` is true; "tile fit" only for a shuttle pilot. Write the notes (under 600 characters) as: what passed, what failed with citations, what is advised.

5. **Version and commit (main session, pass only).** Set each stage document's control table to `Approved` at the next major version (`0.x` → `1.0`, `1.y` → `2.0`) with today's date, add a revision row "Approved for G<n> (<mode>)", re-run `npu-trace validate` and `npu-gate check G<n>`, then `git add` the stage's paths and `git commit -m "docs(product-research): approve for G<n>" -- <paths>` when the project is its own git repository. Never edit a frozen file in this step. `/npu:gate` step 4 lists the documents per gate.

6. **Record (main session only).** Run the record command for the mode after the user's yes where the mode needs one. After `pass` or `waive`, `npu-gate record` stores the document versions and the commit, appends the gate's freeze globs, hashes the frozen files, moves the stage to `next_stage` and tags the commit. Show the user `npu-state show` afterwards; pushing commits and tags is their decision.

## Quality checks

```bash
npu-gate check G0
npu-gate check G1
npu-gate check G2
npu-trace validate
npu-trace matrix
npu-state show
```

## Pitfalls

- Recording a gate from the gate reviewer or any other subagent bypasses the human loop; only the main session records, after the user's yes where the mode needs one.
- Auto mode on G1 and G2 still needs the required human items; green checks cannot see whether differentiators are agreed or change control is accepted.
- A fork of the main conversation inherits the authors' reasoning and is not independent; the reviewer must be the named `npu:gate-reviewer` subagent.
- A green automated run is not a pass in review mode; the required human items still need evidence.
- Holding a non-NPU product, an FPGA pilot or a free IP to NPU, shuttle or revenue wording fails good projects; read the items against the project facts.
- Waivers hide debt. Record the reason, the owner and the follow-up risk (`RISK-NNN`) for every waiver.
- After a pass, frozen files are hashed; any change without an open ECO fails `frozen_intact` at the next gate and in `npu-gate ci`. Plan ECOs before the gate, not after.
- Approving documents before the decision, or committing the user's unrelated changes with the gate commit, corrupts the audit trail.
- `npu-gate record` moves the stage. Recording the wrong gate ID moves the project; double-check the ID against `npu-state show` first.

## References

- Checklists G0–G2: `${CLAUDE_SKILL_DIR}/references/checklists.md`
- Phase 1 interface contract §5 to §7 and update 1 §4 to §7 (plugin guidance, not project sources): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md`
- ISO 26262-1:2018 Road vehicles — Functional safety: https://www.iso.org/standard/68383.html
- Automotive Electronics Council, AEC-Q100 "Failure Mechanism Based Stress Test Qualification for Integrated Circuits" (temperature grades), published on the AEC documents page
- OpenTitan development stages (sign-off checklists as gate model): https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/303543449838578c1e95b3ef6ef7afdef411142d/doc/project_governance/development_stages.md
