---
name: risk
description: Use when the user runs /soc:risk to update the chip project's risk register - add a new risk, review and re-rate all open risks, or close RISK-NNN with evidence - through the program manager. User-invoked only.
argument-hint: "[add \"risk text\" | review | close RISK-NNN \"evidence\"]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-trace validate *)
---

# /soc:risk — update the risk register

## Purpose

Keep `docs/program/risk-register.md` current: new risks with owner, rating, mitigation and trigger; re-rated open risks; closed risks with evidence. Delegates to `soc:program-manager`, which follows the `risk-register` skill.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS`
  - `add "<risk text>"`: one new risk; the program manager rates it and asks for anything missing.
  - `review` (default when empty): re-rate every `Open` and `Mitigating` risk and add risks visible in the current stage's files.
  - `close RISK-NNN "<evidence>"`: close one risk; evidence is a file path, gate record or ADR.
- `docs/program/risk-register.md` and the current stage's artifacts.

## Outputs

`docs/program/risk-register.md` (Risk table, contract §4): `| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |`

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /soc:init first."`

   If there is no project, stop and suggest `/soc:init`. If the register is missing, the program manager seeds it from `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md`.

2. **Parse the request** from the arguments under Inputs (`add`, `review`, `close`; empty means `review`). For `close`, confirm the evidence path exists before delegating.

3. **Delegate to `soc:program-manager`** (Agent tool, `subagent_type: "soc:program-manager"`). Brief: the request and its text; the current stage from step 1; follow the `risk-register` skill; keep the exact table header; owners are subagent names; tag numbers inside text cells; validate the file; report the changed rows and the top five risks by score (Likelihood × Impact).

4. **Validate.** `npu-trace validate docs/program/risk-register.md`. If red, send the error back to the program manager once, then report.

5. **Report.** Show the changed rows and the top five risks with owner and score. High risks (score 15 or more) get one line each on the next mitigation step.

## Quality checks

```bash
npu-trace validate docs/program/risk-register.md
grep -nE '^\| RISK-[0-9]{3} ' docs/program/risk-register.md
```

## Pitfalls

- Closing a risk without evidence, or deleting its row, hides history; close with evidence and move the row under `## Closed risks`.
- A `Score` column breaks the machine table; scores are shown in chat and reports only.

## References

- `risk-register` skill: `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/SKILL.md`
