# Status: {{PROJECT}} — week of {{DATE}}

Stage **{{STAGE}}** · next gate **{{NEXT_GATE}}** ({{NEXT_GATE_MODE}} mode) · overall **{{RAG}}**  <!-- Green | Amber | Red, rule below -->

## Headline

One or two sentences: where the project is and the single most important thing for the coming week.

## Gates

| Gate | Status | Mode | Decided | Record | Tag |
| --- | --- | --- | --- | --- | --- |
| G0 Kickoff | | | | | |
| G1 Concept approval | | | | | |
| G2 Spec freeze | | | | | |

## Next-gate blockers

Failing checks and missing artifacts from `npu-gate check {{NEXT_GATE}}`, one line each, with the owner who fixes it.

## Done since last report

Artifacts created or changed (from `git log --since`), gates recorded, ADRs accepted.

## Top risks

The five highest-scoring open risks (Score = Likelihood × Impact), with owner, trend since last report and next mitigation step.

| ID | Risk (short) | Score | Trend | Owner | Next step |
| --- | --- | --- | --- | --- | --- |

## Decisions needed from the user

Numbered questions, each with the options and a recommendation.

## Plan for next week

Commands to run and the expected artifacts.

## Sources

Every number above comes from a gate record, `npu-state show`, the risk register or a tagged document; cite the path.
